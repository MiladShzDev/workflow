import 'package:flutter/material.dart';
import 'package:file_picker/file_picker.dart';
import 'package:provider/provider.dart';

import '../design_system/myagent_components.dart';
import '../services/provider_definition_service.dart';
import '../services/native_inference_service.dart';
import '../services/provider_service.dart';
import '../services/web_provider_catalog.dart';
import '../services/workspace_service.dart';
import 'capability_profile_screen.dart';
import 'native_inference_screen.dart';
import '../webviews/ai_webview_manager.dart';
import '../design_system/myagent_tokens.dart';

class ProviderPanel extends StatefulWidget {
  final Future<List<WebProviderCatalogEntry>> Function() catalogLoader;

  const ProviderPanel({
    super.key,
    this.catalogLoader = WebProviderCatalog.load,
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
  String? requestError;
  bool sending = false;
  bool loadingProviders = true;
  String? loadError;
  String? workspacePath;
  bool updatingWorkspace = false;

  @override
  void initState() {
    super.initState();
    manager = context.read<AIWebViewManager>();
    manager.addListener(_onRuntimeChanged);
    _initializeProviderPanel();
    _loadWorkspaceLocation();
  }

  Future<void> _loadWorkspaceLocation() async {
    final config = await WorkspaceService.getWorkspaceConfig();
    if (!mounted || config == null) return;
    final path = config['default_workspace'] ?? config['workspace'] ?? config['active_workspace'];
    setState(() => workspacePath = path?.toString());
  }

  Future<void> _chooseWorkspaceLocation() async {
    if (updatingWorkspace) return;
    final path = await WorkspaceService.pickFolder();
    if (!mounted || path == null || path.trim().isEmpty) return;
    setState(() => updatingWorkspace = true);
    try {
      final saved = await WorkspaceService.setDefaultWorkspace(path);
      if (!mounted) return;
      if (!saved) {
        _showError('Could not save MyAgentWorkspace location.');
        return;
      }
      setState(() => workspacePath = path);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Workspace location saved. Existing project files were not moved.')),
      );
    } catch (error) {
      if (mounted) _showError('Could not update workspace location: $error');
    } finally {
      if (mounted) setState(() => updatingWorkspace = false);
    }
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
    try {
      models = await NativeInferenceService.listLocalOllamaModels();
    } catch (_) {
      models = const [];
    }
    if (!mounted) return;
    final choice = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Add Local AI Provider'),
        content: SizedBox(
          width: 440,
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            const Align(alignment: Alignment.centerLeft, child: Text('Installed Ollama models')),
            if (models.isEmpty) const Padding(padding: EdgeInsets.symmetric(vertical: 12), child: Text('No Ollama models detected. You can still choose a GGUF file.')),
            Flexible(child: ListView(shrinkWrap: true, children: models.map((model) {
              final modelId = model['model_id'] as String;
              final slug = modelId.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-').replaceAll(RegExp(r'^-+|-+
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
      final loaded = await ProviderDefinitionService.list();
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
      requestError = null;
    });

    final type = provider['provider_type'];
    final endpoint = provider['endpoint'];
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
    if (provider == null ||
        prompt.isEmpty ||
        sending ||
        definition?['enabled'] != true ||
        manager.status(provider) != ProviderRuntimeStatus.ready) {
      return;
    }

    setState(() {
      sending = true;
      requestStatus = 'queued';
      requestId = null;
      requestResponse = '';
      requestError = null;
    });

    try {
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
        requestError = status == 'failed'
            ? response?.toString() ?? 'Request failed'
            : null;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        requestStatus = 'failed';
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
        title: const Text('Settings'),
        actions: [
          IconButton(
            key: const ValueKey<String>('native-inference-setup-button'),
            tooltip: 'Local AI setup',
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const NativeInferenceScreen()),
            ),
            icon: const Icon(Icons.memory_rounded),
          ),
          IconButton(key: const ValueKey<String>('workspace-location-button'), tooltip: 'Choose MyAgentWorkspace location', onPressed: updatingWorkspace ? null : _chooseWorkspaceLocation, icon: updatingWorkspace ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.folder_open_rounded)),
        ],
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
                        tooltip: 'Add Local AI Provider',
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
                              '${provider['provider_type']} • ${_runtimeLabel(id)}',
                              style: TextStyle(
                                color: _runtimeColor(id),
                                fontSize: 11,
                              ),
                            ),
                            onTap: provider['enabled'] == true
                                ? () => selectProvider(provider)
                                : null,
                            trailing: PopupMenuButton<String>(
                              onSelected: (value) {
                                if (value == 'edit') editProvider(provider);
                                if (value == 'toggle') toggleProvider(provider);
                                if (value == 'delete') deleteProvider(provider);
                              },
                              itemBuilder: (_) => [
                                const PopupMenuItem(
                                  value: 'edit',
                                  child: Text('Edit'),
                                ),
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
    if (type == 'local') {
      final configuration = provider['configuration'] is Map ? Map<String, dynamic>.from(provider['configuration'] as Map) : const <String, dynamic>{};
      final isGguf = configuration['model_kind'] == 'gguf';
      return Padding(
        padding: const EdgeInsets.all(24),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(provider['display_name']?.toString() ?? 'Local AI Provider', style: Theme.of(context).textTheme.headlineSmall),
          const SizedBox(height: 8),
          const Text('This local provider is available in the main chat provider selector. Select it there to send prompts directly to this model.'),
          const SizedBox(height: 18),
          ListTile(leading: const Icon(Icons.memory_outlined), title: Text(isGguf ? 'GGUF model file' : 'Ollama model'), subtitle: SelectableText(isGguf ? (configuration['model_path']?.toString() ?? 'Missing model path') : (configuration['model_id']?.toString() ?? 'Missing model ID'))),
          const SizedBox(height: 8),
          OutlinedButton.icon(onPressed: () => Navigator.of(context).popUntil((route) => route.isFirst), icon: const Icon(Icons.chat_bubble_outline), label: const Text('Return to chat')),
        ]),
      );
    }
    if (type != 'web' || endpoint is! String || endpoint.trim().isEmpty) {
      return Center(child: Text('Runtime adapter for $type providers is not available in this slice.', style: const TextStyle(color: Colors.white54)));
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
  final String? error;
  final bool sending;
  final VoidCallback onSend;

  const _RequestLifecyclePanel({
    required this.provider,
    required this.controller,
    required this.status,
    required this.requestId,
    required this.response,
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
), '');
              return ListTile(
                leading: const Icon(Icons.memory_outlined),
                title: Text(modelId),
                subtitle: const Text('Ollama · installed on this device'),
                onTap: () => Navigator.pop(dialogContext, {
                  'id': 'local-ollama-' + (slug.isEmpty ? 'model' : slug),
                  'display_name': modelId,
                  'configuration': {'model_kind': 'ollama', 'model_id': modelId},
                }),
              );
            }).toList(growable: false))),
            const Divider(),
            Align(alignment: Alignment.centerLeft, child: OutlinedButton.icon(
              key: const ValueKey<String>('add-local-provider-choose-gguf'),
              icon: const Icon(Icons.folder_open_outlined),
              label: const Text('Choose GGUF model file'),
              onPressed: () async {
                try {
                  final file = await FilePicker.pickFile(type: FileType.custom, allowedExtensions: const ['gguf']);
                  if (file == null || file.path == null || file.path!.trim().isEmpty) return;
                  final path = file.path!;
                  final filename = path.split('/').last.split('\\\\').last;
                  final stem = filename.replaceFirst(RegExp(r'\\.gguf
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
      final loaded = await ProviderDefinitionService.list();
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
      requestError = null;
    });

    final type = provider['provider_type'];
    final endpoint = provider['endpoint'];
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
    if (provider == null ||
        prompt.isEmpty ||
        sending ||
        definition?['enabled'] != true ||
        manager.status(provider) != ProviderRuntimeStatus.ready) {
      return;
    }

    setState(() {
      sending = true;
      requestStatus = 'queued';
      requestId = null;
      requestResponse = '';
      requestError = null;
    });

    try {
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
        requestError = status == 'failed'
            ? response?.toString() ?? 'Request failed'
            : null;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        requestStatus = 'failed';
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
        title: const Text('Settings'),
        actions: [
          IconButton(
            key: const ValueKey<String>('native-inference-setup-button'),
            tooltip: 'Local AI setup',
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const NativeInferenceScreen()),
            ),
            icon: const Icon(Icons.memory_rounded),
          ),
          IconButton(key: const ValueKey<String>('workspace-location-button'), tooltip: 'Choose MyAgentWorkspace location', onPressed: updatingWorkspace ? null : _chooseWorkspaceLocation, icon: updatingWorkspace ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.folder_open_rounded)),
        ],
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
                              '${provider['provider_type']} • ${_runtimeLabel(id)}',
                              style: TextStyle(
                                color: _runtimeColor(id),
                                fontSize: 11,
                              ),
                            ),
                            onTap: provider['enabled'] == true
                                ? () => selectProvider(provider)
                                : null,
                            trailing: PopupMenuButton<String>(
                              onSelected: (value) {
                                if (value == 'edit') editProvider(provider);
                                if (value == 'toggle') toggleProvider(provider);
                                if (value == 'delete') deleteProvider(provider);
                              },
                              itemBuilder: (_) => [
                                const PopupMenuItem(
                                  value: 'edit',
                                  child: Text('Edit'),
                                ),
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
    if (type != 'web' || endpoint is! String || endpoint.trim().isEmpty) {
      return Center(
        child: Text(
          'Runtime adapter for $type providers is not available in this slice.',
          style: const TextStyle(color: Colors.white54),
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
  final String? error;
  final bool sending;
  final VoidCallback onSend;

  const _RequestLifecyclePanel({
    required this.provider,
    required this.controller,
    required this.status,
    required this.requestId,
    required this.response,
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
, caseSensitive: false), '');
                  final slug = stem.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-').replaceAll(RegExp(r'^-+|-+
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
      final loaded = await ProviderDefinitionService.list();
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
      requestError = null;
    });

    final type = provider['provider_type'];
    final endpoint = provider['endpoint'];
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
    if (provider == null ||
        prompt.isEmpty ||
        sending ||
        definition?['enabled'] != true ||
        manager.status(provider) != ProviderRuntimeStatus.ready) {
      return;
    }

    setState(() {
      sending = true;
      requestStatus = 'queued';
      requestId = null;
      requestResponse = '';
      requestError = null;
    });

    try {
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
        requestError = status == 'failed'
            ? response?.toString() ?? 'Request failed'
            : null;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        requestStatus = 'failed';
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
        title: const Text('Settings'),
        actions: [
          IconButton(
            key: const ValueKey<String>('native-inference-setup-button'),
            tooltip: 'Local AI setup',
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const NativeInferenceScreen()),
            ),
            icon: const Icon(Icons.memory_rounded),
          ),
          IconButton(key: const ValueKey<String>('workspace-location-button'), tooltip: 'Choose MyAgentWorkspace location', onPressed: updatingWorkspace ? null : _chooseWorkspaceLocation, icon: updatingWorkspace ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.folder_open_rounded)),
        ],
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
                              '${provider['provider_type']} • ${_runtimeLabel(id)}',
                              style: TextStyle(
                                color: _runtimeColor(id),
                                fontSize: 11,
                              ),
                            ),
                            onTap: provider['enabled'] == true
                                ? () => selectProvider(provider)
                                : null,
                            trailing: PopupMenuButton<String>(
                              onSelected: (value) {
                                if (value == 'edit') editProvider(provider);
                                if (value == 'toggle') toggleProvider(provider);
                                if (value == 'delete') deleteProvider(provider);
                              },
                              itemBuilder: (_) => [
                                const PopupMenuItem(
                                  value: 'edit',
                                  child: Text('Edit'),
                                ),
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
    if (type != 'web' || endpoint is! String || endpoint.trim().isEmpty) {
      return Center(
        child: Text(
          'Runtime adapter for $type providers is not available in this slice.',
          style: const TextStyle(color: Colors.white54),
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
  final String? error;
  final bool sending;
  final VoidCallback onSend;

  const _RequestLifecyclePanel({
    required this.provider,
    required this.controller,
    required this.status,
    required this.requestId,
    required this.response,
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
), '');
                  if (dialogContext.mounted) Navigator.pop(dialogContext, {
                    'id': 'local-gguf-' + (slug.isEmpty ? 'model' : slug),
                    'display_name': stem.isEmpty ? filename : stem,
                    'configuration': {'model_kind': 'gguf', 'model_path': path},
                  });
                } catch (error) {
                  if (dialogContext.mounted) ScaffoldMessenger.of(dialogContext).showSnackBar(SnackBar(content: Text('Could not choose model file: ' + error.toString())));
                }
              },
            )),
          ]),
        ),
        actions: [TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('Cancel'))],
      ),
    );
    if (!mounted || choice == null) return;
    final id = choice['id'] as String;
    if (_definition(id) != null) {
      _showError('This local model is already configured. Remove the existing provider or choose a different model.');
      return;
    }
    try {
      await ProviderDefinitionService.create(
        id: id,
        displayName: choice['display_name'] as String,
        providerType: 'local',
        configuration: Map<String, dynamic>.from(choice['configuration'] as Map),
        capabilities: const ['chat', 'text-generation'],
      );
      await loadProviders();
      final created = _definition(id);
      if (created != null) await selectProvider(created);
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
      final loaded = await ProviderDefinitionService.list();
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
      requestError = null;
    });

    final type = provider['provider_type'];
    final endpoint = provider['endpoint'];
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
    if (provider == null ||
        prompt.isEmpty ||
        sending ||
        definition?['enabled'] != true ||
        manager.status(provider) != ProviderRuntimeStatus.ready) {
      return;
    }

    setState(() {
      sending = true;
      requestStatus = 'queued';
      requestId = null;
      requestResponse = '';
      requestError = null;
    });

    try {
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
        requestError = status == 'failed'
            ? response?.toString() ?? 'Request failed'
            : null;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        requestStatus = 'failed';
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
        title: const Text('Settings'),
        actions: [
          IconButton(
            key: const ValueKey<String>('native-inference-setup-button'),
            tooltip: 'Local AI setup',
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const NativeInferenceScreen()),
            ),
            icon: const Icon(Icons.memory_rounded),
          ),
          IconButton(key: const ValueKey<String>('workspace-location-button'), tooltip: 'Choose MyAgentWorkspace location', onPressed: updatingWorkspace ? null : _chooseWorkspaceLocation, icon: updatingWorkspace ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.folder_open_rounded)),
        ],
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
                              '${provider['provider_type']} • ${_runtimeLabel(id)}',
                              style: TextStyle(
                                color: _runtimeColor(id),
                                fontSize: 11,
                              ),
                            ),
                            onTap: provider['enabled'] == true
                                ? () => selectProvider(provider)
                                : null,
                            trailing: PopupMenuButton<String>(
                              onSelected: (value) {
                                if (value == 'edit') editProvider(provider);
                                if (value == 'toggle') toggleProvider(provider);
                                if (value == 'delete') deleteProvider(provider);
                              },
                              itemBuilder: (_) => [
                                const PopupMenuItem(
                                  value: 'edit',
                                  child: Text('Edit'),
                                ),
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
    if (type != 'web' || endpoint is! String || endpoint.trim().isEmpty) {
      return Center(
        child: Text(
          'Runtime adapter for $type providers is not available in this slice.',
          style: const TextStyle(color: Colors.white54),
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
  final String? error;
  final bool sending;
  final VoidCallback onSend;

  const _RequestLifecyclePanel({
    required this.provider,
    required this.controller,
    required this.status,
    required this.requestId,
    required this.response,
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
