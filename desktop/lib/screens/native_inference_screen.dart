import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';
import '../design_system/myagent_components.dart';
import '../services/native_inference_service.dart';
import 'bundled_inference_engines_section.dart';

class NativeInferenceScreen extends StatefulWidget {
  const NativeInferenceScreen({super.key});

  @override
  State<NativeInferenceScreen> createState() => _NativeInferenceScreenState();
}

class _NativeInferenceScreenState extends State<NativeInferenceScreen> {
  Map<String, dynamic>? status;
  String? error;
  bool loading = true;
  final TextEditingController _repoController = TextEditingController();
  final TextEditingController _revisionController = TextEditingController();
  final TextEditingController _filenameController = TextEditingController();
  final TextEditingController _catalogQueryController = TextEditingController(text: 'small instruct');
  final TextEditingController _ollamaPullController = TextEditingController(text: 'qwen2.5:0.5b');
  bool _pullingOllamaModel = false;
  String? _ollamaPullMessage;
  String? _ollamaPullError;
  String _catalogSource = 'hugging_face';
  bool _searchingOnlineModels = false;
  String? _loadingOnlineDetailModelId;
  bool _loadingRecommendations = false;
  List<Map<String, dynamic>> _onlineModels = const [];
  List<Map<String, dynamic>> _recommendedModels = const [];
  Map<String, dynamic>? _onlineModelDetail;
  String? _catalogError;
  Map<String, dynamic>? _reviewedArtifact;
  bool _reviewingArtifact = false;
  bool _downloadingArtifact = false;
  bool _cancellingArtifactDownload = false;
  String? _activeArtifactDownloadTaskId;
  int? _artifactDownloadProgressPercent;
  int _artifactDownloadBytesReceived = 0;
  int? _artifactDownloadTotalBytes;
  bool _downloadConsent = false;
  final Map<String, Map<String, dynamic>> _packageTasksByModel = {};
  final Set<String> _packageStartingModels = {};
  final Set<String> _packageStoppingModels = {};
  String? _artifactMessage;
  String? _artifactError;
  Map<String, dynamic>? _managedStorage;
  bool _settingUpStorage = false;
  bool _editingStoragePath = false;
  bool _importingLocalModel = false;
  String? _storageError;
  String? _storageMessage;
  List<Map<String, dynamic>> _managedModels = const [];
  int _downloadedModelsPage = 0;
  int _discoveryModelsPage = 0;
  bool _discoveryHasNextPage = false;
  int _recommendationsPage = 0;
  String? _selectedModelPath;
  bool _loadingModels = false;
  bool _generating = false;
  bool _checkingLocalOllama = false;
  List<Map<String, dynamic>> _localOllamaModels = const [];
  String? _localOllamaError;
  final TextEditingController _promptController = TextEditingController();
  String? _generationResponse;
  String? _generationError;

  @override
  void initState() {
    super.initState();
    _catalogQueryController.text = 'llama';
    _refresh();
    _refreshManagedStorage();
    _refreshManagedModels();
  }

  Future<void> _refresh() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      final next = await NativeInferenceService.getStatus();
      if (!mounted) return;
      setState(() {
        status = next;
        loading = false;
      });
      // The backend status call profiles this host's OS, architecture, and RAM.
      // Use that scan to fetch compatible suggestions and probe the local Ollama
      // daemon, so users do not have to discover either action manually.
      await Future.wait([
        _loadModelRecommendations(),
        _refreshLocalOllamaModels(),
        _searchOnlineModels(page: 0),
      ]);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        error = exception.toString();
        loading = false;
      });
    }
  }

  @override
  void dispose() {
    _repoController.dispose();
    _revisionController.dispose();
    _filenameController.dispose();
    _catalogQueryController.dispose();
    _ollamaPullController.dispose();
    _promptController.dispose();
    super.dispose();
  }

  Future<void> _refreshManagedStorage() async {
    try {
      final result = await NativeInferenceService.getManagedStorageStatus();
      if (!mounted) return;
      setState(() {
        _managedStorage = result;
        _storageError = null;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _storageError = exception.toString());
    }
  }

  Future<void> _setupManagedStorage() async {
    if (_settingUpStorage) return;
    setState(() {
      _settingUpStorage = true;
      _storageError = null;
      _storageMessage = null;
    });
    try {
      final result = await NativeInferenceService.setupManagedStorage();
      if (!mounted) return;
      setState(() {
        _managedStorage = result;
        _storageMessage = 'Private model storage is ready.';
      });
      await _refreshManagedModels();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _storageError = exception.toString());
    } finally {
      if (mounted) setState(() => _settingUpStorage = false);
    }
  }

  Future<void> _editManagedStoragePath() async {
    if (_editingStoragePath || _settingUpStorage || _importingLocalModel) return;
    final currentPath = _managedStorage?['app_state_root'];
    final controller = TextEditingController(
      text: currentPath is String ? currentPath : '',
    );
    String? selectedPath;
    try {
      selectedPath = await showDialog<String>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: const Text('Edit model storage location'),
          content: SizedBox(
            width: 560,
            child: TextField(
              controller: controller,
              autofocus: true,
              autocorrect: false,
              decoration: const InputDecoration(
                labelText: 'Existing absolute directory',
                helperText: 'The backend validates safety and write access. Existing files are not moved.',
                border: OutlineInputBorder(),
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.of(dialogContext).pop(controller.text.trim()),
              child: const Text('Validate and save'),
            ),
          ],
        ),
      );
      if (selectedPath == null || selectedPath.trim().isEmpty) return;
      setState(() {
        _editingStoragePath = true;
        _storageError = null;
        _storageMessage = null;
      });
      final result = await NativeInferenceService.updateManagedStoragePath(
        appStateRoot: selectedPath,
      );
      if (!mounted) return;
      setState(() {
        _managedStorage = result;
        _storageMessage = 'Storage location updated. Existing files were not moved.';
      });
      await _refreshManagedModels();
    } catch (exception) {
      if (mounted) setState(() => _storageError = exception.toString());
    } finally {
      controller.dispose();
      if (mounted) setState(() => _editingStoragePath = false);
    }
  }

  Future<void> _importLocalModel() async {
    if (_importingLocalModel) return;
    setState(() { _importingLocalModel = true; _storageError = null; _storageMessage = null; });
    try {
      final selected = await FilePicker.pickFile(
        type: FileType.custom,
        allowedExtensions: const ['gguf'],
      );
      if (selected == null) return;
      final path = selected.path;
      if (path == null || path.isEmpty) throw Exception('The selected file has no accessible local path.');
      final result = await NativeInferenceService.importLocalGguf(filePath: path, filename: selected.name);
      if (!mounted) return;
      final model = result['model'] is Map ? Map<String, dynamic>.from(result['model'] as Map) : const <String, dynamic>{};
      setState(() {
        _storageMessage = 'Imported ${model['model_id'] ?? selected.name}. The source file was not moved or deleted; generation remains disabled until runtime verification.';
      });
      await _refreshManagedModels();
    } catch (exception) {
      if (mounted) setState(() => _storageError = exception.toString());
    } finally {
      if (mounted) setState(() => _importingLocalModel = false);
    }
  }

  Widget _managedStorageSection() {
    final configured = _managedStorage?['storage_configured'] == true;
    final modelReady = _managedStorage?['model_root_ready'] == true;
    final setupRequired = _managedStorage?['setup_required'] != false;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      const Text(
        'MYAGENT creates private per-user model storage only after you request setup. Engine binaries are not downloaded or installed at runtime.',
        style: TextStyle(color: Color(0xFF103F3C), fontSize: 14, height: 1.35),
      ),
      const SizedBox(height: 24),
      _statusRow('Application storage root', configured ? 'Available' : 'Unavailable',
          color: configured ? MyAgentTokens.success : MyAgentTokens.warning),
      _statusRow('Model storage', modelReady ? 'Ready' : 'Not initialized',
          color: modelReady ? MyAgentTokens.success : MyAgentTokens.warning),
      if (_managedStorage?['model_root'] is String)
        _statusRow('Model location', _managedStorage!['model_root'] as String),
      if (_storageError != null) ...[
        const SizedBox(height: 8),
        Text(_storageError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_storageMessage != null) ...[
        const SizedBox(height: 8),
        Text(_storageMessage!, style: const TextStyle(color: MyAgentTokens.success)),
      ],
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-edit-managed-storage'),
          onPressed: _editingStoragePath || _settingUpStorage || !configured
              ? null
              : _editManagedStoragePath,
          icon: _editingStoragePath
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.edit_location_alt_outlined),
          label: Text(_editingStoragePath ? 'Validating location…' : 'Edit storage location'),
        ),
      ),
      const SizedBox(height: 8),
      Wrap(
        spacing: 18,
        runSpacing: 6,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          TextButton.icon(
            key: const ValueKey<String>('native-inference-setup-managed-storage'),
            onPressed: _settingUpStorage || !configured || !setupRequired
                ? null
                : _setupManagedStorage,
            icon: _settingUpStorage
                ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.folder_open, size: 18),
            label: Text(_settingUpStorage
                ? 'Preparing private storage…'
                : setupRequired ? 'Set up storage' : 'Storage ready'),
          ),
          TextButton.icon(
            key: const ValueKey<String>('native-inference-import-local-model'),
            onPressed: _importingLocalModel || !modelReady ? null : _importLocalModel,
            icon: _importingLocalModel
                ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                : const Icon(Icons.file_open_outlined, size: 18),
            label: Text(_importingLocalModel ? 'Importing model…' : 'Load model from this computer'),
          ),
        ],
      ),
      if (!configured)
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text(
            'The platform launcher has not supplied a safe application storage root. Setup is blocked; no fallback path will be guessed.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        ),
    ]);
  }
  void _invalidateArtifactReview() {
    if (_reviewedArtifact == null && !_downloadConsent) return;
    setState(() {
      _reviewedArtifact = null;
      _downloadConsent = false;
      _artifactMessage = 'Artifact inputs changed. Review the source metadata again before downloading.';
      _artifactError = null;
    });
  }

  Future<void> _reviewArtifact() async {
    FocusScope.of(context).unfocus();
    setState(() {
      _reviewingArtifact = true;
      _reviewedArtifact = null;
      _downloadConsent = false;
      _artifactMessage = null;
      _artifactError = null;
    });
    try {
      final result = await NativeInferenceService.reviewHuggingFaceArtifact(
        repoId: _repoController.text,
        revision: _revisionController.text,
        filename: _filenameController.text,
      );
      if (!mounted) return;
      setState(() {
        _reviewedArtifact = result;
        _artifactMessage = result['review_metadata_complete'] == true
            ? 'Pinned source metadata verified. Review the digest and license before consenting.'
            : 'Source metadata is incomplete; download is disabled.';
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _artifactError = exception.toString());
    } finally {
      if (mounted) setState(() => _reviewingArtifact = false);
    }
  }

  Future<void> _downloadReviewedArtifact() async {
    final review = _reviewedArtifact;
    if (review == null || review['review_metadata_complete'] != true || !_downloadConsent || _downloadingArtifact) return;
    setState(() {
      _downloadingArtifact = true;
      _cancellingArtifactDownload = false;
      _activeArtifactDownloadTaskId = null;
      _artifactDownloadProgressPercent = null;
      _artifactDownloadBytesReceived = 0;
      _artifactDownloadTotalBytes = null;
      _artifactError = null;
      _artifactMessage = null;
    });
    try {
      final task = await NativeInferenceService.startHuggingFaceDownloadTask(
        repoId: review['model_id'] as String,
        revision: review['revision'] as String,
        filename: review['artifact_filename'] as String,
        expectedSha256: review['expected_sha256'] as String,
        consentGranted: true,
      );
      final taskId = task['task_id'] as String;
      if (!mounted) return;
      setState(() => _activeArtifactDownloadTaskId = taskId);
      var current = task;
      while (mounted && current['status'] is String &&
          const {'queued', 'running', 'cancelling'}.contains(current['status'])) {
        if (current['bytes_received'] is int) {
          setState(() {
            _artifactDownloadBytesReceived = current['bytes_received'] as int;
            _artifactDownloadTotalBytes = current['total_bytes'] is int ? current['total_bytes'] as int : null;
            _artifactDownloadProgressPercent = current['progress_percent'] is int ? current['progress_percent'] as int : null;
          });
        }
        await Future<void>.delayed(const Duration(milliseconds: 500));
        if (!mounted) return;
        current = await NativeInferenceService.getHuggingFaceDownloadTask(taskId: taskId);
      }
      if (!mounted) return;
      if (current['status'] == 'completed') {
        final result = current['result'];
        if (result is! Map || result['status'] != 'downloaded_and_digest_verified') {
          throw const FormatException('Completed task omitted the verified artifact result.');
        }
        final completed = Map<String, dynamic>.from(result);
        await _refreshManagedModels(preferredPath: completed['path'] is String ? completed['path'] as String : null);
        if (!mounted) return;
        setState(() {
          _artifactMessage = 'Download completed and SHA-256 verified. Saved '
              '${completed['artifact_filename']} (${_humanBytes(completed['size_bytes'])}). '
              'The file is available in managed storage; a compatible verified llama.cpp runtime is still required.';
          _downloadConsent = false;
        });
      } else if (current['status'] == 'cancelled') {
        setState(() {
          _artifactMessage = 'Download cancelled. The incomplete file was not added to the model library; you can retry when ready.';
          _cancellingArtifactDownload = false;
        });
      } else {
        throw Exception('Model download failed: ${current['error_code'] ?? current['status'] ?? 'unknown task state'}');
      }
    } catch (exception) {
      if (!mounted) return;
      setState(() => _artifactError = exception.toString());
    } finally {
      if (mounted) {
        setState(() {
          _downloadingArtifact = false;
          _cancellingArtifactDownload = false;
          _activeArtifactDownloadTaskId = null;
        });
      }
    }
  }

  Future<void> _cancelReviewedArtifactDownload() async {
    final taskId = _activeArtifactDownloadTaskId;
    if (taskId == null || _cancellingArtifactDownload) return;
    setState(() {
      _cancellingArtifactDownload = true;
      _artifactError = null;
    });
    try {
      final result = await NativeInferenceService.cancelHuggingFaceDownloadTask(taskId: taskId);
      if (!mounted) return;
      if (result['status'] == 'cancelled') {
        setState(() => _artifactMessage = 'Cancellation confirmed by the backend.');
      } else if (result['status'] == 'completed') {
        setState(() => _artifactMessage = 'The download completed before cancellation could take effect.');
      } else {
        setState(() => _artifactMessage = 'Cancellation requested; waiting for the backend task to settle.');
      }
    } catch (exception) {
      if (!mounted) return;
      setState(() => _artifactError = exception.toString());
    } finally {
      if (mounted) setState(() => _cancellingArtifactDownload = false);
    }
  }


  Future<void> _pullOllamaModel({String? modelOverride}) async {
    final model = (modelOverride ?? _ollamaPullController.text).trim();
    if (_pullingOllamaModel || model.isEmpty) return;
    final approved = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Download Ollama model?'),
        content: Text(
          'Ask the already-running local Ollama service to download "$model". '
          'The model may be several gigabytes. This does not install the Ollama runtime itself.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Download model'),
          ),
        ],
      ),
    );
    if (approved != true || !mounted) return;
    setState(() {
      _pullingOllamaModel = true;
      _ollamaPullMessage = null;
      _ollamaPullError = null;
    });
    try {
      final result = await NativeInferenceService.pullOllamaModel(
        model: model,
        consentGranted: true,
      );
      if (!mounted) return;
      setState(() => _ollamaPullMessage =
          'Downloaded ${result['model_id']} into the local Ollama service. Refreshing the installed-model list.');
      await _refreshLocalOllamaModels();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _ollamaPullError = exception.toString());
    } finally {
      if (mounted) setState(() => _pullingOllamaModel = false);
    }
  }

  Future<void> _searchOnlineModels({int page = 0}) async {
    final query = _catalogQueryController.text.trim();
    if (query.length < 2) {
      setState(() => _catalogError = 'Enter at least two characters to search.');
      return;
    }
    setState(() {
      _searchingOnlineModels = true;
      _catalogError = null;
      _onlineModelDetail = null;
      _loadingOnlineDetailModelId = null;
      _onlineModels = const [];
      _discoveryModelsPage = page;
      _discoveryHasNextPage = false;
    });
    try {
      final results = _catalogSource == 'ollama'
          ? await NativeInferenceService.searchOllamaCatalog(query: query, limit: 9, offset: page * 8)
          : await NativeInferenceService.searchHuggingFaceCatalog(query: query, limit: 9, offset: page * 8);
      if (mounted) {
        setState(() {
          _discoveryHasNextPage = results.length > 8;
          _onlineModels = results.take(8).toList(growable: false);
        });
      }
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _searchingOnlineModels = false);
    }
  }

  Future<void> _showOnlineModelDetail(String repoId) async {
    setState(() {
      _loadingOnlineDetailModelId = repoId;
      _onlineModelDetail = null;
      _catalogError = null;
    });
    try {
      final detail = await NativeInferenceService.getHuggingFaceCatalogDetail(repoId: repoId);
      if (mounted && _loadingOnlineDetailModelId == repoId) {
        setState(() => _onlineModelDetail = detail);
      }
    } catch (exception) {
      if (mounted && _loadingOnlineDetailModelId == repoId) {
        setState(() => _catalogError = exception.toString());
      }
    } finally {
      if (mounted && _loadingOnlineDetailModelId == repoId) {
        setState(() => _loadingOnlineDetailModelId = null);
      }
    }
  }


  Future<void> _loadModelRecommendations() async {
    if (_loadingRecommendations) return;
    final query = _catalogQueryController.text.trim().length >= 2
        ? _catalogQueryController.text.trim()
        : 'instruct';
    setState(() { _loadingRecommendations = true; _catalogError = null; });
    try {
      final results = await NativeInferenceService.getModelRecommendations(query: query);
      if (mounted) setState(() { _recommendedModels = results; _recommendationsPage = 0; });
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingRecommendations = false);
    }
  }

  String _modelCompatibility(Map<String, dynamic> model) {
    final raw = model['compatibility_status'] ?? model['compatibility'];
    if (raw is String) {
      final normalized = raw.toLowerCase();
      if (const {'compatible', 'supported', 'fits'}.contains(normalized)) return 'Compatible';
      if (const {'incompatible', 'unsupported', 'does_not_fit'}.contains(normalized)) return 'Incompatible';
    }
    if (raw is Map) {
      final status = raw['status'];
      if (status is String) {
        final normalized = status.toLowerCase();
        if (const {'compatible', 'supported', 'fits'}.contains(normalized)) return 'Compatible';
        if (const {'incompatible', 'unsupported', 'does_not_fit'}.contains(normalized)) return 'Incompatible';
      }
      final reason = raw['reason'];
      if (reason is String && reason.trim().isNotEmpty) return 'Unknown · $reason';
    }
    return 'Unknown · compatibility metadata unavailable';
  }

  Widget _modelCardsGrid({
    required List<Map<String, dynamic>> models,
    required int page,
    required ValueChanged<int> onPageChanged,
    required Widget Function(Map<String, dynamic>) actionBuilder,
    required String emptyMessage,
  }) {
    const pageSize = 20;
    const cardFill = Color(0xB84DE0CE);
    const cardImageFallback = Color(0xFF087F78);
    final pageCount = models.isEmpty ? 0 : (models.length / pageSize).ceil();
    final safePage = pageCount == 0 ? 0 : page.clamp(0, pageCount - 1).toInt();
    final visibleModels = models.skip(safePage * pageSize).take(pageSize).toList(growable: false);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (models.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 24),
            child: Text(emptyMessage, style: const TextStyle(color: Color(0xFF173B3A))),
          )
        else ...[
          LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth;
              final columns = width >= 1100 ? 4 : width >= 790 ? 3 : width >= 500 ? 2 : 1;
              return GridView.builder(
                key: ValueKey<String>('model-grid-page-$safePage-${models.length}'),
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: visibleModels.length,
                gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: columns,
                  crossAxisSpacing: 20,
                  mainAxisSpacing: 20,
                  mainAxisExtent: 342,
                ),
                itemBuilder: (context, index) {
                  final model = visibleModels[index];
                  final modelId = (model['model_id'] ?? model['name'] ?? 'Unknown model').toString();
                  final compatibility = _modelCompatibility(model);
                  final borderColor = compatibility == 'Compatible'
                      ? const Color(0xFF149B63)
                      : compatibility == 'Incompatible'
                          ? const Color(0xFFC83F53)
                          : const Color(0x663B8E89);
                  final description = model['description'] is String &&
                          (model['description'] as String).trim().isNotEmpty
                      ? model['description'] as String
                      : 'Description unavailable';
                  final size = model['size_bytes'] ?? model['size'];
                  final sourceLabel = model['source_kind']?.toString() ??
                      model['library']?.toString() ??
                      (_catalogSource == 'ollama' ? 'Ollama library' : 'Hugging Face');
                  final imageUrl = model['thumbnail_url'] ?? model['image_url'] ?? model['avatar_url'];

                  return Card(
                    key: ValueKey<String>('model-card-$modelId'),
                    color: cardFill,
                    elevation: 0,
                    clipBehavior: Clip.antiAlias,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(36),
                      side: BorderSide(color: borderColor, width: compatibility == 'Unknown' ? 1 : 2),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          ClipRRect(
                            borderRadius: BorderRadius.circular(15),
                            child: SizedBox(
                              height: 130,
                              child: imageUrl is String && imageUrl.startsWith('https://')
                                  ? Image.network(
                                      imageUrl,
                                      fit: BoxFit.cover,
                                      errorBuilder: (_, _, _) => _modelImageFallback(cardImageFallback),
                                    )
                                  : _modelImageFallback(cardImageFallback),
                            ),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            modelId,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              color: Color(0xFF041C1D),
                              fontWeight: FontWeight.w800,
                              fontSize: 14,
                            ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            sourceLabel,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(color: Color(0xFF153E3D), fontSize: 12),
                          ),
                          const SizedBox(height: 3),
                          Expanded(
                            child: Text(
                              description,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(color: Color(0xFF092E2D), fontSize: 12),
                            ),
                          ),
                          Text(
                            'Size: ${size is num ? _humanBytes(size) : 'Unknown'}',
                            style: const TextStyle(fontSize: 12, color: Color(0xFF153E3D)),
                          ),
                          const SizedBox(height: 3),
                          Row(
                            children: [
                              Icon(
                                compatibility == 'Compatible'
                                    ? Icons.check_circle_outline
                                    : compatibility == 'Incompatible'
                                        ? Icons.cancel_outlined
                                        : Icons.help_outline,
                                size: 15,
                                color: borderColor,
                              ),
                              const SizedBox(width: 5),
                              Expanded(
                                child: Text(
                                  compatibility,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: TextStyle(fontSize: 11, color: borderColor, fontWeight: FontWeight.w700),
                                ),
                              ),
                              IconTheme(
                                data: const IconThemeData(color: Color(0xFF003F3B)),
                                child: DefaultTextStyle(
                                  style: const TextStyle(color: Color(0xFF003F3B), fontSize: 12),
                                  child: actionBuilder(model),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  );
                },
              );
            },
          ),
          if (pageCount > 1) ...[
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                IconButton(
                  tooltip: 'Previous page',
                  onPressed: safePage > 0 ? () => onPageChanged(safePage - 1) : null,
                  icon: const Icon(Icons.chevron_left),
                ),
                Text(
                  'Page ${safePage + 1} of $pageCount · ${models.length} models',
                  style: const TextStyle(color: Color(0xFF073D3A), fontWeight: FontWeight.w600),
                ),
                IconButton(
                  tooltip: 'Next page',
                  onPressed: safePage + 1 < pageCount ? () => onPageChanged(safePage + 1) : null,
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
          ],
        ],
      ],
    );
  }

  Widget _modelImageFallback(Color background) => CustomPaint(
        painter: _CyberpunkModelArtworkPainter(baseColor: background),
        child: const SizedBox.expand(),
      );

  List<Map<String, dynamic>> get _downloadedModelCards => [
        ..._managedModels,
        ..._localOllamaModels.map((model) => {
              ...model,
              'source_kind': 'Ollama installed',
            }),
      ];

  Widget _downloadedModelsSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_ollamaPullMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(_ollamaPullMessage!, style: const TextStyle(color: Color(0xFF087A4B), fontWeight: FontWeight.w600)),
          ),
        if (_ollamaPullError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(_ollamaPullError!, style: const TextStyle(color: Color(0xFF9A343D), fontWeight: FontWeight.w600)),
          ),
        _modelCardsGrid(
          models: _downloadedModelCards,
          page: _downloadedModelsPage,
          onPageChanged: (page) => setState(() => _downloadedModelsPage = page),
          emptyMessage: 'No managed GGUF models yet. Use Load model from this computer or choose a verified artifact in Discovery Models.',
          actionBuilder: (model) {
            final path = model['path'];
            if (path is! String) {
              return const Text('Installed in Ollama', style: TextStyle(fontSize: 11, color: MyAgentTokens.textSecondary));
            }
            return TextButton.icon(
              onPressed: _generating ? null : () => setState(() {
                _selectedModelPath = path;
                _generationResponse = null;
                _generationError = null;
              }),
              icon: const Icon(Icons.play_arrow, size: 16),
              label: const Text('Select'),
            );
          },
        ),
      ],
    );
  }

  Widget _onlineModelCatalogSection() {
    final detail = _onlineModelDetail;
    final files = detail?['gguf_files'] is List
        ? (detail!['gguf_files'] as List).whereType<Map>().map((raw) => Map<String, dynamic>.from(raw)).toList()
        : const <Map<String, dynamic>>[];
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      const SizedBox(height: 2),
      TextField(
        controller: _catalogQueryController,
        enabled: !_searchingOnlineModels,
        decoration: const InputDecoration(labelText: 'Model search', hintText: 'small instruct, llama, qwen…'),
        onSubmitted: (_) => _searchOnlineModels(),
      ),
      const SizedBox(height: 8),
      Wrap(spacing: 8, runSpacing: 8, children: [
        OutlinedButton.icon(
          onPressed: _searchingOnlineModels ? null : _searchOnlineModels,
          icon: _searchingOnlineModels
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.search),
          label: Text(_searchingOnlineModels ? 'Searching…' : 'Search catalog'),
        ),
        OutlinedButton.icon(
          onPressed: _loadingRecommendations ? null : _loadModelRecommendations,
          icon: _loadingRecommendations
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.recommend_outlined),
          label: const Text('Recommend for this device'),
        ),
      ]),
      if (_catalogError != null) ...[
        const SizedBox(height: 8),
        Text(_catalogError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_onlineModels.isNotEmpty) ...[
        const Divider(height: 24),
        _modelCardsGrid(
          models: _onlineModels,
          page: 0,
          onPageChanged: (_) {},
          emptyMessage: 'No discovery results. Search the selected library.',
          actionBuilder: (model) {
            final modelId = model['model_id']?.toString() ?? '';
            return Wrap(
              alignment: WrapAlignment.end,
              spacing: 4,
              children: [
                if (_catalogSource == 'hugging_face')
                  TextButton.icon(
                    onPressed: modelId.isEmpty ? null : () => _showOnlineModelDetail(modelId),
                    icon: _loadingOnlineDetailModelId == modelId
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.folder_open_outlined, size: 16),
                    label: Text(_loadingOnlineDetailModelId == modelId ? 'Loading files…' : 'View GGUF files'),
                  )
                else
                  TextButton.icon(
                    onPressed: _pullingOllamaModel || modelId.isEmpty
                        ? null
                        : () => _pullOllamaModel(modelOverride: modelId),
                    icon: _pullingOllamaModel
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.download_outlined, size: 16),
                    label: Text(_pullingOllamaModel ? 'Downloading…' : 'Download'),
                  ),
              ],
            );
          },
        ),
        if (_pullingOllamaModel || _ollamaPullError != null || _ollamaPullMessage != null) ...[
          const SizedBox(height: 12),
          if (_pullingOllamaModel)
            const Row(
              children: [
                SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                SizedBox(width: 10),
                Expanded(child: Text('Downloading through the local Ollama service. Large models may take several minutes.')),
              ],
            ),
          if (_ollamaPullMessage != null)
            Text(_ollamaPullMessage!, style: const TextStyle(color: Color(0xFF087A4B), fontWeight: FontWeight.w600)),
          if (_ollamaPullError != null)
            Text(_ollamaPullError!, style: const TextStyle(color: Color(0xFF9A343D), fontWeight: FontWeight.w600)),
        ],
        if (_onlineModels.isNotEmpty || _discoveryModelsPage > 0) ...[
          const SizedBox(height: 16),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              OutlinedButton.icon(
                onPressed: _searchingOnlineModels || _discoveryModelsPage == 0
                    ? null
                    : () => _searchOnlineModels(page: _discoveryModelsPage - 1),
                icon: const Icon(Icons.chevron_left),
                label: const Text('Previous'),
              ),
              const SizedBox(width: 16),
              Text('Page ' + (_discoveryModelsPage + 1).toString(), style: const TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(width: 16),
              OutlinedButton.icon(
                onPressed: _searchingOnlineModels || !_discoveryHasNextPage
                    ? null
                    : () => _searchOnlineModels(page: _discoveryModelsPage + 1),
                icon: const Icon(Icons.chevron_right),
                label: const Text('Next 8 models'),
              ),
            ],
          ),
        ],
      ],
      if (_loadingOnlineDetailModelId != null) const LinearProgressIndicator(),
      if (detail != null) ...[
        const Divider(height: 24),
        Text('${detail['model_id']} details', style: const TextStyle(fontWeight: FontWeight.w700)),
        _statusRow('Pinned revision', detail['revision'].toString()),
        _statusRow('License', detail['license_id']?.toString() ?? 'Not provided'),
        _statusRow('Task', detail['pipeline_tag']?.toString() ?? 'Not specified'),
        _statusRow('Downloads', detail['downloads']?.toString() ?? 'Unknown'),
        _statusRow('Source', detail['source_url']?.toString() ?? 'Unavailable'),
        _statusRow('Provenance', detail['provenance_url']?.toString() ?? 'Unavailable'),
        if (detail['description'] is String)
          Padding(padding: const EdgeInsets.symmetric(vertical: 8), child: Text(detail['description'] as String)),
        if (files.isEmpty) const Text('No GGUF files were listed for this revision.'),
        Builder(builder: (context) {
          final repo = detail['model_id']?.toString() ?? '';
          final task = _packageTasksByModel[repo];
          final active = task != null && const {'queued', 'running', 'cancelling'}.contains(task['status']);
          final progress = task?['progress_percent'] is num ? (task!['progress_percent'] as num).toDouble() : null;
          final received = task?['bytes_received'] is int ? task!['bytes_received'] as int : 0;
          final total = task?['total_bytes'] is int ? task!['total_bytes'] as int : null;
          return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            Text('${files.where((f) => f['downloadable'] == true).length} GGUF files · one click downloads the complete pinned set',
              style: const TextStyle(fontWeight: FontWeight.w600)),
            ...files.map((file) => ListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(file['filename'].toString()),
              subtitle: Text('Size: ${_humanBytes(file['size_bytes'])} · SHA-256: ${file['sha256']?.toString() ?? 'not provided'}'),
              trailing: const Icon(Icons.verified_user_outlined, size: 18),
            )),
            Align(alignment: Alignment.centerLeft, child: active
              ? Row(mainAxisSize: MainAxisSize.min, children: [
                  SizedBox(width: 52, height: 52, child: Stack(alignment: Alignment.center, children: [
                    CircularProgressIndicator(value: progress == null ? null : (progress / 100).clamp(0.0, 1.0), strokeWidth: 3),
                    IconButton(tooltip: 'Stop download', onPressed: _packageStoppingModels.contains(repo) ? null : () => _stopHuggingFaceModelPackage(repo),
                      icon: const Icon(Icons.stop_circle_outlined, size: 22), padding: EdgeInsets.zero),
                  ])),
                  const SizedBox(width: 10),
                  Text(progress == null ? 'Downloading · ${_humanBytes(received)}' : 'Downloading ${progress.toStringAsFixed(0)}% · ${_humanBytes(received)} / ${_humanBytes(total)}'),
                ])
              : FilledButton.icon(
                  onPressed: repo.isEmpty || _packageStartingModels.contains(repo) || _managedStorage?['model_root_ready'] != true || files.isEmpty
                    ? null : () => _startHuggingFaceModelPackage(detail),
                  icon: _packageStartingModels.contains(repo) ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.download_outlined),
                  label: Text(task?['status'] == 'completed' ? 'Downloaded' : 'Download all / Resume'),
                )),
          ]);
        }),
        const Text(
          'Resource estimates are advisory. Actual memory use depends on quantization, context length and runtime overhead.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        ),
      ],
      if (_recommendedModels.isNotEmpty) ...[
        const Divider(height: 24),
        const Text('Device-aware recommendations (advisory)', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        _modelCardsGrid(
          models: _recommendedModels.map((model) {
            final artifact = model['recommended_artifact'] is Map
                ? Map<String, dynamic>.from(model['recommended_artifact'] as Map)
                : const <String, dynamic>{};
            return <String, dynamic>{
              ...model,
              'size_bytes': artifact['size_bytes'],
              'description': model['description'] is String
                  ? model['description']
                  : 'Recommendation is advisory; resource estimates are not a guarantee of successful execution.',
              // Recommendation is advisory and is not a complete runtime
              // compatibility verdict. Preserve unknown unless the backend
              // explicitly supplies a compatibility result.
              'compatibility_status': model['compatibility_status'] ?? 'unknown',
              if (model['compatibility'] is Map)
                'compatibility': model['compatibility'],
            };
          }).toList(growable: false),
          page: _recommendationsPage,
          onPageChanged: (page) => setState(() => _recommendationsPage = page),
          emptyMessage: 'No recommendations available.',
          actionBuilder: (model) => IconButton(
            tooltip: 'View details',
            onPressed: () => _showOnlineModelDetail(model['model_id'].toString()),
            icon: const Icon(Icons.info_outline),
          ),
        ),
      ],
    ]);
  }
  Widget _huggingFaceDownloadSection() {
    final review = _reviewedArtifact;
    final reviewComplete = review?['review_metadata_complete'] == true;
    final modelStorageReady = _managedStorage?['model_root_ready'] == true;
    return _section('Download a model artifact', [
      const Text(
        'Downloads one selected file from a pinned Hugging Face commit. After digest verification, add the downloaded GGUF through Settings → Providers → Add Local AI Providers, then select it in the main chat composer. A configured compatible llama.cpp executable is still required.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      if (!modelStorageReady) ...[
        const SizedBox(height: 8),
        const Text(
          'Set up app-managed storage above before downloading. Model downloads stay disabled until the private model directory is ready.',
          style: TextStyle(color: MyAgentTokens.warning),
        ),
      ],
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('hf-model-repo-id'),
        controller: _repoController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Repository ID', hintText: 'organization/model'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-revision'),
        controller: _revisionController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Immutable commit SHA', hintText: '40-character commit SHA'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-filename'),
        controller: _filenameController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Exact artifact filename', hintText: 'model.gguf'),
        autocorrect: false,
      ),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: OutlinedButton.icon(
          key: const ValueKey<String>('hf-model-review-button'),
          onPressed: _reviewingArtifact || _downloadingArtifact ? null : _reviewArtifact,
          icon: _reviewingArtifact
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.fact_check_outlined),
          label: Text(_reviewingArtifact ? 'Reviewing source…' : 'Review source metadata'),
        ),
      ),
      if (review != null) ...[
        const Divider(height: 24),
        _statusRow('Pinned repository', '${review['model_id']}'),
        _statusRow('Commit SHA', '${review['revision']}'),
        _statusRow('Filename', '${review['artifact_filename']}'),
        _statusRow('Expected SHA-256', '${review['expected_sha256'] ?? 'Unavailable'}'),
        _statusRow('License', '${review['license_id'] ?? 'Not provided'}'),
        _statusRow('Source', '${review['source_url'] ?? 'Unavailable'}'),
        _statusRow('Provenance', '${review['provenance_url'] ?? 'Unavailable'}'),
        if (reviewComplete)
          CheckboxListTile(
            key: const ValueKey<String>('hf-model-download-consent'),
            contentPadding: EdgeInsets.zero,
            value: _downloadConsent,
            onChanged: _downloadingArtifact ? null : (value) => setState(() => _downloadConsent = value == true),
            title: const Text('I reviewed this exact artifact and explicitly consent to downloading it.'),
            subtitle: const Text('The backend rechecks the pinned source metadata and digest before saving.'),
            controlAffinity: ListTileControlAffinity.leading,
          )
        else
          const Text(
            'Source review is incomplete. Download is disabled because a verified SHA-256 or required metadata is missing.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        if (_downloadingArtifact)
          Row(
            children: [
              SizedBox(
                width: 48,
                height: 48,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    CircularProgressIndicator(
                      value: _artifactDownloadProgressPercent == null
                          ? null
                          : _artifactDownloadProgressPercent! / 100,
                      strokeWidth: 3,
                    ),
                    IconButton(
                      tooltip: _cancellingArtifactDownload ? 'Cancelling download' : 'Stop download',
                      onPressed: _cancellingArtifactDownload ? null : _cancelReviewedArtifactDownload,
                      icon: const Icon(Icons.stop_circle_outlined, size: 22),
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints.tightFor(width: 32, height: 32),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  _artifactDownloadProgressPercent == null
                      ? 'Downloading… ${_humanBytes(_artifactDownloadBytesReceived)} received'
                      : 'Downloading… ${_artifactDownloadProgressPercent}% '
                          '(${_humanBytes(_artifactDownloadBytesReceived)} / ${_humanBytes(_artifactDownloadTotalBytes)})',
                ),
              ),
            ],
          )
        else
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton.icon(
              key: const ValueKey<String>('hf-model-download-button'),
              onPressed: modelStorageReady && reviewComplete && _downloadConsent
                  ? _downloadReviewedArtifact
                  : null,
              icon: const Icon(Icons.download_outlined),
              label: const Text('Download reviewed artifact'),
            ),
          ),
      ],
      if (_artifactMessage != null) ...[
        const SizedBox(height: 8),
        Text(_artifactMessage!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
      ],
      if (_artifactError != null) ...[
        const SizedBox(height: 8),
        Text(_artifactError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
    ]);
  }

  Future<void> _refreshLocalOllamaModels() async {
    if (_checkingLocalOllama) return;
    setState(() {
      _checkingLocalOllama = true;
      _localOllamaError = null;
    });
    try {
      final models = await NativeInferenceService.listLocalOllamaModels();
      if (!mounted) return;
      setState(() => _localOllamaModels = models);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _localOllamaModels = const [];
        _localOllamaError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _checkingLocalOllama = false);
    }
  }

  Future<void> _refreshManagedModels({String? preferredPath}) async {
    if (_loadingModels) return;
    setState(() => _loadingModels = true);
    try {
      final models = await NativeInferenceService.listManagedGgufModels();
      if (!mounted) return;
      final availablePaths = models
          .map((model) => model['path'])
          .whereType<String>()
          .toSet();
      setState(() {
        _managedModels = models;
        if (preferredPath != null && availablePaths.contains(preferredPath)) {
          _selectedModelPath = preferredPath;
        } else if (_selectedModelPath == null || !availablePaths.contains(_selectedModelPath)) {
          _selectedModelPath = models.isEmpty ? null : models.first['path'] as String?;
        }
        _generationError = null;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _generationError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingModels = false);
    }
  }

  Future<void> _runLocalPrompt() async {
    final modelPath = _selectedModelPath;
    final prompt = _promptController.text.trim();
    if (_generating || modelPath == null || prompt.isEmpty) return;
    setState(() {
      _generating = true;
      _generationError = null;
      _generationResponse = null;
    });
    try {
      final processorCount = Platform.numberOfProcessors.clamp(1, 64);
      final threads = ((processorCount * _hardwareBudgetPercent) / 100).round().clamp(1, 64);
      final system = status?['system'] is Map ? status!['system'] as Map : const {};
      final gpuLayers = _hardwareTarget == 'cpu' ? 0 : _hardwareTarget == 'gpu' ? _gpuLayers : (system['metal_supported'] == true ? 999 : 0);
      final contextSize = _responseProfile == 'fast' ? 2048 : _contextSize;
      final maxTokens = _responseProfile == 'fast' ? 256 : _responseProfile == 'reasoning' ? 1024 : 512;
      final result = await NativeInferenceService.generateWithLocalGGUF(
        modelPath: modelPath,
        prompt: prompt,
        maxTokens: maxTokens,
        threads: threads,
        gpuLayers: gpuLayers,
        contextSize: contextSize,
      );
      if (!mounted) return;
      setState(() => _generationResponse = result['response'] as String);
      // The backend records generation verification only after a non-empty
      // response. Refresh its lifecycle state so the readiness label updates.
      await _refresh();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _generationError = exception.toString());
    } finally {
      if (mounted) setState(() => _generating = false);
    }
  }

  Widget _localPromptSection({required bool runtimeVerified}) {
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      const Text(
        'Choose a GGUF model in app-managed storage and send a prompt without leaving this screen. This uses the already-configured local runtime; it does not download or install runtime dependencies.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 10),
      if (_loadingModels)
        const LinearProgressIndicator()
      else if (_managedModels.isEmpty)
        const Text(
          'No downloaded GGUF models found. Complete a verified model download above or select a local GGUF file through the existing provider flow.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        )
      else
        DropdownButtonFormField<String>(
          key: const ValueKey<String>('native-inference-local-model-selector'),
          initialValue: _selectedModelPath,
          isExpanded: true,
          decoration: const InputDecoration(labelText: 'Downloaded GGUF model'),
          items: _managedModels.map((model) {
            final path = model['path'] as String;
            final name = model['model_id'] as String;
            return DropdownMenuItem<String>(
              value: path,
              child: Text('$name · ${_humanBytes(model['size_bytes'])}', overflow: TextOverflow.ellipsis),
            );
          }).toList(growable: false),
          onChanged: _generating ? null : (value) => setState(() {
            _selectedModelPath = value;
            _generationResponse = null;
            _generationError = null;
          }),
        ),
      const SizedBox(height: 10),
      TextField(
        key: const ValueKey<String>('native-inference-local-prompt'),
        controller: _promptController,
        minLines: 3,
        maxLines: 8,
        enabled: !_generating,
        onChanged: (_) => setState(() {}),
        decoration: const InputDecoration(
          labelText: 'Prompt',
          hintText: 'Ask the selected local model something…',
          border: OutlineInputBorder(),
        ),
      ),
      const SizedBox(height: 10),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-run-local-prompt'),
          onPressed: !_generating && runtimeVerified && _selectedModelPath != null &&
                  _promptController.text.trim().isNotEmpty
              ? _runLocalPrompt
              : null,
          icon: _generating
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.chat_bubble_outline),
          label: Text(_generating ? 'Generating…' : 'Send prompt'),
        ),
      ),
      if (!runtimeVerified)
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text(
            'A compatible local inference runtime is not currently available. Runtime acquisition remains disabled until trust and installer safety gates pass.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        ),
      if (_generationError != null) ...[
        const SizedBox(height: 8),
        Text(_generationError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_generationResponse != null) ...[
        const Divider(height: 24),
        const Text('Model response', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        SelectableText(_generationResponse!),
      ],
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton.icon(
          onPressed: _loadingModels || _generating ? null : _refreshManagedModels,
          icon: const Icon(Icons.refresh),
          label: const Text('Refresh downloaded models'),
        ),
      ),
    ]);
  }

  Widget _hardwareTuningSection({required Map<String, dynamic> system}) {
    final metalSupported = system['metal_supported'] == true;
    final processorCount = Platform.numberOfProcessors.clamp(1, 64);
    final threads = ((processorCount * _hardwareBudgetPercent) / 100).round().clamp(1, 64);
    final gpuLayers = _hardwareTarget == 'cpu' ? 0 : _hardwareTarget == 'gpu' ? _gpuLayers : (metalSupported ? 999 : 0);
    final contextSize = _responseProfile == 'fast' ? 2048 : _contextSize;
    final maxTokens = _responseProfile == 'fast' ? 256 : _responseProfile == 'reasoning' ? 1024 : 512;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      _section('Hardware target', [
        _statusRow('Processor', (system['processor'] ?? 'Unknown').toString()),
        _statusRow('Accelerator', (system['accelerator'] ?? 'Not detected').toString()),
        _statusRow('Metal support', metalSupported ? 'Detected by backend' : 'Not reported by backend', color: metalSupported ? const Color(0xFF087A4B) : const Color(0xFF8B6411)),
        const SizedBox(height: 10),
        DropdownButtonFormField<String>(
          value: _hardwareTarget,
          decoration: const InputDecoration(labelText: 'Inference hardware', border: OutlineInputBorder()),
          items: const [
            DropdownMenuItem(value: 'auto', child: Text('Automatic (recommended)')),
            DropdownMenuItem(value: 'cpu', child: Text('CPU only')),
            DropdownMenuItem(value: 'gpu', child: Text('GPU / Metal offload layers')),
          ],
          onChanged: _generating ? null : (value) => setState(() => _hardwareTarget = value ?? 'auto'),
        ),
        if (_hardwareTarget == 'gpu' && !metalSupported)
          const Padding(padding: EdgeInsets.only(top: 8), child: Text('The backend has not reported Metal support. GPU offload is not confirmed on this device.', style: TextStyle(color: Color(0xFF8B6411)))),
        if (_hardwareTarget == 'gpu') ...[
          const SizedBox(height: 10),
          Text('GPU offload layers: ' + _gpuLayers.toString()),
          Slider(value: _gpuLayers.toDouble(), min: 1, max: 999, divisions: 998, label: _gpuLayers.toString(), onChanged: _generating ? null : (value) => setState(() => _gpuLayers = value.round())),
        ],
        const Text('Engine installation is intentionally unavailable in this build. This panel configures the existing bundled llama.cpp runtime; it does not install drivers or third-party engines.', style: TextStyle(color: Color(0xFF174A47), fontSize: 13)),
      ]),
      _section('Resource budget', [
        Text('CPU thread budget: ' + _hardwareBudgetPercent.toString() + '% · ' + threads.toString() + ' of ' + processorCount.toString() + ' logical processors'),
        Slider(value: _hardwareBudgetPercent.toDouble(), min: 10, max: 100, divisions: 18, label: _hardwareBudgetPercent.toString() + '%', onChanged: _generating ? null : (value) => setState(() => _hardwareBudgetPercent = value.round())),
        const Text('Approximate thread allocation, not an operating-system CPU quota. GPU memory and total system load can still limit performance.', style: TextStyle(color: Color(0xFF174A47), fontSize: 13)),
        const SizedBox(height: 10),
        Text('Context window: ' + _contextSize.toString() + ' tokens'),
        Slider(value: _contextSize.toDouble(), min: 512, max: 16384, divisions: 31, label: _contextSize.toString(), onChanged: _generating ? null : (value) => setState(() => _contextSize = value.round())),
      ]),
      _section('Response behavior', [
        DropdownButtonFormField<String>(
          value: _responseProfile,
          decoration: const InputDecoration(labelText: 'Optimization profile', border: OutlineInputBorder()),
          items: const [
            DropdownMenuItem(value: 'fast', child: Text('Fast response · lower token budget')),
            DropdownMenuItem(value: 'balanced', child: Text('Balanced · default')),
            DropdownMenuItem(value: 'reasoning', child: Text('Complex reasoning · larger token budget')),
          ],
          onChanged: _generating ? null : (value) => setState(() => _responseProfile = value ?? 'balanced'),
        ),
        const SizedBox(height: 8),
        _statusRow('Max generated tokens', maxTokens.toString()),
        _statusRow('Applied threads', threads.toString()),
        _statusRow('Applied GPU layers', gpuLayers.toString()),
        _statusRow('Applied context size', contextSize.toString()),
        const SizedBox(height: 8),
        const Text('These settings are sent to llama.cpp for the next GGUF generation request. Ollama models use a separate runtime and are not controlled by these GGUF-specific parameters.', style: TextStyle(color: Color(0xFF174A47), fontSize: 13)),
      ]),
    ]);
  }

  String _humanBytes(dynamic raw) {
    if (raw is! num || raw < 0) return 'Unknown';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    var value = raw.toDouble();
    var unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit++;
    }
    return '${value.toStringAsFixed(unit == 0 ? 0 : 1)} ${units[unit]}';
  }

  Widget _statusRow(String label, String value, {Color? color}) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 7),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              flex: 2,
              child: Text(
                label,
                style: const TextStyle(color: Color(0xFF174A47), fontWeight: FontWeight.w600),
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              flex: 3,
              child: SelectableText(
                value,
                style: TextStyle(color: color == null ? const Color(0xFF031C1D) : color, fontWeight: FontWeight.w500),
              ),
            ),
          ],
        ),
      );

  Widget _statusGrid(List<Widget> rows) => LayoutBuilder(
        builder: (context, constraints) {
          final columns = constraints.maxWidth >= 760 ? 2 : 1;
          return GridView.count(
            crossAxisCount: columns,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisSpacing: 34,
            mainAxisSpacing: 2,
            childAspectRatio: columns == 2 ? 10.5 : 5.8,
            children: rows,
          );
        },
      );

  Widget _section(String title, List<Widget> children) => Padding(
        padding: const EdgeInsets.only(bottom: 28),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.only(left: 2, bottom: 16),
              child: Text(
                title,
                style: const TextStyle(
                  color: Color(0xFF031C1D),
                  fontSize: 22,
                  fontWeight: FontWeight.w800,
                  letterSpacing: -0.35,
                ),
              ),
            ),
            ...children,
          ],
        ),
      );

  Widget _systemAndEnginesSection({required Map<String, dynamic> runtime, required Map<String, dynamic> system, required bool runtimeVerified, required bool runtimeReady, required bool acquisitionEnabled}) {
    return     _section('System & Inference Engines', [
      if (error != null) ...[
        Text(error!, style: const TextStyle(color: MyAgentTokens.danger)),
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton.icon(
            onPressed: loading ? null : _refresh,
            icon: const Icon(Icons.refresh),
            label: const Text('Retry'),
          ),
        ),
        const Divider(height: 28),
      ],
      const Text('Runtime status', style: TextStyle(fontWeight: FontWeight.w700)),
      const SizedBox(height: 8),
      _statusGrid([
        _statusRow(
          'Runtime',
          runtimeReady
              ? 'Ready for generation'
              : runtimeVerified
                  ? 'Verified; generation not yet proven'
                  : 'Not bundled/verified',
          color: runtimeReady || runtimeVerified
              ? const Color(0xFF078A50)
              : const Color(0xFF9B5C00),
        ),
      _statusRow('Runtime reason', '${runtime['reason_code'] ?? 'UNKNOWN'}'),
      if (runtime['reason'] is String)
        _statusRow('Details', runtime['reason'] as String),
      _statusRow(
        'GGUF runtime',
        runtimeReady
            ? 'Real generation smoke test passed'
            : runtimeVerified
                ? 'Integrity verified; real generation pending'
                : 'Bundled engine verification pending',
        color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning,
      ),
      _statusRow(
        'Engine downloads',
        acquisitionEnabled ? 'Enabled' : 'Disabled by design',
        color: acquisitionEnabled ? MyAgentTokens.success : MyAgentTokens.warning,
      ),
      _statusRow(
        'Ollama service',
        _checkingLocalOllama
            ? 'Checking local service…'
            : _localOllamaError != null
                ? 'Not reachable'
                : 'Available (${_localOllamaModels.length} model(s))',
        color: !_checkingLocalOllama && _localOllamaError == null
            ? MyAgentTokens.success
            : MyAgentTokens.warning,
      ),
      if (_localOllamaModels.isNotEmpty)
        _statusRow(
          'Installed Ollama models',
          _localOllamaModels.map((model) => model['model_id']).join(', '),
        ),
      ]),
      const Divider(height: 28),
      const Text('Device specifications', style: TextStyle(fontWeight: FontWeight.w700)),
      const SizedBox(height: 8),
      _statusGrid([
        _statusRow('Operating system', '${system['os_name'] ?? 'Unknown'}'),
        _statusRow('Available storage on app volume', _humanBytes(system['available_storage_bytes'])),
        _statusRow('Architecture', '${system['architecture'] ?? 'Unknown'}'),
        _statusRow('Processor / Accelerator', '${system['processor'] ?? system['accelerator'] ?? 'Unknown'}'),
        _statusRow('Installed RAM', _humanBytes(system['total_ram_bytes'])),
        _statusRow('Bundled engine', runtimeVerified
            ? 'GGUF / llama.cpp'
            : _checkingLocalOllama
                ? 'Checking local Ollama…'
                : _localOllamaError == null
                    ? 'Ollama reachable'
                    : 'No verified bundled runtime; Ollama not reachable',
            color: runtimeVerified || (!_checkingLocalOllama && _localOllamaError == null)
                ? const Color(0xFF078A50)
                : const Color(0xFF9B5C00)),
        _statusRow('Available RAM', _humanBytes(system['available_ram_bytes'])),
        _statusRow('Accelerator', '${system['accelerator'] ?? 'Not detected'}'),
        _statusRow('Reported accelerator memory (total)', _humanBytes(system['accelerator_memory_bytes'])),
        _statusRow('Available accelerator memory', _humanBytes(system['available_device_memory_bytes'])),
      ]),
      const SizedBox(height: 14),
      const BundledInferenceEnginesSection(),
    ]);
  }

  int _selectedNavigationIndex = 2;
  int _hardwareBudgetPercent = 70;
  int _gpuLayers = 32;
  int _contextSize = 4096;
  String _hardwareTarget = 'auto';
  String _responseProfile = 'balanced';

  Widget _navigationRail() {
    const labels = <String>[
      'System & Inference Engines',
      'Model Storage',
      'Discovery Models',
      'Downloaded Models',
      'Hardware & Model Tuning',
    ];
    return Container(
      width: 92,
      padding: const EdgeInsets.only(top: 42),
      child: Column(
        children: [
          for (var index = 0; index < labels.length; index++) ...[
            Tooltip(
              message: labels[index],
              child: Semantics(
                button: true,
                selected: _selectedNavigationIndex == index,
                label: labels[index],
                child: InkWell(
                  customBorder: const CircleBorder(),
                  onTap: () => setState(() => _selectedNavigationIndex = index),
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 160),
                    width: 58,
                    height: 58,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: _selectedNavigationIndex == index
                          ? const Color(0xFF00C4D0)
                          : const Color(0xFFD9DEDE),
                      border: _selectedNavigationIndex == index
                          ? Border.all(color: const Color(0x5500E6E2), width: 2)
                          : null,
                    ),
                  ),
                ),
              ),
            ),
            if (index != labels.length - 1) const SizedBox(height: 34),
          ],
        ],
      ),
    );
  }

  Widget _pageHeading(String title, {Widget? trailing}) => Padding(
        padding: const EdgeInsets.only(bottom: 30),
        child: Row(
          children: [
            Expanded(
              child: Text(title, style: const TextStyle(
                color: Color(0xFF031C1D), fontSize: 27,
                fontWeight: FontWeight.w800, letterSpacing: -0.5,
              )),
            ),
            if (trailing != null) trailing,
          ],
        ),
      );

  Widget _pageContent({required Map<String, dynamic> runtime, required Map<String, dynamic> system, required bool runtimeVerified, required bool runtimeReady, required bool acquisitionEnabled}) {
    switch (_selectedNavigationIndex) {
      case 0:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const SizedBox(height: 0),
          _systemAndEnginesSection(runtime: runtime, system: system, runtimeVerified: runtimeVerified, runtimeReady: runtimeReady, acquisitionEnabled: acquisitionEnabled),
        ]);
      case 1:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Model Storage'),
          _managedStorageSection(),
        ]);
      case 2:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Discovery models', trailing: _providerPills()),
          _onlineModelCatalogSection(),
          if (_catalogSource == 'hugging_face' && _repoController.text.trim().isNotEmpty)
            _huggingFaceDownloadSection(),
        ]);
      case 3:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Downloaded models'),
          _downloadedModelsSection(),
          _section('Try a local model', [_localPromptSection(runtimeVerified: runtimeVerified)]),
        ]);
      default:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Hardware & Model Tuning'),
          _hardwareTuningSection(system: system),
        ]);
    }
  }

  Widget _providerPills() => SegmentedButton<String>(
        showSelectedIcon: false,
        style: SegmentedButton.styleFrom(
          backgroundColor: const Color(0xFF007A6E),
          foregroundColor: Colors.white,
          selectedForegroundColor: Colors.white,
          selectedBackgroundColor: const Color(0xFF005F56),
          side: BorderSide.none,
          textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
          padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 17),
        ),
        segments: const [
          ButtonSegment(value: 'hugging_face', label: Text('Hugging Face')),
          ButtonSegment(value: 'ollama', label: Text('Ollama Library')),
        ],
        selected: {_catalogSource},
        onSelectionChanged: _searchingOnlineModels ? null : (selection) {
          setState(() {
            _catalogSource = selection.first;
            _onlineModels = const [];
            _discoveryModelsPage = 0;
            _discoveryHasNextPage = false;
            _recommendationsPage = 0;
            _onlineModelDetail = null;
          });
          if (_catalogQueryController.text.trim().length >= 2) _searchOnlineModels();
        },
      );

  @override
  Widget build(BuildContext context) {
    final runtime = status?['runtime'] is Map
        ? Map<String, dynamic>.from(status!['runtime'] as Map)
        : const <String, dynamic>{};
    final system = status?['system'] is Map
        ? Map<String, dynamic>.from(status!['system'] as Map)
        : const <String, dynamic>{};
    final runtimeVerified = runtime['supported'] == true;
    final runtimeReady = runtime['ready_for_generation'] == true;
    final acquisitionEnabled = status?['runtime_acquisition_enabled'] == true;

    return Theme(
      data: Theme.of(context).copyWith(
        brightness: Brightness.light,
        scaffoldBackgroundColor: Colors.transparent,
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF00BEB7), brightness: Brightness.light),
        textTheme: Theme.of(context).textTheme.apply(bodyColor: const Color(0xFF031C1D), displayColor: const Color(0xFF031C1D)),
      ),
      child: MyAgentBackdrop(
        child: Scaffold(
          backgroundColor: Colors.transparent,
          body: SafeArea(
            child: loading && status == null
                ? const Center(child: CircularProgressIndicator())
                : Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _navigationRail(),
                      Expanded(
                        child: LayoutBuilder(builder: (context, constraints) {
                          return SingleChildScrollView(
                            padding: EdgeInsets.fromLTRB(
                              constraints.maxWidth > 1150 ? 48 : 28,
                              18,
                              constraints.maxWidth > 1150 ? 50 : 28,
                              40,
                            ),
                            child: Center(
                              child: ConstrainedBox(
                                constraints: const BoxConstraints(maxWidth: 1450),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.stretch,
                                  children: [
                                    Align(
                                      alignment: Alignment.centerLeft,
                                      child: TextButton.icon(
                                        key: const ValueKey<String>('local-ai-setup-back-button'),
                                        onPressed: () => Navigator.of(context).maybePop(),
                                        icon: const Icon(Icons.arrow_back_rounded),
                                        label: const Text('Back to MyAgent'),
                                        style: TextButton.styleFrom(
                                          foregroundColor: MyAgentTokens.textPrimary,
                                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                                        ),
                                      ),
                                    ),
                                    const SizedBox(height: 8),
                                    _pageContent(
                                      runtime: runtime,
                                      system: system,
                                      runtimeVerified: runtimeVerified,
                                      runtimeReady: runtimeReady,
                                      acquisitionEnabled: acquisitionEnabled,
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          );
                        }),
                      ),
                    ],
                  ),
          ),
        ),
      ),
    );
  }
}


  Future<void> _startHuggingFaceModelPackage(Map<String, dynamic> detail) async {
    final repo = detail['model_id'];
    final revision = detail['revision'];
    final rawFiles = detail['gguf_files'];
    if (repo is! String ||
        revision is! String ||
        rawFiles is! List ||
        !RegExp(r'^[0-9a-f]{40}').hasMatch(revision)) {
      setState(() => _catalogError = 'Pinned revision or package file list is invalid.'); return;
    }
    final files = <Map<String, dynamic>>[];
    for (final raw in rawFiles) {
      if (raw is! Map) continue;
      final file = Map<String, dynamic>.from(raw);
      if (file['downloadable'] == true && file['filename'] is String && file['sha256'] is String &&
          file['size_bytes'] is int && (file['size_bytes'] as int) > 0) {
        files.add({'filename': file['filename'], 'expected_sha256': file['sha256'], 'size_bytes': file['size_bytes']});
      }
    }
    final downloadableCount = rawFiles.where((v) => v is Map && v['downloadable'] == true).length;
    if (files.isEmpty || files.length != downloadableCount) {
      setState(() => _catalogError = 'All downloadable GGUF files must include a verified SHA-256 and known size.'); return;
    }
    if (_packageStartingModels.contains(repo)) return;
    setState(() { _packageStartingModels.add(repo); _catalogError = null; });
    try {
      final task = await NativeInferenceService.startHuggingFaceModelPackageTask(repoId: repo, revision: revision, files: files);
      if (!mounted) return;
      setState(() => _packageTasksByModel[repo] = task);
      await _pollHuggingFaceModelPackage(repo, task);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally { if (mounted) setState(() => _packageStartingModels.remove(repo)); }
  }

  Future<void> _pollHuggingFaceModelPackage(String repo, Map<String, dynamic> initial) async {
    var task = initial;
    while (mounted && const {'queued', 'running', 'cancelling'}.contains(task['status'])) {
      setState(() => _packageTasksByModel[repo] = task);
      await Future<void>.delayed(const Duration(milliseconds: 750));
      if (!mounted) return;
      try {
        final taskId = task['task_id'];
        if (taskId is! String || taskId.isEmpty) {
          throw const FormatException('Package task response omitted its task id.');
        }
        task = await NativeInferenceService.getHuggingFaceModelPackageTask(taskId: taskId);
      } catch (exception) {
        if (mounted) {
          setState(() => _catalogError = 'Could not refresh package download status. Last known progress is retained: $exception');
        }
        return;
      }
    }
    if (!mounted) return;
    setState(() => _packageTasksByModel[repo] = task);
    if (task['status'] == 'completed') {
      await _refreshManagedModels();
      if (mounted) setState(() => _catalogError = 'Package downloaded and SHA-256 verified. Preparation and Ready registration are separate lifecycle steps.');
    } else if (task['status'] == 'cancelled') {
      setState(() => _catalogError = 'Download stopped. Partial data was retained; use Download / Resume to continue.');
    } else if (task['status'] == 'failed') {
      setState(() => _catalogError = 'Package download failed: ${task['error_code'] ?? 'unknown error'}. Download / Resume retries the package.');
    }
  }

  Future<void> _stopHuggingFaceModelPackage(String repo) async {
    final task = _packageTasksByModel[repo]; final id = task?['task_id'];
    if (id is! String || _packageStoppingModels.contains(repo)) return;
    setState(() => _packageStoppingModels.add(repo));
    try {
      final stopped = await NativeInferenceService.cancelHuggingFaceModelPackageTask(taskId: id);
      if (mounted) setState(() => _packageTasksByModel[repo] = stopped);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally { if (mounted) setState(() => _packageStoppingModels.remove(repo)); }
  }

  void _selectCatalogArtifact(Map<String, dynamic> detail, Map<String, dynamic> file) {
    final repo = detail['model_id'];
    final revision = detail['revision'];
    final filename = file['filename'];
    if (repo is! String || revision is! String || filename is! String) return;
    setState(() {
      _repoController.text = repo;
      _revisionController.text = revision;
      _filenameController.text = filename;
      _reviewedArtifact = null;
      _downloadConsent = false;
      _artifactMessage = 'Selected catalog artifact. Review its pinned metadata and digest before downloading.';
      _artifactError = null;
    });
  }

  Future<void> _loadModelRecommendations() async {
    if (_loadingRecommendations) return;
    final query = _catalogQueryController.text.trim().length >= 2
        ? _catalogQueryController.text.trim()
        : 'instruct';
    setState(() { _loadingRecommendations = true; _catalogError = null; });
    try {
      final results = await NativeInferenceService.getModelRecommendations(query: query);
      if (mounted) setState(() { _recommendedModels = results; _recommendationsPage = 0; });
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingRecommendations = false);
    }
  }

  String _modelCompatibility(Map<String, dynamic> model) {
    final raw = model['compatibility_status'] ?? model['compatibility'];
    if (raw is String) {
      final normalized = raw.toLowerCase();
      if (const {'compatible', 'supported', 'fits'}.contains(normalized)) return 'Compatible';
      if (const {'incompatible', 'unsupported', 'does_not_fit'}.contains(normalized)) return 'Incompatible';
    }
    if (raw is Map) {
      final status = raw['status'];
      if (status is String) {
        final normalized = status.toLowerCase();
        if (const {'compatible', 'supported', 'fits'}.contains(normalized)) return 'Compatible';
        if (const {'incompatible', 'unsupported', 'does_not_fit'}.contains(normalized)) return 'Incompatible';
      }
      final reason = raw['reason'];
      if (reason is String && reason.trim().isNotEmpty) return 'Unknown · $reason';
    }
    return 'Unknown · compatibility metadata unavailable';
  }

  Widget _modelCardsGrid({
    required List<Map<String, dynamic>> models,
    required int page,
    required ValueChanged<int> onPageChanged,
    required Widget Function(Map<String, dynamic>) actionBuilder,
    required String emptyMessage,
  }) {
    const pageSize = 20;
    const cardFill = Color(0xB84DE0CE);
    const cardImageFallback = Color(0xFF087F78);
    final pageCount = models.isEmpty ? 0 : (models.length / pageSize).ceil();
    final safePage = pageCount == 0 ? 0 : page.clamp(0, pageCount - 1).toInt();
    final visibleModels = models.skip(safePage * pageSize).take(pageSize).toList(growable: false);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (models.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 24),
            child: Text(emptyMessage, style: const TextStyle(color: Color(0xFF173B3A))),
          )
        else ...[
          LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth;
              final columns = width >= 1100 ? 4 : width >= 790 ? 3 : width >= 500 ? 2 : 1;
              return GridView.builder(
                key: ValueKey<String>('model-grid-page-$safePage-${models.length}'),
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: visibleModels.length,
                gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: columns,
                  crossAxisSpacing: 20,
                  mainAxisSpacing: 20,
                  mainAxisExtent: 342,
                ),
                itemBuilder: (context, index) {
                  final model = visibleModels[index];
                  final modelId = (model['model_id'] ?? model['name'] ?? 'Unknown model').toString();
                  final compatibility = _modelCompatibility(model);
                  final borderColor = compatibility == 'Compatible'
                      ? const Color(0xFF149B63)
                      : compatibility == 'Incompatible'
                          ? const Color(0xFFC83F53)
                          : const Color(0x663B8E89);
                  final description = model['description'] is String &&
                          (model['description'] as String).trim().isNotEmpty
                      ? model['description'] as String
                      : 'Description unavailable';
                  final size = model['size_bytes'] ?? model['size'];
                  final sourceLabel = model['source_kind']?.toString() ??
                      model['library']?.toString() ??
                      (_catalogSource == 'ollama' ? 'Ollama library' : 'Hugging Face');
                  final imageUrl = model['thumbnail_url'] ?? model['image_url'] ?? model['avatar_url'];

                  return Card(
                    key: ValueKey<String>('model-card-$modelId'),
                    color: cardFill,
                    elevation: 0,
                    clipBehavior: Clip.antiAlias,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(36),
                      side: BorderSide(color: borderColor, width: compatibility == 'Unknown' ? 1 : 2),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          ClipRRect(
                            borderRadius: BorderRadius.circular(15),
                            child: SizedBox(
                              height: 130,
                              child: imageUrl is String && imageUrl.startsWith('https://')
                                  ? Image.network(
                                      imageUrl,
                                      fit: BoxFit.cover,
                                      errorBuilder: (_, _, _) => _modelImageFallback(cardImageFallback),
                                    )
                                  : _modelImageFallback(cardImageFallback),
                            ),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            modelId,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              color: Color(0xFF041C1D),
                              fontWeight: FontWeight.w800,
                              fontSize: 14,
                            ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            sourceLabel,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(color: Color(0xFF153E3D), fontSize: 12),
                          ),
                          const SizedBox(height: 3),
                          Expanded(
                            child: Text(
                              description,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(color: Color(0xFF092E2D), fontSize: 12),
                            ),
                          ),
                          Text(
                            'Size: ${size is num ? _humanBytes(size) : 'Unknown'}',
                            style: const TextStyle(fontSize: 12, color: Color(0xFF153E3D)),
                          ),
                          const SizedBox(height: 3),
                          Row(
                            children: [
                              Icon(
                                compatibility == 'Compatible'
                                    ? Icons.check_circle_outline
                                    : compatibility == 'Incompatible'
                                        ? Icons.cancel_outlined
                                        : Icons.help_outline,
                                size: 15,
                                color: borderColor,
                              ),
                              const SizedBox(width: 5),
                              Expanded(
                                child: Text(
                                  compatibility,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: TextStyle(fontSize: 11, color: borderColor, fontWeight: FontWeight.w700),
                                ),
                              ),
                              IconTheme(
                                data: const IconThemeData(color: Color(0xFF003F3B)),
                                child: DefaultTextStyle(
                                  style: const TextStyle(color: Color(0xFF003F3B), fontSize: 12),
                                  child: actionBuilder(model),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  );
                },
              );
            },
          ),
          if (pageCount > 1) ...[
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                IconButton(
                  tooltip: 'Previous page',
                  onPressed: safePage > 0 ? () => onPageChanged(safePage - 1) : null,
                  icon: const Icon(Icons.chevron_left),
                ),
                Text(
                  'Page ${safePage + 1} of $pageCount · ${models.length} models',
                  style: const TextStyle(color: Color(0xFF073D3A), fontWeight: FontWeight.w600),
                ),
                IconButton(
                  tooltip: 'Next page',
                  onPressed: safePage + 1 < pageCount ? () => onPageChanged(safePage + 1) : null,
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
          ],
        ],
      ],
    );
  }

  Widget _modelImageFallback(Color background) => CustomPaint(
        painter: _CyberpunkModelArtworkPainter(baseColor: background),
        child: const SizedBox.expand(),
      );

  List<Map<String, dynamic>> get _downloadedModelCards => [
        ..._managedModels,
        ..._localOllamaModels.map((model) => {
              ...model,
              'source_kind': 'Ollama installed',
            }),
      ];

  Widget _downloadedModelsSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_ollamaPullMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(_ollamaPullMessage!, style: const TextStyle(color: Color(0xFF087A4B), fontWeight: FontWeight.w600)),
          ),
        if (_ollamaPullError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(_ollamaPullError!, style: const TextStyle(color: Color(0xFF9A343D), fontWeight: FontWeight.w600)),
          ),
        _modelCardsGrid(
          models: _downloadedModelCards,
          page: _downloadedModelsPage,
          onPageChanged: (page) => setState(() => _downloadedModelsPage = page),
          emptyMessage: 'No managed GGUF models yet. Use Load model from this computer or choose a verified artifact in Discovery Models.',
          actionBuilder: (model) {
            final path = model['path'];
            if (path is! String) {
              return const Text('Installed in Ollama', style: TextStyle(fontSize: 11, color: MyAgentTokens.textSecondary));
            }
            return TextButton.icon(
              onPressed: _generating ? null : () => setState(() {
                _selectedModelPath = path;
                _generationResponse = null;
                _generationError = null;
              }),
              icon: const Icon(Icons.play_arrow, size: 16),
              label: const Text('Select'),
            );
          },
        ),
      ],
    );
  }

  Widget _onlineModelCatalogSection() {
    final detail = _onlineModelDetail;
    final files = detail?['gguf_files'] is List
        ? (detail!['gguf_files'] as List).whereType<Map>().map((raw) => Map<String, dynamic>.from(raw)).toList()
        : const <Map<String, dynamic>>[];
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      const SizedBox(height: 2),
      TextField(
        controller: _catalogQueryController,
        enabled: !_searchingOnlineModels,
        decoration: const InputDecoration(labelText: 'Model search', hintText: 'small instruct, llama, qwen…'),
        onSubmitted: (_) => _searchOnlineModels(),
      ),
      const SizedBox(height: 8),
      Wrap(spacing: 8, runSpacing: 8, children: [
        OutlinedButton.icon(
          onPressed: _searchingOnlineModels ? null : _searchOnlineModels,
          icon: _searchingOnlineModels
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.search),
          label: Text(_searchingOnlineModels ? 'Searching…' : 'Search catalog'),
        ),
        OutlinedButton.icon(
          onPressed: _loadingRecommendations ? null : _loadModelRecommendations,
          icon: _loadingRecommendations
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.recommend_outlined),
          label: const Text('Recommend for this device'),
        ),
      ]),
      if (_catalogError != null) ...[
        const SizedBox(height: 8),
        Text(_catalogError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_onlineModels.isNotEmpty) ...[
        const Divider(height: 24),
        _modelCardsGrid(
          models: _onlineModels,
          page: 0,
          onPageChanged: (_) {},
          emptyMessage: 'No discovery results. Search the selected library.',
          actionBuilder: (model) {
            final modelId = model['model_id']?.toString() ?? '';
            return Wrap(
              alignment: WrapAlignment.end,
              spacing: 4,
              children: [
                if (_catalogSource == 'hugging_face')
                  TextButton.icon(
                    onPressed: modelId.isEmpty ? null : () => _showOnlineModelDetail(modelId),
                    icon: _loadingOnlineDetailModelId == modelId
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.folder_open_outlined, size: 16),
                    label: Text(_loadingOnlineDetailModelId == modelId ? 'Loading files…' : 'View GGUF files'),
                  )
                else
                  TextButton.icon(
                    onPressed: _pullingOllamaModel || modelId.isEmpty
                        ? null
                        : () => _pullOllamaModel(modelOverride: modelId),
                    icon: _pullingOllamaModel
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.download_outlined, size: 16),
                    label: Text(_pullingOllamaModel ? 'Downloading…' : 'Download'),
                  ),
              ],
            );
          },
        ),
        if (_pullingOllamaModel || _ollamaPullError != null || _ollamaPullMessage != null) ...[
          const SizedBox(height: 12),
          if (_pullingOllamaModel)
            const Row(
              children: [
                SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                SizedBox(width: 10),
                Expanded(child: Text('Downloading through the local Ollama service. Large models may take several minutes.')),
              ],
            ),
          if (_ollamaPullMessage != null)
            Text(_ollamaPullMessage!, style: const TextStyle(color: Color(0xFF087A4B), fontWeight: FontWeight.w600)),
          if (_ollamaPullError != null)
            Text(_ollamaPullError!, style: const TextStyle(color: Color(0xFF9A343D), fontWeight: FontWeight.w600)),
        ],
        if (_onlineModels.isNotEmpty || _discoveryModelsPage > 0) ...[
          const SizedBox(height: 16),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              OutlinedButton.icon(
                onPressed: _searchingOnlineModels || _discoveryModelsPage == 0
                    ? null
                    : () => _searchOnlineModels(page: _discoveryModelsPage - 1),
                icon: const Icon(Icons.chevron_left),
                label: const Text('Previous'),
              ),
              const SizedBox(width: 16),
              Text('Page ' + (_discoveryModelsPage + 1).toString(), style: const TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(width: 16),
              OutlinedButton.icon(
                onPressed: _searchingOnlineModels || !_discoveryHasNextPage
                    ? null
                    : () => _searchOnlineModels(page: _discoveryModelsPage + 1),
                icon: const Icon(Icons.chevron_right),
                label: const Text('Next 8 models'),
              ),
            ],
          ),
        ],
      ],
      if (_loadingOnlineDetailModelId != null) const LinearProgressIndicator(),
      if (detail != null) ...[
        const Divider(height: 24),
        Text('${detail['model_id']} details', style: const TextStyle(fontWeight: FontWeight.w700)),
        _statusRow('Pinned revision', detail['revision'].toString()),
        _statusRow('License', detail['license_id']?.toString() ?? 'Not provided'),
        _statusRow('Task', detail['pipeline_tag']?.toString() ?? 'Not specified'),
        _statusRow('Downloads', detail['downloads']?.toString() ?? 'Unknown'),
        _statusRow('Source', detail['source_url']?.toString() ?? 'Unavailable'),
        _statusRow('Provenance', detail['provenance_url']?.toString() ?? 'Unavailable'),
        if (detail['description'] is String)
          Padding(padding: const EdgeInsets.symmetric(vertical: 8), child: Text(detail['description'] as String)),
        if (files.isEmpty) const Text('No GGUF files were listed for this revision.'),
        ...files.map((file) => ListTile(
          contentPadding: EdgeInsets.zero,
          title: Text(file['filename'].toString()),
          subtitle: Text('Size: ${_humanBytes(file['size_bytes'])} · SHA-256: ${file['sha256']?.toString() ?? 'not provided'}'),
          trailing: FilledButton.tonalIcon(
            onPressed: file['downloadable'] == true ? () => _selectCatalogArtifact(detail, file) : null,
            icon: const Icon(Icons.check_circle_outline, size: 18),
            label: const Text('Select file'),
          ),
        )),
        const Text(
          'Resource estimates are advisory. Actual memory use depends on quantization, context length and runtime overhead.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        ),
      ],
      if (_recommendedModels.isNotEmpty) ...[
        const Divider(height: 24),
        const Text('Device-aware recommendations (advisory)', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        _modelCardsGrid(
          models: _recommendedModels.map((model) {
            final artifact = model['recommended_artifact'] is Map
                ? Map<String, dynamic>.from(model['recommended_artifact'] as Map)
                : const <String, dynamic>{};
            return <String, dynamic>{
              ...model,
              'size_bytes': artifact['size_bytes'],
              'description': model['description'] is String
                  ? model['description']
                  : 'Recommendation is advisory; resource estimates are not a guarantee of successful execution.',
              // Recommendation is advisory and is not a complete runtime
              // compatibility verdict. Preserve unknown unless the backend
              // explicitly supplies a compatibility result.
              'compatibility_status': model['compatibility_status'] ?? 'unknown',
              if (model['compatibility'] is Map)
                'compatibility': model['compatibility'],
            };
          }).toList(growable: false),
          page: _recommendationsPage,
          onPageChanged: (page) => setState(() => _recommendationsPage = page),
          emptyMessage: 'No recommendations available.',
          actionBuilder: (model) => IconButton(
            tooltip: 'View details',
            onPressed: () => _showOnlineModelDetail(model['model_id'].toString()),
            icon: const Icon(Icons.info_outline),
          ),
        ),
      ],
    ]);
  }
  Widget _huggingFaceDownloadSection() {
    final review = _reviewedArtifact;
    final reviewComplete = review?['review_metadata_complete'] == true;
    final modelStorageReady = _managedStorage?['model_root_ready'] == true;
    return _section('Download a model artifact', [
      const Text(
        'Downloads one selected file from a pinned Hugging Face commit. After digest verification, add the downloaded GGUF through Settings → Providers → Add Local AI Providers, then select it in the main chat composer. A configured compatible llama.cpp executable is still required.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      if (!modelStorageReady) ...[
        const SizedBox(height: 8),
        const Text(
          'Set up app-managed storage above before downloading. Model downloads stay disabled until the private model directory is ready.',
          style: TextStyle(color: MyAgentTokens.warning),
        ),
      ],
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('hf-model-repo-id'),
        controller: _repoController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Repository ID', hintText: 'organization/model'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-revision'),
        controller: _revisionController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Immutable commit SHA', hintText: '40-character commit SHA'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-filename'),
        controller: _filenameController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Exact artifact filename', hintText: 'model.gguf'),
        autocorrect: false,
      ),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: OutlinedButton.icon(
          key: const ValueKey<String>('hf-model-review-button'),
          onPressed: _reviewingArtifact || _downloadingArtifact ? null : _reviewArtifact,
          icon: _reviewingArtifact
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.fact_check_outlined),
          label: Text(_reviewingArtifact ? 'Reviewing source…' : 'Review source metadata'),
        ),
      ),
      if (review != null) ...[
        const Divider(height: 24),
        _statusRow('Pinned repository', '${review['model_id']}'),
        _statusRow('Commit SHA', '${review['revision']}'),
        _statusRow('Filename', '${review['artifact_filename']}'),
        _statusRow('Expected SHA-256', '${review['expected_sha256'] ?? 'Unavailable'}'),
        _statusRow('License', '${review['license_id'] ?? 'Not provided'}'),
        _statusRow('Source', '${review['source_url'] ?? 'Unavailable'}'),
        _statusRow('Provenance', '${review['provenance_url'] ?? 'Unavailable'}'),
        if (reviewComplete)
          CheckboxListTile(
            key: const ValueKey<String>('hf-model-download-consent'),
            contentPadding: EdgeInsets.zero,
            value: _downloadConsent,
            onChanged: _downloadingArtifact ? null : (value) => setState(() => _downloadConsent = value == true),
            title: const Text('I reviewed this exact artifact and explicitly consent to downloading it.'),
            subtitle: const Text('The backend rechecks the pinned source metadata and digest before saving.'),
            controlAffinity: ListTileControlAffinity.leading,
          )
        else
          const Text(
            'Source review is incomplete. Download is disabled because a verified SHA-256 or required metadata is missing.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        if (_downloadingArtifact)
          Row(
            children: [
              SizedBox(
                width: 48,
                height: 48,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    CircularProgressIndicator(
                      value: _artifactDownloadProgressPercent == null
                          ? null
                          : _artifactDownloadProgressPercent! / 100,
                      strokeWidth: 3,
                    ),
                    IconButton(
                      tooltip: _cancellingArtifactDownload ? 'Cancelling download' : 'Stop download',
                      onPressed: _cancellingArtifactDownload ? null : _cancelReviewedArtifactDownload,
                      icon: const Icon(Icons.stop_circle_outlined, size: 22),
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints.tightFor(width: 32, height: 32),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  _artifactDownloadProgressPercent == null
                      ? 'Downloading… ${_humanBytes(_artifactDownloadBytesReceived)} received'
                      : 'Downloading… ${_artifactDownloadProgressPercent}% '
                          '(${_humanBytes(_artifactDownloadBytesReceived)} / ${_humanBytes(_artifactDownloadTotalBytes)})',
                ),
              ),
            ],
          )
        else
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton.icon(
              key: const ValueKey<String>('hf-model-download-button'),
              onPressed: modelStorageReady && reviewComplete && _downloadConsent
                  ? _downloadReviewedArtifact
                  : null,
              icon: const Icon(Icons.download_outlined),
              label: const Text('Download reviewed artifact'),
            ),
          ),
      ],
      if (_artifactMessage != null) ...[
        const SizedBox(height: 8),
        Text(_artifactMessage!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
      ],
      if (_artifactError != null) ...[
        const SizedBox(height: 8),
        Text(_artifactError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
    ]);
  }

  Future<void> _refreshLocalOllamaModels() async {
    if (_checkingLocalOllama) return;
    setState(() {
      _checkingLocalOllama = true;
      _localOllamaError = null;
    });
    try {
      final models = await NativeInferenceService.listLocalOllamaModels();
      if (!mounted) return;
      setState(() => _localOllamaModels = models);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _localOllamaModels = const [];
        _localOllamaError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _checkingLocalOllama = false);
    }
  }

  Future<void> _refreshManagedModels({String? preferredPath}) async {
    if (_loadingModels) return;
    setState(() => _loadingModels = true);
    try {
      final models = await NativeInferenceService.listManagedGgufModels();
      if (!mounted) return;
      final availablePaths = models
          .map((model) => model['path'])
          .whereType<String>()
          .toSet();
      setState(() {
        _managedModels = models;
        if (preferredPath != null && availablePaths.contains(preferredPath)) {
          _selectedModelPath = preferredPath;
        } else if (_selectedModelPath == null || !availablePaths.contains(_selectedModelPath)) {
          _selectedModelPath = models.isEmpty ? null : models.first['path'] as String?;
        }
        _generationError = null;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _generationError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingModels = false);
    }
  }

  Future<void> _runLocalPrompt() async {
    final modelPath = _selectedModelPath;
    final prompt = _promptController.text.trim();
    if (_generating || modelPath == null || prompt.isEmpty) return;
    setState(() {
      _generating = true;
      _generationError = null;
      _generationResponse = null;
    });
    try {
      final processorCount = Platform.numberOfProcessors.clamp(1, 64);
      final threads = ((processorCount * _hardwareBudgetPercent) / 100).round().clamp(1, 64);
      final system = status?['system'] is Map ? status!['system'] as Map : const {};
      final gpuLayers = _hardwareTarget == 'cpu' ? 0 : _hardwareTarget == 'gpu' ? _gpuLayers : (system['metal_supported'] == true ? 999 : 0);
      final contextSize = _responseProfile == 'fast' ? 2048 : _contextSize;
      final maxTokens = _responseProfile == 'fast' ? 256 : _responseProfile == 'reasoning' ? 1024 : 512;
      final result = await NativeInferenceService.generateWithLocalGGUF(
        modelPath: modelPath,
        prompt: prompt,
        maxTokens: maxTokens,
        threads: threads,
        gpuLayers: gpuLayers,
        contextSize: contextSize,
      );
      if (!mounted) return;
      setState(() => _generationResponse = result['response'] as String);
      // The backend records generation verification only after a non-empty
      // response. Refresh its lifecycle state so the readiness label updates.
      await _refresh();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _generationError = exception.toString());
    } finally {
      if (mounted) setState(() => _generating = false);
    }
  }

  Widget _localPromptSection({required bool runtimeVerified}) {
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      const Text(
        'Choose a GGUF model in app-managed storage and send a prompt without leaving this screen. This uses the already-configured local runtime; it does not download or install runtime dependencies.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 10),
      if (_loadingModels)
        const LinearProgressIndicator()
      else if (_managedModels.isEmpty)
        const Text(
          'No downloaded GGUF models found. Complete a verified model download above or select a local GGUF file through the existing provider flow.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        )
      else
        DropdownButtonFormField<String>(
          key: const ValueKey<String>('native-inference-local-model-selector'),
          initialValue: _selectedModelPath,
          isExpanded: true,
          decoration: const InputDecoration(labelText: 'Downloaded GGUF model'),
          items: _managedModels.map((model) {
            final path = model['path'] as String;
            final name = model['model_id'] as String;
            return DropdownMenuItem<String>(
              value: path,
              child: Text('$name · ${_humanBytes(model['size_bytes'])}', overflow: TextOverflow.ellipsis),
            );
          }).toList(growable: false),
          onChanged: _generating ? null : (value) => setState(() {
            _selectedModelPath = value;
            _generationResponse = null;
            _generationError = null;
          }),
        ),
      const SizedBox(height: 10),
      TextField(
        key: const ValueKey<String>('native-inference-local-prompt'),
        controller: _promptController,
        minLines: 3,
        maxLines: 8,
        enabled: !_generating,
        onChanged: (_) => setState(() {}),
        decoration: const InputDecoration(
          labelText: 'Prompt',
          hintText: 'Ask the selected local model something…',
          border: OutlineInputBorder(),
        ),
      ),
      const SizedBox(height: 10),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-run-local-prompt'),
          onPressed: !_generating && runtimeVerified && _selectedModelPath != null &&
                  _promptController.text.trim().isNotEmpty
              ? _runLocalPrompt
              : null,
          icon: _generating
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.chat_bubble_outline),
          label: Text(_generating ? 'Generating…' : 'Send prompt'),
        ),
      ),
      if (!runtimeVerified)
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text(
            'A compatible local inference runtime is not currently available. Runtime acquisition remains disabled until trust and installer safety gates pass.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        ),
      if (_generationError != null) ...[
        const SizedBox(height: 8),
        Text(_generationError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_generationResponse != null) ...[
        const Divider(height: 24),
        const Text('Model response', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        SelectableText(_generationResponse!),
      ],
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton.icon(
          onPressed: _loadingModels || _generating ? null : _refreshManagedModels,
          icon: const Icon(Icons.refresh),
          label: const Text('Refresh downloaded models'),
        ),
      ),
    ]);
  }

  Widget _hardwareTuningSection({required Map<String, dynamic> system}) {
    final metalSupported = system['metal_supported'] == true;
    final processorCount = Platform.numberOfProcessors.clamp(1, 64);
    final threads = ((processorCount * _hardwareBudgetPercent) / 100).round().clamp(1, 64);
    final gpuLayers = _hardwareTarget == 'cpu' ? 0 : _hardwareTarget == 'gpu' ? _gpuLayers : (metalSupported ? 999 : 0);
    final contextSize = _responseProfile == 'fast' ? 2048 : _contextSize;
    final maxTokens = _responseProfile == 'fast' ? 256 : _responseProfile == 'reasoning' ? 1024 : 512;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      _section('Hardware target', [
        _statusRow('Processor', (system['processor'] ?? 'Unknown').toString()),
        _statusRow('Accelerator', (system['accelerator'] ?? 'Not detected').toString()),
        _statusRow('Metal support', metalSupported ? 'Detected by backend' : 'Not reported by backend', color: metalSupported ? const Color(0xFF087A4B) : const Color(0xFF8B6411)),
        const SizedBox(height: 10),
        DropdownButtonFormField<String>(
          value: _hardwareTarget,
          decoration: const InputDecoration(labelText: 'Inference hardware', border: OutlineInputBorder()),
          items: const [
            DropdownMenuItem(value: 'auto', child: Text('Automatic (recommended)')),
            DropdownMenuItem(value: 'cpu', child: Text('CPU only')),
            DropdownMenuItem(value: 'gpu', child: Text('GPU / Metal offload layers')),
          ],
          onChanged: _generating ? null : (value) => setState(() => _hardwareTarget = value ?? 'auto'),
        ),
        if (_hardwareTarget == 'gpu' && !metalSupported)
          const Padding(padding: EdgeInsets.only(top: 8), child: Text('The backend has not reported Metal support. GPU offload is not confirmed on this device.', style: TextStyle(color: Color(0xFF8B6411)))),
        if (_hardwareTarget == 'gpu') ...[
          const SizedBox(height: 10),
          Text('GPU offload layers: ' + _gpuLayers.toString()),
          Slider(value: _gpuLayers.toDouble(), min: 1, max: 999, divisions: 998, label: _gpuLayers.toString(), onChanged: _generating ? null : (value) => setState(() => _gpuLayers = value.round())),
        ],
        const Text('Engine installation is intentionally unavailable in this build. This panel configures the existing bundled llama.cpp runtime; it does not install drivers or third-party engines.', style: TextStyle(color: Color(0xFF174A47), fontSize: 13)),
      ]),
      _section('Resource budget', [
        Text('CPU thread budget: ' + _hardwareBudgetPercent.toString() + '% · ' + threads.toString() + ' of ' + processorCount.toString() + ' logical processors'),
        Slider(value: _hardwareBudgetPercent.toDouble(), min: 10, max: 100, divisions: 18, label: _hardwareBudgetPercent.toString() + '%', onChanged: _generating ? null : (value) => setState(() => _hardwareBudgetPercent = value.round())),
        const Text('Approximate thread allocation, not an operating-system CPU quota. GPU memory and total system load can still limit performance.', style: TextStyle(color: Color(0xFF174A47), fontSize: 13)),
        const SizedBox(height: 10),
        Text('Context window: ' + _contextSize.toString() + ' tokens'),
        Slider(value: _contextSize.toDouble(), min: 512, max: 16384, divisions: 31, label: _contextSize.toString(), onChanged: _generating ? null : (value) => setState(() => _contextSize = value.round())),
      ]),
      _section('Response behavior', [
        DropdownButtonFormField<String>(
          value: _responseProfile,
          decoration: const InputDecoration(labelText: 'Optimization profile', border: OutlineInputBorder()),
          items: const [
            DropdownMenuItem(value: 'fast', child: Text('Fast response · lower token budget')),
            DropdownMenuItem(value: 'balanced', child: Text('Balanced · default')),
            DropdownMenuItem(value: 'reasoning', child: Text('Complex reasoning · larger token budget')),
          ],
          onChanged: _generating ? null : (value) => setState(() => _responseProfile = value ?? 'balanced'),
        ),
        const SizedBox(height: 8),
        _statusRow('Max generated tokens', maxTokens.toString()),
        _statusRow('Applied threads', threads.toString()),
        _statusRow('Applied GPU layers', gpuLayers.toString()),
        _statusRow('Applied context size', contextSize.toString()),
        const SizedBox(height: 8),
        const Text('These settings are sent to llama.cpp for the next GGUF generation request. Ollama models use a separate runtime and are not controlled by these GGUF-specific parameters.', style: TextStyle(color: Color(0xFF174A47), fontSize: 13)),
      ]),
    ]);
  }

  String _humanBytes(dynamic raw) {
    if (raw is! num || raw < 0) return 'Unknown';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    var value = raw.toDouble();
    var unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit++;
    }
    return '${value.toStringAsFixed(unit == 0 ? 0 : 1)} ${units[unit]}';
  }

  Widget _statusRow(String label, String value, {Color? color}) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 7),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              flex: 2,
              child: Text(
                label,
                style: const TextStyle(color: Color(0xFF174A47), fontWeight: FontWeight.w600),
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              flex: 3,
              child: SelectableText(
                value,
                style: TextStyle(color: color == null ? const Color(0xFF031C1D) : color, fontWeight: FontWeight.w500),
              ),
            ),
          ],
        ),
      );

  Widget _statusGrid(List<Widget> rows) => LayoutBuilder(
        builder: (context, constraints) {
          final columns = constraints.maxWidth >= 760 ? 2 : 1;
          return GridView.count(
            crossAxisCount: columns,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisSpacing: 34,
            mainAxisSpacing: 2,
            childAspectRatio: columns == 2 ? 10.5 : 5.8,
            children: rows,
          );
        },
      );

  Widget _section(String title, List<Widget> children) => Padding(
        padding: const EdgeInsets.only(bottom: 28),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.only(left: 2, bottom: 16),
              child: Text(
                title,
                style: const TextStyle(
                  color: Color(0xFF031C1D),
                  fontSize: 22,
                  fontWeight: FontWeight.w800,
                  letterSpacing: -0.35,
                ),
              ),
            ),
            ...children,
          ],
        ),
      );

  Widget _systemAndEnginesSection({required Map<String, dynamic> runtime, required Map<String, dynamic> system, required bool runtimeVerified, required bool runtimeReady, required bool acquisitionEnabled}) {
    return     _section('System & Inference Engines', [
      if (error != null) ...[
        Text(error!, style: const TextStyle(color: MyAgentTokens.danger)),
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton.icon(
            onPressed: loading ? null : _refresh,
            icon: const Icon(Icons.refresh),
            label: const Text('Retry'),
          ),
        ),
        const Divider(height: 28),
      ],
      const Text('Runtime status', style: TextStyle(fontWeight: FontWeight.w700)),
      const SizedBox(height: 8),
      _statusGrid([
        _statusRow(
          'Runtime',
          runtimeReady
              ? 'Ready for generation'
              : runtimeVerified
                  ? 'Verified; generation not yet proven'
                  : 'Not bundled/verified',
          color: runtimeReady || runtimeVerified
              ? const Color(0xFF078A50)
              : const Color(0xFF9B5C00),
        ),
      _statusRow('Runtime reason', '${runtime['reason_code'] ?? 'UNKNOWN'}'),
      if (runtime['reason'] is String)
        _statusRow('Details', runtime['reason'] as String),
      _statusRow(
        'GGUF runtime',
        runtimeReady
            ? 'Real generation smoke test passed'
            : runtimeVerified
                ? 'Integrity verified; real generation pending'
                : 'Bundled engine verification pending',
        color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning,
      ),
      _statusRow(
        'Engine downloads',
        acquisitionEnabled ? 'Enabled' : 'Disabled by design',
        color: acquisitionEnabled ? MyAgentTokens.success : MyAgentTokens.warning,
      ),
      _statusRow(
        'Ollama service',
        _checkingLocalOllama
            ? 'Checking local service…'
            : _localOllamaError != null
                ? 'Not reachable'
                : 'Available (${_localOllamaModels.length} model(s))',
        color: !_checkingLocalOllama && _localOllamaError == null
            ? MyAgentTokens.success
            : MyAgentTokens.warning,
      ),
      if (_localOllamaModels.isNotEmpty)
        _statusRow(
          'Installed Ollama models',
          _localOllamaModels.map((model) => model['model_id']).join(', '),
        ),
      ]),
      const Divider(height: 28),
      const Text('Device specifications', style: TextStyle(fontWeight: FontWeight.w700)),
      const SizedBox(height: 8),
      _statusGrid([
        _statusRow('Operating system', '${system['os_name'] ?? 'Unknown'}'),
        _statusRow('Available storage on app volume', _humanBytes(system['available_storage_bytes'])),
        _statusRow('Architecture', '${system['architecture'] ?? 'Unknown'}'),
        _statusRow('Processor / Accelerator', '${system['processor'] ?? system['accelerator'] ?? 'Unknown'}'),
        _statusRow('Installed RAM', _humanBytes(system['total_ram_bytes'])),
        _statusRow('Bundled engine', runtimeVerified
            ? 'GGUF / llama.cpp'
            : _checkingLocalOllama
                ? 'Checking local Ollama…'
                : _localOllamaError == null
                    ? 'Ollama reachable'
                    : 'No verified bundled runtime; Ollama not reachable',
            color: runtimeVerified || (!_checkingLocalOllama && _localOllamaError == null)
                ? const Color(0xFF078A50)
                : const Color(0xFF9B5C00)),
        _statusRow('Available RAM', _humanBytes(system['available_ram_bytes'])),
        _statusRow('Accelerator', '${system['accelerator'] ?? 'Not detected'}'),
        _statusRow('Reported accelerator memory (total)', _humanBytes(system['accelerator_memory_bytes'])),
        _statusRow('Available accelerator memory', _humanBytes(system['available_device_memory_bytes'])),
      ]),
      const SizedBox(height: 14),
      const BundledInferenceEnginesSection(),
    ]);
  }

  int _selectedNavigationIndex = 2;
  int _hardwareBudgetPercent = 70;
  int _gpuLayers = 32;
  int _contextSize = 4096;
  String _hardwareTarget = 'auto';
  String _responseProfile = 'balanced';

  Widget _navigationRail() {
    const labels = <String>[
      'System & Inference Engines',
      'Model Storage',
      'Discovery Models',
      'Downloaded Models',
      'Hardware & Model Tuning',
    ];
    return Container(
      width: 92,
      padding: const EdgeInsets.only(top: 42),
      child: Column(
        children: [
          for (var index = 0; index < labels.length; index++) ...[
            Tooltip(
              message: labels[index],
              child: Semantics(
                button: true,
                selected: _selectedNavigationIndex == index,
                label: labels[index],
                child: InkWell(
                  customBorder: const CircleBorder(),
                  onTap: () => setState(() => _selectedNavigationIndex = index),
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 160),
                    width: 58,
                    height: 58,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: _selectedNavigationIndex == index
                          ? const Color(0xFF00C4D0)
                          : const Color(0xFFD9DEDE),
                      border: _selectedNavigationIndex == index
                          ? Border.all(color: const Color(0x5500E6E2), width: 2)
                          : null,
                    ),
                  ),
                ),
              ),
            ),
            if (index != labels.length - 1) const SizedBox(height: 34),
          ],
        ],
      ),
    );
  }

  Widget _pageHeading(String title, {Widget? trailing}) => Padding(
        padding: const EdgeInsets.only(bottom: 30),
        child: Row(
          children: [
            Expanded(
              child: Text(title, style: const TextStyle(
                color: Color(0xFF031C1D), fontSize: 27,
                fontWeight: FontWeight.w800, letterSpacing: -0.5,
              )),
            ),
            if (trailing != null) trailing,
          ],
        ),
      );

  Widget _pageContent({required Map<String, dynamic> runtime, required Map<String, dynamic> system, required bool runtimeVerified, required bool runtimeReady, required bool acquisitionEnabled}) {
    switch (_selectedNavigationIndex) {
      case 0:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const SizedBox(height: 0),
          _systemAndEnginesSection(runtime: runtime, system: system, runtimeVerified: runtimeVerified, runtimeReady: runtimeReady, acquisitionEnabled: acquisitionEnabled),
        ]);
      case 1:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Model Storage'),
          _managedStorageSection(),
        ]);
      case 2:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Discovery models', trailing: _providerPills()),
          _onlineModelCatalogSection(),
          if (_catalogSource == 'hugging_face' && _repoController.text.trim().isNotEmpty)
            _huggingFaceDownloadSection(),
        ]);
      case 3:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Downloaded models'),
          _downloadedModelsSection(),
          _section('Try a local model', [_localPromptSection(runtimeVerified: runtimeVerified)]),
        ]);
      default:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Hardware & Model Tuning'),
          _hardwareTuningSection(system: system),
        ]);
    }
  }

  Widget _providerPills() => SegmentedButton<String>(
        showSelectedIcon: false,
        style: SegmentedButton.styleFrom(
          backgroundColor: const Color(0xFF007A6E),
          foregroundColor: Colors.white,
          selectedForegroundColor: Colors.white,
          selectedBackgroundColor: const Color(0xFF005F56),
          side: BorderSide.none,
          textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
          padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 17),
        ),
        segments: const [
          ButtonSegment(value: 'hugging_face', label: Text('Hugging Face')),
          ButtonSegment(value: 'ollama', label: Text('Ollama Library')),
        ],
        selected: {_catalogSource},
        onSelectionChanged: _searchingOnlineModels ? null : (selection) {
          setState(() {
            _catalogSource = selection.first;
            _onlineModels = const [];
            _discoveryModelsPage = 0;
            _discoveryHasNextPage = false;
            _recommendationsPage = 0;
            _onlineModelDetail = null;
          });
          if (_catalogQueryController.text.trim().length >= 2) _searchOnlineModels();
        },
      );

  @override
  Widget build(BuildContext context) {
    final runtime = status?['runtime'] is Map
        ? Map<String, dynamic>.from(status!['runtime'] as Map)
        : const <String, dynamic>{};
    final system = status?['system'] is Map
        ? Map<String, dynamic>.from(status!['system'] as Map)
        : const <String, dynamic>{};
    final runtimeVerified = runtime['supported'] == true;
    final runtimeReady = runtime['ready_for_generation'] == true;
    final acquisitionEnabled = status?['runtime_acquisition_enabled'] == true;

    return Theme(
      data: Theme.of(context).copyWith(
        brightness: Brightness.light,
        scaffoldBackgroundColor: Colors.transparent,
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF00BEB7), brightness: Brightness.light),
        textTheme: Theme.of(context).textTheme.apply(bodyColor: const Color(0xFF031C1D), displayColor: const Color(0xFF031C1D)),
      ),
      child: MyAgentBackdrop(
        child: Scaffold(
          backgroundColor: Colors.transparent,
          body: SafeArea(
            child: loading && status == null
                ? const Center(child: CircularProgressIndicator())
                : Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _navigationRail(),
                      Expanded(
                        child: LayoutBuilder(builder: (context, constraints) {
                          return SingleChildScrollView(
                            padding: EdgeInsets.fromLTRB(
                              constraints.maxWidth > 1150 ? 48 : 28,
                              18,
                              constraints.maxWidth > 1150 ? 50 : 28,
                              40,
                            ),
                            child: Center(
                              child: ConstrainedBox(
                                constraints: const BoxConstraints(maxWidth: 1450),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.stretch,
                                  children: [
                                    Align(
                                      alignment: Alignment.centerLeft,
                                      child: TextButton.icon(
                                        key: const ValueKey<String>('local-ai-setup-back-button'),
                                        onPressed: () => Navigator.of(context).maybePop(),
                                        icon: const Icon(Icons.arrow_back_rounded),
                                        label: const Text('Back to MyAgent'),
                                        style: TextButton.styleFrom(
                                          foregroundColor: MyAgentTokens.textPrimary,
                                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                                        ),
                                      ),
                                    ),
                                    const SizedBox(height: 8),
                                    _pageContent(
                                      runtime: runtime,
                                      system: system,
                                      runtimeVerified: runtimeVerified,
                                      runtimeReady: runtimeReady,
                                      acquisitionEnabled: acquisitionEnabled,
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          );
                        }),
                      ),
                    ],
                  ),
          ),
        ),
      ),
    );
  }
}


/// A local, dependency-free neon thumbnail used when a catalog does not supply
/// an image. It keeps the reference's cyan/magenta cyberpunk language without
/// inventing a remote URL or making a network request.
class _CyberpunkModelArtworkPainter extends CustomPainter {
  const _CyberpunkModelArtworkPainter({required this.baseColor});

  final Color baseColor;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    canvas.drawRect(
      rect,
      Paint()
        ..shader = const LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [Color(0xFF162B70), Color(0xFF00BFC9), Color(0xFF32134F)],
        ).createShader(rect),
    );

    final cyan = Paint()..color = const Color(0xFF31F5FF);
    final pink = Paint()..color = const Color(0xFFFF4FCB);
    final dark = Paint()..color = const Color(0xFF101A35);
    final glow = Paint()
      ..color = const Color(0xAA31F5FF)
      ..strokeWidth = 1.2
      ..style = PaintingStyle.stroke;

    // Neon server-city silhouettes.
    for (var i = 0; i < 7; i++) {
      final x = size.width * i / 7;
      final height = size.height * (0.28 + (i % 3) * 0.12);
      final building = Rect.fromLTWH(
        x,
        size.height - height,
        size.width / 8,
        height,
      );
      canvas.drawRect(building, Paint()..color = const Color(0x77331B70));
      canvas.drawRect(building, glow);
      for (var row = 1; row < 5; row++) {
        final y = building.top + height * row / 5;
        canvas.drawLine(Offset(x + 2, y), Offset(x + building.width - 2, y), pink);
      }
    }

    // Helmet and torso silhouette behind the keyboard.
    final head = Rect.fromCircle(
      center: Offset(size.width * .58, size.height * .28),
      radius: size.height * .19,
    );
    canvas.drawCircle(head.center, head.width * .5, dark);
    canvas.drawCircle(head.center, head.width * .5, cyan..style = PaintingStyle.stroke..strokeWidth = 2);
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(
          center: Offset(size.width * .57, size.height * .64),
          width: size.width * .43,
          height: size.height * .47,
        ),
        const Radius.circular(18),
      ),
      dark,
    );
    canvas.drawLine(
      Offset(size.width * .48, size.height * .42),
      Offset(size.width * .28, size.height * .56),
      pink..strokeWidth = 7..strokeCap = StrokeCap.round,
    );
    canvas.drawLine(
      Offset(size.width * .68, size.height * .43),
      Offset(size.width * .83, size.height * .55),
      cyan..strokeWidth = 7..strokeCap = StrokeCap.round,
    );

    // Angled illuminated keyboard.
    canvas.save();
    canvas.translate(size.width * .51, size.height * .58);
    canvas.rotate(-.22);
    final keyboard = Rect.fromCenter(
      center: Offset.zero,
      width: size.width * .66,
      height: size.height * .25,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(keyboard, const Radius.circular(6)),
      dark,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(keyboard, const Radius.circular(6)),
      cyan..style = PaintingStyle.stroke..strokeWidth = 2,
    );
    final keyPaint = Paint()..color = const Color(0xFFE0FFFF);
    for (var row = 0; row < 3; row++) {
      for (var col = 0; col < 12; col++) {
        final keyWidth = keyboard.width / 14;
        final keyHeight = keyboard.height / 5;
        canvas.drawRRect(
          RRect.fromRectAndRadius(
            Rect.fromLTWH(
              keyboard.left + 4 + col * (keyWidth + 1),
              keyboard.top + 3 + row * (keyHeight + 1),
              keyWidth,
              keyHeight,
            ),
            const Radius.circular(1.5),
          ),
          keyPaint,
        );
      }
    }
    canvas.restore();

    // Fine neon traces add texture at small card-thumbnail sizes.
    canvas.drawLine(Offset(0, size.height * .15), Offset(size.width * .26, 0), pink);
    canvas.drawLine(Offset(size.width * .8, size.height), Offset(size.width, size.height * .72), cyan);
  }

  @override
  bool shouldRepaint(covariant _CyberpunkModelArtworkPainter oldDelegate) =>
      oldDelegate.baseColor != baseColor;
}
).hasMatch(revision)) {
      setState(() => _catalogError = 'Pinned revision or package file list is invalid.'); return;
    }
    final files = <Map<String, dynamic>>[];
    for (final raw in rawFiles) {
      if (raw is! Map) continue;
      final file = Map<String, dynamic>.from(raw);
      if (file['downloadable'] == true && file['filename'] is String && file['sha256'] is String &&
          file['size_bytes'] is int && (file['size_bytes'] as int) > 0) {
        files.add({'filename': file['filename'], 'expected_sha256': file['sha256'], 'size_bytes': file['size_bytes']});
      }
    }
    final downloadableCount = rawFiles.where((v) => v is Map && v['downloadable'] == true).length;
    if (files.isEmpty || files.length != downloadableCount) {
      setState(() => _catalogError = 'All downloadable GGUF files must include a verified SHA-256 and known size.'); return;
    }
    if (_packageStartingModels.contains(repo)) return;
    setState(() { _packageStartingModels.add(repo); _catalogError = null; });
    try {
      final task = await NativeInferenceService.startHuggingFaceModelPackageTask(repoId: repo, revision: revision, files: files);
      if (!mounted) return;
      setState(() => _packageTasksByModel[repo] = task);
      await _pollHuggingFaceModelPackage(repo, task);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally { if (mounted) setState(() => _packageStartingModels.remove(repo)); }
  }

  Future<void> _pollHuggingFaceModelPackage(String repo, Map<String, dynamic> initial) async {
    var task = initial;
    while (mounted && const {'queued', 'running', 'cancelling'}.contains(task['status'])) {
      setState(() => _packageTasksByModel[repo] = task);
      await Future<void>.delayed(const Duration(milliseconds: 750));
      if (!mounted) return;
      try {
        final taskId = task['task_id'];
        if (taskId is! String || taskId.isEmpty) {
          throw const FormatException('Package task response omitted its task id.');
        }
        task = await NativeInferenceService.getHuggingFaceModelPackageTask(taskId: taskId);
      } catch (exception) {
        if (mounted) {
          setState(() => _catalogError = 'Could not refresh package download status. Last known progress is retained: $exception');
        }
        return;
      }
    }
    if (!mounted) return;
    setState(() => _packageTasksByModel[repo] = task);
    if (task['status'] == 'completed') {
      await _refreshManagedModels();
      if (mounted) setState(() => _catalogError = 'Package downloaded and SHA-256 verified. Preparation and Ready registration are separate lifecycle steps.');
    } else if (task['status'] == 'cancelled') {
      setState(() => _catalogError = 'Download stopped. Partial data was retained; use Download / Resume to continue.');
    } else if (task['status'] == 'failed') {
      setState(() => _catalogError = 'Package download failed: ${task['error_code'] ?? 'unknown error'}. Download / Resume retries the package.');
    }
  }

  Future<void> _stopHuggingFaceModelPackage(String repo) async {
    final task = _packageTasksByModel[repo]; final id = task?['task_id'];
    if (id is! String || _packageStoppingModels.contains(repo)) return;
    setState(() => _packageStoppingModels.add(repo));
    try {
      final stopped = await NativeInferenceService.cancelHuggingFaceModelPackageTask(taskId: id);
      if (mounted) setState(() => _packageTasksByModel[repo] = stopped);
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally { if (mounted) setState(() => _packageStoppingModels.remove(repo)); }
  }

  void _selectCatalogArtifact(Map<String, dynamic> detail, Map<String, dynamic> file) {
    final repo = detail['model_id'];
    final revision = detail['revision'];
    final filename = file['filename'];
    if (repo is! String || revision is! String || filename is! String) return;
    setState(() {
      _repoController.text = repo;
      _revisionController.text = revision;
      _filenameController.text = filename;
      _reviewedArtifact = null;
      _downloadConsent = false;
      _artifactMessage = 'Selected catalog artifact. Review its pinned metadata and digest before downloading.';
      _artifactError = null;
    });
  }

  Future<void> _loadModelRecommendations() async {
    if (_loadingRecommendations) return;
    final query = _catalogQueryController.text.trim().length >= 2
        ? _catalogQueryController.text.trim()
        : 'instruct';
    setState(() { _loadingRecommendations = true; _catalogError = null; });
    try {
      final results = await NativeInferenceService.getModelRecommendations(query: query);
      if (mounted) setState(() { _recommendedModels = results; _recommendationsPage = 0; });
    } catch (exception) {
      if (mounted) setState(() => _catalogError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingRecommendations = false);
    }
  }

  String _modelCompatibility(Map<String, dynamic> model) {
    final raw = model['compatibility_status'] ?? model['compatibility'];
    if (raw is String) {
      final normalized = raw.toLowerCase();
      if (const {'compatible', 'supported', 'fits'}.contains(normalized)) return 'Compatible';
      if (const {'incompatible', 'unsupported', 'does_not_fit'}.contains(normalized)) return 'Incompatible';
    }
    if (raw is Map) {
      final status = raw['status'];
      if (status is String) {
        final normalized = status.toLowerCase();
        if (const {'compatible', 'supported', 'fits'}.contains(normalized)) return 'Compatible';
        if (const {'incompatible', 'unsupported', 'does_not_fit'}.contains(normalized)) return 'Incompatible';
      }
      final reason = raw['reason'];
      if (reason is String && reason.trim().isNotEmpty) return 'Unknown · $reason';
    }
    return 'Unknown · compatibility metadata unavailable';
  }

  Widget _modelCardsGrid({
    required List<Map<String, dynamic>> models,
    required int page,
    required ValueChanged<int> onPageChanged,
    required Widget Function(Map<String, dynamic>) actionBuilder,
    required String emptyMessage,
  }) {
    const pageSize = 20;
    const cardFill = Color(0xB84DE0CE);
    const cardImageFallback = Color(0xFF087F78);
    final pageCount = models.isEmpty ? 0 : (models.length / pageSize).ceil();
    final safePage = pageCount == 0 ? 0 : page.clamp(0, pageCount - 1).toInt();
    final visibleModels = models.skip(safePage * pageSize).take(pageSize).toList(growable: false);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (models.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 24),
            child: Text(emptyMessage, style: const TextStyle(color: Color(0xFF173B3A))),
          )
        else ...[
          LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth;
              final columns = width >= 1100 ? 4 : width >= 790 ? 3 : width >= 500 ? 2 : 1;
              return GridView.builder(
                key: ValueKey<String>('model-grid-page-$safePage-${models.length}'),
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: visibleModels.length,
                gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: columns,
                  crossAxisSpacing: 20,
                  mainAxisSpacing: 20,
                  mainAxisExtent: 342,
                ),
                itemBuilder: (context, index) {
                  final model = visibleModels[index];
                  final modelId = (model['model_id'] ?? model['name'] ?? 'Unknown model').toString();
                  final compatibility = _modelCompatibility(model);
                  final borderColor = compatibility == 'Compatible'
                      ? const Color(0xFF149B63)
                      : compatibility == 'Incompatible'
                          ? const Color(0xFFC83F53)
                          : const Color(0x663B8E89);
                  final description = model['description'] is String &&
                          (model['description'] as String).trim().isNotEmpty
                      ? model['description'] as String
                      : 'Description unavailable';
                  final size = model['size_bytes'] ?? model['size'];
                  final sourceLabel = model['source_kind']?.toString() ??
                      model['library']?.toString() ??
                      (_catalogSource == 'ollama' ? 'Ollama library' : 'Hugging Face');
                  final imageUrl = model['thumbnail_url'] ?? model['image_url'] ?? model['avatar_url'];

                  return Card(
                    key: ValueKey<String>('model-card-$modelId'),
                    color: cardFill,
                    elevation: 0,
                    clipBehavior: Clip.antiAlias,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(36),
                      side: BorderSide(color: borderColor, width: compatibility == 'Unknown' ? 1 : 2),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(14),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          ClipRRect(
                            borderRadius: BorderRadius.circular(15),
                            child: SizedBox(
                              height: 130,
                              child: imageUrl is String && imageUrl.startsWith('https://')
                                  ? Image.network(
                                      imageUrl,
                                      fit: BoxFit.cover,
                                      errorBuilder: (_, _, _) => _modelImageFallback(cardImageFallback),
                                    )
                                  : _modelImageFallback(cardImageFallback),
                            ),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            modelId,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              color: Color(0xFF041C1D),
                              fontWeight: FontWeight.w800,
                              fontSize: 14,
                            ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            sourceLabel,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(color: Color(0xFF153E3D), fontSize: 12),
                          ),
                          const SizedBox(height: 3),
                          Expanded(
                            child: Text(
                              description,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                              style: const TextStyle(color: Color(0xFF092E2D), fontSize: 12),
                            ),
                          ),
                          Text(
                            'Size: ${size is num ? _humanBytes(size) : 'Unknown'}',
                            style: const TextStyle(fontSize: 12, color: Color(0xFF153E3D)),
                          ),
                          const SizedBox(height: 3),
                          Row(
                            children: [
                              Icon(
                                compatibility == 'Compatible'
                                    ? Icons.check_circle_outline
                                    : compatibility == 'Incompatible'
                                        ? Icons.cancel_outlined
                                        : Icons.help_outline,
                                size: 15,
                                color: borderColor,
                              ),
                              const SizedBox(width: 5),
                              Expanded(
                                child: Text(
                                  compatibility,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                  style: TextStyle(fontSize: 11, color: borderColor, fontWeight: FontWeight.w700),
                                ),
                              ),
                              IconTheme(
                                data: const IconThemeData(color: Color(0xFF003F3B)),
                                child: DefaultTextStyle(
                                  style: const TextStyle(color: Color(0xFF003F3B), fontSize: 12),
                                  child: actionBuilder(model),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  );
                },
              );
            },
          ),
          if (pageCount > 1) ...[
            const SizedBox(height: 16),
            Row(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                IconButton(
                  tooltip: 'Previous page',
                  onPressed: safePage > 0 ? () => onPageChanged(safePage - 1) : null,
                  icon: const Icon(Icons.chevron_left),
                ),
                Text(
                  'Page ${safePage + 1} of $pageCount · ${models.length} models',
                  style: const TextStyle(color: Color(0xFF073D3A), fontWeight: FontWeight.w600),
                ),
                IconButton(
                  tooltip: 'Next page',
                  onPressed: safePage + 1 < pageCount ? () => onPageChanged(safePage + 1) : null,
                  icon: const Icon(Icons.chevron_right),
                ),
              ],
            ),
          ],
        ],
      ],
    );
  }

  Widget _modelImageFallback(Color background) => CustomPaint(
        painter: _CyberpunkModelArtworkPainter(baseColor: background),
        child: const SizedBox.expand(),
      );

  List<Map<String, dynamic>> get _downloadedModelCards => [
        ..._managedModels,
        ..._localOllamaModels.map((model) => {
              ...model,
              'source_kind': 'Ollama installed',
            }),
      ];

  Widget _downloadedModelsSection() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (_ollamaPullMessage != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(_ollamaPullMessage!, style: const TextStyle(color: Color(0xFF087A4B), fontWeight: FontWeight.w600)),
          ),
        if (_ollamaPullError != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: Text(_ollamaPullError!, style: const TextStyle(color: Color(0xFF9A343D), fontWeight: FontWeight.w600)),
          ),
        _modelCardsGrid(
          models: _downloadedModelCards,
          page: _downloadedModelsPage,
          onPageChanged: (page) => setState(() => _downloadedModelsPage = page),
          emptyMessage: 'No managed GGUF models yet. Use Load model from this computer or choose a verified artifact in Discovery Models.',
          actionBuilder: (model) {
            final path = model['path'];
            if (path is! String) {
              return const Text('Installed in Ollama', style: TextStyle(fontSize: 11, color: MyAgentTokens.textSecondary));
            }
            return TextButton.icon(
              onPressed: _generating ? null : () => setState(() {
                _selectedModelPath = path;
                _generationResponse = null;
                _generationError = null;
              }),
              icon: const Icon(Icons.play_arrow, size: 16),
              label: const Text('Select'),
            );
          },
        ),
      ],
    );
  }

  Widget _onlineModelCatalogSection() {
    final detail = _onlineModelDetail;
    final files = detail?['gguf_files'] is List
        ? (detail!['gguf_files'] as List).whereType<Map>().map((raw) => Map<String, dynamic>.from(raw)).toList()
        : const <Map<String, dynamic>>[];
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      const SizedBox(height: 2),
      TextField(
        controller: _catalogQueryController,
        enabled: !_searchingOnlineModels,
        decoration: const InputDecoration(labelText: 'Model search', hintText: 'small instruct, llama, qwen…'),
        onSubmitted: (_) => _searchOnlineModels(),
      ),
      const SizedBox(height: 8),
      Wrap(spacing: 8, runSpacing: 8, children: [
        OutlinedButton.icon(
          onPressed: _searchingOnlineModels ? null : _searchOnlineModels,
          icon: _searchingOnlineModels
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.search),
          label: Text(_searchingOnlineModels ? 'Searching…' : 'Search catalog'),
        ),
        OutlinedButton.icon(
          onPressed: _loadingRecommendations ? null : _loadModelRecommendations,
          icon: _loadingRecommendations
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.recommend_outlined),
          label: const Text('Recommend for this device'),
        ),
      ]),
      if (_catalogError != null) ...[
        const SizedBox(height: 8),
        Text(_catalogError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_onlineModels.isNotEmpty) ...[
        const Divider(height: 24),
        _modelCardsGrid(
          models: _onlineModels,
          page: 0,
          onPageChanged: (_) {},
          emptyMessage: 'No discovery results. Search the selected library.',
          actionBuilder: (model) {
            final modelId = model['model_id']?.toString() ?? '';
            return Wrap(
              alignment: WrapAlignment.end,
              spacing: 4,
              children: [
                if (_catalogSource == 'hugging_face')
                  TextButton.icon(
                    onPressed: modelId.isEmpty ? null : () => _showOnlineModelDetail(modelId),
                    icon: _loadingOnlineDetailModelId == modelId
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.folder_open_outlined, size: 16),
                    label: Text(_loadingOnlineDetailModelId == modelId ? 'Loading files…' : 'View GGUF files'),
                  )
                else
                  TextButton.icon(
                    onPressed: _pullingOllamaModel || modelId.isEmpty
                        ? null
                        : () => _pullOllamaModel(modelOverride: modelId),
                    icon: _pullingOllamaModel
                        ? const SizedBox(width: 14, height: 14, child: CircularProgressIndicator(strokeWidth: 2))
                        : const Icon(Icons.download_outlined, size: 16),
                    label: Text(_pullingOllamaModel ? 'Downloading…' : 'Download'),
                  ),
              ],
            );
          },
        ),
        if (_pullingOllamaModel || _ollamaPullError != null || _ollamaPullMessage != null) ...[
          const SizedBox(height: 12),
          if (_pullingOllamaModel)
            const Row(
              children: [
                SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                SizedBox(width: 10),
                Expanded(child: Text('Downloading through the local Ollama service. Large models may take several minutes.')),
              ],
            ),
          if (_ollamaPullMessage != null)
            Text(_ollamaPullMessage!, style: const TextStyle(color: Color(0xFF087A4B), fontWeight: FontWeight.w600)),
          if (_ollamaPullError != null)
            Text(_ollamaPullError!, style: const TextStyle(color: Color(0xFF9A343D), fontWeight: FontWeight.w600)),
        ],
        if (_onlineModels.isNotEmpty || _discoveryModelsPage > 0) ...[
          const SizedBox(height: 16),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              OutlinedButton.icon(
                onPressed: _searchingOnlineModels || _discoveryModelsPage == 0
                    ? null
                    : () => _searchOnlineModels(page: _discoveryModelsPage - 1),
                icon: const Icon(Icons.chevron_left),
                label: const Text('Previous'),
              ),
              const SizedBox(width: 16),
              Text('Page ' + (_discoveryModelsPage + 1).toString(), style: const TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(width: 16),
              OutlinedButton.icon(
                onPressed: _searchingOnlineModels || !_discoveryHasNextPage
                    ? null
                    : () => _searchOnlineModels(page: _discoveryModelsPage + 1),
                icon: const Icon(Icons.chevron_right),
                label: const Text('Next 8 models'),
              ),
            ],
          ),
        ],
      ],
      if (_loadingOnlineDetailModelId != null) const LinearProgressIndicator(),
      if (detail != null) ...[
        const Divider(height: 24),
        Text('${detail['model_id']} details', style: const TextStyle(fontWeight: FontWeight.w700)),
        _statusRow('Pinned revision', detail['revision'].toString()),
        _statusRow('License', detail['license_id']?.toString() ?? 'Not provided'),
        _statusRow('Task', detail['pipeline_tag']?.toString() ?? 'Not specified'),
        _statusRow('Downloads', detail['downloads']?.toString() ?? 'Unknown'),
        _statusRow('Source', detail['source_url']?.toString() ?? 'Unavailable'),
        _statusRow('Provenance', detail['provenance_url']?.toString() ?? 'Unavailable'),
        if (detail['description'] is String)
          Padding(padding: const EdgeInsets.symmetric(vertical: 8), child: Text(detail['description'] as String)),
        if (files.isEmpty) const Text('No GGUF files were listed for this revision.'),
        ...files.map((file) => ListTile(
          contentPadding: EdgeInsets.zero,
          title: Text(file['filename'].toString()),
          subtitle: Text('Size: ${_humanBytes(file['size_bytes'])} · SHA-256: ${file['sha256']?.toString() ?? 'not provided'}'),
          trailing: FilledButton.tonalIcon(
            onPressed: file['downloadable'] == true ? () => _selectCatalogArtifact(detail, file) : null,
            icon: const Icon(Icons.check_circle_outline, size: 18),
            label: const Text('Select file'),
          ),
        )),
        const Text(
          'Resource estimates are advisory. Actual memory use depends on quantization, context length and runtime overhead.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        ),
      ],
      if (_recommendedModels.isNotEmpty) ...[
        const Divider(height: 24),
        const Text('Device-aware recommendations (advisory)', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        _modelCardsGrid(
          models: _recommendedModels.map((model) {
            final artifact = model['recommended_artifact'] is Map
                ? Map<String, dynamic>.from(model['recommended_artifact'] as Map)
                : const <String, dynamic>{};
            return <String, dynamic>{
              ...model,
              'size_bytes': artifact['size_bytes'],
              'description': model['description'] is String
                  ? model['description']
                  : 'Recommendation is advisory; resource estimates are not a guarantee of successful execution.',
              // Recommendation is advisory and is not a complete runtime
              // compatibility verdict. Preserve unknown unless the backend
              // explicitly supplies a compatibility result.
              'compatibility_status': model['compatibility_status'] ?? 'unknown',
              if (model['compatibility'] is Map)
                'compatibility': model['compatibility'],
            };
          }).toList(growable: false),
          page: _recommendationsPage,
          onPageChanged: (page) => setState(() => _recommendationsPage = page),
          emptyMessage: 'No recommendations available.',
          actionBuilder: (model) => IconButton(
            tooltip: 'View details',
            onPressed: () => _showOnlineModelDetail(model['model_id'].toString()),
            icon: const Icon(Icons.info_outline),
          ),
        ),
      ],
    ]);
  }
  Widget _huggingFaceDownloadSection() {
    final review = _reviewedArtifact;
    final reviewComplete = review?['review_metadata_complete'] == true;
    final modelStorageReady = _managedStorage?['model_root_ready'] == true;
    return _section('Download a model artifact', [
      const Text(
        'Downloads one selected file from a pinned Hugging Face commit. After digest verification, add the downloaded GGUF through Settings → Providers → Add Local AI Providers, then select it in the main chat composer. A configured compatible llama.cpp executable is still required.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      if (!modelStorageReady) ...[
        const SizedBox(height: 8),
        const Text(
          'Set up app-managed storage above before downloading. Model downloads stay disabled until the private model directory is ready.',
          style: TextStyle(color: MyAgentTokens.warning),
        ),
      ],
      const SizedBox(height: 12),
      TextField(
        key: const ValueKey<String>('hf-model-repo-id'),
        controller: _repoController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Repository ID', hintText: 'organization/model'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-revision'),
        controller: _revisionController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Immutable commit SHA', hintText: '40-character commit SHA'),
        autocorrect: false,
      ),
      const SizedBox(height: 8),
      TextField(
        key: const ValueKey<String>('hf-model-filename'),
        controller: _filenameController,
        enabled: !_reviewingArtifact && !_downloadingArtifact,
        onChanged: (_) => _invalidateArtifactReview(),
        decoration: const InputDecoration(labelText: 'Exact artifact filename', hintText: 'model.gguf'),
        autocorrect: false,
      ),
      const SizedBox(height: 12),
      Align(
        alignment: Alignment.centerLeft,
        child: OutlinedButton.icon(
          key: const ValueKey<String>('hf-model-review-button'),
          onPressed: _reviewingArtifact || _downloadingArtifact ? null : _reviewArtifact,
          icon: _reviewingArtifact
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.fact_check_outlined),
          label: Text(_reviewingArtifact ? 'Reviewing source…' : 'Review source metadata'),
        ),
      ),
      if (review != null) ...[
        const Divider(height: 24),
        _statusRow('Pinned repository', '${review['model_id']}'),
        _statusRow('Commit SHA', '${review['revision']}'),
        _statusRow('Filename', '${review['artifact_filename']}'),
        _statusRow('Expected SHA-256', '${review['expected_sha256'] ?? 'Unavailable'}'),
        _statusRow('License', '${review['license_id'] ?? 'Not provided'}'),
        _statusRow('Source', '${review['source_url'] ?? 'Unavailable'}'),
        _statusRow('Provenance', '${review['provenance_url'] ?? 'Unavailable'}'),
        if (reviewComplete)
          CheckboxListTile(
            key: const ValueKey<String>('hf-model-download-consent'),
            contentPadding: EdgeInsets.zero,
            value: _downloadConsent,
            onChanged: _downloadingArtifact ? null : (value) => setState(() => _downloadConsent = value == true),
            title: const Text('I reviewed this exact artifact and explicitly consent to downloading it.'),
            subtitle: const Text('The backend rechecks the pinned source metadata and digest before saving.'),
            controlAffinity: ListTileControlAffinity.leading,
          )
        else
          const Text(
            'Source review is incomplete. Download is disabled because a verified SHA-256 or required metadata is missing.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        if (_downloadingArtifact)
          Row(
            children: [
              SizedBox(
                width: 48,
                height: 48,
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    CircularProgressIndicator(
                      value: _artifactDownloadProgressPercent == null
                          ? null
                          : _artifactDownloadProgressPercent! / 100,
                      strokeWidth: 3,
                    ),
                    IconButton(
                      tooltip: _cancellingArtifactDownload ? 'Cancelling download' : 'Stop download',
                      onPressed: _cancellingArtifactDownload ? null : _cancelReviewedArtifactDownload,
                      icon: const Icon(Icons.stop_circle_outlined, size: 22),
                      padding: EdgeInsets.zero,
                      constraints: const BoxConstraints.tightFor(width: 32, height: 32),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  _artifactDownloadProgressPercent == null
                      ? 'Downloading… ${_humanBytes(_artifactDownloadBytesReceived)} received'
                      : 'Downloading… ${_artifactDownloadProgressPercent}% '
                          '(${_humanBytes(_artifactDownloadBytesReceived)} / ${_humanBytes(_artifactDownloadTotalBytes)})',
                ),
              ),
            ],
          )
        else
          Align(
            alignment: Alignment.centerLeft,
            child: FilledButton.icon(
              key: const ValueKey<String>('hf-model-download-button'),
              onPressed: modelStorageReady && reviewComplete && _downloadConsent
                  ? _downloadReviewedArtifact
                  : null,
              icon: const Icon(Icons.download_outlined),
              label: const Text('Download reviewed artifact'),
            ),
          ),
      ],
      if (_artifactMessage != null) ...[
        const SizedBox(height: 8),
        Text(_artifactMessage!, style: const TextStyle(color: MyAgentTokens.textSecondary)),
      ],
      if (_artifactError != null) ...[
        const SizedBox(height: 8),
        Text(_artifactError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
    ]);
  }

  Future<void> _refreshLocalOllamaModels() async {
    if (_checkingLocalOllama) return;
    setState(() {
      _checkingLocalOllama = true;
      _localOllamaError = null;
    });
    try {
      final models = await NativeInferenceService.listLocalOllamaModels();
      if (!mounted) return;
      setState(() => _localOllamaModels = models);
    } catch (exception) {
      if (!mounted) return;
      setState(() {
        _localOllamaModels = const [];
        _localOllamaError = exception.toString();
      });
    } finally {
      if (mounted) setState(() => _checkingLocalOllama = false);
    }
  }

  Future<void> _refreshManagedModels({String? preferredPath}) async {
    if (_loadingModels) return;
    setState(() => _loadingModels = true);
    try {
      final models = await NativeInferenceService.listManagedGgufModels();
      if (!mounted) return;
      final availablePaths = models
          .map((model) => model['path'])
          .whereType<String>()
          .toSet();
      setState(() {
        _managedModels = models;
        if (preferredPath != null && availablePaths.contains(preferredPath)) {
          _selectedModelPath = preferredPath;
        } else if (_selectedModelPath == null || !availablePaths.contains(_selectedModelPath)) {
          _selectedModelPath = models.isEmpty ? null : models.first['path'] as String?;
        }
        _generationError = null;
      });
    } catch (exception) {
      if (!mounted) return;
      setState(() => _generationError = exception.toString());
    } finally {
      if (mounted) setState(() => _loadingModels = false);
    }
  }

  Future<void> _runLocalPrompt() async {
    final modelPath = _selectedModelPath;
    final prompt = _promptController.text.trim();
    if (_generating || modelPath == null || prompt.isEmpty) return;
    setState(() {
      _generating = true;
      _generationError = null;
      _generationResponse = null;
    });
    try {
      final processorCount = Platform.numberOfProcessors.clamp(1, 64);
      final threads = ((processorCount * _hardwareBudgetPercent) / 100).round().clamp(1, 64);
      final system = status?['system'] is Map ? status!['system'] as Map : const {};
      final gpuLayers = _hardwareTarget == 'cpu' ? 0 : _hardwareTarget == 'gpu' ? _gpuLayers : (system['metal_supported'] == true ? 999 : 0);
      final contextSize = _responseProfile == 'fast' ? 2048 : _contextSize;
      final maxTokens = _responseProfile == 'fast' ? 256 : _responseProfile == 'reasoning' ? 1024 : 512;
      final result = await NativeInferenceService.generateWithLocalGGUF(
        modelPath: modelPath,
        prompt: prompt,
        maxTokens: maxTokens,
        threads: threads,
        gpuLayers: gpuLayers,
        contextSize: contextSize,
      );
      if (!mounted) return;
      setState(() => _generationResponse = result['response'] as String);
      // The backend records generation verification only after a non-empty
      // response. Refresh its lifecycle state so the readiness label updates.
      await _refresh();
    } catch (exception) {
      if (!mounted) return;
      setState(() => _generationError = exception.toString());
    } finally {
      if (mounted) setState(() => _generating = false);
    }
  }

  Widget _localPromptSection({required bool runtimeVerified}) {
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      const Text(
        'Choose a GGUF model in app-managed storage and send a prompt without leaving this screen. This uses the already-configured local runtime; it does not download or install runtime dependencies.',
        style: TextStyle(color: MyAgentTokens.textSecondary),
      ),
      const SizedBox(height: 10),
      if (_loadingModels)
        const LinearProgressIndicator()
      else if (_managedModels.isEmpty)
        const Text(
          'No downloaded GGUF models found. Complete a verified model download above or select a local GGUF file through the existing provider flow.',
          style: TextStyle(color: MyAgentTokens.textSecondary),
        )
      else
        DropdownButtonFormField<String>(
          key: const ValueKey<String>('native-inference-local-model-selector'),
          initialValue: _selectedModelPath,
          isExpanded: true,
          decoration: const InputDecoration(labelText: 'Downloaded GGUF model'),
          items: _managedModels.map((model) {
            final path = model['path'] as String;
            final name = model['model_id'] as String;
            return DropdownMenuItem<String>(
              value: path,
              child: Text('$name · ${_humanBytes(model['size_bytes'])}', overflow: TextOverflow.ellipsis),
            );
          }).toList(growable: false),
          onChanged: _generating ? null : (value) => setState(() {
            _selectedModelPath = value;
            _generationResponse = null;
            _generationError = null;
          }),
        ),
      const SizedBox(height: 10),
      TextField(
        key: const ValueKey<String>('native-inference-local-prompt'),
        controller: _promptController,
        minLines: 3,
        maxLines: 8,
        enabled: !_generating,
        onChanged: (_) => setState(() {}),
        decoration: const InputDecoration(
          labelText: 'Prompt',
          hintText: 'Ask the selected local model something…',
          border: OutlineInputBorder(),
        ),
      ),
      const SizedBox(height: 10),
      Align(
        alignment: Alignment.centerLeft,
        child: FilledButton.icon(
          key: const ValueKey<String>('native-inference-run-local-prompt'),
          onPressed: !_generating && runtimeVerified && _selectedModelPath != null &&
                  _promptController.text.trim().isNotEmpty
              ? _runLocalPrompt
              : null,
          icon: _generating
              ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.chat_bubble_outline),
          label: Text(_generating ? 'Generating…' : 'Send prompt'),
        ),
      ),
      if (!runtimeVerified)
        const Padding(
          padding: EdgeInsets.only(top: 8),
          child: Text(
            'A compatible local inference runtime is not currently available. Runtime acquisition remains disabled until trust and installer safety gates pass.',
            style: TextStyle(color: MyAgentTokens.warning),
          ),
        ),
      if (_generationError != null) ...[
        const SizedBox(height: 8),
        Text(_generationError!, style: const TextStyle(color: MyAgentTokens.danger)),
      ],
      if (_generationResponse != null) ...[
        const Divider(height: 24),
        const Text('Model response', style: TextStyle(fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        SelectableText(_generationResponse!),
      ],
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton.icon(
          onPressed: _loadingModels || _generating ? null : _refreshManagedModels,
          icon: const Icon(Icons.refresh),
          label: const Text('Refresh downloaded models'),
        ),
      ),
    ]);
  }

  Widget _hardwareTuningSection({required Map<String, dynamic> system}) {
    final metalSupported = system['metal_supported'] == true;
    final processorCount = Platform.numberOfProcessors.clamp(1, 64);
    final threads = ((processorCount * _hardwareBudgetPercent) / 100).round().clamp(1, 64);
    final gpuLayers = _hardwareTarget == 'cpu' ? 0 : _hardwareTarget == 'gpu' ? _gpuLayers : (metalSupported ? 999 : 0);
    final contextSize = _responseProfile == 'fast' ? 2048 : _contextSize;
    final maxTokens = _responseProfile == 'fast' ? 256 : _responseProfile == 'reasoning' ? 1024 : 512;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      _section('Hardware target', [
        _statusRow('Processor', (system['processor'] ?? 'Unknown').toString()),
        _statusRow('Accelerator', (system['accelerator'] ?? 'Not detected').toString()),
        _statusRow('Metal support', metalSupported ? 'Detected by backend' : 'Not reported by backend', color: metalSupported ? const Color(0xFF087A4B) : const Color(0xFF8B6411)),
        const SizedBox(height: 10),
        DropdownButtonFormField<String>(
          value: _hardwareTarget,
          decoration: const InputDecoration(labelText: 'Inference hardware', border: OutlineInputBorder()),
          items: const [
            DropdownMenuItem(value: 'auto', child: Text('Automatic (recommended)')),
            DropdownMenuItem(value: 'cpu', child: Text('CPU only')),
            DropdownMenuItem(value: 'gpu', child: Text('GPU / Metal offload layers')),
          ],
          onChanged: _generating ? null : (value) => setState(() => _hardwareTarget = value ?? 'auto'),
        ),
        if (_hardwareTarget == 'gpu' && !metalSupported)
          const Padding(padding: EdgeInsets.only(top: 8), child: Text('The backend has not reported Metal support. GPU offload is not confirmed on this device.', style: TextStyle(color: Color(0xFF8B6411)))),
        if (_hardwareTarget == 'gpu') ...[
          const SizedBox(height: 10),
          Text('GPU offload layers: ' + _gpuLayers.toString()),
          Slider(value: _gpuLayers.toDouble(), min: 1, max: 999, divisions: 998, label: _gpuLayers.toString(), onChanged: _generating ? null : (value) => setState(() => _gpuLayers = value.round())),
        ],
        const Text('Engine installation is intentionally unavailable in this build. This panel configures the existing bundled llama.cpp runtime; it does not install drivers or third-party engines.', style: TextStyle(color: Color(0xFF174A47), fontSize: 13)),
      ]),
      _section('Resource budget', [
        Text('CPU thread budget: ' + _hardwareBudgetPercent.toString() + '% · ' + threads.toString() + ' of ' + processorCount.toString() + ' logical processors'),
        Slider(value: _hardwareBudgetPercent.toDouble(), min: 10, max: 100, divisions: 18, label: _hardwareBudgetPercent.toString() + '%', onChanged: _generating ? null : (value) => setState(() => _hardwareBudgetPercent = value.round())),
        const Text('Approximate thread allocation, not an operating-system CPU quota. GPU memory and total system load can still limit performance.', style: TextStyle(color: Color(0xFF174A47), fontSize: 13)),
        const SizedBox(height: 10),
        Text('Context window: ' + _contextSize.toString() + ' tokens'),
        Slider(value: _contextSize.toDouble(), min: 512, max: 16384, divisions: 31, label: _contextSize.toString(), onChanged: _generating ? null : (value) => setState(() => _contextSize = value.round())),
      ]),
      _section('Response behavior', [
        DropdownButtonFormField<String>(
          value: _responseProfile,
          decoration: const InputDecoration(labelText: 'Optimization profile', border: OutlineInputBorder()),
          items: const [
            DropdownMenuItem(value: 'fast', child: Text('Fast response · lower token budget')),
            DropdownMenuItem(value: 'balanced', child: Text('Balanced · default')),
            DropdownMenuItem(value: 'reasoning', child: Text('Complex reasoning · larger token budget')),
          ],
          onChanged: _generating ? null : (value) => setState(() => _responseProfile = value ?? 'balanced'),
        ),
        const SizedBox(height: 8),
        _statusRow('Max generated tokens', maxTokens.toString()),
        _statusRow('Applied threads', threads.toString()),
        _statusRow('Applied GPU layers', gpuLayers.toString()),
        _statusRow('Applied context size', contextSize.toString()),
        const SizedBox(height: 8),
        const Text('These settings are sent to llama.cpp for the next GGUF generation request. Ollama models use a separate runtime and are not controlled by these GGUF-specific parameters.', style: TextStyle(color: Color(0xFF174A47), fontSize: 13)),
      ]),
    ]);
  }

  String _humanBytes(dynamic raw) {
    if (raw is! num || raw < 0) return 'Unknown';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    var value = raw.toDouble();
    var unit = 0;
    while (value >= 1024 && unit < units.length - 1) {
      value /= 1024;
      unit++;
    }
    return '${value.toStringAsFixed(unit == 0 ? 0 : 1)} ${units[unit]}';
  }

  Widget _statusRow(String label, String value, {Color? color}) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 7),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(
              flex: 2,
              child: Text(
                label,
                style: const TextStyle(color: Color(0xFF174A47), fontWeight: FontWeight.w600),
              ),
            ),
            const SizedBox(width: 16),
            Expanded(
              flex: 3,
              child: SelectableText(
                value,
                style: TextStyle(color: color == null ? const Color(0xFF031C1D) : color, fontWeight: FontWeight.w500),
              ),
            ),
          ],
        ),
      );

  Widget _statusGrid(List<Widget> rows) => LayoutBuilder(
        builder: (context, constraints) {
          final columns = constraints.maxWidth >= 760 ? 2 : 1;
          return GridView.count(
            crossAxisCount: columns,
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            crossAxisSpacing: 34,
            mainAxisSpacing: 2,
            childAspectRatio: columns == 2 ? 10.5 : 5.8,
            children: rows,
          );
        },
      );

  Widget _section(String title, List<Widget> children) => Padding(
        padding: const EdgeInsets.only(bottom: 28),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.only(left: 2, bottom: 16),
              child: Text(
                title,
                style: const TextStyle(
                  color: Color(0xFF031C1D),
                  fontSize: 22,
                  fontWeight: FontWeight.w800,
                  letterSpacing: -0.35,
                ),
              ),
            ),
            ...children,
          ],
        ),
      );

  Widget _systemAndEnginesSection({required Map<String, dynamic> runtime, required Map<String, dynamic> system, required bool runtimeVerified, required bool runtimeReady, required bool acquisitionEnabled}) {
    return     _section('System & Inference Engines', [
      if (error != null) ...[
        Text(error!, style: const TextStyle(color: MyAgentTokens.danger)),
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: OutlinedButton.icon(
            onPressed: loading ? null : _refresh,
            icon: const Icon(Icons.refresh),
            label: const Text('Retry'),
          ),
        ),
        const Divider(height: 28),
      ],
      const Text('Runtime status', style: TextStyle(fontWeight: FontWeight.w700)),
      const SizedBox(height: 8),
      _statusGrid([
        _statusRow(
          'Runtime',
          runtimeReady
              ? 'Ready for generation'
              : runtimeVerified
                  ? 'Verified; generation not yet proven'
                  : 'Not bundled/verified',
          color: runtimeReady || runtimeVerified
              ? const Color(0xFF078A50)
              : const Color(0xFF9B5C00),
        ),
      _statusRow('Runtime reason', '${runtime['reason_code'] ?? 'UNKNOWN'}'),
      if (runtime['reason'] is String)
        _statusRow('Details', runtime['reason'] as String),
      _statusRow(
        'GGUF runtime',
        runtimeReady
            ? 'Real generation smoke test passed'
            : runtimeVerified
                ? 'Integrity verified; real generation pending'
                : 'Bundled engine verification pending',
        color: runtimeReady ? MyAgentTokens.success : MyAgentTokens.warning,
      ),
      _statusRow(
        'Engine downloads',
        acquisitionEnabled ? 'Enabled' : 'Disabled by design',
        color: acquisitionEnabled ? MyAgentTokens.success : MyAgentTokens.warning,
      ),
      _statusRow(
        'Ollama service',
        _checkingLocalOllama
            ? 'Checking local service…'
            : _localOllamaError != null
                ? 'Not reachable'
                : 'Available (${_localOllamaModels.length} model(s))',
        color: !_checkingLocalOllama && _localOllamaError == null
            ? MyAgentTokens.success
            : MyAgentTokens.warning,
      ),
      if (_localOllamaModels.isNotEmpty)
        _statusRow(
          'Installed Ollama models',
          _localOllamaModels.map((model) => model['model_id']).join(', '),
        ),
      ]),
      const Divider(height: 28),
      const Text('Device specifications', style: TextStyle(fontWeight: FontWeight.w700)),
      const SizedBox(height: 8),
      _statusGrid([
        _statusRow('Operating system', '${system['os_name'] ?? 'Unknown'}'),
        _statusRow('Available storage on app volume', _humanBytes(system['available_storage_bytes'])),
        _statusRow('Architecture', '${system['architecture'] ?? 'Unknown'}'),
        _statusRow('Processor / Accelerator', '${system['processor'] ?? system['accelerator'] ?? 'Unknown'}'),
        _statusRow('Installed RAM', _humanBytes(system['total_ram_bytes'])),
        _statusRow('Bundled engine', runtimeVerified
            ? 'GGUF / llama.cpp'
            : _checkingLocalOllama
                ? 'Checking local Ollama…'
                : _localOllamaError == null
                    ? 'Ollama reachable'
                    : 'No verified bundled runtime; Ollama not reachable',
            color: runtimeVerified || (!_checkingLocalOllama && _localOllamaError == null)
                ? const Color(0xFF078A50)
                : const Color(0xFF9B5C00)),
        _statusRow('Available RAM', _humanBytes(system['available_ram_bytes'])),
        _statusRow('Accelerator', '${system['accelerator'] ?? 'Not detected'}'),
        _statusRow('Reported accelerator memory (total)', _humanBytes(system['accelerator_memory_bytes'])),
        _statusRow('Available accelerator memory', _humanBytes(system['available_device_memory_bytes'])),
      ]),
      const SizedBox(height: 14),
      const BundledInferenceEnginesSection(),
    ]);
  }

  int _selectedNavigationIndex = 2;
  int _hardwareBudgetPercent = 70;
  int _gpuLayers = 32;
  int _contextSize = 4096;
  String _hardwareTarget = 'auto';
  String _responseProfile = 'balanced';

  Widget _navigationRail() {
    const labels = <String>[
      'System & Inference Engines',
      'Model Storage',
      'Discovery Models',
      'Downloaded Models',
      'Hardware & Model Tuning',
    ];
    return Container(
      width: 92,
      padding: const EdgeInsets.only(top: 42),
      child: Column(
        children: [
          for (var index = 0; index < labels.length; index++) ...[
            Tooltip(
              message: labels[index],
              child: Semantics(
                button: true,
                selected: _selectedNavigationIndex == index,
                label: labels[index],
                child: InkWell(
                  customBorder: const CircleBorder(),
                  onTap: () => setState(() => _selectedNavigationIndex = index),
                  child: AnimatedContainer(
                    duration: const Duration(milliseconds: 160),
                    width: 58,
                    height: 58,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: _selectedNavigationIndex == index
                          ? const Color(0xFF00C4D0)
                          : const Color(0xFFD9DEDE),
                      border: _selectedNavigationIndex == index
                          ? Border.all(color: const Color(0x5500E6E2), width: 2)
                          : null,
                    ),
                  ),
                ),
              ),
            ),
            if (index != labels.length - 1) const SizedBox(height: 34),
          ],
        ],
      ),
    );
  }

  Widget _pageHeading(String title, {Widget? trailing}) => Padding(
        padding: const EdgeInsets.only(bottom: 30),
        child: Row(
          children: [
            Expanded(
              child: Text(title, style: const TextStyle(
                color: Color(0xFF031C1D), fontSize: 27,
                fontWeight: FontWeight.w800, letterSpacing: -0.5,
              )),
            ),
            if (trailing != null) trailing,
          ],
        ),
      );

  Widget _pageContent({required Map<String, dynamic> runtime, required Map<String, dynamic> system, required bool runtimeVerified, required bool runtimeReady, required bool acquisitionEnabled}) {
    switch (_selectedNavigationIndex) {
      case 0:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          const SizedBox(height: 0),
          _systemAndEnginesSection(runtime: runtime, system: system, runtimeVerified: runtimeVerified, runtimeReady: runtimeReady, acquisitionEnabled: acquisitionEnabled),
        ]);
      case 1:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Model Storage'),
          _managedStorageSection(),
        ]);
      case 2:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Discovery models', trailing: _providerPills()),
          _onlineModelCatalogSection(),
          if (_catalogSource == 'hugging_face' && _repoController.text.trim().isNotEmpty)
            _huggingFaceDownloadSection(),
        ]);
      case 3:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Downloaded models'),
          _downloadedModelsSection(),
          _section('Try a local model', [_localPromptSection(runtimeVerified: runtimeVerified)]),
        ]);
      default:
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          _pageHeading('Hardware & Model Tuning'),
          _hardwareTuningSection(system: system),
        ]);
    }
  }

  Widget _providerPills() => SegmentedButton<String>(
        showSelectedIcon: false,
        style: SegmentedButton.styleFrom(
          backgroundColor: const Color(0xFF007A6E),
          foregroundColor: Colors.white,
          selectedForegroundColor: Colors.white,
          selectedBackgroundColor: const Color(0xFF005F56),
          side: BorderSide.none,
          textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
          padding: const EdgeInsets.symmetric(horizontal: 22, vertical: 17),
        ),
        segments: const [
          ButtonSegment(value: 'hugging_face', label: Text('Hugging Face')),
          ButtonSegment(value: 'ollama', label: Text('Ollama Library')),
        ],
        selected: {_catalogSource},
        onSelectionChanged: _searchingOnlineModels ? null : (selection) {
          setState(() {
            _catalogSource = selection.first;
            _onlineModels = const [];
            _discoveryModelsPage = 0;
            _discoveryHasNextPage = false;
            _recommendationsPage = 0;
            _onlineModelDetail = null;
          });
          if (_catalogQueryController.text.trim().length >= 2) _searchOnlineModels();
        },
      );

  @override
  Widget build(BuildContext context) {
    final runtime = status?['runtime'] is Map
        ? Map<String, dynamic>.from(status!['runtime'] as Map)
        : const <String, dynamic>{};
    final system = status?['system'] is Map
        ? Map<String, dynamic>.from(status!['system'] as Map)
        : const <String, dynamic>{};
    final runtimeVerified = runtime['supported'] == true;
    final runtimeReady = runtime['ready_for_generation'] == true;
    final acquisitionEnabled = status?['runtime_acquisition_enabled'] == true;

    return Theme(
      data: Theme.of(context).copyWith(
        brightness: Brightness.light,
        scaffoldBackgroundColor: Colors.transparent,
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF00BEB7), brightness: Brightness.light),
        textTheme: Theme.of(context).textTheme.apply(bodyColor: const Color(0xFF031C1D), displayColor: const Color(0xFF031C1D)),
      ),
      child: MyAgentBackdrop(
        child: Scaffold(
          backgroundColor: Colors.transparent,
          body: SafeArea(
            child: loading && status == null
                ? const Center(child: CircularProgressIndicator())
                : Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _navigationRail(),
                      Expanded(
                        child: LayoutBuilder(builder: (context, constraints) {
                          return SingleChildScrollView(
                            padding: EdgeInsets.fromLTRB(
                              constraints.maxWidth > 1150 ? 48 : 28,
                              18,
                              constraints.maxWidth > 1150 ? 50 : 28,
                              40,
                            ),
                            child: Center(
                              child: ConstrainedBox(
                                constraints: const BoxConstraints(maxWidth: 1450),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.stretch,
                                  children: [
                                    Align(
                                      alignment: Alignment.centerLeft,
                                      child: TextButton.icon(
                                        key: const ValueKey<String>('local-ai-setup-back-button'),
                                        onPressed: () => Navigator.of(context).maybePop(),
                                        icon: const Icon(Icons.arrow_back_rounded),
                                        label: const Text('Back to MyAgent'),
                                        style: TextButton.styleFrom(
                                          foregroundColor: MyAgentTokens.textPrimary,
                                          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
                                        ),
                                      ),
                                    ),
                                    const SizedBox(height: 8),
                                    _pageContent(
                                      runtime: runtime,
                                      system: system,
                                      runtimeVerified: runtimeVerified,
                                      runtimeReady: runtimeReady,
                                      acquisitionEnabled: acquisitionEnabled,
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          );
                        }),
                      ),
                    ],
                  ),
          ),
        ),
      ),
    );
  }
}


/// A local, dependency-free neon thumbnail used when a catalog does not supply
/// an image. It keeps the reference's cyan/magenta cyberpunk language without
/// inventing a remote URL or making a network request.
