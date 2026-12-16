import 'dart:io';

import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import 'package:provider/provider.dart';

import '../design_system/myagent_components.dart';
import '../models/gguf_artifact_policy.dart';
import '../services/provider_definition_service.dart';
import '../services/native_inference_service.dart';
import '../services/native_inference_tuning_settings.dart';
import '../services/provider_service.dart';
import '../services/web_provider_catalog.dart';
import 'capability_profile_screen.dart';
import '../webviews/ai_webview_manager.dart';
import '../widgets/chat_model_selection.dart';
import '../design_system/myagent_tokens.dart';
import '../widgets/video_components_dialog.dart';

class ProviderPanel extends StatefulWidget {
  final Future<List<WebProviderCatalogEntry>> Function() catalogLoader;
  final Future<List<Map<String, dynamic>>> Function() ollamaModelsLoader;
  final Future<Map<String, List<Map<String, dynamic>>>> Function()
      managedGgufInventoryLoader;
  final Future<Map<String, dynamic>> Function() managedLocalPackagesLoader;
  final Future<Map<String, dynamic>> Function() downloadedImageModelsLoader;
  final Future<List<Map<String, dynamic>>> Function()
      imageGenerationProvidersLoader;
  final Future<List<Map<String, dynamic>>> Function()
      videoGenerationProvidersLoader;

  const ProviderPanel({
    super.key,
    this.catalogLoader = WebProviderCatalog.load,
    this.ollamaModelsLoader = NativeInferenceService.listLocalOllamaModels,
    this.managedGgufInventoryLoader =
        NativeInferenceService.listManagedGgufInventory,
    this.managedLocalPackagesLoader =
        NativeInferenceService.listManagedLocalModelPackages,
    this.downloadedImageModelsLoader =
        NativeInferenceService.listDownloadedImageGenerationModels,
    this.imageGenerationProvidersLoader =
        NativeInferenceService.listImageGenerationProviders,
    this.videoGenerationProvidersLoader =
        NativeInferenceService.listVideoGenerationProviders,
  });

  @override
  State<ProviderPanel> createState() => _ProviderPanelState();
}

class _ProviderPanelState extends State<ProviderPanel> {
  late final AIWebViewManager manager;
  final TextEditingController promptController = TextEditingController();

  List<Map<String, dynamic>> providers = [];
  List<WebProviderCatalogEntry> webCatalog = [];
  bool loadingCatalog = true;
  String? catalogError;
  String? selected;
  String? currentProvider;
  Widget? currentView;
  String requestStatus = 'idle';
  String? requestId;
  String requestResponse = '';
  String? requestRuntimeDetails;
  String? requestError;
  bool sending = false;
  bool loadingProviders = true;
  String? loadError;

  @override
  void initState() {
    super.initState();
    manager = context.read<AIWebViewManager>();
    manager.addListener(_onRuntimeChanged);
    _initializeProviderPanel();
  }

  Future<void> _initializeProviderPanel() async {
    await loadProviders();
    if (!mounted) return;
    await _loadWebCatalog();
  }

  Future<void> _loadWebCatalog() async {
    try {
      final entries = await widget.catalogLoader();
      if (!mounted) return;
      setState(() {
        webCatalog = entries;
        loadingCatalog = false;
        catalogError = null;
      });
      await _reconcileBundledCatalog(entries);
    } catch (error) {
      if (!mounted) return;
      setState(() {
        loadingCatalog = false;
        catalogError = error.toString();
      });
    }
  }

  Future<void> _reconcileBundledCatalog(
    List<WebProviderCatalogEntry> entries,
  ) async {
    try {
      var changed = false;
      final loaded = List<Map<String, dynamic>>.from(providers);
      for (final provider in loaded) {
        if (provider['provider_type'] != 'web') continue;
        final id = provider['id'];
        if (id is! String || id.isEmpty) continue;

        final configuration = provider['configuration'];
        if (configuration is! Map) continue;
        final catalogProviderId = configuration['catalog_provider_id'];
        final schema = configuration['catalog_schema_version'];

        WebProviderCatalogEntry? entry;
        if (catalogProviderId is String &&
            schema is num &&
            schema.toInt() >= 2) {
          for (final candidate in entries) {
            if (candidate.id == catalogProviderId &&
                candidate.id == id &&
                provider['endpoint'] == candidate.uri.toString()) {
              entry = candidate;
              break;
            }
          }
        } else {
          // Recover providers whose catalog marker is missing or stale, but
          // only when both the stable provider id and endpoint identify the
          // bundled catalog entry. Custom Web providers remain untouched.
          final endpoint = provider['endpoint'];
          if (endpoint is String) {
            for (final candidate in entries) {
              if (candidate.id == id &&
                  endpoint == candidate.uri.toString()) {
                entry = candidate;
                break;
              }
            }
          }
        }
        if (entry == null) continue;

        final updatedConfiguration = Map<String, dynamic>.from(configuration);
        updatedConfiguration['catalog_provider_id'] = entry.id;
        updatedConfiguration['catalog_schema_version'] = 2;
        updatedConfiguration['capability_profile'] = {
          'source': 'bundled',
          'version': 2,
          'capabilities': entry.capabilities,
        };

        await ProviderDefinitionService.update(
          id,
          capabilities: entry.capabilities,
          configuration: updatedConfiguration,
        );
        changed = true;
      }

      if (!mounted || !changed) return;
      await loadProviders();
    } catch (error) {
      if (!mounted) return;
      _showError('Could not reconcile bundled Web catalog: $error');
    }
  }

  Future<void> addWebProvider() async {
    if (loadingCatalog) return;
    if (catalogError != null) {
      _showError('Could not load bundled Web catalog: ${catalogError!}');
      return;
    }

    final entry = await showDialog<WebProviderCatalogEntry>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Add Web AI provider'),
        content: SizedBox(
          width: 420,
          child: ListView(
            shrinkWrap: true,
            children: [
              for (final item in webCatalog)
                ListTile(
                  key: ValueKey<String>('web-catalog-${item.id}'),
                  title: Text(item.displayName),
                  subtitle: Text(item.uri.host),
                  onTap: () => Navigator.pop(dialogContext, item),
                ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext),
            child: const Text('Cancel'),
          ),
        ],
      ),
    );

    if (!mounted || entry == null) return;
    if (_definition(entry.id) != null) {
      _showError('${entry.displayName} is already configured.');
      return;
    }

    try {
      await ProviderDefinitionService.create(
        id: entry.id,
        displayName: entry.displayName,
        providerType: 'web',
        endpoint: entry.uri.toString(),
        capabilities: entry.capabilities,
        configuration: {
          'catalog_provider_id': entry.id,
          'catalog_schema_version': 2,
          'capability_profile': {
            'source': 'bundled',
            'version': 2,
            'capabilities': entry.capabilities,
          },
        },
      );
      await loadProviders();
      final created = _definition(entry.id);
      if (created != null) await selectProvider(created);
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> addLocalProvider() async {
    List<Map<String, dynamic>> models;
    List<Map<String, dynamic>> downloadedModels;
    List<Map<String, dynamic>> downloadedProjectors;
    try {
      models = await widget.ollamaModelsLoader();
    } catch (_) {
      models = const [];
    }
    try {
      final inventory = await widget.managedGgufInventoryLoader();
      downloadedModels = (inventory['models'] ?? const [])
          .where((model) =>
              model['path'] is String &&
              !GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(
                model['model_id']?.toString(),
              ) &&
              !GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(
                model['path']?.toString(),
              ))
          .toList(growable: false);
      downloadedProjectors = (inventory['projectors'] ?? const [])
          .where((projector) =>
              projector['artifact_type'] == 'mmproj' &&
              projector['path'] is String &&
              projector['filename'] is String)
          .toList(growable: false);
    } catch (_) {
      downloadedModels = const [];
      downloadedProjectors = const [];
    }
    final projectorParentModels = <String, List<Map<String, dynamic>>>{};
    for (final projector in downloadedProjectors) {
      final projectorPath = projector['path'] as String;
      final rawPackageModelIds = projector['package_model_ids'];
      final packageModelIds = rawPackageModelIds is List
          ? rawPackageModelIds.whereType<String>().toSet()
          : <String>{};
      final matchingModels = downloadedModels.where((model) {
        final modelId = model['model_id'];
        final modelPath = model['path'];
        if (modelId is! String ||
            modelPath is! String ||
            !ProviderDefinitionService.isProjectorPathInPackage(
              modelPath,
              projectorPath,
            ) ||
            (packageModelIds.isNotEmpty &&
                !packageModelIds.contains(modelId))) {
          return false;
        }
        // Package membership is necessary but not sufficient. The projector
        // must match the model family, or a generic "model" projector must
        // carry the same explicit parameter-size marker.
        return ProviderDefinitionService.isProjectorForModelFamily(
          modelPath: modelPath,
          projectorFilename: projector['filename'] as String,
        );
      }).toList(growable: false);
      if (matchingModels.isNotEmpty) {
        projectorParentModels[projectorPath] = matchingModels;
      }
    }

    final localChoices = <Map<String, dynamic>>[];
    for (final model in models) {
      final modelId = model['model_id'] as String;
      final slug = modelId
          .toLowerCase()
          .replaceAll(RegExp('[^a-z0-9]+'), '-');
      final providerSlug = slug.length > 70 ? slug.substring(0, 70) : slug;
      localChoices.add({
        'id': 'local-ollama-${providerSlug.isEmpty ? 'model' : providerSlug}',
        'display_name': modelId,
        'subtitle': 'Ollama · installed on this device',
        'configuration': {
          'model_kind': 'ollama',
          'model_id': modelId,
        },
        'capabilities': const ['chat', 'text-generation'],
        'projectors': const <Map<String, dynamic>>[],
      });
    }

    for (final model in downloadedModels) {
      final modelPath = model['path'] as String;
      final modelId = model['model_id'] as String;
      final associatedProjectors = downloadedProjectors.where((projector) {
        final projectorPath = projector['path'] as String;
        final parents = projectorParentModels[projectorPath] ??
            const <Map<String, dynamic>>[];
        return parents.any((parent) =>
            parent['model_id'] == modelId && parent['path'] == modelPath);
      }).toList(growable: false);
      final projectors = List<Map<String, dynamic>>.from(
        associatedProjectors,
      );
      if (projectors.isEmpty) {
        final adjacentPath =
            ProviderDefinitionService.findAdjacentProjectorPath(modelPath);
        if (adjacentPath != null &&
            ProviderDefinitionService.isProjectorForModelFamily(
              modelPath: modelPath,
              projectorFilename:
                  adjacentPath.replaceAll(String.fromCharCode(92), '/').split('/').last,
            )) {
          final filename = adjacentPath
              .replaceAll(String.fromCharCode(92), '/')
              .split('/')
              .last;
          projectors.add({
            'path': adjacentPath,
            'filename': filename,
            'model_id': filename,
          });
        }
      }

      // Image/video generation GGUFs are not chat models.
      final modelMetadata = model['model_metadata'] is Map
          ? Map<String, dynamic>.from(model['model_metadata'] as Map)
          : const <String, dynamic>{};
      final source = model['source'] is Map
          ? Map<String, dynamic>.from(model['source'] as Map)
          : const <String, dynamic>{};
      final declaredTask = (model['task'] ?? modelMetadata['pipeline_tag'])
          ?.toString()
          .toLowerCase();
      final declaredArchitecture = model['architecture'] ??
          (modelMetadata['architectures'] is List &&
                  (modelMetadata['architectures'] as List).length == 1
              ? (modelMetadata['architectures'] as List).single
              : null);
      final generationCapabilities =
          (model['detected_capabilities'] is List
                  ? (model['detected_capabilities'] as List)
                  : const [])
              .whereType<String>()
              .where((item) =>
                  item == 'image-generation' || item == 'video-generation')
              .toList(growable: false);
      final videoTask = const {
        'text-to-video',
        'text_to_video',
        'video-generation',
        'video_generation',
      }.contains(declaredTask);
      final video = generationCapabilities.contains('video-generation') ||
          videoTask;
      final modelFormat = model['format']?.toString().toLowerCase();
      final revision = source['revision'];
      final sourceModelId = source['model_id'];
      final comfyModelId = source['kind'] == 'hugging_face' &&
              sourceModelId is String &&
              revision is String &&
              RegExp(r'^[0-9a-f]{40}
      localChoices.add({
        'id': ProviderDefinitionService.localGgufProviderId(
          modelId: modelId,
        ),
        'display_name': modelId,
        'subtitle': [
          'GGUF · downloaded · ${model['size_bytes']?.toString() ?? 'size unknown'} bytes',
          if (projectors.length == 1)
            'Vision · ${projectors.single['filename']}'
          else if (projectors.length > 1)
            'Vision · ${projectors.length} compatible projector choices',
        ].join(' · '),
        'configuration': {
          'model_kind': 'gguf',
          'model_path': modelPath,
        },
        'capabilities': [
          'chat',
          'text-generation',
          if (projectors.isNotEmpty) ...['vision', 'image-input'],
        ],
        'projectors': projectors,
      });
    }

    List<Map<String, dynamic>> inventoryOnlyModels = [];
    try {
      final inventory = await widget.managedLocalPackagesLoader();
      inventoryOnlyModels.addAll(
        (inventory['packages'] as List? ?? const [])
            .whereType<Map>()
            .map((item) => Map<String, dynamic>.from(item)),
      );
      inventoryOnlyModels.addAll(
        (inventory['folders'] as List? ?? const [])
            .whereType<Map>()
            .map((item) => Map<String, dynamic>.from(item)),
      );
    } catch (_) {
      // Keep other local discovery sources available if package inventory fails.
    }
    try {
      final imageInventory =
          await widget.downloadedImageModelsLoader();
      inventoryOnlyModels.addAll(
        (imageInventory['models'] as List? ?? const [])
            .whereType<Map>()
            .map((item) => {
                  ...Map<String, dynamic>.from(item),
                  'detected_capabilities': const ['image-generation'],
                  'inventory_source': 'MLX image model',
                }),
      );
    } catch (_) {
      // Image-generation inventory is optional when its runtime is unavailable.
    }
    final uniqueInventoryModels = <String, Map<String, dynamic>>{};
    for (final model in inventoryOnlyModels) {
      final path = model['path']?.toString().trim();
      if (path == null || path.isEmpty) continue;
      final existing = uniqueInventoryModels[path];
      if (existing == null) {
        uniqueInventoryModels[path] = model;
      } else {
        final capabilities = <String>{
          if (existing['detected_capabilities'] is List)
            ...(existing['detected_capabilities'] as List).whereType<String>(),
          if (model['detected_capabilities'] is List)
            ...(model['detected_capabilities'] as List).whereType<String>(),
        };
        existing['detected_capabilities'] = capabilities.toList();
      }
    }
    for (final model in uniqueInventoryModels.values) {
      final modelId = model['model_id']?.toString().trim();
      final modelPath = model['path']?.toString().trim();
      if (modelId == null || modelId.isEmpty || modelPath == null || modelPath.isEmpty) {
        continue;
      }
      final rawCapabilities = model['detected_capabilities'];
      final capabilities = rawCapabilities is List
          ? rawCapabilities.whereType<String>().toSet().toList()
          : <String>[];
      if (capabilities.isEmpty) capabilities.add('unclassified-model');
      final slug = modelId.toLowerCase().replaceAll(RegExp('[^a-z0-9]+'), '-');
      final displayName = model['display_name']?.toString().trim();
      localChoices.add({
        'id': 'local-inventory-${slug.isEmpty ? 'model' : slug}',
        'display_name': displayName == null || displayName.isEmpty
            ? modelId
            : displayName,
        'subtitle': '${model['inventory_source'] ?? model['artifact_type'] ?? 'Local model'} · runtime not verified · inventory only',
        'configuration': {
          'model_kind': 'inventory_only',
          'model_path': modelPath,
          'artifact_type': model['artifact_type'],
          'source_kind': model['source_kind'],
        },
        'capabilities': capabilities,
        'projectors': const <Map<String, dynamic>>[],
        'selectable': false,
      });
    }

    Future<Map<String, dynamic>?> resolveLocalChoice(
      Map<String, dynamic> candidate,
      BuildContext dialogContext,
    ) async {
      final configuration = Map<String, dynamic>.from(
        candidate['configuration'] as Map,
      );
      if (configuration['model_kind'] != 'gguf') return candidate;

      final modelId = candidate['display_name'] as String;
      final modelPath = configuration['model_path'] as String;
      final projectors = List<Map<String, dynamic>>.from(
        candidate['projectors'] as List,
      );
      Map<String, dynamic>? projector;
      if (projectors.length == 1) {
        projector = projectors.single;
      } else if (projectors.length > 1) {
        projector = await showDialog<Map<String, dynamic>>(
          context: dialogContext,
          builder: (selectionContext) => AlertDialog(
            title: Text('Choose Vision projector for $modelId'),
            content: SizedBox(
              width: 400,
              child: ListView(
                shrinkWrap: true,
                children: [
                  for (final item in projectors)
                    ListTile(
                      key: ValueKey<String>(
                        'local-gguf-projector-choice-${item['path']}',
                      ),
                      leading: const Icon(Icons.image_search_outlined),
                      title: Text(item['filename']?.toString() ?? 'mmproj'),
                      subtitle: const Text('Paired with this main GGUF model'),
                      onTap: () => Navigator.pop(selectionContext, item),
                    ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(selectionContext),
                child: const Text('Cancel'),
              ),
            ],
          ),
        );
        if (projector == null || !dialogContext.mounted) return null;
      }

      String? projectorFilename;
      String? projectorIdentity;
      if (projector != null) {
        final projectorPath = projector['path'] as String;
        projectorFilename = projector['filename']?.toString() ?? 'mmproj.gguf';
        projectorIdentity =
            ProviderDefinitionService.projectorIdentityInPackage(
              modelPath,
              projectorPath,
            ) ??
            projector['model_id']?.toString() ??
            projectorFilename;
        configuration['mmproj_path'] = projectorPath;
      }

      return {
        'id': ProviderDefinitionService.localGgufProviderId(
          modelId: modelId,
          projectorIdentity: projectorIdentity,
        ),
        'display_name': projectorFilename == null
            ? modelId
            : '$modelId · $projectorFilename',
        'configuration': configuration,
      };
    }

    if (!mounted) return;
    final searchController = TextEditingController();
    var selectedSpecialtyId = 'text';
    final choice = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) {
          final query = searchController.text.trim().toLowerCase();
          List<Map<String, dynamic>> matchesForSpecialty(
            ChatModelSpecialty specialty,
          ) {
            return localChoices.where((candidate) {
              final capabilities = (candidate['capabilities'] as List)
                  .whereType<String>()
                  .toSet();
              final searchable =
                  '${candidate['display_name'] ?? ''} ${candidate['subtitle'] ?? ''}'
                      .toLowerCase();
              return specialty.capabilityIds.any(capabilities.contains) &&
                  (query.isEmpty ||
                      specialty.label.toLowerCase().contains(query) ||
                      searchable.contains(query));
            }).toList(growable: false);
          }

          final activeSpecialty = ChatModelSpecialty.localProviderAll.firstWhere(
            (specialty) => specialty.id == selectedSpecialtyId,
          );
          final specialtyCounts = {
            for (final specialty in ChatModelSpecialty.localProviderAll)
              specialty.id: matchesForSpecialty(specialty).length,
          };
          final visibleChoices = matchesForSpecialty(activeSpecialty);
          final viewport = MediaQuery.sizeOf(dialogContext);

          return Dialog(
            key: const ValueKey<String>('local-provider-picker-dialog'),
            backgroundColor: MyAgentTokens.surfaceRaised,
            surfaceTintColor: Colors.transparent,
            insetPadding: const EdgeInsets.symmetric(
              horizontal: 24,
              vertical: 24,
            ),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(24),
              side: BorderSide(
                color: MyAgentTokens.primaryBright.withValues(alpha: 0.22),
              ),
            ),
            child: SizedBox(
              width: (viewport.width - 48).clamp(560.0, 1040.0).toDouble(),
              height: (viewport.height - 48).clamp(440.0, 720.0).toDouble(),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(22, 16, 14, 12),
                    child: Row(
                      children: [
                        Container(
                          width: 38,
                          height: 38,
                          decoration: BoxDecoration(
                            color: MyAgentTokens.primary.withValues(alpha: 0.16),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: const Icon(
                            Icons.memory_rounded,
                            color: MyAgentTokens.primaryBright,
                          ),
                        ),
                        const SizedBox(width: 12),
                        const Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Add Local AI Providers',
                                style: TextStyle(
                                  fontSize: 18,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                              SizedBox(height: 2),
                              Text(
                                'Choose a model available on this device',
                                style: TextStyle(
                                  color: MyAgentTokens.textMuted,
                                  fontSize: 11,
                                ),
                              ),
                            ],
                          ),
                        ),
                        IconButton(
                          key: const ValueKey<String>(
                            'local-provider-picker-close',
                          ),
                          tooltip: 'Close',
                          onPressed: () => Navigator.pop(dialogContext),
                          icon: const Icon(Icons.close_rounded),
                        ),
                      ],
                    ),
                  ),
                  const Divider(height: 1, color: MyAgentTokens.border),
                  Container(
                    margin: const EdgeInsets.fromLTRB(20, 12, 20, 14),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 10,
                    ),
                    decoration: BoxDecoration(
                      color: MyAgentTokens.primary.withValues(alpha: 0.07),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: MyAgentTokens.primaryBright.withValues(
                          alpha: 0.16,
                        ),
                      ),
                    ),
                    child: const Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Icon(
                          Icons.info_outline_rounded,
                          size: 17,
                          color: MyAgentTokens.primaryBright,
                        ),
                        SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            'Choose a model by its capabilities. A GGUF main model and its compatible mmproj are shown together as one Vision-capable Provider.',
                            key: ValueKey<String>(
                              'provider-projector-role-independence-guidance',
                            ),
                            style: TextStyle(
                              fontSize: 11,
                              height: 1.4,
                              color: MyAgentTokens.textSecondary,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(18, 0, 18, 14),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          ModelSpecialtySidebar(
                            sidebarKey: const ValueKey<String>(
                              'local-provider-specialty-sidebar',
                            ),
                            specialties: ChatModelSpecialty.localProviderAll,
                            selectedSpecialtyId: selectedSpecialtyId,
                            counts: specialtyCounts,
                            onSelected: (specialty) {
                              setDialogState(
                                () => selectedSpecialtyId = specialty.id,
                              );
                            },
                          ),
                          const SizedBox(width: 16),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                TextField(
                                  key: const ValueKey<String>(
                                    'local-provider-picker-search',
                                  ),
                                  controller: searchController,
                                  onChanged: (_) => setDialogState(() {}),
                                  decoration: const InputDecoration(
                                    hintText: 'Search local models',
                                    prefixIcon: Icon(Icons.search_rounded),
                                  ),
                                ),
                                const SizedBox(height: 12),
                                Expanded(
                                  child: visibleChoices.isEmpty
                                      ? Center(
                                          child: Padding(
                                            padding: const EdgeInsets.all(24),
                                            child: Column(
                                              mainAxisSize: MainAxisSize.min,
                                              children: [
                                                Icon(
                                                  activeSpecialty.icon,
                                                  size: 30,
                                                  color: activeSpecialty.color
                                                      .withValues(alpha: 0.7),
                                                ),
                                                const SizedBox(height: 10),
                                                const Text(
                                                  'No local models found',
                                                  style: TextStyle(
                                                    fontWeight: FontWeight.w700,
                                                  ),
                                                ),
                                                const SizedBox(height: 4),
                                                const Text(
                                                  'Try another specialty or adjust your search.',
                                                  textAlign: TextAlign.center,
                                                  style: TextStyle(
                                                    color: MyAgentTokens.textMuted,
                                                    fontSize: 11,
                                                  ),
                                                ),
                                              ],
                                            ),
                                          ),
                                        )
                                      : ListView(
                                          key: ValueKey<String>(
                                            'local-provider-specialty-${activeSpecialty.id}',
                                          ),
                                          padding: const EdgeInsets.only(
                                            bottom: 8,
                                          ),
                                          children: [
                                            Padding(
                                              padding: const EdgeInsets.fromLTRB(
                                                4,
                                                2,
                                                4,
                                                10,
                                              ),
                                              child: Row(
                                                children: [
                                                  Icon(
                                                    activeSpecialty.icon,
                                                    size: 17,
                                                    color: activeSpecialty.color,
                                                  ),
                                                  const SizedBox(width: 8),
                                                  Expanded(
                                                    child: Text(
                                                      activeSpecialty.label,
                                                      style: TextStyle(
                                                        color: activeSpecialty.color,
                                                        fontWeight: FontWeight.w700,
                                                      ),
                                                    ),
                                                  ),
                                                  Text(
                                                    '${visibleChoices.length} models',
                                                    style: const TextStyle(
                                                      color: MyAgentTokens.textMuted,
                                                      fontSize: 11,
                                                    ),
                                                  ),
                                                ],
                                              ),
                                            ),
                                            for (final candidate in visibleChoices)
                                              Container(
                                                margin: const EdgeInsets.only(
                                                  bottom: 7,
                                                ),
                                                decoration: BoxDecoration(
                                                  color: MyAgentTokens.surface,
                                                  borderRadius:
                                                      BorderRadius.circular(13),
                                                  border: Border.all(
                                                    color: MyAgentTokens.border,
                                                  ),
                                                ),
                                                child: Material(
                                                  color: Colors.transparent,
                                                  borderRadius: BorderRadius.circular(13),
                                                  clipBehavior: Clip.antiAlias,
                                                  child: ListTile(
                                                    key: ValueKey<String>(
                                                      'local-provider-choice-${candidate['id']}-${activeSpecialty.id}',
                                                    ),
                                                  contentPadding:
                                                      const EdgeInsets.symmetric(
                                                    horizontal: 14,
                                                    vertical: 5,
                                                  ),
                                                  leading: Container(
                                                    width: 38,
                                                    height: 38,
                                                    decoration: BoxDecoration(
                                                      color: activeSpecialty.color
                                                          .withValues(alpha: 0.12),
                                                      borderRadius:
                                                          BorderRadius.circular(11),
                                                    ),
                                                    child: Icon(
                                                      activeSpecialty.icon,
                                                      color: activeSpecialty.color,
                                                      size: 19,
                                                    ),
                                                  ),
                                                  title: Text(
                                                    candidate['display_name']
                                                            ?.toString() ??
                                                        'Local model',
                                                    maxLines: 1,
                                                    overflow: TextOverflow.ellipsis,
                                                  ),
                                                  subtitle: Text(
                                                    candidate['subtitle']
                                                            ?.toString() ??
                                                        '',
                                                    maxLines: 2,
                                                    overflow: TextOverflow.ellipsis,
                                                    style: const TextStyle(
                                                      color: MyAgentTokens.textMuted,
                                                      fontSize: 11,
                                                    ),
                                                  ),
                                                  trailing: Icon(
                                                    candidate['selectable'] == false
                                                        ? Icons.info_outline_rounded
                                                        : Icons.add_circle_outline_rounded,
                                                    color: candidate['selectable'] == false
                                                        ? MyAgentTokens.textMuted
                                                        : MyAgentTokens.primaryBright,
                                                  ),
                                                    onTap: () async {
                                                      if (candidate['selectable'] == false) {
                                                        ScaffoldMessenger.of(dialogContext).showSnackBar(
                                                          const SnackBar(
                                                            content: Text(
                                                              'This model is visible in the local inventory, but no verified Provider runtime adapter is available yet.',
                                                            ),
                                                          ),
                                                        );
                                                        return;
                                                      }
                                                      final resolved =
                                                          await resolveLocalChoice(
                                                        candidate,
                                                        dialogContext,
                                                      );
                                                      if (resolved != null &&
                                                          dialogContext.mounted) {
                                                        Navigator.pop(
                                                          dialogContext,
                                                          resolved,
                                                        );
                                                      }
                                                    },
                                                  ),
                                                ),
                                              ),
                                          ],
                                        ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const Divider(height: 1, color: MyAgentTokens.border),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(20, 10, 20, 12),
                    child: Row(
                      children: [
                        OutlinedButton.icon(
                          key: const ValueKey<String>(
                            'add-local-provider-choose-gguf',
                          ),
                          icon: const Icon(Icons.folder_open_outlined),
                          label: const Text('Choose GGUF file'),
                          onPressed: () async {
                            try {
                              final file = await FilePicker.pickFile(
                                type: FileType.custom,
                                allowedExtensions: const ['gguf'],
                              );
                              if (file == null ||
                                  file.path == null ||
                                  file.path!.trim().isEmpty) {
                                return;
                              }
                              final path = file.path!;
                              final filename =
                                  path.split(Platform.pathSeparator).last;
                              if (GgufArtifactPolicy
                                  .isAuxiliaryGgufArtifactPath(filename)) {
                                if (dialogContext.mounted) {
                                  ScaffoldMessenger.of(dialogContext)
                                      .showSnackBar(
                                    const SnackBar(
                                      content: Text(
                                        'This is a multimodal projector sidecar, not a standalone chat model. Choose the main model GGUF file.',
                                      ),
                                    ),
                                  );
                                }
                                return;
                              }
                              final stem = filename.toLowerCase().endsWith('.gguf')
                                  ? filename.substring(0, filename.length - 5)
                                  : filename;
                              final slug = stem
                                  .toLowerCase()
                                  .replaceAll(RegExp('[^a-z0-9]+'), '-');
                              final providerSlug = slug.length > 70
                                  ? slug.substring(0, 70)
                                  : slug;
                              if (dialogContext.mounted) {
                                Navigator.pop(dialogContext, {
                                  'id':
                                      'local-gguf-${providerSlug.isEmpty ? 'model' : providerSlug}',
                                  'display_name': stem.isEmpty ? filename : stem,
                                  'configuration': {
                                    'model_kind': 'gguf',
                                    'model_path': path,
                                  },
                                });
                              }
                            } catch (error) {
                              if (dialogContext.mounted) {
                                ScaffoldMessenger.of(dialogContext).showSnackBar(
                                  SnackBar(
                                    content: Text(
                                      'Could not choose model file: $error',
                                    ),
                                  ),
                                );
                              }
                            }
                          },
                        ),
                        const Spacer(),
                        TextButton(
                          onPressed: () => Navigator.pop(dialogContext),
                          child: const Text('Cancel'),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
    searchController.dispose();
    if (!mounted || choice == null) return;
    final id = choice['id'] as String;
    final config = Map<String, dynamic>.from(choice['configuration'] as Map);
    if (config['model_kind'] == 'comfyui_video_generation') {
      try {
        final added = await NativeInferenceService.addComfyUIVideoGenerationProvider(
          modelId: config['model_id'] as String,
        );
        if (!mounted) return;
        await loadProviders();
        final created = _definition(added['provider_id'].toString());
        if (created != null) await selectProvider(created);
      } catch (error) {
        if (!mounted) return;
        await showDialog<void>(
          context: context,
          builder: (errorContext) => AlertDialog(
            title: const Text('ComfyUI Video Provider not added'),
            content: SelectableText(
              error is StateError ? error.message : error.toString(),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(errorContext),
                child: const Text('Close'),
              ),
            ],
          ),
        );
      }
      return;
    }
    if (config['model_kind'] == 'video_generation') {
      try {
        final components = await NativeInferenceService.videoComponents('GET');
        if ((components['missing'] as List? ?? const []).isNotEmpty) {
          if (!mounted) return;
          final downloaded = await showDialog<bool>(
            context: context,
            barrierDismissible: false,
            builder: (_) => const VideoComponentsDialog(),
          );
          if (downloaded != true) return;
        }
        final added = await NativeInferenceService.addVideoGenerationProvider(
          modelId: choice['display_name'] as String,
        );
        if (!mounted) return;
        await loadProviders();
        final created = _definition(added['provider_id'].toString());
        if (created != null) await selectProvider(created);
      } catch (error) {
        if (!mounted) return;
        // A dialog keeps the component folder path readable and copyable.
        await showDialog<void>(
          context: context,
          builder: (errorContext) => AlertDialog(
            title: const Text('Video Provider not added'),
            content: SelectableText(
              error is StateError ? error.message : error.toString(),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(errorContext),
                child: const Text('Close'),
              ),
            ],
          ),
        );
      }
      return;
    }
    final existing = _definition(id);
    if (existing != null) {
      if (config['model_kind'] == 'gguf' &&
          existing['configuration'] is Map &&
          (existing['configuration'] as Map)['model_kind'] == 'gguf') {
        try {
          await ProviderDefinitionService.configureLocalGgufComputerUse(
            provider: existing,
            modelId: choice['display_name'] as String,
            modelPath: config['model_path'] as String,
            projectorPath: config['mmproj_path']?.toString(),
          );
          if (!mounted) return;
          await loadProviders();
          if (!mounted) return;
          final upgraded = _definition(id);
          if (upgraded != null) await selectProvider(upgraded);
        } catch (error) {
          if (mounted) _showError(error.toString());
        }
        return;
      }
      _showError('This local model is already configured. Remove the existing provider or choose a different model.');
      return;
    }
    try {
      if (config['model_kind'] == 'gguf') {
        await ProviderDefinitionService.createLocalGguf(
          modelId: choice['display_name'] as String,
          modelPath: config['model_path'] as String,
          projectorPath: config['mmproj_path']?.toString(),
          providerId: id,
        );
      } else {
        await ProviderDefinitionService.create(
          id: id,
          displayName: choice['display_name'] as String,
          providerType: 'local',
          endpoint: 'http://127.0.0.1:11434/api/generate',
          configuration: {
            ...config,
            'model_kind': 'ollama',
            'protocol': 'ollama_chat_v1',
            'computer_use_tool_endpoint':
                'http://127.0.0.1:11434/api/chat',
            'body': {'model': config['model_id'], 'stream': false},
          },
          capabilities: const ['chat', 'text-generation'],
        );
      }
      await loadProviders();
      final created = _definition(id);
      if (created != null) await selectProvider(created);
    } catch (error) { if (mounted) _showError(error.toString()); }
  }
  Future<void> addImageGenerationProvider() async {
    try {
      final inventory = await widget.downloadedImageModelsLoader();
      final models = (inventory['models'] as List? ?? const [])
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .where((model) {
            final modelId = model['model_id'];
            final repoId = model['repo_id'];
            final revision = model['revision'];
            return model['provider_id'] == null &&
                modelId is String &&
                modelId.trim().isNotEmpty &&
                repoId is String &&
                repoId.trim().isNotEmpty &&
                revision is String &&
                revision.length == 40 &&
                revision.codeUnits.every((unit) =>
                    (unit >= 48 && unit <= 57) ||
                    (unit >= 97 && unit <= 102));
          })
          .toList(growable: false);
      if (!mounted) return;
      if (models.isEmpty) {
        _showError('No unregistered, pinned MLX image models are available.');
        return;
      }
      final selectedModel = await showDialog<Map<String, dynamic>>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Add Image Generation Provider'),
          content: SizedBox(
            width: 440,
            child: ListView(
              shrinkWrap: true,
              children: [
                for (final model in models)
                  ListTile(
                    key: ValueKey<String>(
                      'image-provider-candidate-${model['model_id']}',
                    ),
                    title: Text(
                      model['display_name']?.toString() ??
                          model['repo_id'].toString(),
                    ),
                    subtitle: Text(
                      'MLX-Gen · pinned revision '
                      '${(model['revision'] as String).substring(0, 12)}',
                    ),
                    onTap: () => Navigator.pop(dialogContext, model),
                  ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('Cancel'),
            ),
          ],
        ),
      );
      if (!mounted || selectedModel == null) return;
      final existingCapabilityState =
          selectedModel['capability_state']?.toString() ?? 'unverified';
      if (existingCapabilityState != 'declared' &&
          existingCapabilityState != 'verified') {
        final activation = await NativeInferenceService.activateImageGenerationModel(
          repoId: selectedModel['repo_id'] as String,
          revision: selectedModel['revision'] as String,
        );
        if (!mounted) return;
        final activationData = activation['activation'];
        if (activationData is! Map ||
            activationData['runtime_id'] != 'mlxgen_mlx' ||
            activationData['capability_state'] != 'declared' ||
            activation['generation_enabled'] != false ||
            activation['model_loaded'] != false) {
          throw StateError(
            'MLX-Gen activation did not satisfy the declared-only lifecycle contract.',
          );
        }
      }
      final added = await NativeInferenceService.addImageGenerationProvider(
        modelId: selectedModel['model_id'] as String,
        repoId: selectedModel['repo_id'] as String,
        revision: selectedModel['revision'] as String,
      );
      await loadProviders();
      final created = _definition(added['provider_id']?.toString() ?? '');
      if (created != null) await selectProvider(created);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Image Generation Provider added. Enable it after its first successful local generation verifies the runtime capability.',
          ),
        ),
      );
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  @override
  void dispose() {
    manager.removeListener(_onRuntimeChanged);
    promptController.dispose();
    super.dispose();
  }

  void _onRuntimeChanged() {
    if (mounted) setState(() {});
  }

  Future<void> loadProviders() async {
    setState(() {
      loadingProviders = true;
      loadError = null;
    });
    try {
      final initialProviders = await ProviderDefinitionService.list();
      final responseProviders =
          await ProviderDefinitionService.upgradeLegacyLocalGgufProviders(
        providers: initialProviders,
      );
      if (!mounted) return;
      final loaded = responseProviders.where((provider) {
        final configuration = provider['configuration'];
        return !(configuration is Map &&
            configuration['managed_model'] == true);
      }).toList(growable: true);
      List<Map<String, dynamic>> imageProviders = const [];
      try {
        imageProviders = await widget.imageGenerationProvidersLoader();
      } catch (_) {
        // Generic Providers remain manageable before Local AI storage is configured.
      }
      loaded.addAll(imageProviders.map((provider) => {
            'id': provider['provider_id'],
            'display_name': provider['display_name'],
            'provider_type': 'image_generation',
            'endpoint': null,
            'capabilities': const ['image-generation'],
            'enabled': provider['enabled'],
            'configuration': {
              'managed_model': true,
              'model_kind': 'mlx_image',
              'runtime_id': provider['runtime_id'],
              'model_id': provider['model_id'],
              'repo_id': provider['repo_id'],
              'revision': provider['revision'],
              'runtime_fingerprint': provider['runtime_fingerprint'],
              'model_fingerprint': provider['model_fingerprint'],
              'runtime_verified': provider['runtime_verified'] == true,
              'capability_state': provider['capability_state'],
            },
          }));
      List<Map<String, dynamic>> videoProviders = const [];
      try {
        videoProviders = await widget.videoGenerationProvidersLoader();
      } catch (_) {
        // Other Providers remain manageable if video inventory is unavailable.
      }
      loaded.addAll(videoProviders.map((provider) => {
            'id': provider['provider_id'],
            'display_name': provider['display_name'],
            'provider_type': 'video_generation',
            'endpoint': null,
            'capabilities': const ['video-generation'],
            'enabled': provider['enabled'] == true,
            'configuration': {
              'managed_model': true,
              'model_id': provider['model_id'],
              'driver_id': provider['driver_id'],
              'components_ready': provider['components_ready'] == true,
            },
          }));
      if (!mounted) return;
      setState(() {
        providers = loaded;
        loadingProviders = false;
        if (selected != null && !loaded.any((p) => p['id'] == selected)) {
          selected = null;
          currentProvider = null;
          currentView = null;
        }
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        loadingProviders = false;
        loadError = error.toString();
      });
    }
  }

  Map<String, dynamic>? _definition(String id) {
    for (final provider in providers) {
      if (provider['id'] == id) return provider;
    }
    return null;
  }

  Future<void> selectProvider(Map<String, dynamic> provider) async {
    final id = provider['id'] as String?;
    if (id == null || id.isEmpty) return;

    setState(() {
      selected = id;
      currentProvider = id;
      requestStatus = 'idle';
      requestId = null;
      requestResponse = '';
      requestRuntimeDetails = null;
      requestError = null;
    });

    final type = provider['provider_type'];
    final endpoint = provider['endpoint'];
    if (type == 'video_generation') {
      setState(() => currentView = null);
      return;
    }
    if (type == 'image_generation') {
      final config = provider['configuration'] is Map
          ? Map<String, dynamic>.from(provider['configuration'] as Map)
          : const <String, dynamic>{};
      setState(() {
        currentView = SingleChildScrollView(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  provider['display_name']?.toString() ?? 'Image Generation',
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
                const SizedBox(height: 12),
                const Text(
                  'Dedicated MLX-Gen runtime. This Provider never uses the generic HTTP/Ollama adapter.',
                ),
                const SizedBox(height: 16),
                ListTile(
                  leading: const Icon(Icons.image_outlined),
                  title: const Text('Model identity'),
                  subtitle: SelectableText(config['model_id']?.toString() ?? ''),
                ),
                ListTile(
                  leading: const Icon(Icons.memory_outlined),
                  title: const Text('Runtime'),
                  subtitle: const SelectableText('mlxgen_mlx'),
                ),
                ListTile(
                  leading: const Icon(Icons.verified_user_outlined),
                  title: const Text('Pinned revision'),
                  subtitle: SelectableText(config['revision']?.toString() ?? ''),
                ),
                ListTile(
                  leading: const Icon(Icons.fingerprint_outlined),
                  title: const Text('Activation fingerprints'),
                  subtitle: SelectableText(
                    '${config['runtime_fingerprint']?.toString() ?? ''} · '
                    '${config['model_fingerprint']?.toString() ?? ''}',
                  ),
                ),
                Text(
                  provider['enabled'] == true
                      ? (config['runtime_verified'] == true
                          ? 'Active Provider · exact runtime/model fingerprints are verified.'
                          : 'Enabled Provider · runtime evidence must be revalidated before Chat execution.')
                      : 'Disabled Provider · model files and existing Chat selections are unchanged.',
                ),
              ],
            ),
          ),
        );
      });
      return;
    }
    if (type == 'local') {
      final config = provider['configuration'] is Map ? Map<String, dynamic>.from(provider['configuration'] as Map) : const <String, dynamic>{};
      final gguf = config['model_kind'] == 'gguf';
      setState(() {
        currentView = SingleChildScrollView(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  provider['display_name']?.toString() ?? 'Local AI Provider',
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
                const SizedBox(height: 8),
                const Text(
                  'This model is available in the provider selector above the main chat composer.',
                ),
                const SizedBox(height: 16),
                ListTile(
                  leading: const Icon(Icons.memory_outlined),
                  title: Text(gguf ? 'Main GGUF model file' : 'Ollama model'),
                  subtitle: SelectableText(
                    gguf
                        ? (config['model_path']?.toString() ?? 'Missing path')
                        : (config['model_id']?.toString() ?? 'Missing model ID'),
                  ),
                ),
                if (gguf && config['mmproj_path'] is String)
                  ListTile(
                    leading: const Icon(Icons.image_search_outlined),
                    title: const Text('Separate mmproj vision sidecar'),
                    subtitle: SelectableText(config['mmproj_path'] as String),
                  ),
              ],
            ),
          ),
        );
      });
      return;
    }
    if (type != 'web' || endpoint is! String || endpoint.trim().isEmpty) {
      setState(() => currentView = null);
      return;
    }

    setState(() {
      currentView = manager.buildView(
        id,
        endpoint,
      );
    });
  }

  Future<void> addProvider() async {
    final data = await _showProviderDialog(context);
    if (!mounted || data == null) return;
    try {
      await ProviderDefinitionService.create(
        id: data['id']!,
        displayName: data['display_name']!,
        providerType: data['provider_type']!,
        endpoint: data['endpoint'],
      );
      await loadProviders();
      final created = _definition(data['id']!);
      if (created != null) await selectProvider(created);
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> editProvider(Map<String, dynamic> provider) async {
    final data = await _showProviderDialog(context, initial: provider);
    if (!mounted || data == null) return;
    try {
      await ProviderDefinitionService.update(
        provider['id'] as String,
        displayName: data['display_name'],
        endpoint: data['endpoint'],
      );
      await loadProviders();
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> toggleProvider(Map<String, dynamic> provider) async {
    final id = provider['id'] as String;
    try {
      if (provider['provider_type'] == 'video_generation') {
        await NativeInferenceService.setVideoGenerationProviderEnabled(
          providerId: id,
          enabled: provider['enabled'] != true,
        );
        await loadProviders();
        return;
      }
      if (provider['provider_type'] == 'image_generation') {
        await NativeInferenceService.setImageGenerationProviderEnabled(
          providerId: id,
          enabled: provider['enabled'] != true,
        );
        await loadProviders();
        final updated = _definition(id);
        if (updated != null && selected == id) {
          await selectProvider(updated);
        }
        return;
      }
      await ProviderDefinitionService.setEnabled(
        id,
        provider['enabled'] != true,
      );
      await loadProviders();
      if (provider['enabled'] == true && selected == id) {
        await manager.disconnect(id);
        if (mounted) setState(() => currentView = null);
      }
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> deleteProvider(Map<String, dynamic> provider) async {
    final id = provider['id'] as String;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Remove provider?'),
        content: Text(
          'Remove "${provider['display_name']}" from configured providers? Existing execution history is preserved.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Remove'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      if (provider['provider_type'] == 'video_generation') {
        await NativeInferenceService.removeVideoGenerationProvider(providerId: id);
        if (!mounted) return;
        setState(() {
          if (selected == id) {
            selected = null;
            currentProvider = null;
            currentView = null;
          }
        });
        await loadProviders();
        return;
      }
      if (provider['provider_type'] == 'image_generation') {
        await NativeInferenceService.removeImageGenerationProvider(providerId: id);
        if (!mounted) return;
        setState(() {
          if (selected == id) {
            selected = null;
            currentProvider = null;
            currentView = null;
          }
        });
        await loadProviders();
        return;
      }
      await manager.disconnect(id);
      await ProviderDefinitionService.delete(id);
      if (!mounted) return;
      setState(() {
        if (selected == id) {
          selected = null;
          currentProvider = null;
          currentView = null;
        }
      });
      await loadProviders();
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> runPrompt() async {
    final provider = selected;
    final prompt = promptController.text.trim();
    final definition = provider == null ? null : _definition(provider);
    final isLocal = definition?['provider_type'] == 'local';
    if (provider == null ||
        prompt.isEmpty ||
        sending ||
        definition?['enabled'] != true ||
        (!isLocal && manager.status(provider) != ProviderRuntimeStatus.ready)) {
      return;
    }

    setState(() {
      sending = true;
      requestStatus = isLocal ? 'running' : 'queued';
      requestId = null;
      requestResponse = '';
      requestRuntimeDetails = null;
      requestError = null;
    });

    try {
      if (isLocal) {
        final rawConfiguration = definition?['configuration'];
        final configuration = rawConfiguration is Map
            ? Map<String, dynamic>.from(rawConfiguration)
            : <String, dynamic>{};
        final modelKind = configuration['model_kind'];
        final Map<String, dynamic> result;
        if (modelKind == 'gguf') {
          final modelPath = configuration['model_path'];
          if (modelPath is! String || modelPath.trim().isEmpty) {
            throw Exception('Local GGUF provider has no configured model path.');
          }
          // Read the persisted tuning at request time so settings saved in
          // Local AI Setup are applied to every local GGUF generation.
          final tuning = await NativeInferenceTuningSettingsStore().load();
          result = await NativeInferenceService.generateWithLocalGGUF(
            modelPath: modelPath,
            prompt: prompt,
            maxTokens: tuning.maxTokens,
            threads: tuning.threads,
            gpuLayers: tuning.effectiveGpuLayers,
            contextSize: tuning.effectiveContextSize,
          );
        } else if (modelKind == 'ollama') {
          final modelId = configuration['model_id'];
          if (modelId is! String || modelId.trim().isEmpty) {
            throw Exception('Local Ollama provider has no configured model ID.');
          }
          result = await NativeInferenceService.generateWithLocalOllama(
            model: modelId,
            prompt: prompt,
          );
        } else {
          throw Exception('Unsupported local provider model kind.');
        }
        if (!mounted) return;
        String? runtimeDetails;
        if (modelKind == 'gguf') {
          final applied = result['inference_settings'];
          final maxTokens = result['max_tokens'];
          if (applied is Map &&
              applied['threads'] is int &&
              applied['gpu_layers'] is int &&
              applied['context_size'] is int &&
              maxTokens is int) {
            runtimeDetails =
                'Backend reported: threads ${applied['threads']}, GPU layers ${applied['gpu_layers']}, context ${applied['context_size']}, max tokens $maxTokens.';
          } else {
            runtimeDetails =
                'Backend did not return a complete effective-settings report for this GGUF request.';
          }
        }
        setState(() {
          requestStatus = 'completed';
          requestResponse = result['response']?.toString() ?? '';
          requestRuntimeDetails = runtimeDetails;
          requestError = null;
        });
        return;
      }

      final queued = await ProviderService.sendPrompt(provider, prompt);
      final id = queued['request_id'];
      if (id is! String || id.isEmpty) {
        throw Exception('Provider request did not return request_id');
      }
      if (!mounted) return;
      setState(() {
        requestId = id;
        requestStatus = queued['status'] as String? ?? 'queued';
      });
      final completed = await ProviderService.waitForCompletion(id);
      if (!mounted) return;
      final status = completed['status'] as String? ?? 'failed';
      final response = completed['response'];
      setState(() {
        requestStatus = status;
        requestResponse = response?.toString() ?? '';
        requestRuntimeDetails = null;
        requestError = status == 'failed'
            ? response?.toString() ?? 'Request failed'
            : null;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        requestStatus = 'failed';
        requestRuntimeDetails = null;
        requestError = error.toString();
      });
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  void _showError(String message) {
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(message)));
  }

  String _runtimeLabel(String id) {
    switch (manager.status(id)) {
      case ProviderRuntimeStatus.loading:
        return 'Loading';
      case ProviderRuntimeStatus.ready:
        return 'Ready';
      case ProviderRuntimeStatus.error:
        return 'Error';
      case ProviderRuntimeStatus.disconnected:
        return 'Disconnected';
      case ProviderRuntimeStatus.idle:
        return 'Not opened';
    }
  }

  Color _runtimeColor(String id) {
    switch (manager.status(id)) {
      case ProviderRuntimeStatus.ready:
        return Colors.greenAccent;
      case ProviderRuntimeStatus.error:
        return Colors.redAccent;
      case ProviderRuntimeStatus.loading:
        return Colors.amberAccent;
      default:
        return Colors.white38;
    }
  }

  @override
  Widget build(BuildContext context) {
    return MyAgentBackdrop(child: Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(
        title: const Text('Providers'),

        leading: IconButton(
          key: const ValueKey<String>('provider-panel-back-button'),
          tooltip: 'Back',
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.maybePop(context),
        ),
      ),
      body: Row(
        children: [
          SizedBox(
            width: 300,
            child: Column(
              children: [
                const SizedBox(height: 16),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  child: Row(
                    children: [
                      const Expanded(
                        child: Text(
                          'Providers',
                          style: TextStyle(
                            fontSize: 20,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      IconButton(
                        onPressed: loadingProviders ? null : loadProviders,
                        icon: const Icon(Icons.refresh),
                      ),
                      IconButton(
                        tooltip: 'Add from bundled Web catalog',
                        onPressed: loadingCatalog ? null : addWebProvider,
                        icon: const Icon(Icons.apps_outlined),
                      ),
                      IconButton(
                        key: const ValueKey<String>('add-local-ai-provider'),
                        tooltip: 'Add Local AI Providers',
                        onPressed: addLocalProvider,
                        icon: const Icon(Icons.memory_outlined),
                      ),
                      IconButton(
                        onPressed: addProvider,
                        icon: const Icon(Icons.add),
                      ),
                    ],
                  ),
                ),
                const Divider(),
                if (loadingProviders)
                  const Expanded(
                    child: Center(child: CircularProgressIndicator()),
                  )
                else if (loadError != null)
                  Expanded(
                    child: Center(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Text(loadError!, textAlign: TextAlign.center),
                      ),
                    ),
                  )
                else if (providers.isEmpty)
                  const Expanded(
                    child: Center(
                      child: Padding(
                        padding: EdgeInsets.all(20),
                        child: Text(
                          'No providers configured.\nUse + to add your first provider.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: Colors.white54),
                        ),
                      ),
                    ),
                  )
                else
                  Expanded(
                    child: ListView.builder(
                      itemCount: providers.length,
                      itemBuilder: (_, index) {
                        final provider = providers[index];
                        final id = provider['id'] as String;
                        final active = selected == id;
                        final configuration = provider['configuration'];
                        final managedModel = configuration is Map &&
                            configuration['managed_model'] == true;
                        final managedSpecialties = configuration is Map &&
                                configuration['detected_capabilities'] is List
                            ? (configuration['detected_capabilities'] as List)
                                .whereType<String>()
                                .join(', ')
                            : '';
                        final auxiliaryGguf = provider['provider_type'] == 'local' &&
                            configuration is Map &&
                            configuration['model_kind'] == 'gguf' &&
                            GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(
                              configuration['model_path']?.toString(),
                            );
                        return Material(
                          color: active
                              ? MyAgentTokens.surfaceRaised
                              : Colors.transparent,
                          child: ListTile(
                            selected: active,
                            leading: Icon(
                              Icons.smart_toy_outlined,
                              color: provider['enabled'] == true
                                  ? Colors.white70
                                  : Colors.white24,
                            ),
                            title: Text(provider['display_name'] as String),
                            subtitle: Text(
                              auxiliaryGguf
                                  ? 'Auxiliary GGUF projector · not a chat model'
                                  : provider['provider_type'] == 'video_generation'
                                      ? 'Video Generation · stable-diffusion.cpp · ${provider['enabled'] == true ? 'Enabled' : 'Disabled'}'
                                      : provider['provider_type'] == 'image_generation'
                                      ? 'Image Generation · MLX-Gen · ${provider['enabled'] == true ? 'Enabled' : 'Disabled'} · ${configuration is Map && configuration['runtime_verified'] == true ? 'Runtime verified' : 'Runtime revalidation required'}'
                                      : managedModel
                                          ? [
                                              'Local model · discovered',
                                              managedSpecialties.isEmpty
                                                  ? 'Specialty unknown'
                                                  : 'Specialty: $managedSpecialties',
                                              'Runtime not verified',
                                            ].join(' · ')
                                          : [
                                              '${provider['provider_type']} • ${provider['provider_type'] == 'local' ? (provider['enabled'] == true ? 'Local model' : 'Disabled') : _runtimeLabel(id)}',
                                              if (configuration is Map && configuration['mmproj_path'] is String)
                                                'Vision sidecar · ${(configuration['mmproj_path'] as String).replaceAll(String.fromCharCode(92), '/').split('/').last}',
                                            ].join(' · '),
                              style: TextStyle(
                                color: provider['provider_type'] == 'local'
                                    ? (provider['enabled'] == true ? Colors.greenAccent : Colors.white24)
                                    : provider['provider_type'] == 'image_generation' ||
                                            provider['provider_type'] == 'video_generation'
                                        ? (provider['enabled'] == true ? Colors.greenAccent : Colors.white24)
                                        : _runtimeColor(id),
                                fontSize: 11,
                              ),
                            ),
                            onTap: (provider['enabled'] == true ||
                                    provider['provider_type'] == 'image_generation') &&
                                    !auxiliaryGguf
                                ? () => selectProvider(provider)
                                : null,
                            trailing: PopupMenuButton<String>(
                              onSelected: (value) {
                                if (value == 'edit') editProvider(provider);
                                if (value == 'toggle') toggleProvider(provider);
                                if (value == 'delete') deleteProvider(provider);
                              },
                              itemBuilder: (_) => [
                                if (!managedModel)
                                  const PopupMenuItem(
                                    value: 'edit',
                                    child: Text('Edit'),
                                  ),
                                if (!managedModel ||
                                    provider['provider_type'] == 'image_generation' ||
                                    provider['provider_type'] == 'video_generation')
                                  PopupMenuItem(
                                    value: 'toggle',
                                    child: Text(
                                      provider['enabled'] == true
                                          ? 'Disable'
                                          : 'Enable',
                                    ),
                                  ),
                                const PopupMenuItem(
                                  value: 'delete',
                                  child: Text('Remove'),
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
                  ),
              ],
            ),
          ),
          const VerticalDivider(width: 1),
          Expanded(child: _buildContent()),
        ],
      ),
    ));
  }

  Widget _buildContent() {
    final provider = selected == null ? null : _definition(selected!);
    if (provider == null) {
      return const Center(
        child: Text(
          'Select a configured provider',
          style: TextStyle(color: Colors.white54),
        ),
      );
    }
    final type = provider['provider_type'];
    final endpoint = provider['endpoint'];
    if (type == 'video_generation') {
      final configuration = provider['configuration'] as Map;
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            '${provider['display_name']}\n\n'
            '${configuration['components_ready'] == true ? 'Model components found.' : 'Model components or engine are missing.'}\n'
            'Video generation from Chat is not available yet.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    if (type == 'image_generation') {
      return currentView ?? const Center(
        child: Text('Select an Image Generation Provider'),
      );
    }
    if (type != 'web' && type != 'local') {
      return Center(
        child: Text(
          'Runtime adapter for $type providers is not available in this slice.',
          style: const TextStyle(color: Colors.white54),
        ),
      );
    }
    if (type == 'web' && (endpoint is! String || endpoint.trim().isEmpty)) {
      return const Center(
        child: Text(
          'This Web provider has no valid endpoint configured.',
          style: TextStyle(color: Colors.white54),
        ),
      );
    }

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 6),
          child: Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 8,
            children: [
              SizedBox(
                width: 180,
                child: Text(
                  provider['display_name'] as String,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
              ),
              OutlinedButton.icon(
                key: const ValueKey<String>('provider-capability-profile-button'),
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => CapabilityProfileScreen(
                        providerId: provider['id'] as String,
                        providerName: provider['display_name'] as String,
                      ),
                    ),
                  );
                },
                icon: const Icon(Icons.auto_awesome_outlined),
                label: const Text('Capability Profile'),
              ),
            ],
          ),
        ),
        Expanded(
          child:
              currentView ?? const Center(child: CircularProgressIndicator()),
        ),
        _RequestLifecyclePanel(
          provider: currentProvider,
          controller: promptController,
          status: requestStatus,
          requestId: requestId,
          response: requestResponse,
          runtimeDetails: requestRuntimeDetails,
          error: requestError,
          sending: sending,
          onSend: runPrompt,
        ),
      ],
    );
  }
}

Future<Map<String, String>?> _showProviderDialog(
  BuildContext context, {
  Map<String, dynamic>? initial,
}) async {
  final idController = TextEditingController(
    text: initial?['id'] as String? ?? '',
  );
  final nameController = TextEditingController(
    text: initial?['display_name'] as String? ?? '',
  );
  final endpointController = TextEditingController(
    text: initial?['endpoint'] as String? ?? '',
  );
  var type = initial?['provider_type'] as String? ?? 'web';
  final editing = initial != null;

  final result = await showDialog<Map<String, String>>(
    context: context,
    builder: (_) => StatefulBuilder(
      builder: (context, setState) => AlertDialog(
        title: Text(editing ? 'Edit provider' : 'Add provider'),
        content: SizedBox(
          width: 480,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: idController,
                enabled: !editing,
                decoration: const InputDecoration(labelText: 'Provider ID'),
              ),
              TextField(
                controller: nameController,
                decoration: const InputDecoration(labelText: 'Display name'),
              ),
              DropdownButtonFormField<String>(
                initialValue: type,
                decoration: const InputDecoration(labelText: 'Type'),
                items: const [
                  DropdownMenuItem(value: 'web', child: Text('Web')),
                  DropdownMenuItem(value: 'api', child: Text('API')),
                  DropdownMenuItem(value: 'local', child: Text('Local model')),
                  DropdownMenuItem(value: 'custom', child: Text('Custom')),
                ],
                onChanged: editing
                    ? null
                    : (value) => setState(() => type = value ?? 'web'),
              ),
              TextField(
                controller: endpointController,
                decoration: const InputDecoration(
                  labelText: 'Endpoint / login URL',
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              final id = idController.text.trim();
              final name = nameController.text.trim();
              final endpoint = endpointController.text.trim();
              if (id.isEmpty || name.isEmpty) return;
              Navigator.pop(context, {
                'id': id,
                'display_name': name,
                'provider_type': type,
                'endpoint': endpoint,
              });
            },
            child: Text(editing ? 'Save' : 'Add'),
          ),
        ],
      ),
    ),
  );
  idController.dispose();
  nameController.dispose();
  endpointController.dispose();
  return result;
}

class _RequestLifecyclePanel extends StatelessWidget {
  final String? provider;
  final TextEditingController controller;
  final String status;
  final String? requestId;
  final String response;
  final String? runtimeDetails;
  final String? error;
  final bool sending;
  final VoidCallback onSend;

  const _RequestLifecyclePanel({
    required this.provider,
    required this.controller,
    required this.status,
    required this.requestId,
    required this.response,
    required this.runtimeDetails,
    required this.error,
    required this.sending,
    required this.onSend,
  });

  Widget _text(String value) => Container(
    constraints: const BoxConstraints(maxHeight: 140),
    padding: const EdgeInsets.all(8),
    decoration: BoxDecoration(
      color: MyAgentTokens.surface,
      borderRadius: BorderRadius.circular(8),
      border: Border.all(color: MyAgentTokens.border),
    ),
    child: SingleChildScrollView(child: SelectableText(value)),
  );

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(14),
    decoration: const BoxDecoration(
      color: MyAgentTokens.sidebar,
      border: Border(top: BorderSide(color: MyAgentTokens.border)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        Row(
          children: [
            const Text(
              'Request lifecycle',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            const Spacer(),
            Text(status),
          ],
        ),
        if (requestId != null)
          Text(
            'Request ID: $requestId',
            style: const TextStyle(color: Colors.white38, fontSize: 11),
          ),
        const SizedBox(height: 8),
        TextField(
          controller: controller,
          minLines: 2,
          maxLines: 4,
          enabled: !sending && provider != null,
          decoration: const InputDecoration(
            hintText: 'Send a prompt to the selected provider...',
            filled: true,
            fillColor: MyAgentTokens.surface,
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 8),
        Align(
          alignment: Alignment.centerRight,
          child: FilledButton.icon(
            onPressed: sending || provider == null ? null : onSend,
            icon: sending
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.send),
            label: Text(sending ? 'Running...' : 'Run request'),
          ),
        ),
        if (error != null) ...[const SizedBox(height: 8), _text(error!)],
        if (runtimeDetails != null && status == 'completed') ...[
          const SizedBox(height: 8),
          const Text(
            'Effective GGUF settings (Backend report)',
            style: TextStyle(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 4),
          _text(runtimeDetails!),
        ],
        if (response.isNotEmpty && status == 'completed') ...[
          const SizedBox(height: 8),
          const Text('Response', style: TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: 4),
          _text(response),
        ],
      ],
    ),
  );
}).hasMatch(revision)
          ? '$sourceModelId:$revision'
          : null;
      final isComfyUIVideo = video &&
          modelFormat == 'safetensors' &&
          comfyModelId != null &&
          comfyModelId.length <= 128 &&
          declaredArchitecture is String &&
          declaredArchitecture.trim().isNotEmpty;
      if (generationCapabilities.isNotEmpty || videoTask) {
        final isWanVideo = video && modelFormat == 'gguf';
        final capabilities = <String>{
          ...generationCapabilities,
          if (video) 'video-generation',
        }.toList(growable: false);
        final slug = modelId.toLowerCase().replaceAll(
              RegExp('[^a-z0-9]+'),
              '-',
            );
        localChoices.add({
          'id': isComfyUIVideo
              ? 'local-comfyui-video-$slug'
              : ProviderDefinitionService.localGgufProviderId(
                  modelId: modelId,
                ),
          'display_name': modelId,
          'subtitle': isComfyUIVideo
              ? 'Safetensors · ComfyUI universal Driver · readiness required'
              : isWanVideo
                  ? 'GGUF · downloaded · stable-diffusion.cpp'
                  : 'Downloaded · runtime not verified · inventory only',
          'configuration': {
            'model_kind': isComfyUIVideo
                ? 'comfyui_video_generation'
                : isWanVideo
                    ? 'video_generation'
                    : 'inventory_only',
            'model_id': comfyModelId,
            'model_path': modelPath,
            'format': modelFormat,
            'architecture': declaredArchitecture,
          },
          'capabilities': capabilities,
          'projectors': const <Map<String, dynamic>>[],
          'selectable': isWanVideo || isComfyUIVideo,
        });
        continue;
      }

      localChoices.add({
        'id': ProviderDefinitionService.localGgufProviderId(
          modelId: modelId,
        ),
        'display_name': modelId,
        'subtitle': [
          'GGUF · downloaded · ${model['size_bytes']?.toString() ?? 'size unknown'} bytes',
          if (projectors.length == 1)
            'Vision · ${projectors.single['filename']}'
          else if (projectors.length > 1)
            'Vision · ${projectors.length} compatible projector choices',
        ].join(' · '),
        'configuration': {
          'model_kind': 'gguf',
          'model_path': modelPath,
        },
        'capabilities': [
          'chat',
          'text-generation',
          if (projectors.isNotEmpty) ...['vision', 'image-input'],
        ],
        'projectors': projectors,
      });
    }

    List<Map<String, dynamic>> inventoryOnlyModels = [];
    try {
      final inventory = await widget.managedLocalPackagesLoader();
      inventoryOnlyModels.addAll(
        (inventory['packages'] as List? ?? const [])
            .whereType<Map>()
            .map((item) => Map<String, dynamic>.from(item)),
      );
      inventoryOnlyModels.addAll(
        (inventory['folders'] as List? ?? const [])
            .whereType<Map>()
            .map((item) => Map<String, dynamic>.from(item)),
      );
    } catch (_) {
      // Keep other local discovery sources available if package inventory fails.
    }
    try {
      final imageInventory =
          await widget.downloadedImageModelsLoader();
      inventoryOnlyModels.addAll(
        (imageInventory['models'] as List? ?? const [])
            .whereType<Map>()
            .map((item) => {
                  ...Map<String, dynamic>.from(item),
                  'detected_capabilities': const ['image-generation'],
                  'inventory_source': 'MLX image model',
                }),
      );
    } catch (_) {
      // Image-generation inventory is optional when its runtime is unavailable.
    }
    final uniqueInventoryModels = <String, Map<String, dynamic>>{};
    for (final model in inventoryOnlyModels) {
      final path = model['path']?.toString().trim();
      if (path == null || path.isEmpty) continue;
      final existing = uniqueInventoryModels[path];
      if (existing == null) {
        uniqueInventoryModels[path] = model;
      } else {
        final capabilities = <String>{
          if (existing['detected_capabilities'] is List)
            ...(existing['detected_capabilities'] as List).whereType<String>(),
          if (model['detected_capabilities'] is List)
            ...(model['detected_capabilities'] as List).whereType<String>(),
        };
        existing['detected_capabilities'] = capabilities.toList();
      }
    }
    for (final model in uniqueInventoryModels.values) {
      final modelId = model['model_id']?.toString().trim();
      final modelPath = model['path']?.toString().trim();
      if (modelId == null || modelId.isEmpty || modelPath == null || modelPath.isEmpty) {
        continue;
      }
      final rawCapabilities = model['detected_capabilities'];
      final capabilities = rawCapabilities is List
          ? rawCapabilities.whereType<String>().toSet().toList()
          : <String>[];
      if (capabilities.isEmpty) capabilities.add('unclassified-model');
      final slug = modelId.toLowerCase().replaceAll(RegExp('[^a-z0-9]+'), '-');
      final displayName = model['display_name']?.toString().trim();
      localChoices.add({
        'id': 'local-inventory-${slug.isEmpty ? 'model' : slug}',
        'display_name': displayName == null || displayName.isEmpty
            ? modelId
            : displayName,
        'subtitle': '${model['inventory_source'] ?? model['artifact_type'] ?? 'Local model'} · runtime not verified · inventory only',
        'configuration': {
          'model_kind': 'inventory_only',
          'model_path': modelPath,
          'artifact_type': model['artifact_type'],
          'source_kind': model['source_kind'],
        },
        'capabilities': capabilities,
        'projectors': const <Map<String, dynamic>>[],
        'selectable': false,
      });
    }

    Future<Map<String, dynamic>?> resolveLocalChoice(
      Map<String, dynamic> candidate,
      BuildContext dialogContext,
    ) async {
      final configuration = Map<String, dynamic>.from(
        candidate['configuration'] as Map,
      );
      if (configuration['model_kind'] != 'gguf') return candidate;

      final modelId = candidate['display_name'] as String;
      final modelPath = configuration['model_path'] as String;
      final projectors = List<Map<String, dynamic>>.from(
        candidate['projectors'] as List,
      );
      Map<String, dynamic>? projector;
      if (projectors.length == 1) {
        projector = projectors.single;
      } else if (projectors.length > 1) {
        projector = await showDialog<Map<String, dynamic>>(
          context: dialogContext,
          builder: (selectionContext) => AlertDialog(
            title: Text('Choose Vision projector for $modelId'),
            content: SizedBox(
              width: 400,
              child: ListView(
                shrinkWrap: true,
                children: [
                  for (final item in projectors)
                    ListTile(
                      key: ValueKey<String>(
                        'local-gguf-projector-choice-${item['path']}',
                      ),
                      leading: const Icon(Icons.image_search_outlined),
                      title: Text(item['filename']?.toString() ?? 'mmproj'),
                      subtitle: const Text('Paired with this main GGUF model'),
                      onTap: () => Navigator.pop(selectionContext, item),
                    ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(selectionContext),
                child: const Text('Cancel'),
              ),
            ],
          ),
        );
        if (projector == null || !dialogContext.mounted) return null;
      }

      String? projectorFilename;
      String? projectorIdentity;
      if (projector != null) {
        final projectorPath = projector['path'] as String;
        projectorFilename = projector['filename']?.toString() ?? 'mmproj.gguf';
        projectorIdentity =
            ProviderDefinitionService.projectorIdentityInPackage(
              modelPath,
              projectorPath,
            ) ??
            projector['model_id']?.toString() ??
            projectorFilename;
        configuration['mmproj_path'] = projectorPath;
      }

      return {
        'id': ProviderDefinitionService.localGgufProviderId(
          modelId: modelId,
          projectorIdentity: projectorIdentity,
        ),
        'display_name': projectorFilename == null
            ? modelId
            : '$modelId · $projectorFilename',
        'configuration': configuration,
      };
    }

    if (!mounted) return;
    final searchController = TextEditingController();
    var selectedSpecialtyId = 'text';
    final choice = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (dialogContext) => StatefulBuilder(
        builder: (dialogContext, setDialogState) {
          final query = searchController.text.trim().toLowerCase();
          List<Map<String, dynamic>> matchesForSpecialty(
            ChatModelSpecialty specialty,
          ) {
            return localChoices.where((candidate) {
              final capabilities = (candidate['capabilities'] as List)
                  .whereType<String>()
                  .toSet();
              final searchable =
                  '${candidate['display_name'] ?? ''} ${candidate['subtitle'] ?? ''}'
                      .toLowerCase();
              return specialty.capabilityIds.any(capabilities.contains) &&
                  (query.isEmpty ||
                      specialty.label.toLowerCase().contains(query) ||
                      searchable.contains(query));
            }).toList(growable: false);
          }

          final activeSpecialty = ChatModelSpecialty.localProviderAll.firstWhere(
            (specialty) => specialty.id == selectedSpecialtyId,
          );
          final specialtyCounts = {
            for (final specialty in ChatModelSpecialty.localProviderAll)
              specialty.id: matchesForSpecialty(specialty).length,
          };
          final visibleChoices = matchesForSpecialty(activeSpecialty);
          final viewport = MediaQuery.sizeOf(dialogContext);

          return Dialog(
            key: const ValueKey<String>('local-provider-picker-dialog'),
            backgroundColor: MyAgentTokens.surfaceRaised,
            surfaceTintColor: Colors.transparent,
            insetPadding: const EdgeInsets.symmetric(
              horizontal: 24,
              vertical: 24,
            ),
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(24),
              side: BorderSide(
                color: MyAgentTokens.primaryBright.withValues(alpha: 0.22),
              ),
            ),
            child: SizedBox(
              width: (viewport.width - 48).clamp(560.0, 1040.0).toDouble(),
              height: (viewport.height - 48).clamp(440.0, 720.0).toDouble(),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Padding(
                    padding: const EdgeInsets.fromLTRB(22, 16, 14, 12),
                    child: Row(
                      children: [
                        Container(
                          width: 38,
                          height: 38,
                          decoration: BoxDecoration(
                            color: MyAgentTokens.primary.withValues(alpha: 0.16),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: const Icon(
                            Icons.memory_rounded,
                            color: MyAgentTokens.primaryBright,
                          ),
                        ),
                        const SizedBox(width: 12),
                        const Expanded(
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                'Add Local AI Providers',
                                style: TextStyle(
                                  fontSize: 18,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                              SizedBox(height: 2),
                              Text(
                                'Choose a model available on this device',
                                style: TextStyle(
                                  color: MyAgentTokens.textMuted,
                                  fontSize: 11,
                                ),
                              ),
                            ],
                          ),
                        ),
                        IconButton(
                          key: const ValueKey<String>(
                            'local-provider-picker-close',
                          ),
                          tooltip: 'Close',
                          onPressed: () => Navigator.pop(dialogContext),
                          icon: const Icon(Icons.close_rounded),
                        ),
                      ],
                    ),
                  ),
                  const Divider(height: 1, color: MyAgentTokens.border),
                  Container(
                    margin: const EdgeInsets.fromLTRB(20, 12, 20, 14),
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 10,
                    ),
                    decoration: BoxDecoration(
                      color: MyAgentTokens.primary.withValues(alpha: 0.07),
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: MyAgentTokens.primaryBright.withValues(
                          alpha: 0.16,
                        ),
                      ),
                    ),
                    child: const Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Icon(
                          Icons.info_outline_rounded,
                          size: 17,
                          color: MyAgentTokens.primaryBright,
                        ),
                        SizedBox(width: 10),
                        Expanded(
                          child: Text(
                            'Choose a model by its capabilities. A GGUF main model and its compatible mmproj are shown together as one Vision-capable Provider.',
                            key: ValueKey<String>(
                              'provider-projector-role-independence-guidance',
                            ),
                            style: TextStyle(
                              fontSize: 11,
                              height: 1.4,
                              color: MyAgentTokens.textSecondary,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(18, 0, 18, 14),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          ModelSpecialtySidebar(
                            sidebarKey: const ValueKey<String>(
                              'local-provider-specialty-sidebar',
                            ),
                            specialties: ChatModelSpecialty.localProviderAll,
                            selectedSpecialtyId: selectedSpecialtyId,
                            counts: specialtyCounts,
                            onSelected: (specialty) {
                              setDialogState(
                                () => selectedSpecialtyId = specialty.id,
                              );
                            },
                          ),
                          const SizedBox(width: 16),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.stretch,
                              children: [
                                TextField(
                                  key: const ValueKey<String>(
                                    'local-provider-picker-search',
                                  ),
                                  controller: searchController,
                                  onChanged: (_) => setDialogState(() {}),
                                  decoration: const InputDecoration(
                                    hintText: 'Search local models',
                                    prefixIcon: Icon(Icons.search_rounded),
                                  ),
                                ),
                                const SizedBox(height: 12),
                                Expanded(
                                  child: visibleChoices.isEmpty
                                      ? Center(
                                          child: Padding(
                                            padding: const EdgeInsets.all(24),
                                            child: Column(
                                              mainAxisSize: MainAxisSize.min,
                                              children: [
                                                Icon(
                                                  activeSpecialty.icon,
                                                  size: 30,
                                                  color: activeSpecialty.color
                                                      .withValues(alpha: 0.7),
                                                ),
                                                const SizedBox(height: 10),
                                                const Text(
                                                  'No local models found',
                                                  style: TextStyle(
                                                    fontWeight: FontWeight.w700,
                                                  ),
                                                ),
                                                const SizedBox(height: 4),
                                                const Text(
                                                  'Try another specialty or adjust your search.',
                                                  textAlign: TextAlign.center,
                                                  style: TextStyle(
                                                    color: MyAgentTokens.textMuted,
                                                    fontSize: 11,
                                                  ),
                                                ),
                                              ],
                                            ),
                                          ),
                                        )
                                      : ListView(
                                          key: ValueKey<String>(
                                            'local-provider-specialty-${activeSpecialty.id}',
                                          ),
                                          padding: const EdgeInsets.only(
                                            bottom: 8,
                                          ),
                                          children: [
                                            Padding(
                                              padding: const EdgeInsets.fromLTRB(
                                                4,
                                                2,
                                                4,
                                                10,
                                              ),
                                              child: Row(
                                                children: [
                                                  Icon(
                                                    activeSpecialty.icon,
                                                    size: 17,
                                                    color: activeSpecialty.color,
                                                  ),
                                                  const SizedBox(width: 8),
                                                  Expanded(
                                                    child: Text(
                                                      activeSpecialty.label,
                                                      style: TextStyle(
                                                        color: activeSpecialty.color,
                                                        fontWeight: FontWeight.w700,
                                                      ),
                                                    ),
                                                  ),
                                                  Text(
                                                    '${visibleChoices.length} models',
                                                    style: const TextStyle(
                                                      color: MyAgentTokens.textMuted,
                                                      fontSize: 11,
                                                    ),
                                                  ),
                                                ],
                                              ),
                                            ),
                                            for (final candidate in visibleChoices)
                                              Container(
                                                margin: const EdgeInsets.only(
                                                  bottom: 7,
                                                ),
                                                decoration: BoxDecoration(
                                                  color: MyAgentTokens.surface,
                                                  borderRadius:
                                                      BorderRadius.circular(13),
                                                  border: Border.all(
                                                    color: MyAgentTokens.border,
                                                  ),
                                                ),
                                                child: Material(
                                                  color: Colors.transparent,
                                                  borderRadius: BorderRadius.circular(13),
                                                  clipBehavior: Clip.antiAlias,
                                                  child: ListTile(
                                                    key: ValueKey<String>(
                                                      'local-provider-choice-${candidate['id']}-${activeSpecialty.id}',
                                                    ),
                                                  contentPadding:
                                                      const EdgeInsets.symmetric(
                                                    horizontal: 14,
                                                    vertical: 5,
                                                  ),
                                                  leading: Container(
                                                    width: 38,
                                                    height: 38,
                                                    decoration: BoxDecoration(
                                                      color: activeSpecialty.color
                                                          .withValues(alpha: 0.12),
                                                      borderRadius:
                                                          BorderRadius.circular(11),
                                                    ),
                                                    child: Icon(
                                                      activeSpecialty.icon,
                                                      color: activeSpecialty.color,
                                                      size: 19,
                                                    ),
                                                  ),
                                                  title: Text(
                                                    candidate['display_name']
                                                            ?.toString() ??
                                                        'Local model',
                                                    maxLines: 1,
                                                    overflow: TextOverflow.ellipsis,
                                                  ),
                                                  subtitle: Text(
                                                    candidate['subtitle']
                                                            ?.toString() ??
                                                        '',
                                                    maxLines: 2,
                                                    overflow: TextOverflow.ellipsis,
                                                    style: const TextStyle(
                                                      color: MyAgentTokens.textMuted,
                                                      fontSize: 11,
                                                    ),
                                                  ),
                                                  trailing: Icon(
                                                    candidate['selectable'] == false
                                                        ? Icons.info_outline_rounded
                                                        : Icons.add_circle_outline_rounded,
                                                    color: candidate['selectable'] == false
                                                        ? MyAgentTokens.textMuted
                                                        : MyAgentTokens.primaryBright,
                                                  ),
                                                    onTap: () async {
                                                      if (candidate['selectable'] == false) {
                                                        ScaffoldMessenger.of(dialogContext).showSnackBar(
                                                          const SnackBar(
                                                            content: Text(
                                                              'This model is visible in the local inventory, but no verified Provider runtime adapter is available yet.',
                                                            ),
                                                          ),
                                                        );
                                                        return;
                                                      }
                                                      final resolved =
                                                          await resolveLocalChoice(
                                                        candidate,
                                                        dialogContext,
                                                      );
                                                      if (resolved != null &&
                                                          dialogContext.mounted) {
                                                        Navigator.pop(
                                                          dialogContext,
                                                          resolved,
                                                        );
                                                      }
                                                    },
                                                  ),
                                                ),
                                              ),
                                          ],
                                        ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const Divider(height: 1, color: MyAgentTokens.border),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(20, 10, 20, 12),
                    child: Row(
                      children: [
                        OutlinedButton.icon(
                          key: const ValueKey<String>(
                            'add-local-provider-choose-gguf',
                          ),
                          icon: const Icon(Icons.folder_open_outlined),
                          label: const Text('Choose GGUF file'),
                          onPressed: () async {
                            try {
                              final file = await FilePicker.pickFile(
                                type: FileType.custom,
                                allowedExtensions: const ['gguf'],
                              );
                              if (file == null ||
                                  file.path == null ||
                                  file.path!.trim().isEmpty) {
                                return;
                              }
                              final path = file.path!;
                              final filename =
                                  path.split(Platform.pathSeparator).last;
                              if (GgufArtifactPolicy
                                  .isAuxiliaryGgufArtifactPath(filename)) {
                                if (dialogContext.mounted) {
                                  ScaffoldMessenger.of(dialogContext)
                                      .showSnackBar(
                                    const SnackBar(
                                      content: Text(
                                        'This is a multimodal projector sidecar, not a standalone chat model. Choose the main model GGUF file.',
                                      ),
                                    ),
                                  );
                                }
                                return;
                              }
                              final stem = filename.toLowerCase().endsWith('.gguf')
                                  ? filename.substring(0, filename.length - 5)
                                  : filename;
                              final slug = stem
                                  .toLowerCase()
                                  .replaceAll(RegExp('[^a-z0-9]+'), '-');
                              final providerSlug = slug.length > 70
                                  ? slug.substring(0, 70)
                                  : slug;
                              if (dialogContext.mounted) {
                                Navigator.pop(dialogContext, {
                                  'id':
                                      'local-gguf-${providerSlug.isEmpty ? 'model' : providerSlug}',
                                  'display_name': stem.isEmpty ? filename : stem,
                                  'configuration': {
                                    'model_kind': 'gguf',
                                    'model_path': path,
                                  },
                                });
                              }
                            } catch (error) {
                              if (dialogContext.mounted) {
                                ScaffoldMessenger.of(dialogContext).showSnackBar(
                                  SnackBar(
                                    content: Text(
                                      'Could not choose model file: $error',
                                    ),
                                  ),
                                );
                              }
                            }
                          },
                        ),
                        const Spacer(),
                        TextButton(
                          onPressed: () => Navigator.pop(dialogContext),
                          child: const Text('Cancel'),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
    searchController.dispose();
    if (!mounted || choice == null) return;
    final id = choice['id'] as String;
    final config = Map<String, dynamic>.from(choice['configuration'] as Map);
    if (config['model_kind'] == 'video_generation') {
      try {
        final components = await NativeInferenceService.videoComponents('GET');
        if ((components['missing'] as List? ?? const []).isNotEmpty) {
          if (!mounted) return;
          final downloaded = await showDialog<bool>(
            context: context,
            barrierDismissible: false,
            builder: (_) => const VideoComponentsDialog(),
          );
          if (downloaded != true) return;
        }
        final added = await NativeInferenceService.addVideoGenerationProvider(
          modelId: choice['display_name'] as String,
        );
        if (!mounted) return;
        await loadProviders();
        final created = _definition(added['provider_id'].toString());
        if (created != null) await selectProvider(created);
      } catch (error) {
        if (!mounted) return;
        // A dialog keeps the component folder path readable and copyable.
        await showDialog<void>(
          context: context,
          builder: (errorContext) => AlertDialog(
            title: const Text('Video Provider not added'),
            content: SelectableText(
              error is StateError ? error.message : error.toString(),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(errorContext),
                child: const Text('Close'),
              ),
            ],
          ),
        );
      }
      return;
    }
    final existing = _definition(id);
    if (existing != null) {
      if (config['model_kind'] == 'gguf' &&
          existing['configuration'] is Map &&
          (existing['configuration'] as Map)['model_kind'] == 'gguf') {
        try {
          await ProviderDefinitionService.configureLocalGgufComputerUse(
            provider: existing,
            modelId: choice['display_name'] as String,
            modelPath: config['model_path'] as String,
            projectorPath: config['mmproj_path']?.toString(),
          );
          if (!mounted) return;
          await loadProviders();
          if (!mounted) return;
          final upgraded = _definition(id);
          if (upgraded != null) await selectProvider(upgraded);
        } catch (error) {
          if (mounted) _showError(error.toString());
        }
        return;
      }
      _showError('This local model is already configured. Remove the existing provider or choose a different model.');
      return;
    }
    try {
      if (config['model_kind'] == 'gguf') {
        await ProviderDefinitionService.createLocalGguf(
          modelId: choice['display_name'] as String,
          modelPath: config['model_path'] as String,
          projectorPath: config['mmproj_path']?.toString(),
          providerId: id,
        );
      } else {
        await ProviderDefinitionService.create(
          id: id,
          displayName: choice['display_name'] as String,
          providerType: 'local',
          endpoint: 'http://127.0.0.1:11434/api/generate',
          configuration: {
            ...config,
            'model_kind': 'ollama',
            'protocol': 'ollama_chat_v1',
            'computer_use_tool_endpoint':
                'http://127.0.0.1:11434/api/chat',
            'body': {'model': config['model_id'], 'stream': false},
          },
          capabilities: const ['chat', 'text-generation'],
        );
      }
      await loadProviders();
      final created = _definition(id);
      if (created != null) await selectProvider(created);
    } catch (error) { if (mounted) _showError(error.toString()); }
  }
  Future<void> addImageGenerationProvider() async {
    try {
      final inventory = await widget.downloadedImageModelsLoader();
      final models = (inventory['models'] as List? ?? const [])
          .whereType<Map>()
          .map((item) => Map<String, dynamic>.from(item))
          .where((model) {
            final modelId = model['model_id'];
            final repoId = model['repo_id'];
            final revision = model['revision'];
            return model['provider_id'] == null &&
                modelId is String &&
                modelId.trim().isNotEmpty &&
                repoId is String &&
                repoId.trim().isNotEmpty &&
                revision is String &&
                revision.length == 40 &&
                revision.codeUnits.every((unit) =>
                    (unit >= 48 && unit <= 57) ||
                    (unit >= 97 && unit <= 102));
          })
          .toList(growable: false);
      if (!mounted) return;
      if (models.isEmpty) {
        _showError('No unregistered, pinned MLX image models are available.');
        return;
      }
      final selectedModel = await showDialog<Map<String, dynamic>>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Add Image Generation Provider'),
          content: SizedBox(
            width: 440,
            child: ListView(
              shrinkWrap: true,
              children: [
                for (final model in models)
                  ListTile(
                    key: ValueKey<String>(
                      'image-provider-candidate-${model['model_id']}',
                    ),
                    title: Text(
                      model['display_name']?.toString() ??
                          model['repo_id'].toString(),
                    ),
                    subtitle: Text(
                      'MLX-Gen · pinned revision '
                      '${(model['revision'] as String).substring(0, 12)}',
                    ),
                    onTap: () => Navigator.pop(dialogContext, model),
                  ),
              ],
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext),
              child: const Text('Cancel'),
            ),
          ],
        ),
      );
      if (!mounted || selectedModel == null) return;
      final existingCapabilityState =
          selectedModel['capability_state']?.toString() ?? 'unverified';
      if (existingCapabilityState != 'declared' &&
          existingCapabilityState != 'verified') {
        final activation = await NativeInferenceService.activateImageGenerationModel(
          repoId: selectedModel['repo_id'] as String,
          revision: selectedModel['revision'] as String,
        );
        if (!mounted) return;
        final activationData = activation['activation'];
        if (activationData is! Map ||
            activationData['runtime_id'] != 'mlxgen_mlx' ||
            activationData['capability_state'] != 'declared' ||
            activation['generation_enabled'] != false ||
            activation['model_loaded'] != false) {
          throw StateError(
            'MLX-Gen activation did not satisfy the declared-only lifecycle contract.',
          );
        }
      }
      final added = await NativeInferenceService.addImageGenerationProvider(
        modelId: selectedModel['model_id'] as String,
        repoId: selectedModel['repo_id'] as String,
        revision: selectedModel['revision'] as String,
      );
      await loadProviders();
      final created = _definition(added['provider_id']?.toString() ?? '');
      if (created != null) await selectProvider(created);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text(
            'Image Generation Provider added. Enable it after its first successful local generation verifies the runtime capability.',
          ),
        ),
      );
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  @override
  void dispose() {
    manager.removeListener(_onRuntimeChanged);
    promptController.dispose();
    super.dispose();
  }

  void _onRuntimeChanged() {
    if (mounted) setState(() {});
  }

  Future<void> loadProviders() async {
    setState(() {
      loadingProviders = true;
      loadError = null;
    });
    try {
      final initialProviders = await ProviderDefinitionService.list();
      final responseProviders =
          await ProviderDefinitionService.upgradeLegacyLocalGgufProviders(
        providers: initialProviders,
      );
      if (!mounted) return;
      final loaded = responseProviders.where((provider) {
        final configuration = provider['configuration'];
        return !(configuration is Map &&
            configuration['managed_model'] == true);
      }).toList(growable: true);
      List<Map<String, dynamic>> imageProviders = const [];
      try {
        imageProviders = await widget.imageGenerationProvidersLoader();
      } catch (_) {
        // Generic Providers remain manageable before Local AI storage is configured.
      }
      loaded.addAll(imageProviders.map((provider) => {
            'id': provider['provider_id'],
            'display_name': provider['display_name'],
            'provider_type': 'image_generation',
            'endpoint': null,
            'capabilities': const ['image-generation'],
            'enabled': provider['enabled'],
            'configuration': {
              'managed_model': true,
              'model_kind': 'mlx_image',
              'runtime_id': provider['runtime_id'],
              'model_id': provider['model_id'],
              'repo_id': provider['repo_id'],
              'revision': provider['revision'],
              'runtime_fingerprint': provider['runtime_fingerprint'],
              'model_fingerprint': provider['model_fingerprint'],
              'runtime_verified': provider['runtime_verified'] == true,
              'capability_state': provider['capability_state'],
            },
          }));
      List<Map<String, dynamic>> videoProviders = const [];
      try {
        videoProviders = await widget.videoGenerationProvidersLoader();
      } catch (_) {
        // Other Providers remain manageable if video inventory is unavailable.
      }
      loaded.addAll(videoProviders.map((provider) => {
            'id': provider['provider_id'],
            'display_name': provider['display_name'],
            'provider_type': 'video_generation',
            'endpoint': null,
            'capabilities': const ['video-generation'],
            'enabled': provider['enabled'] == true,
            'configuration': {
              'managed_model': true,
              'model_id': provider['model_id'],
              'components_ready': provider['components_ready'] == true,
            },
          }));
      if (!mounted) return;
      setState(() {
        providers = loaded;
        loadingProviders = false;
        if (selected != null && !loaded.any((p) => p['id'] == selected)) {
          selected = null;
          currentProvider = null;
          currentView = null;
        }
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        loadingProviders = false;
        loadError = error.toString();
      });
    }
  }

  Map<String, dynamic>? _definition(String id) {
    for (final provider in providers) {
      if (provider['id'] == id) return provider;
    }
    return null;
  }

  Future<void> selectProvider(Map<String, dynamic> provider) async {
    final id = provider['id'] as String?;
    if (id == null || id.isEmpty) return;

    setState(() {
      selected = id;
      currentProvider = id;
      requestStatus = 'idle';
      requestId = null;
      requestResponse = '';
      requestRuntimeDetails = null;
      requestError = null;
    });

    final type = provider['provider_type'];
    final endpoint = provider['endpoint'];
    if (type == 'video_generation') {
      setState(() => currentView = null);
      return;
    }
    if (type == 'image_generation') {
      final config = provider['configuration'] is Map
          ? Map<String, dynamic>.from(provider['configuration'] as Map)
          : const <String, dynamic>{};
      setState(() {
        currentView = SingleChildScrollView(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  provider['display_name']?.toString() ?? 'Image Generation',
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
                const SizedBox(height: 12),
                const Text(
                  'Dedicated MLX-Gen runtime. This Provider never uses the generic HTTP/Ollama adapter.',
                ),
                const SizedBox(height: 16),
                ListTile(
                  leading: const Icon(Icons.image_outlined),
                  title: const Text('Model identity'),
                  subtitle: SelectableText(config['model_id']?.toString() ?? ''),
                ),
                ListTile(
                  leading: const Icon(Icons.memory_outlined),
                  title: const Text('Runtime'),
                  subtitle: const SelectableText('mlxgen_mlx'),
                ),
                ListTile(
                  leading: const Icon(Icons.verified_user_outlined),
                  title: const Text('Pinned revision'),
                  subtitle: SelectableText(config['revision']?.toString() ?? ''),
                ),
                ListTile(
                  leading: const Icon(Icons.fingerprint_outlined),
                  title: const Text('Activation fingerprints'),
                  subtitle: SelectableText(
                    '${config['runtime_fingerprint']?.toString() ?? ''} · '
                    '${config['model_fingerprint']?.toString() ?? ''}',
                  ),
                ),
                Text(
                  provider['enabled'] == true
                      ? (config['runtime_verified'] == true
                          ? 'Active Provider · exact runtime/model fingerprints are verified.'
                          : 'Enabled Provider · runtime evidence must be revalidated before Chat execution.')
                      : 'Disabled Provider · model files and existing Chat selections are unchanged.',
                ),
              ],
            ),
          ),
        );
      });
      return;
    }
    if (type == 'local') {
      final config = provider['configuration'] is Map ? Map<String, dynamic>.from(provider['configuration'] as Map) : const <String, dynamic>{};
      final gguf = config['model_kind'] == 'gguf';
      setState(() {
        currentView = SingleChildScrollView(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  provider['display_name']?.toString() ?? 'Local AI Provider',
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
                const SizedBox(height: 8),
                const Text(
                  'This model is available in the provider selector above the main chat composer.',
                ),
                const SizedBox(height: 16),
                ListTile(
                  leading: const Icon(Icons.memory_outlined),
                  title: Text(gguf ? 'Main GGUF model file' : 'Ollama model'),
                  subtitle: SelectableText(
                    gguf
                        ? (config['model_path']?.toString() ?? 'Missing path')
                        : (config['model_id']?.toString() ?? 'Missing model ID'),
                  ),
                ),
                if (gguf && config['mmproj_path'] is String)
                  ListTile(
                    leading: const Icon(Icons.image_search_outlined),
                    title: const Text('Separate mmproj vision sidecar'),
                    subtitle: SelectableText(config['mmproj_path'] as String),
                  ),
              ],
            ),
          ),
        );
      });
      return;
    }
    if (type != 'web' || endpoint is! String || endpoint.trim().isEmpty) {
      setState(() => currentView = null);
      return;
    }

    setState(() {
      currentView = manager.buildView(
        id,
        endpoint,
      );
    });
  }

  Future<void> addProvider() async {
    final data = await _showProviderDialog(context);
    if (!mounted || data == null) return;
    try {
      await ProviderDefinitionService.create(
        id: data['id']!,
        displayName: data['display_name']!,
        providerType: data['provider_type']!,
        endpoint: data['endpoint'],
      );
      await loadProviders();
      final created = _definition(data['id']!);
      if (created != null) await selectProvider(created);
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> editProvider(Map<String, dynamic> provider) async {
    final data = await _showProviderDialog(context, initial: provider);
    if (!mounted || data == null) return;
    try {
      await ProviderDefinitionService.update(
        provider['id'] as String,
        displayName: data['display_name'],
        endpoint: data['endpoint'],
      );
      await loadProviders();
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> toggleProvider(Map<String, dynamic> provider) async {
    final id = provider['id'] as String;
    try {
      if (provider['provider_type'] == 'video_generation') {
        await NativeInferenceService.setVideoGenerationProviderEnabled(
          providerId: id,
          enabled: provider['enabled'] != true,
        );
        await loadProviders();
        return;
      }
      if (provider['provider_type'] == 'image_generation') {
        await NativeInferenceService.setImageGenerationProviderEnabled(
          providerId: id,
          enabled: provider['enabled'] != true,
        );
        await loadProviders();
        final updated = _definition(id);
        if (updated != null && selected == id) {
          await selectProvider(updated);
        }
        return;
      }
      await ProviderDefinitionService.setEnabled(
        id,
        provider['enabled'] != true,
      );
      await loadProviders();
      if (provider['enabled'] == true && selected == id) {
        await manager.disconnect(id);
        if (mounted) setState(() => currentView = null);
      }
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> deleteProvider(Map<String, dynamic> provider) async {
    final id = provider['id'] as String;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (_) => AlertDialog(
        title: const Text('Remove provider?'),
        content: Text(
          'Remove "${provider['display_name']}" from configured providers? Existing execution history is preserved.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Remove'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      if (provider['provider_type'] == 'video_generation') {
        await NativeInferenceService.removeVideoGenerationProvider(providerId: id);
        if (!mounted) return;
        setState(() {
          if (selected == id) {
            selected = null;
            currentProvider = null;
            currentView = null;
          }
        });
        await loadProviders();
        return;
      }
      if (provider['provider_type'] == 'image_generation') {
        await NativeInferenceService.removeImageGenerationProvider(providerId: id);
        if (!mounted) return;
        setState(() {
          if (selected == id) {
            selected = null;
            currentProvider = null;
            currentView = null;
          }
        });
        await loadProviders();
        return;
      }
      await manager.disconnect(id);
      await ProviderDefinitionService.delete(id);
      if (!mounted) return;
      setState(() {
        if (selected == id) {
          selected = null;
          currentProvider = null;
          currentView = null;
        }
      });
      await loadProviders();
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> runPrompt() async {
    final provider = selected;
    final prompt = promptController.text.trim();
    final definition = provider == null ? null : _definition(provider);
    final isLocal = definition?['provider_type'] == 'local';
    if (provider == null ||
        prompt.isEmpty ||
        sending ||
        definition?['enabled'] != true ||
        (!isLocal && manager.status(provider) != ProviderRuntimeStatus.ready)) {
      return;
    }

    setState(() {
      sending = true;
      requestStatus = isLocal ? 'running' : 'queued';
      requestId = null;
      requestResponse = '';
      requestRuntimeDetails = null;
      requestError = null;
    });

    try {
      if (isLocal) {
        final rawConfiguration = definition?['configuration'];
        final configuration = rawConfiguration is Map
            ? Map<String, dynamic>.from(rawConfiguration)
            : <String, dynamic>{};
        final modelKind = configuration['model_kind'];
        final Map<String, dynamic> result;
        if (modelKind == 'gguf') {
          final modelPath = configuration['model_path'];
          if (modelPath is! String || modelPath.trim().isEmpty) {
            throw Exception('Local GGUF provider has no configured model path.');
          }
          // Read the persisted tuning at request time so settings saved in
          // Local AI Setup are applied to every local GGUF generation.
          final tuning = await NativeInferenceTuningSettingsStore().load();
          result = await NativeInferenceService.generateWithLocalGGUF(
            modelPath: modelPath,
            prompt: prompt,
            maxTokens: tuning.maxTokens,
            threads: tuning.threads,
            gpuLayers: tuning.effectiveGpuLayers,
            contextSize: tuning.effectiveContextSize,
          );
        } else if (modelKind == 'ollama') {
          final modelId = configuration['model_id'];
          if (modelId is! String || modelId.trim().isEmpty) {
            throw Exception('Local Ollama provider has no configured model ID.');
          }
          result = await NativeInferenceService.generateWithLocalOllama(
            model: modelId,
            prompt: prompt,
          );
        } else {
          throw Exception('Unsupported local provider model kind.');
        }
        if (!mounted) return;
        String? runtimeDetails;
        if (modelKind == 'gguf') {
          final applied = result['inference_settings'];
          final maxTokens = result['max_tokens'];
          if (applied is Map &&
              applied['threads'] is int &&
              applied['gpu_layers'] is int &&
              applied['context_size'] is int &&
              maxTokens is int) {
            runtimeDetails =
                'Backend reported: threads ${applied['threads']}, GPU layers ${applied['gpu_layers']}, context ${applied['context_size']}, max tokens $maxTokens.';
          } else {
            runtimeDetails =
                'Backend did not return a complete effective-settings report for this GGUF request.';
          }
        }
        setState(() {
          requestStatus = 'completed';
          requestResponse = result['response']?.toString() ?? '';
          requestRuntimeDetails = runtimeDetails;
          requestError = null;
        });
        return;
      }

      final queued = await ProviderService.sendPrompt(provider, prompt);
      final id = queued['request_id'];
      if (id is! String || id.isEmpty) {
        throw Exception('Provider request did not return request_id');
      }
      if (!mounted) return;
      setState(() {
        requestId = id;
        requestStatus = queued['status'] as String? ?? 'queued';
      });
      final completed = await ProviderService.waitForCompletion(id);
      if (!mounted) return;
      final status = completed['status'] as String? ?? 'failed';
      final response = completed['response'];
      setState(() {
        requestStatus = status;
        requestResponse = response?.toString() ?? '';
        requestRuntimeDetails = null;
        requestError = status == 'failed'
            ? response?.toString() ?? 'Request failed'
            : null;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        requestStatus = 'failed';
        requestRuntimeDetails = null;
        requestError = error.toString();
      });
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  void _showError(String message) {
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(message)));
  }

  String _runtimeLabel(String id) {
    switch (manager.status(id)) {
      case ProviderRuntimeStatus.loading:
        return 'Loading';
      case ProviderRuntimeStatus.ready:
        return 'Ready';
      case ProviderRuntimeStatus.error:
        return 'Error';
      case ProviderRuntimeStatus.disconnected:
        return 'Disconnected';
      case ProviderRuntimeStatus.idle:
        return 'Not opened';
    }
  }

  Color _runtimeColor(String id) {
    switch (manager.status(id)) {
      case ProviderRuntimeStatus.ready:
        return Colors.greenAccent;
      case ProviderRuntimeStatus.error:
        return Colors.redAccent;
      case ProviderRuntimeStatus.loading:
        return Colors.amberAccent;
      default:
        return Colors.white38;
    }
  }

  @override
  Widget build(BuildContext context) {
    return MyAgentBackdrop(child: Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(
        title: const Text('Providers'),

        leading: IconButton(
          key: const ValueKey<String>('provider-panel-back-button'),
          tooltip: 'Back',
          icon: const Icon(Icons.arrow_back),
          onPressed: () => Navigator.maybePop(context),
        ),
      ),
      body: Row(
        children: [
          SizedBox(
            width: 300,
            child: Column(
              children: [
                const SizedBox(height: 16),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  child: Row(
                    children: [
                      const Expanded(
                        child: Text(
                          'Providers',
                          style: TextStyle(
                            fontSize: 20,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                      ),
                      IconButton(
                        onPressed: loadingProviders ? null : loadProviders,
                        icon: const Icon(Icons.refresh),
                      ),
                      IconButton(
                        tooltip: 'Add from bundled Web catalog',
                        onPressed: loadingCatalog ? null : addWebProvider,
                        icon: const Icon(Icons.apps_outlined),
                      ),
                      IconButton(
                        key: const ValueKey<String>('add-local-ai-provider'),
                        tooltip: 'Add Local AI Providers',
                        onPressed: addLocalProvider,
                        icon: const Icon(Icons.memory_outlined),
                      ),
                      IconButton(
                        onPressed: addProvider,
                        icon: const Icon(Icons.add),
                      ),
                    ],
                  ),
                ),
                const Divider(),
                if (loadingProviders)
                  const Expanded(
                    child: Center(child: CircularProgressIndicator()),
                  )
                else if (loadError != null)
                  Expanded(
                    child: Center(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Text(loadError!, textAlign: TextAlign.center),
                      ),
                    ),
                  )
                else if (providers.isEmpty)
                  const Expanded(
                    child: Center(
                      child: Padding(
                        padding: EdgeInsets.all(20),
                        child: Text(
                          'No providers configured.\nUse + to add your first provider.',
                          textAlign: TextAlign.center,
                          style: TextStyle(color: Colors.white54),
                        ),
                      ),
                    ),
                  )
                else
                  Expanded(
                    child: ListView.builder(
                      itemCount: providers.length,
                      itemBuilder: (_, index) {
                        final provider = providers[index];
                        final id = provider['id'] as String;
                        final active = selected == id;
                        final configuration = provider['configuration'];
                        final managedModel = configuration is Map &&
                            configuration['managed_model'] == true;
                        final managedSpecialties = configuration is Map &&
                                configuration['detected_capabilities'] is List
                            ? (configuration['detected_capabilities'] as List)
                                .whereType<String>()
                                .join(', ')
                            : '';
                        final auxiliaryGguf = provider['provider_type'] == 'local' &&
                            configuration is Map &&
                            configuration['model_kind'] == 'gguf' &&
                            GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(
                              configuration['model_path']?.toString(),
                            );
                        return Material(
                          color: active
                              ? MyAgentTokens.surfaceRaised
                              : Colors.transparent,
                          child: ListTile(
                            selected: active,
                            leading: Icon(
                              Icons.smart_toy_outlined,
                              color: provider['enabled'] == true
                                  ? Colors.white70
                                  : Colors.white24,
                            ),
                            title: Text(provider['display_name'] as String),
                            subtitle: Text(
                              auxiliaryGguf
                                  ? 'Auxiliary GGUF projector · not a chat model'
                                  : provider['provider_type'] == 'video_generation'
                                      ? 'Video Generation · stable-diffusion.cpp · ${provider['enabled'] == true ? 'Enabled' : 'Disabled'}'
                                      : provider['provider_type'] == 'image_generation'
                                      ? 'Image Generation · MLX-Gen · ${provider['enabled'] == true ? 'Enabled' : 'Disabled'} · ${configuration is Map && configuration['runtime_verified'] == true ? 'Runtime verified' : 'Runtime revalidation required'}'
                                      : managedModel
                                          ? [
                                              'Local model · discovered',
                                              managedSpecialties.isEmpty
                                                  ? 'Specialty unknown'
                                                  : 'Specialty: $managedSpecialties',
                                              'Runtime not verified',
                                            ].join(' · ')
                                          : [
                                              '${provider['provider_type']} • ${provider['provider_type'] == 'local' ? (provider['enabled'] == true ? 'Local model' : 'Disabled') : _runtimeLabel(id)}',
                                              if (configuration is Map && configuration['mmproj_path'] is String)
                                                'Vision sidecar · ${(configuration['mmproj_path'] as String).replaceAll(String.fromCharCode(92), '/').split('/').last}',
                                            ].join(' · '),
                              style: TextStyle(
                                color: provider['provider_type'] == 'local'
                                    ? (provider['enabled'] == true ? Colors.greenAccent : Colors.white24)
                                    : provider['provider_type'] == 'image_generation' ||
                                            provider['provider_type'] == 'video_generation'
                                        ? (provider['enabled'] == true ? Colors.greenAccent : Colors.white24)
                                        : _runtimeColor(id),
                                fontSize: 11,
                              ),
                            ),
                            onTap: (provider['enabled'] == true ||
                                    provider['provider_type'] == 'image_generation') &&
                                    !auxiliaryGguf
                                ? () => selectProvider(provider)
                                : null,
                            trailing: PopupMenuButton<String>(
                              onSelected: (value) {
                                if (value == 'edit') editProvider(provider);
                                if (value == 'toggle') toggleProvider(provider);
                                if (value == 'delete') deleteProvider(provider);
                              },
                              itemBuilder: (_) => [
                                if (!managedModel)
                                  const PopupMenuItem(
                                    value: 'edit',
                                    child: Text('Edit'),
                                  ),
                                if (!managedModel ||
                                    provider['provider_type'] == 'image_generation' ||
                                    provider['provider_type'] == 'video_generation')
                                  PopupMenuItem(
                                    value: 'toggle',
                                    child: Text(
                                      provider['enabled'] == true
                                          ? 'Disable'
                                          : 'Enable',
                                    ),
                                  ),
                                const PopupMenuItem(
                                  value: 'delete',
                                  child: Text('Remove'),
                                ),
                              ],
                            ),
                          ),
                        );
                      },
                    ),
                  ),
              ],
            ),
          ),
          const VerticalDivider(width: 1),
          Expanded(child: _buildContent()),
        ],
      ),
    ));
  }

  Widget _buildContent() {
    final provider = selected == null ? null : _definition(selected!);
    if (provider == null) {
      return const Center(
        child: Text(
          'Select a configured provider',
          style: TextStyle(color: Colors.white54),
        ),
      );
    }
    final type = provider['provider_type'];
    final endpoint = provider['endpoint'];
    if (type == 'video_generation') {
      final configuration = provider['configuration'] as Map;
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Text(
            '${provider['display_name']}\n\n'
            '${configuration['components_ready'] == true ? 'Model components found.' : 'Model components or engine are missing.'}\n'
            'Video generation from Chat is not available yet.',
            textAlign: TextAlign.center,
          ),
        ),
      );
    }
    if (type == 'image_generation') {
      return currentView ?? const Center(
        child: Text('Select an Image Generation Provider'),
      );
    }
    if (type != 'web' && type != 'local') {
      return Center(
        child: Text(
          'Runtime adapter for $type providers is not available in this slice.',
          style: const TextStyle(color: Colors.white54),
        ),
      );
    }
    if (type == 'web' && (endpoint is! String || endpoint.trim().isEmpty)) {
      return const Center(
        child: Text(
          'This Web provider has no valid endpoint configured.',
          style: TextStyle(color: Colors.white54),
        ),
      );
    }

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(12, 10, 12, 6),
          child: Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            runSpacing: 8,
            children: [
              SizedBox(
                width: 180,
                child: Text(
                  provider['display_name'] as String,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(fontWeight: FontWeight.w700),
                ),
              ),
              OutlinedButton.icon(
                key: const ValueKey<String>('provider-capability-profile-button'),
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => CapabilityProfileScreen(
                        providerId: provider['id'] as String,
                        providerName: provider['display_name'] as String,
                      ),
                    ),
                  );
                },
                icon: const Icon(Icons.auto_awesome_outlined),
                label: const Text('Capability Profile'),
              ),
            ],
          ),
        ),
        Expanded(
          child:
              currentView ?? const Center(child: CircularProgressIndicator()),
        ),
        _RequestLifecyclePanel(
          provider: currentProvider,
          controller: promptController,
          status: requestStatus,
          requestId: requestId,
          response: requestResponse,
          runtimeDetails: requestRuntimeDetails,
          error: requestError,
          sending: sending,
          onSend: runPrompt,
        ),
      ],
    );
  }
}

Future<Map<String, String>?> _showProviderDialog(
  BuildContext context, {
  Map<String, dynamic>? initial,
}) async {
  final idController = TextEditingController(
    text: initial?['id'] as String? ?? '',
  );
  final nameController = TextEditingController(
    text: initial?['display_name'] as String? ?? '',
  );
  final endpointController = TextEditingController(
    text: initial?['endpoint'] as String? ?? '',
  );
  var type = initial?['provider_type'] as String? ?? 'web';
  final editing = initial != null;

  final result = await showDialog<Map<String, String>>(
    context: context,
    builder: (_) => StatefulBuilder(
      builder: (context, setState) => AlertDialog(
        title: Text(editing ? 'Edit provider' : 'Add provider'),
        content: SizedBox(
          width: 480,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(
                controller: idController,
                enabled: !editing,
                decoration: const InputDecoration(labelText: 'Provider ID'),
              ),
              TextField(
                controller: nameController,
                decoration: const InputDecoration(labelText: 'Display name'),
              ),
              DropdownButtonFormField<String>(
                initialValue: type,
                decoration: const InputDecoration(labelText: 'Type'),
                items: const [
                  DropdownMenuItem(value: 'web', child: Text('Web')),
                  DropdownMenuItem(value: 'api', child: Text('API')),
                  DropdownMenuItem(value: 'local', child: Text('Local model')),
                  DropdownMenuItem(value: 'custom', child: Text('Custom')),
                ],
                onChanged: editing
                    ? null
                    : (value) => setState(() => type = value ?? 'web'),
              ),
              TextField(
                controller: endpointController,
                decoration: const InputDecoration(
                  labelText: 'Endpoint / login URL',
                ),
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () {
              final id = idController.text.trim();
              final name = nameController.text.trim();
              final endpoint = endpointController.text.trim();
              if (id.isEmpty || name.isEmpty) return;
              Navigator.pop(context, {
                'id': id,
                'display_name': name,
                'provider_type': type,
                'endpoint': endpoint,
              });
            },
            child: Text(editing ? 'Save' : 'Add'),
          ),
        ],
      ),
    ),
  );
  idController.dispose();
  nameController.dispose();
  endpointController.dispose();
  return result;
}

class _RequestLifecyclePanel extends StatelessWidget {
  final String? provider;
  final TextEditingController controller;
  final String status;
  final String? requestId;
  final String response;
  final String? runtimeDetails;
  final String? error;
  final bool sending;
  final VoidCallback onSend;

  const _RequestLifecyclePanel({
    required this.provider,
    required this.controller,
    required this.status,
    required this.requestId,
    required this.response,
    required this.runtimeDetails,
    required this.error,
    required this.sending,
    required this.onSend,
  });

  Widget _text(String value) => Container(
    constraints: const BoxConstraints(maxHeight: 140),
    padding: const EdgeInsets.all(8),
    decoration: BoxDecoration(
      color: MyAgentTokens.surface,
      borderRadius: BorderRadius.circular(8),
      border: Border.all(color: MyAgentTokens.border),
    ),
    child: SingleChildScrollView(child: SelectableText(value)),
  );

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(14),
    decoration: const BoxDecoration(
      color: MyAgentTokens.sidebar,
      border: Border(top: BorderSide(color: MyAgentTokens.border)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        Row(
          children: [
            const Text(
              'Request lifecycle',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            const Spacer(),
            Text(status),
          ],
        ),
        if (requestId != null)
          Text(
            'Request ID: $requestId',
            style: const TextStyle(color: Colors.white38, fontSize: 11),
          ),
        const SizedBox(height: 8),
        TextField(
          controller: controller,
          minLines: 2,
          maxLines: 4,
          enabled: !sending && provider != null,
          decoration: const InputDecoration(
            hintText: 'Send a prompt to the selected provider...',
            filled: true,
            fillColor: MyAgentTokens.surface,
            border: OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 8),
        Align(
          alignment: Alignment.centerRight,
          child: FilledButton.icon(
            onPressed: sending || provider == null ? null : onSend,
            icon: sending
                ? const SizedBox(
                    width: 16,
                    height: 16,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Icon(Icons.send),
            label: Text(sending ? 'Running...' : 'Run request'),
          ),
        ),
        if (error != null) ...[const SizedBox(height: 8), _text(error!)],
        if (runtimeDetails != null && status == 'completed') ...[
          const SizedBox(height: 8),
          const Text(
            'Effective GGUF settings (Backend report)',
            style: TextStyle(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 4),
          _text(runtimeDetails!),
        ],
        if (response.isNotEmpty && status == 'completed') ...[
          const SizedBox(height: 8),
          const Text('Response', style: TextStyle(fontWeight: FontWeight.w700)),
          const SizedBox(height: 4),
          _text(response),
        ],
      ],
    ),
  );
}