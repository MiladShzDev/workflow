import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../services/provider_definition_service.dart';
import '../services/provider_service.dart';
import '../webviews/ai_webview_manager.dart';

class ProviderPanel extends StatefulWidget {
  const ProviderPanel({super.key});

  @override
  State<ProviderPanel> createState() => _ProviderPanelState();
}

class _ProviderPanelState extends State<ProviderPanel> {
  late final AIWebViewManager manager;

  List<Map<String, dynamic>> providers = [];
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

  @override
  void initState() {
    super.initState();
    manager = context.read<AIWebViewManager>();
    manager.addListener(_onRuntimeChanged);
    loadProviders();
  }

  @override
  void dispose() {
    manager.removeListener(_onRuntimeChanged);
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

  bool _isPersistedAuthenticated(Map<String, dynamic> provider) {
    final configuration = provider['configuration'];
    return configuration is Map && configuration['authenticated'] == true;
  }

  Future<void> _markAuthenticated(String providerId) async {
    final provider = _definition(providerId);
    if (provider == null) return;

    final existing = provider['configuration'];
    final configuration = <String, dynamic>{
      if (existing is Map) ...Map<String, dynamic>.from(existing),
      'authenticated': true,
    };

    try {
      await ProviderDefinitionService.update(
        providerId,
        configuration: configuration,
      );
      if (!mounted) return;
      manager.markAuthenticated(providerId);
      await loadProviders();
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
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
      final configuration = provider['configuration'];
      currentView = manager.buildView(
        id,
        endpoint,
        authenticated: _isPersistedAuthenticated(provider),
        interactionConfiguration:
            configuration is Map
                ? Map<String, dynamic>.from(configuration)
                : null,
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
        configuration: data['configuration'],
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
      final providerId = provider['id'] as String;
      await ProviderDefinitionService.update(
        providerId,
        displayName: data['display_name'],
        endpoint: data['endpoint'],
        configuration: data['configuration'],
      );
      await loadProviders();
      final updated = _definition(providerId);
      if (mounted && updated != null && selected == providerId) {
        await manager.disconnect(providerId);
        if (mounted) await selectProvider(updated);
      }
    } catch (error) {
      if (mounted) _showError(error.toString());
    }
  }

  Future<void> toggleProvider(Map<String, dynamic> provider) async {
    final id = provider['id'] as String;
    try {
      await ProviderDefinitionService.setEnabled(id, provider['enabled'] != true);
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
        content: Text('Remove "${provider['display_name']}" from configured providers? Existing execution history is preserved.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Remove')),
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

  Future<void> runPrompt(String rawPrompt) async {
    final provider = selected;
    final prompt = rawPrompt.trim();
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
        requestError = status == 'failed' ? response?.toString() ?? 'Request failed' : null;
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
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  String _runtimeLabel(String id) {
    switch (manager.status(id)) {
      case ProviderRuntimeStatus.loading:
        return 'Loading';
      case ProviderRuntimeStatus.authRequired:
        return 'Login required';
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
      case ProviderRuntimeStatus.authRequired:
        return Colors.amberAccent;
      default:
        return Colors.white38;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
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
                  child: Row(children: [
                    const Expanded(child: Text('Providers', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700))),
                    IconButton(onPressed: loadingProviders ? null : loadProviders, icon: const Icon(Icons.refresh)),
                    IconButton(onPressed: addProvider, icon: const Icon(Icons.add)),
                  ]),
                ),
                const Divider(),
                if (loadingProviders)
                  const Expanded(child: Center(child: CircularProgressIndicator()))
                else if (loadError != null)
                  Expanded(child: Center(child: Padding(padding: const EdgeInsets.all(16), child: Text(loadError!, textAlign: TextAlign.center))))
                else if (providers.isEmpty)
                  const Expanded(child: Center(child: Padding(padding: EdgeInsets.all(20), child: Text('No providers configured.\nUse + to add your first provider.', textAlign: TextAlign.center, style: TextStyle(color: Colors.white54)))))
                else
                  Expanded(
                    child: ListView.builder(
                      itemCount: providers.length,
                      itemBuilder: (_, index) {
                        final provider = providers[index];
                        final id = provider['id'] as String;
                        final active = selected == id;
                        return Material(
                          color: active ? const Color(0xFF202023) : Colors.transparent,
                          child: ListTile(
                            selected: active,
                            leading: Icon(Icons.smart_toy_outlined, color: provider['enabled'] == true ? Colors.white70 : Colors.white24),
                            title: Text(provider['display_name'] as String),
                            subtitle: Text('${provider['provider_type']} • ${_runtimeLabel(id)}', style: TextStyle(color: _runtimeColor(id), fontSize: 11)),
                            onTap: provider['enabled'] == true ? () => selectProvider(provider) : null,
                            trailing: PopupMenuButton<String>(
                              onSelected: (value) {
                                if (value == 'edit') editProvider(provider);
                                if (value == 'toggle') toggleProvider(provider);
                                if (value == 'delete') deleteProvider(provider);
                              },
                              itemBuilder: (_) => [
                                const PopupMenuItem(value: 'edit', child: Text('Edit')),
                                PopupMenuItem(value: 'toggle', child: Text(provider['enabled'] == true ? 'Disable' : 'Enable')),
                                const PopupMenuItem(value: 'delete', child: Text('Remove')),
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
    );
  }

  Widget _buildContent() {
    final provider = selected == null ? null : _definition(selected!);
    if (provider == null) {
      return const Center(child: Text('Select a configured provider', style: TextStyle(color: Colors.white54)));
    }
    final type = provider['provider_type'];
    final endpoint = provider['endpoint'];
    if (type != 'web' || endpoint is! String || endpoint.trim().isEmpty) {
      return Center(child: Text('Runtime adapter for $type providers is not available in this slice.', style: const TextStyle(color: Colors.white54)));
    }

    final runtimeStatus = manager.status(selected!);
    final authRequired = runtimeStatus == ProviderRuntimeStatus.authRequired;

    return Column(children: [
      Expanded(child: currentView ?? const Center(child: CircularProgressIndicator())),
      if (authRequired)
        Container(
          padding: const EdgeInsets.fromLTRB(14, 10, 14, 10),
          color: const Color(0xFF24200E),
          child: Row(children: [
            const Expanded(
              child: Text(
                'Sign in to this provider in the WebView above. MYAGENT does not read or store your credentials.',
                style: TextStyle(color: Colors.amberAccent),
              ),
            ),
            const SizedBox(width: 12),
            FilledButton.icon(
              onPressed: () => _markAuthenticated(selected!),
              icon: const Icon(Icons.verified_user_outlined),
              label: const Text('I am signed in'),
            ),
          ]),
        ),
      _RequestLifecyclePanel(
        provider: currentProvider,
        status: requestStatus,
        requestId: requestId,
        response: requestResponse,
        error: requestError,
        sending: sending,
        onSend: runPrompt,
      ),
    ]);
  }
}

Future<Map<String, dynamic>?> _showProviderDialog(
  BuildContext context, {
  Map<String, dynamic>? initial,
}) async {
  final idController = TextEditingController(text: initial?['id'] as String? ?? '');
  final nameController = TextEditingController(text: initial?['display_name'] as String? ?? '');
  final endpointController = TextEditingController(text: initial?['endpoint'] as String? ?? '');
  final configuration = initial?['configuration'];
  final existingInteraction =
      configuration is Map && configuration['web_interaction'] is Map
          ? Map<String, dynamic>.from(configuration['web_interaction'] as Map)
          : <String, dynamic>{};
  final inputSelectorsController = TextEditingController(
    text: _selectorText(existingInteraction['input_selectors']),
  );
  final submitSelectorsController = TextEditingController(
    text: _selectorText(existingInteraction['submit_selectors']),
  );
  final responseSelectorsController = TextEditingController(
    text: _selectorText(existingInteraction['response_selectors']),
  );
  var submitAction =
      existingInteraction['submit_action'] as String? ?? 'click';
  var responseMode =
      existingInteraction['response_mode'] as String? ?? 'last_visible_text';
  var type = initial?['provider_type'] as String? ?? 'web';
  final editing = initial != null;

  final result = await showDialog<Map<String, dynamic>>(
    context: context,
    builder: (_) => StatefulBuilder(builder: (context, setState) => AlertDialog(
      title: Text(editing ? 'Edit provider' : 'Add provider'),
      content: SizedBox(
        width: 560,
        child: SingleChildScrollView(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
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
            if (type == 'web') ...[
              const SizedBox(height: 16),
              const Align(
                alignment: Alignment.centerLeft,
                child: Text(
                  'Web interaction',
                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
              ),
              const SizedBox(height: 6),
              const Align(
                alignment: Alignment.centerLeft,
                child: Text(
                  'Enter one CSS selector per line. These selectors are the runtime interaction contract for this provider.',
                  style: TextStyle(fontSize: 12, color: Colors.white54),
                ),
              ),
              TextField(
                controller: inputSelectorsController,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: 'Composer / input selectors',
                  hintText: 'textarea\n[contenteditable="true"]',
                ),
              ),
              TextField(
                controller: submitSelectorsController,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: 'Submit button selectors',
                  hintText: 'button[type="submit"]',
                ),
              ),
              DropdownButtonFormField<String>(
                initialValue: submitAction,
                decoration: const InputDecoration(labelText: 'Submit action'),
                items: const [
                  DropdownMenuItem(value: 'click', child: Text('Click selected submit control')),
                  DropdownMenuItem(value: 'enter', child: Text('Press Enter in composer')),
                ],
                onChanged: (value) =>
                    setState(() => submitAction = value ?? 'click'),
              ),
              TextField(
                controller: responseSelectorsController,
                maxLines: 3,
                decoration: const InputDecoration(
                  labelText: 'Response selectors',
                  hintText: '[data-role="assistant"]',
                ),
              ),
              DropdownButtonFormField<String>(
                initialValue: responseMode,
                decoration: const InputDecoration(labelText: 'Response mode'),
                items: const [
                  DropdownMenuItem(
                    value: 'last_visible_text',
                    child: Text('Last visible text'),
                  ),
                ],
                onChanged: (value) =>
                    setState(() => responseMode = value ?? 'last_visible_text'),
              ),
            ],
          ]),
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
        FilledButton(
          onPressed: () {
            final id = idController.text.trim();
            final name = nameController.text.trim();
            final endpoint = endpointController.text.trim();
            if (id.isEmpty || name.isEmpty) return;
            final nextConfiguration = <String, dynamic>{};
            if (initial?['configuration'] is Map) {
              nextConfiguration.addAll(
                Map<String, dynamic>.from(initial!['configuration'] as Map),
              );
            }
            if (type == 'web') {
              nextConfiguration['web_interaction'] = {
                'version': 1,
                'input_selectors': _selectorsFromText(
                  inputSelectorsController.text,
                ),
                'submit_selectors': _selectorsFromText(
                  submitSelectorsController.text,
                ),
                'submit_action': submitAction,
                'response_selectors': _selectorsFromText(
                  responseSelectorsController.text,
                ),
                'response_mode': responseMode,
              };
            } else {
              nextConfiguration.remove('web_interaction');
            }
            Navigator.pop(context, {
              'id': id,
              'display_name': name,
              'provider_type': type,
              'endpoint': endpoint,
              'configuration': nextConfiguration,
            });
          },
          child: Text(editing ? 'Save' : 'Add'),
        ),
      ],
    )),
  );
  idController.dispose();
  nameController.dispose();
  endpointController.dispose();
  inputSelectorsController.dispose();
  submitSelectorsController.dispose();
  responseSelectorsController.dispose();
  return result;
}

List<String> _selectorsFromText(String value) =>
    value
        .split(RegExp(r'\r?\n'))
        .map((item) => item.trim())
        .where((item) => item.isNotEmpty)
        .toList();

String _selectorText(dynamic value) =>
    value is List
        ? value.whereType<String>().join('\n')
        : '';

class _RequestLifecyclePanel extends StatefulWidget {
  final String? provider;
  final String status;
  final String? requestId;
  final String response;
  final String? error;
  final bool sending;
  final ValueChanged<String> onSend;

  const _RequestLifecyclePanel({
    required this.provider,
    required this.status,
    required this.requestId,
    required this.response,
    required this.error,
    required this.sending,
    required this.onSend,
  });

  @override
  State<_RequestLifecyclePanel> createState() => _RequestLifecyclePanelState();
}

class _RequestLifecyclePanelState extends State<_RequestLifecyclePanel> {
  late final TextEditingController _controller = TextEditingController();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Widget _text(String value) => Container(
    constraints: const BoxConstraints(maxHeight: 140),
    padding: const EdgeInsets.all(8),
    decoration: BoxDecoration(color: const Color(0xFF18181B), borderRadius: BorderRadius.circular(8), border: Border.all(color: const Color(0xFF2A2A2E))),
    child: SingleChildScrollView(child: SelectableText(value)),
  );

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(14),
    decoration: const BoxDecoration(color: Color(0xFF121214), border: Border(top: BorderSide(color: Color(0xFF2A2A2E)))),
    child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, mainAxisSize: MainAxisSize.min, children: [
      Row(children: [const Text('Request lifecycle', style: TextStyle(fontWeight: FontWeight.w700)), const Spacer(), Text(widget.status)]),
      if (widget.requestId != null) Text('Request ID: ${widget.requestId}', style: const TextStyle(color: Colors.white38, fontSize: 11)),
      const SizedBox(height: 8),
      TextField(controller: _controller, minLines: 2, maxLines: 4, enabled: !widget.sending && widget.provider != null, decoration: const InputDecoration(hintText: 'Send a prompt to the selected provider...', filled: true, fillColor: Color(0xFF18181B), border: OutlineInputBorder())),
      const SizedBox(height: 8),
      Align(alignment: Alignment.centerRight, child: FilledButton.icon(onPressed: widget.sending || widget.provider == null ? null : () => widget.onSend(_controller.text), icon: widget.sending ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.send), label: Text(widget.sending ? 'Running...' : 'Run request'))),
      if (widget.error != null) ...[const SizedBox(height: 8), _text(widget.error!)],
      if (widget.response.isNotEmpty && widget.status == 'completed') ...[const SizedBox(height: 8), const Text('Response', style: TextStyle(fontWeight: FontWeight.w700)), const SizedBox(height: 4), _text(widget.response)],
    ]),
  );
}
