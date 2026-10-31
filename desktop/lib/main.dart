import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:provider/provider.dart';

import 'screens/project_overview.dart';
import 'screens/settings_hub_screen.dart';
import 'widgets/conversation_timeline.dart';
import 'design_system/myagent_components.dart';
import 'design_system/myagent_theme.dart';
import 'design_system/myagent_tokens.dart';
import 'services/bridge_server.dart';
import 'services/backend_supervisor.dart';
import 'services/task_service.dart';
import 'services/provider_definition_service.dart';
import 'services/native_inference_service.dart';
import 'webviews/ai_webview_manager.dart';
import 'webviews/provider_runtime.dart';

const background = MyAgentTokens.background;
const sidebar = MyAgentTokens.sidebar;
const surface = MyAgentTokens.surface;
const surfaceLight = MyAgentTokens.surfaceRaised;
const border = MyAgentTokens.border;
const primary = MyAgentTokens.primary;

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // In packaged macOS builds, start the bundled backend when no healthy
  // MyAgent backend is already available. Development can keep using its
  // explicitly launched backend; startup never downloads or installs assets.
  final backendResult = await BackendSupervisor.ensureStarted();
  if (!backendResult.isReady) {
    final message = switch (backendResult.code) {
      'backend_identity_mismatch' =>
        'A different MyAgent backend is already using port 8765. Stop the conflicting backend, then reopen MyAgent.',
      'backend_not_running' =>
        'Debug mode does not start the backend. In another terminal run: cd backend && python3 -m uvicorn main:app --host 127.0.0.1 --port 8765',
      'backend_executable_missing' =>
        'The bundled backend executable is missing. Rebuild the macOS app with the backend packaging step enabled.',
      'development_backend_launch_failed' =>
        'The development backend could not be launched. Check the backend Python environment and dependencies.',
      'backend_launch_failed' =>
        'The bundled backend process could not be launched. Rebuild the macOS app and check its permissions.',
      'backend_readiness_timeout' =>
        'The backend process started but did not become ready. Check backend startup logs and packaging.',
      'backend_bundle_unavailable' =>
        'The app bundle resources are unavailable. Rebuild the macOS app.',
      'supervisor_unavailable' =>
        'The native backend supervisor is unavailable. Rebuild and relaunch the latest macOS app.',
      _ => 'Backend startup failed (${backendResult.code}). Rebuild the latest macOS app and inspect backend startup logs.',
    };
    runApp(MaterialApp(
      debugShowCheckedModeBanner: false,
      home: Scaffold(
        body: Center(
          child: Padding(
            padding: const EdgeInsets.all(32),
            child: SelectableText(
              'MyAgent backend could not start.\\n\\n$message\\n\\nError code: ${backendResult.code}',
              textAlign: TextAlign.center,
            ),
          ),
        ),
      ),
    ));
    return;
  }
  await BridgeServer.start();
  runApp(ChangeNotifierProvider(create: (_) => AIWebViewManager(), child: const MyAgentApp()));
}

class MyAgentApp extends StatelessWidget {
  const MyAgentApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'MyAgent',
    theme: MyAgentTheme.dark,
    home: const ProviderRuntime(child: AgentShell()),
  );
}

class AgentShell extends StatefulWidget {
  @visibleForTesting
  const AgentShell({super.key});

  @override
  State<AgentShell> createState() => _AgentShellState();
}

class _AgentShellState extends State<AgentShell> {
  bool connected = false;
  bool sidebarCollapsed = false;
  List<Map<String, dynamic>> conversations = [];
  String? activeConversationId;
  List<Map<String, dynamic>> conversationMessages = const [];
  bool conversationLoading = false;
  String? conversationError;
  int _conversationLoadGeneration = 0;
  final TextEditingController controller = TextEditingController();
  String? activeRequestId;
  TaskPollingCancellation? _activeTaskPollingCancellation;
  bool taskRunning = false;
  List<Map<String, dynamic>> activeProgress = const [];
  List<Map<String, dynamic>> chatProviders = const [];
  String? selectedChatProviderId;
  bool loadingChatProviders = true;

  @override
  void initState() {
    super.initState();
    checkBackend();
    loadConversations();
    loadChatProviders();
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  Future<void> loadChatProviders() async {
    try {
      final loaded = await ProviderDefinitionService.list(includeDisabled: false);
      if (!mounted) return;
      final enabled = loaded.where((provider) => provider['enabled'] == true).toList(growable: false);
      setState(() {
        chatProviders = enabled;
        if (selectedChatProviderId == null || !enabled.any((provider) => provider['id'] == selectedChatProviderId)) {
          selectedChatProviderId = enabled.isEmpty ? null : enabled.first['id'] as String;
        }
        loadingChatProviders = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() { chatProviders = const []; selectedChatProviderId = null; loadingChatProviders = false; });
      debugPrint('CHAT PROVIDER LIST ERROR: $error');
    }
  }

  Map<String, dynamic>? _selectedChatProvider() {
    for (final provider in chatProviders) { if (provider['id'] == selectedChatProviderId) return provider; }
    return null;
  }

  Future<void> loadConversations() async {
    final loaded = await TaskService.getConversations(limit: 50);
    if (!mounted) return;
    setState(() => conversations = loaded);
    if (activeConversationId == null) await startNewChat(showError: false);
  }

  Future<void> startNewChat({bool showError = true}) async {
    final conversation = await TaskService.createConversation();
    if (!mounted) return;
    if (conversation == null || conversation['conversation_id'] is! String) {
      if (showError) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Could not create a new chat')));
      return;
    }
    setState(() {
      activeConversationId = conversation['conversation_id'] as String;
      conversations = [conversation, ...conversations.where((item) => item['conversation_id'] != conversation['conversation_id'])];
      conversationMessages = const [];
      conversationLoading = false;
      conversationError = null;
      _conversationLoadGeneration++;
      controller.clear();
    });
  }

  Future<void> openConversationPicker() async {
    final loaded = await TaskService.getConversations(limit: 50);
    if (!mounted) return;
    setState(() => conversations = loaded);
    final selected = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Chat history'),
        content: SizedBox(width: 480, height: 420, child: loaded.isEmpty
          ? const Center(child: Text('No saved chats'))
          : ListView.builder(itemCount: loaded.length, itemBuilder: (context, index) {
              final item = loaded[index];
              final id = item['conversation_id']?.toString() ?? '';
              final title = item['title']?.toString() ?? 'New Chat';
              final preview = item['last_message'] is Map ? (item['last_message'] as Map)['content']?.toString() ?? '' : '';
              return ListTile(title: Text(title, maxLines: 1, overflow: TextOverflow.ellipsis), subtitle: Text(preview, maxLines: 2, overflow: TextOverflow.ellipsis), selected: id == activeConversationId, onTap: () => Navigator.of(dialogContext).pop(item));
            })),
        actions: [TextButton(onPressed: () => Navigator.of(dialogContext).pop(), child: const Text('Close'))],
      ),
    );
    if (!mounted || selected == null) return;
    final id = selected['conversation_id']?.toString();
    if (id == null || id.isEmpty) return;
    await openConversation(id);
  }

  Future<void> openConversation(String id) async {
    final generation = ++_conversationLoadGeneration;
    setState(() {
      activeConversationId = id;
      conversationMessages = const [];
      conversationLoading = true;
      conversationError = null;
      controller.clear();
    });
    final transcript = await TaskService.getConversation(id);
    if (!mounted || generation != _conversationLoadGeneration) return;
    if (transcript == null) {
      setState(() {
        conversationLoading = false;
        conversationError = 'Could not load this conversation. Try again.';
      });
      return;
    }
    final rawMessages = transcript['messages'];
    final messages = rawMessages is List
        ? rawMessages.whereType<Map<String, dynamic>>().where((message) => message['content'] is String && (message['role'] == 'user' || message['role'] == 'assistant')).toList(growable: false)
        : <Map<String, dynamic>>[];
    setState(() {
      activeConversationId = id;
      conversationMessages = messages;
      conversationLoading = false;
      conversationError = null;
      conversations = [transcript, ...conversations.where((item) => item['conversation_id'] != id)];
      controller.clear();
    });
  }

  Future<void> checkBackend() async {
    try {
      final response = await http.get(Uri.parse('http://127.0.0.1:8765/health')).timeout(const Duration(seconds: 2));
      if (!mounted) return;
      setState(() => connected = response.statusCode == 200);
    } catch (_) {
      if (!mounted) return;
      setState(() => connected = false);
    }
  }

  Future<void> sendMessage() async {
    final text = controller.text.trim();
    if (text.isEmpty || taskRunning) return;
    final submittedConversationId = activeConversationId;
    final selectedProvider = _selectedChatProvider();
    if (selectedProvider == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Add or enable a provider in Settings before sending a prompt.')));
      return;
    }
    controller.clear();
    if (selectedProvider['provider_type'] == 'local') {
      await _sendLocalPrompt(selectedProvider, text, submittedConversationId);
      return;
    }
    final queued = await TaskService.queueTask(text, providerNames: [selectedProvider['id'] as String], conversationId: submittedConversationId);
    if (!mounted) return;
    if (queued == null) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Connection error')));
      return;
    }
    if (queued['success'] != true) {
      final message = queued['message']?.toString();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(message == null || message.isEmpty ? 'Task was rejected' : message)),
      );
      return;
    }
    final requestId = queued['id']?.toString();
    if (requestId == null || requestId.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Invalid task request')));
      return;
    }
    final pollingCancellation = TaskPollingCancellation();
    setState(() {
      activeRequestId = requestId;
      _activeTaskPollingCancellation = pollingCancellation;
      taskRunning = true;
      activeProgress = const [];
    });
    final result = await TaskService.waitForCompletion(
      requestId,
      initial: queued,
      onUpdate: _applyTaskProgress,
      cancellation: pollingCancellation,
    );
    if (!mounted) return;
    setState(() {
      activeRequestId = null;
      if (identical(_activeTaskPollingCancellation, pollingCancellation)) {
        _activeTaskPollingCancellation = null;
      }
      taskRunning = false;
      activeProgress = const [];
    });
    if (submittedConversationId != null && activeConversationId == submittedConversationId) {
      await openConversation(submittedConversationId);
    }
    if (!mounted) return;
    if (result['data'] != null) {
      // The main surface remains a conversation UI; execution details live under Projects.
    }
    final status = result['status'] ?? 'unknown';
    final resultData = result['data'];
    final responseEnvelope = resultData is Map ? resultData['response'] : null;
    final responseResult = responseEnvelope is Map ? responseEnvelope['result'] : null;
    debugPrint(
      'TASK RESULT BOUNDARY request_id=$requestId status=$status '
      'data_type=${resultData.runtimeType} '
      'data_keys=${resultData is Map ? resultData.keys.toList() : const []} '
      'response_type=${responseEnvelope.runtimeType} '
      'result_type=${responseResult.runtimeType} '
      'result_chars=${responseResult is String ? responseResult.length : 0}',
    );
    final message = switch (status) {
      'completed' => 'Task completed',
      'cancelled' => 'Task cancelled',
      'failed' => result['failure_reason'] == 'task_polling_timeout'
          ? 'Task status polling timed out'
          : 'Task failed',
      _ => 'Task ended with status: $status',
    };
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _sendLocalPrompt(Map<String, dynamic> provider, String prompt, String? conversationId) async {
    final configuration = provider['configuration'];
    if (configuration is! Map) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Local provider configuration is invalid')));
      return;
    }
    final priorTurns = conversationMessages.where((message) => (message['role'] == 'user' || message['role'] == 'assistant') && message['content'] is String).toList(growable: false);
    final boundedTurns = priorTurns.length > 8 ? priorTurns.sublist(priorTurns.length - 8) : priorTurns;
    final promptWithContext = [...boundedTurns, {'role': 'user', 'content': prompt}].map((message) {
      final role = message['role'] == 'assistant' ? 'Assistant' : 'User';
      var content = message['content']?.toString() ?? '';
      if (content.length > 3000) content = content.substring(content.length - 3000);
      return '$role: $content';
    }).join('\n\n');
    setState(() {
      taskRunning = true;
      conversationMessages = [...conversationMessages, {'role': 'user', 'content': prompt}];
    });
    if (conversationId != null) {
      final saved = await TaskService.appendConversationMessage(conversationId, role: 'user', content: prompt);
      if (!saved && mounted) debugPrint('LOCAL CHAT: user message was not persisted');
    }
    try {
      final result = configuration['model_kind'] == 'gguf'
          ? await NativeInferenceService.generateWithLocalGGUF(modelPath: configuration['model_path']?.toString() ?? '', prompt: promptWithContext)
          : await NativeInferenceService.generateWithLocalOllama(model: configuration['model_id']?.toString() ?? '', prompt: promptWithContext);
      if (!mounted) return;
      final responseText = result['response'] as String;
      setState(() => conversationMessages = [...conversationMessages, {'role': 'assistant', 'content': responseText}]);
      if (conversationId != null) {
        final saved = await TaskService.appendConversationMessage(conversationId, role: 'assistant', content: responseText);
        if (!saved && mounted) debugPrint('LOCAL CHAT: assistant response was not persisted');
      }
    } catch (error) {
      if (!mounted) return;
      setState(() => conversationMessages = [...conversationMessages, {'role': 'assistant', 'content': 'Local inference failed: $error'}]);
    } finally {
      if (mounted) setState(() => taskRunning = false);
    }
  }

  void _applyTaskProgress(Map<String, dynamic> status) {
    if (!mounted) return;
    final raw = status['progress'];
    final next = <Map<String, dynamic>>[];
    if (raw is List) {
      for (final item in raw) {
        if (item is! Map) continue;
        final id = item['id']?.toString().trim() ?? '';
        final label = item['label']?.toString().trim() ?? '';
        if (id.isEmpty || label.isEmpty) continue;
        next.add({'id': id, 'label': label});
      }
    }
    // Keep the last visible progress while a request is non-terminal
    // (for example, during the created -> queued transition).
    if (TaskService.isTerminalStatus(status['status']?.toString())) {
      next.clear();
    }
    setState(() => activeProgress = next);
  }

  Future<void> cancelActiveTask() async {
    final requestId = activeRequestId;
    if (requestId == null || !taskRunning) return;
    final success = await TaskService.cancelTask(requestId);
    if (!mounted) return;
    if (!success) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Failed to cancel task')));
      return;
    }
    // The backend confirmed cancellation. Stop the client polling lifecycle as
    // well so the sendMessage future cannot keep issuing status requests.
    _activeTaskPollingCancellation?.cancel();
    setState(() {
      taskRunning = false;
      activeRequestId = null;
      _activeTaskPollingCancellation = null;
      activeProgress = const [];
    });
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Task cancellation requested')));
  }


  Future<void> openProjects() async {
    await Navigator.of(context).push<void>(
      MaterialPageRoute(builder: (_) => const ProjectOverviewScreen()),
    );
  }

  Future<void> openSettings() async {
    await Navigator.of(context).push<void>(
      MaterialPageRoute(builder: (_) => const SettingsHubScreen()),
    );
    if (mounted) await loadChatProviders();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: MyAgentTokens.background,
    body: MyAgentBackdrop(
      child: SafeArea(
        child: Row(
        children: [
          AgentSidebar(
            onNewChat: startNewChat,
            onOpenConversations: openConversationPicker,
            onOpenProjects: openProjects,
            onOpenSettings: openSettings,
          ),
          Expanded(
            child: Column(
              children: [
                TopBar(
                  connected: connected,
                  onRefresh: checkBackend,
                  onToggleSidebar: () {},
                ),
                Expanded(
                  child: AgentHome(
                    connected: connected,
                    conversationMessages: conversationMessages,
                    conversationLoading: conversationLoading,
                    conversationError: conversationError,
                    onRetryConversation: activeConversationId == null
                        ? null
                        : () => openConversation(activeConversationId!),
                    controller: controller,
                    onSend: sendMessage,
                    onCancel: cancelActiveTask,
                    taskRunning: taskRunning,
                    activeProgress: activeProgress,
                    providers: chatProviders,
                    selectedProviderId: selectedChatProviderId,
                    providersLoading: loadingChatProviders,
                    onProviderChanged: (id) => setState(() => selectedChatProviderId = id),
                  ),
                ),
              ],
            ),
          ),
        ],
        ),
      ),
    ),
  );
}

class AgentHome extends StatelessWidget {
  final bool connected;
  final List<Map<String, dynamic>> conversationMessages;
  final bool conversationLoading;
  final String? conversationError;
  final VoidCallback? onRetryConversation;
  final TextEditingController controller;
  final VoidCallback onSend;
  final VoidCallback onCancel;
  final bool taskRunning;
  final List<Map<String, dynamic>> activeProgress;
  final List<Map<String, dynamic>> providers;
  final String? selectedProviderId;
  final bool providersLoading;
  final ValueChanged<String?> onProviderChanged;

  const AgentHome({
    super.key,
    required this.connected,
    required this.conversationMessages,
    required this.conversationLoading,
    required this.conversationError,
    required this.onRetryConversation,
    required this.controller,
    required this.onSend,
    required this.onCancel,
    required this.taskRunning,
    required this.activeProgress,
    required this.providers,
    required this.selectedProviderId,
    required this.providersLoading,
    required this.onProviderChanged,
  });

  String _providerModelLabel(Map<String, dynamic> provider) {
    var label = (provider['display_name']?.toString() ?? provider['id']?.toString() ?? '').trim();
    label = label.replaceFirst(
      RegExp(r'^(?:Hugging Face|Ollama(?: Library)?|GGUF|Model Library)\s*[·|:–—-]\s*', caseSensitive: false),
      '',
    );
    label = label.replaceFirst(
      RegExp(r'\s*[([]?(?:GGUF|GGML|Ollama(?: Library)?|Hugging Face|Model Library)[)\]]?\s*
          physics: const ClampingScrollPhysics(),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight),
            child: Center(
              child: Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: constraints.maxWidth < 600 ? 20 : 36,
                  vertical: 28,
                ),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 780),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Center(child: MyAgentOrb(size: 112)),
                      const SizedBox(height: 24),
                      Text(
                        'Hi there',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(color: MyAgentTokens.textMuted),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'How can I help today?',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.headlineMedium,
                      ),
                      const SizedBox(height: 10),
                      ConversationTimeline(
                        messages: conversationMessages,
                        isLoading: conversationLoading,
                        error: conversationError,
                        onRetry: onRetryConversation,
                      ),
                      const SizedBox(height: 28),
                      // Glass frame around an ink-black input well, as in the
                      // reference composer. Presentation only.
                      Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: MyAgentTokens.glassFrame,
                          borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge + 4),
                          border: Border.all(color: MyAgentTokens.glassBorder),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.22),
                              blurRadius: 34,
                              offset: const Offset(0, 14),
                            ),
                          ],
                        ),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Padding(
                              padding: const EdgeInsets.fromLTRB(12, 6, 12, 10),
                              child: Row(children: [
                                const Icon(Icons.bolt_rounded, size: 15, color: MyAgentTokens.textPrimary),
                                const SizedBox(width: 8),
                                const Expanded(
                                  child: Text(
                                    'Chat with powerful cloud and local ai models',
                                    style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 12, fontWeight: FontWeight.w600),
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                              ]),
                            ),
                            if (!providersLoading && providers.isEmpty)
                              const Padding(
                                padding: EdgeInsets.fromLTRB(16, 0, 16, 10),
                                child: Align(
                                  alignment: Alignment.centerLeft,
                                  child: Text(
                                    'No active providers. Add or enable one in Settings → Providers.',
                                    key: ValueKey<String>('chat-provider-empty-guidance'),
                                    style: TextStyle(
                                      color: MyAgentTokens.textSecondary,
                                      fontSize: 12,
                                    ),
                                  ),
                                ),
                              ),
                            Container(
                          margin: const EdgeInsets.symmetric(horizontal: 14),
                          padding: const EdgeInsets.all(6),
                          decoration: BoxDecoration(
                            color: MyAgentTokens.surfaceInset,
                            borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
                          ),
                          child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            TextField(
                              controller: controller,
                              minLines: 2,
                              maxLines: 6,
                              textCapitalization: TextCapitalization.sentences,
                              decoration: const InputDecoration(
                                hintText: 'Ask me anything…',
                                filled: false,
                                border: InputBorder.none,
                                enabledBorder: InputBorder.none,
                                focusedBorder: InputBorder.none,
                                contentPadding: EdgeInsets.symmetric(
                                  horizontal: 14,
                                  vertical: 8,
                                ),
                              ),
                              onSubmitted: (_) {
                                if (!taskRunning) onSend();
                              },
                            ),
                            const SizedBox(height: 4),
                            LayoutBuilder(
                              builder: (context, constraints) {
                                final compact = constraints.maxWidth < 420;
                                // Round icon buttons as in the reference. The
                                // action, callbacks and enabled state are
                                // unchanged; the label moves to the tooltip.
                                const circle = Size(42, 42);
                                final action = taskRunning
                                    ? Tooltip(
                                        message: 'Cancel',
                                        child: OutlinedButton(
                                          onPressed: onCancel,
                                          style: OutlinedButton.styleFrom(
                                            shape: const CircleBorder(),
                                            side: BorderSide.none,
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.stop_rounded, size: 19),
                                        ),
                                      )
                                    : Tooltip(
                                        message: 'Send',
                                        child: FilledButton(
                                          onPressed: onSend,
                                          style: FilledButton.styleFrom(
                                            shape: const CircleBorder(),
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.arrow_upward_rounded, size: 20),
                                        ),
                                      );
                                // Voice is presentation-only for now (no handler),
                                // so it is rendered disabled.
                                final voice = Tooltip(
                                  message: 'Voice',
                                  child: OutlinedButton(
                                    key: const ValueKey<String>('voice-button'),
                                    onPressed: null,
                                    style: OutlinedButton.styleFrom(
                                      shape: const CircleBorder(),
                                      side: BorderSide.none,
                                      padding: EdgeInsets.zero,
                                      minimumSize: circle,
                                      fixedSize: circle,
                                    ),
                                    child: const Icon(Icons.mic_none_rounded, size: 19),
                                  ),
                                );
                                final toggles = Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    const _ComposerToggle(
                                      key: ValueKey<String>('web-search-toggle'),
                                      tooltip: 'Search the web',
                                      icon: Icons.language_rounded,
                                    ),
                                    const SizedBox(width: 8),
                                    const _ComposerToggle(
                                      key: ValueKey<String>('computer-use-toggle'),
                                      tooltip: 'Computer use',
                                      icon: Icons.desktop_windows_outlined,
                                      label: 'Computer use',
                                    ),
                                    const SizedBox(width: 8),
                                    Flexible(
                                      child: ConstrainedBox(
                                        constraints: const BoxConstraints(maxWidth: 220),
                                        child: DropdownButtonHideUnderline(
                                          child: DropdownButton<String>(
                                            key: const ValueKey<String>('chat-provider-selector'),
                                            value: providers.any((p) => p['id'] == selectedProviderId) ? selectedProviderId : null,
                                            hint: Text(providersLoading ? 'Loading models…' : 'Choose model', overflow: TextOverflow.ellipsis),
                                            isDense: true,
                                            isExpanded: true,
                                            dropdownColor: MyAgentTokens.surfaceRaised,
                                            items: providers.map((provider) => DropdownMenuItem<String>(
                                              value: provider['id'] as String,
                                              child: Text(_providerModelLabel(provider), overflow: TextOverflow.ellipsis, maxLines: 1),
                                            )).toList(growable: false),
                                            onChanged: providersLoading ? null : onProviderChanged,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ],
                                );
                                if (compact) {
                                  return Column(
                                    crossAxisAlignment: CrossAxisAlignment.stretch,
                                    children: [
                                      Row(
                                        children: [
                                          toggles,
                                          const Spacer(),
                                          voice,
                                          const SizedBox(width: 8),
                                          action,
                                        ],
                                      ),
                                    ],
                                  );
                                }
                                return Row(
                                  children: [
                                    toggles,
                                    const Spacer(),
                                    voice,
                                    const SizedBox(width: 8),
                                    action,
                                  ],
                                );
                              },
                            ),
                          ],
                          ),
                        ),
                          ],
                        ),
                      ),
                      if (taskRunning) ...[
                        const SizedBox(height: 16),
                        ActiveTaskProgressView(items: activeProgress),
                      ],
                      const SizedBox(height: 18),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      );
}

/// On/off chip in the composer. Local presentation state only: it is not
/// read by any task, provider or backend logic yet.
class _ComposerToggle extends StatefulWidget {
  const _ComposerToggle({
    super.key,
    required this.tooltip,
    required this.icon,
    this.label,
  });

  final String tooltip;
  final IconData icon;
  final String? label;

  @override
  State<_ComposerToggle> createState() => _ComposerToggleState();
}

class _ComposerToggleState extends State<_ComposerToggle> {
  bool active = false;

  @override
  Widget build(BuildContext context) {
    final color = active ? MyAgentTokens.primaryBright : MyAgentTokens.textSecondary;
    return Tooltip(
      message: widget.tooltip,
      child: Semantics(
        button: true,
        toggled: active,
        label: widget.tooltip,
        child: InkWell(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
          onTap: () => setState(() => active = !active),
          child: AnimatedContainer(
            duration: MyAgentTokens.animationFast,
            height: 36,
            padding: EdgeInsets.symmetric(horizontal: widget.label == null ? 10 : 14),
            decoration: BoxDecoration(
              color: active ? MyAgentTokens.primary.withValues(alpha: 0.16) : MyAgentTokens.glass,
              borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
              border: active
                  ? Border.all(color: MyAgentTokens.primaryBright.withValues(alpha: 0.8))
                  : Border.all(color: Colors.transparent),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(widget.icon, size: 17, color: color),
                if (widget.label != null) ...[
                  const SizedBox(width: 7),
                  Text(widget.label!, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: color)),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class ActiveTaskProgressView extends StatefulWidget {
  final List<Map<String, dynamic>> items;

  const ActiveTaskProgressView({super.key, required this.items});

  @override
  State<ActiveTaskProgressView> createState() => _ActiveTaskProgressViewState();
}

class _ActiveTaskProgressViewState extends State<ActiveTaskProgressView>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Shader _progressShader(Rect bounds) {
    final shift = (_controller.value * 2) - 1;
    return LinearGradient(
      begin: Alignment(shift - 1.4, 0),
      end: Alignment(shift + 1.4, 0),
      colors: const [
        Colors.white38,
        Colors.white,
        primary,
        Colors.white,
        Colors.white38,
      ],
      stops: const [0.0, 0.32, 0.5, 0.68, 1.0],
    ).createShader(bounds);
  }

  @override
  Widget build(BuildContext context) {
    final visibleItems = widget.items.isEmpty
        ? const [
            {'id': 'preparing', 'label': 'Preparing task…'},
          ]
        : widget.items;

    return Container(
      width: double.infinity,
      constraints: const BoxConstraints(maxWidth: 800),
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 15),
      decoration: BoxDecoration(
        color: surface,
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
        border: Border.all(color: primary.withValues(alpha: 0.28)),
        boxShadow: [
          BoxShadow(
            color: primary.withValues(alpha: 0.08),
            blurRadius: 18,
            spreadRadius: 1,
          ),
        ],
      ),
      child: AnimatedSize(
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOut,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                AnimatedBuilder(
                  animation: _controller,
                  builder: (context, child) => Transform.rotate(
                    angle: _controller.value * 6.283185307,
                    child: ShaderMask(
                      blendMode: BlendMode.srcIn,
                      shaderCallback: _progressShader,
                      child: child,
                    ),
                  ),
                  child: const Icon(
                    Icons.auto_awesome_rounded,
                    size: 17,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(width: 9),
                Expanded(
                  child: ShaderMask(
                    blendMode: BlendMode.srcIn,
                    shaderCallback: _progressShader,
                    child: const Text(
                      'Working…',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.4,
                      ),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            for (final item in visibleItems)
              Padding(
                key: ValueKey<String>('active-progress-${item['id']}'),
                padding: const EdgeInsets.symmetric(vertical: 4),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    AnimatedBuilder(
                      animation: _controller,
                      builder: (context, child) => Opacity(
                        opacity: 0.45 +
                            (0.55 *
                                (0.5 +
                                    (0.5 *
                                        (1 -
                                            ((_controller.value - 0.5).abs() *
                                                2))))),
                        child: child,
                      ),
                      child: const Padding(
                        padding: EdgeInsets.only(top: 3),
                        child: Icon(
                          Icons.circle,
                          size: 6,
                          color: primary,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: ShaderMask(
                        blendMode: BlendMode.srcIn,
                        shaderCallback: _progressShader,
                        child: Text(
                          item['label']?.toString() ?? '',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                            height: 1.35,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
class StatusCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String description;
  final String? action;
  final VoidCallback onPressed;

  const StatusCard({
    super.key,
    required this.icon,
    required this.title,
    required this.description,
    required this.action,
    required this.onPressed,
  });

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: surface,
      borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
      border: Border.all(color: border),
    ),
    child: LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 320;
        final content = Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: MyAgentTokens.textMuted),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 12),
                  ),
                ],
              ),
            ),
          ],
        );

        if (action == null) return content;

        if (compact) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              content,
              const SizedBox(height: 12),
              FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: ElevatedButton(
                  onPressed: onPressed,
                  child: Text(action!),
                ),
              ),
            ],
          );
        }

        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(child: content),
            const SizedBox(width: 12),
            ElevatedButton(
              onPressed: onPressed,
              child: Text(action!),
            ),
          ],
        );
      },
    ),
  );
}
class AgentSidebar extends StatelessWidget {
  final VoidCallback onNewChat;
  final VoidCallback onOpenConversations;
  final VoidCallback onOpenProjects;
  final VoidCallback onOpenSettings;

  const AgentSidebar({
    super.key,
    required this.onNewChat,
    required this.onOpenConversations,
    required this.onOpenProjects,
    required this.onOpenSettings,
  });

  Widget _button({
    required String tooltip,
    required IconData icon,
    required VoidCallback onPressed,
    bool selected = false,
  }) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 6),
    child: DecoratedBox(
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        boxShadow: selected
            ? [
                BoxShadow(
                  color: MyAgentTokens.primary.withValues(alpha: 0.38),
                  blurRadius: 16,
                ),
              ]
            : null,
      ),
      child: Tooltip(
        message: tooltip,
        child: IconButton(
          onPressed: onPressed,
          icon: Icon(icon, size: 19),
          style: IconButton.styleFrom(
            fixedSize: const Size(42, 42),
            backgroundColor: selected
                ? MyAgentTokens.primary.withValues(alpha: 0.22)
                : Colors.transparent,
            foregroundColor: selected
                ? MyAgentTokens.primaryBright
                : MyAgentTokens.textSecondary,
            shape: const CircleBorder(),
          ),
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => Container(
    width: 76,
    // Transparent: the icons float over the backdrop like the reference.
    color: Colors.transparent,
    child: Column(
      children: [
        const SizedBox(height: 18),
        const Text('M', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, letterSpacing: -0.5)),
        const SizedBox(height: 12),
        Container(width: 30, height: 1, color: MyAgentTokens.border),
        const SizedBox(height: 14),
        _button(tooltip: 'New chat', icon: Icons.add_comment_outlined, onPressed: onNewChat, selected: true),
        _button(tooltip: 'Chat history', icon: Icons.history_rounded, onPressed: onOpenConversations),
        _button(tooltip: 'Projects', icon: Icons.folder_open_outlined, onPressed: onOpenProjects),
        const Spacer(),
        _button(tooltip: 'Settings', icon: Icons.settings_outlined, onPressed: onOpenSettings),
        const SizedBox(height: 18),
      ],
    ),
  );
}

class TopBar extends StatelessWidget {
  final bool connected;
  final VoidCallback onRefresh;
  final VoidCallback onToggleSidebar;
  const TopBar({super.key, required this.connected, required this.onRefresh, required this.onToggleSidebar});

  @override
  Widget build(BuildContext context) => Container(
    height: 58,
    padding: const EdgeInsets.symmetric(horizontal: 22),
    // Transparent so the backdrop glow shows through, as in the reference.
    color: Colors.transparent,
    child: Row(
      children: [
        const Text('MYAGENT', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 1.4, color: MyAgentTokens.textSecondary)),
        const Spacer(),
        Container(
          width: 7,
          height: 7,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: connected ? MyAgentTokens.success : MyAgentTokens.warning,
          ),
        ),
        const SizedBox(width: 8),
        Text(connected ? 'Connected' : 'Offline', style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 11)),
        const SizedBox(width: 8),
        IconButton(tooltip: 'Refresh connection', onPressed: onRefresh, icon: const Icon(Icons.refresh_rounded, size: 18)),
      ],
    ),
  );
}
, caseSensitive: false),
      '',
    );
    label = label.replaceFirst(
      RegExp(r'\s*(?:[·|:–—-]\s*)?(?:GGUF|GGML|Ollama(?: Library)?|Hugging Face|Model Library)\s*
          physics: const ClampingScrollPhysics(),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight),
            child: Center(
              child: Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: constraints.maxWidth < 600 ? 20 : 36,
                  vertical: 28,
                ),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 780),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Center(child: MyAgentOrb(size: 112)),
                      const SizedBox(height: 24),
                      Text(
                        'Hi there',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(color: MyAgentTokens.textMuted),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'How can I help today?',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.headlineMedium,
                      ),
                      const SizedBox(height: 10),
                      ConversationTimeline(
                        messages: conversationMessages,
                        isLoading: conversationLoading,
                        error: conversationError,
                        onRetry: onRetryConversation,
                      ),
                      const SizedBox(height: 28),
                      // Glass frame around an ink-black input well, as in the
                      // reference composer. Presentation only.
                      Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: MyAgentTokens.glassFrame,
                          borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge + 4),
                          border: Border.all(color: MyAgentTokens.glassBorder),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.22),
                              blurRadius: 34,
                              offset: const Offset(0, 14),
                            ),
                          ],
                        ),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Padding(
                              padding: const EdgeInsets.fromLTRB(12, 6, 12, 10),
                              child: Row(children: [
                                const Icon(Icons.bolt_rounded, size: 15, color: MyAgentTokens.textPrimary),
                                const SizedBox(width: 8),
                                const Expanded(
                                  child: Text(
                                    'Chat with powerful cloud and local ai models',
                                    style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 12, fontWeight: FontWeight.w600),
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                              ]),
                            ),
                            if (!providersLoading && providers.isEmpty)
                              const Padding(
                                padding: EdgeInsets.fromLTRB(16, 0, 16, 10),
                                child: Align(
                                  alignment: Alignment.centerLeft,
                                  child: Text(
                                    'No active providers. Add or enable one in Settings → Providers.',
                                    key: ValueKey<String>('chat-provider-empty-guidance'),
                                    style: TextStyle(
                                      color: MyAgentTokens.textSecondary,
                                      fontSize: 12,
                                    ),
                                  ),
                                ),
                              ),
                            Container(
                          margin: const EdgeInsets.symmetric(horizontal: 14),
                          padding: const EdgeInsets.all(6),
                          decoration: BoxDecoration(
                            color: MyAgentTokens.surfaceInset,
                            borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
                          ),
                          child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            TextField(
                              controller: controller,
                              minLines: 2,
                              maxLines: 6,
                              textCapitalization: TextCapitalization.sentences,
                              decoration: const InputDecoration(
                                hintText: 'Ask me anything…',
                                filled: false,
                                border: InputBorder.none,
                                enabledBorder: InputBorder.none,
                                focusedBorder: InputBorder.none,
                                contentPadding: EdgeInsets.symmetric(
                                  horizontal: 14,
                                  vertical: 8,
                                ),
                              ),
                              onSubmitted: (_) {
                                if (!taskRunning) onSend();
                              },
                            ),
                            const SizedBox(height: 4),
                            LayoutBuilder(
                              builder: (context, constraints) {
                                final compact = constraints.maxWidth < 420;
                                // Round icon buttons as in the reference. The
                                // action, callbacks and enabled state are
                                // unchanged; the label moves to the tooltip.
                                const circle = Size(42, 42);
                                final action = taskRunning
                                    ? Tooltip(
                                        message: 'Cancel',
                                        child: OutlinedButton(
                                          onPressed: onCancel,
                                          style: OutlinedButton.styleFrom(
                                            shape: const CircleBorder(),
                                            side: BorderSide.none,
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.stop_rounded, size: 19),
                                        ),
                                      )
                                    : Tooltip(
                                        message: 'Send',
                                        child: FilledButton(
                                          onPressed: onSend,
                                          style: FilledButton.styleFrom(
                                            shape: const CircleBorder(),
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.arrow_upward_rounded, size: 20),
                                        ),
                                      );
                                // Voice is presentation-only for now (no handler),
                                // so it is rendered disabled.
                                final voice = Tooltip(
                                  message: 'Voice',
                                  child: OutlinedButton(
                                    key: const ValueKey<String>('voice-button'),
                                    onPressed: null,
                                    style: OutlinedButton.styleFrom(
                                      shape: const CircleBorder(),
                                      side: BorderSide.none,
                                      padding: EdgeInsets.zero,
                                      minimumSize: circle,
                                      fixedSize: circle,
                                    ),
                                    child: const Icon(Icons.mic_none_rounded, size: 19),
                                  ),
                                );
                                final toggles = Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    const _ComposerToggle(
                                      key: ValueKey<String>('web-search-toggle'),
                                      tooltip: 'Search the web',
                                      icon: Icons.language_rounded,
                                    ),
                                    const SizedBox(width: 8),
                                    const _ComposerToggle(
                                      key: ValueKey<String>('computer-use-toggle'),
                                      tooltip: 'Computer use',
                                      icon: Icons.desktop_windows_outlined,
                                      label: 'Computer use',
                                    ),
                                    const SizedBox(width: 8),
                                    Flexible(
                                      child: ConstrainedBox(
                                        constraints: const BoxConstraints(maxWidth: 220),
                                        child: DropdownButtonHideUnderline(
                                          child: DropdownButton<String>(
                                            key: const ValueKey<String>('chat-provider-selector'),
                                            value: providers.any((p) => p['id'] == selectedProviderId) ? selectedProviderId : null,
                                            hint: Text(providersLoading ? 'Loading models…' : 'Choose model', overflow: TextOverflow.ellipsis),
                                            isDense: true,
                                            isExpanded: true,
                                            dropdownColor: MyAgentTokens.surfaceRaised,
                                            items: providers.map((provider) => DropdownMenuItem<String>(
                                              value: provider['id'] as String,
                                              child: Text(_providerModelLabel(provider), overflow: TextOverflow.ellipsis, maxLines: 1),
                                            )).toList(growable: false),
                                            onChanged: providersLoading ? null : onProviderChanged,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ],
                                );
                                if (compact) {
                                  return Column(
                                    crossAxisAlignment: CrossAxisAlignment.stretch,
                                    children: [
                                      Row(
                                        children: [
                                          toggles,
                                          const Spacer(),
                                          voice,
                                          const SizedBox(width: 8),
                                          action,
                                        ],
                                      ),
                                    ],
                                  );
                                }
                                return Row(
                                  children: [
                                    toggles,
                                    const Spacer(),
                                    voice,
                                    const SizedBox(width: 8),
                                    action,
                                  ],
                                );
                              },
                            ),
                          ],
                          ),
                        ),
                          ],
                        ),
                      ),
                      if (taskRunning) ...[
                        const SizedBox(height: 16),
                        ActiveTaskProgressView(items: activeProgress),
                      ],
                      const SizedBox(height: 18),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      );
}

/// On/off chip in the composer. Local presentation state only: it is not
/// read by any task, provider or backend logic yet.
class _ComposerToggle extends StatefulWidget {
  const _ComposerToggle({
    super.key,
    required this.tooltip,
    required this.icon,
    this.label,
  });

  final String tooltip;
  final IconData icon;
  final String? label;

  @override
  State<_ComposerToggle> createState() => _ComposerToggleState();
}

class _ComposerToggleState extends State<_ComposerToggle> {
  bool active = false;

  @override
  Widget build(BuildContext context) {
    final color = active ? MyAgentTokens.primaryBright : MyAgentTokens.textSecondary;
    return Tooltip(
      message: widget.tooltip,
      child: Semantics(
        button: true,
        toggled: active,
        label: widget.tooltip,
        child: InkWell(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
          onTap: () => setState(() => active = !active),
          child: AnimatedContainer(
            duration: MyAgentTokens.animationFast,
            height: 36,
            padding: EdgeInsets.symmetric(horizontal: widget.label == null ? 10 : 14),
            decoration: BoxDecoration(
              color: active ? MyAgentTokens.primary.withValues(alpha: 0.16) : MyAgentTokens.glass,
              borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
              border: active
                  ? Border.all(color: MyAgentTokens.primaryBright.withValues(alpha: 0.8))
                  : Border.all(color: Colors.transparent),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(widget.icon, size: 17, color: color),
                if (widget.label != null) ...[
                  const SizedBox(width: 7),
                  Text(widget.label!, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: color)),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class ActiveTaskProgressView extends StatefulWidget {
  final List<Map<String, dynamic>> items;

  const ActiveTaskProgressView({super.key, required this.items});

  @override
  State<ActiveTaskProgressView> createState() => _ActiveTaskProgressViewState();
}

class _ActiveTaskProgressViewState extends State<ActiveTaskProgressView>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Shader _progressShader(Rect bounds) {
    final shift = (_controller.value * 2) - 1;
    return LinearGradient(
      begin: Alignment(shift - 1.4, 0),
      end: Alignment(shift + 1.4, 0),
      colors: const [
        Colors.white38,
        Colors.white,
        primary,
        Colors.white,
        Colors.white38,
      ],
      stops: const [0.0, 0.32, 0.5, 0.68, 1.0],
    ).createShader(bounds);
  }

  @override
  Widget build(BuildContext context) {
    final visibleItems = widget.items.isEmpty
        ? const [
            {'id': 'preparing', 'label': 'Preparing task…'},
          ]
        : widget.items;

    return Container(
      width: double.infinity,
      constraints: const BoxConstraints(maxWidth: 800),
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 15),
      decoration: BoxDecoration(
        color: surface,
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
        border: Border.all(color: primary.withValues(alpha: 0.28)),
        boxShadow: [
          BoxShadow(
            color: primary.withValues(alpha: 0.08),
            blurRadius: 18,
            spreadRadius: 1,
          ),
        ],
      ),
      child: AnimatedSize(
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOut,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                AnimatedBuilder(
                  animation: _controller,
                  builder: (context, child) => Transform.rotate(
                    angle: _controller.value * 6.283185307,
                    child: ShaderMask(
                      blendMode: BlendMode.srcIn,
                      shaderCallback: _progressShader,
                      child: child,
                    ),
                  ),
                  child: const Icon(
                    Icons.auto_awesome_rounded,
                    size: 17,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(width: 9),
                Expanded(
                  child: ShaderMask(
                    blendMode: BlendMode.srcIn,
                    shaderCallback: _progressShader,
                    child: const Text(
                      'Working…',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.4,
                      ),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            for (final item in visibleItems)
              Padding(
                key: ValueKey<String>('active-progress-${item['id']}'),
                padding: const EdgeInsets.symmetric(vertical: 4),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    AnimatedBuilder(
                      animation: _controller,
                      builder: (context, child) => Opacity(
                        opacity: 0.45 +
                            (0.55 *
                                (0.5 +
                                    (0.5 *
                                        (1 -
                                            ((_controller.value - 0.5).abs() *
                                                2))))),
                        child: child,
                      ),
                      child: const Padding(
                        padding: EdgeInsets.only(top: 3),
                        child: Icon(
                          Icons.circle,
                          size: 6,
                          color: primary,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: ShaderMask(
                        blendMode: BlendMode.srcIn,
                        shaderCallback: _progressShader,
                        child: Text(
                          item['label']?.toString() ?? '',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                            height: 1.35,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
class StatusCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String description;
  final String? action;
  final VoidCallback onPressed;

  const StatusCard({
    super.key,
    required this.icon,
    required this.title,
    required this.description,
    required this.action,
    required this.onPressed,
  });

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: surface,
      borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
      border: Border.all(color: border),
    ),
    child: LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 320;
        final content = Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: MyAgentTokens.textMuted),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 12),
                  ),
                ],
              ),
            ),
          ],
        );

        if (action == null) return content;

        if (compact) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              content,
              const SizedBox(height: 12),
              FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: ElevatedButton(
                  onPressed: onPressed,
                  child: Text(action!),
                ),
              ),
            ],
          );
        }

        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(child: content),
            const SizedBox(width: 12),
            ElevatedButton(
              onPressed: onPressed,
              child: Text(action!),
            ),
          ],
        );
      },
    ),
  );
}
class AgentSidebar extends StatelessWidget {
  final VoidCallback onNewChat;
  final VoidCallback onOpenConversations;
  final VoidCallback onOpenProjects;
  final VoidCallback onOpenSettings;

  const AgentSidebar({
    super.key,
    required this.onNewChat,
    required this.onOpenConversations,
    required this.onOpenProjects,
    required this.onOpenSettings,
  });

  Widget _button({
    required String tooltip,
    required IconData icon,
    required VoidCallback onPressed,
    bool selected = false,
  }) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 6),
    child: DecoratedBox(
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        boxShadow: selected
            ? [
                BoxShadow(
                  color: MyAgentTokens.primary.withValues(alpha: 0.38),
                  blurRadius: 16,
                ),
              ]
            : null,
      ),
      child: Tooltip(
        message: tooltip,
        child: IconButton(
          onPressed: onPressed,
          icon: Icon(icon, size: 19),
          style: IconButton.styleFrom(
            fixedSize: const Size(42, 42),
            backgroundColor: selected
                ? MyAgentTokens.primary.withValues(alpha: 0.22)
                : Colors.transparent,
            foregroundColor: selected
                ? MyAgentTokens.primaryBright
                : MyAgentTokens.textSecondary,
            shape: const CircleBorder(),
          ),
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => Container(
    width: 76,
    // Transparent: the icons float over the backdrop like the reference.
    color: Colors.transparent,
    child: Column(
      children: [
        const SizedBox(height: 18),
        const Text('M', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, letterSpacing: -0.5)),
        const SizedBox(height: 12),
        Container(width: 30, height: 1, color: MyAgentTokens.border),
        const SizedBox(height: 14),
        _button(tooltip: 'New chat', icon: Icons.add_comment_outlined, onPressed: onNewChat, selected: true),
        _button(tooltip: 'Chat history', icon: Icons.history_rounded, onPressed: onOpenConversations),
        _button(tooltip: 'Projects', icon: Icons.folder_open_outlined, onPressed: onOpenProjects),
        const Spacer(),
        _button(tooltip: 'Settings', icon: Icons.settings_outlined, onPressed: onOpenSettings),
        const SizedBox(height: 18),
      ],
    ),
  );
}

class TopBar extends StatelessWidget {
  final bool connected;
  final VoidCallback onRefresh;
  final VoidCallback onToggleSidebar;
  const TopBar({super.key, required this.connected, required this.onRefresh, required this.onToggleSidebar});

  @override
  Widget build(BuildContext context) => Container(
    height: 58,
    padding: const EdgeInsets.symmetric(horizontal: 22),
    // Transparent so the backdrop glow shows through, as in the reference.
    color: Colors.transparent,
    child: Row(
      children: [
        const Text('MYAGENT', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 1.4, color: MyAgentTokens.textSecondary)),
        const Spacer(),
        Container(
          width: 7,
          height: 7,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: connected ? MyAgentTokens.success : MyAgentTokens.warning,
          ),
        ),
        const SizedBox(width: 8),
        Text(connected ? 'Connected' : 'Offline', style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 11)),
        const SizedBox(width: 8),
        IconButton(tooltip: 'Refresh connection', onPressed: onRefresh, icon: const Icon(Icons.refresh_rounded, size: 18)),
      ],
    ),
  );
}
, caseSensitive: false),
      '',
    );
    label = label.replaceFirst(
      RegExp(r'\.(?:gguf|ggml|bin|safetensors|onnx|pt|pth)
          physics: const ClampingScrollPhysics(),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight),
            child: Center(
              child: Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: constraints.maxWidth < 600 ? 20 : 36,
                  vertical: 28,
                ),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 780),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Center(child: MyAgentOrb(size: 112)),
                      const SizedBox(height: 24),
                      Text(
                        'Hi there',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(color: MyAgentTokens.textMuted),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'How can I help today?',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.headlineMedium,
                      ),
                      const SizedBox(height: 10),
                      ConversationTimeline(
                        messages: conversationMessages,
                        isLoading: conversationLoading,
                        error: conversationError,
                        onRetry: onRetryConversation,
                      ),
                      const SizedBox(height: 28),
                      // Glass frame around an ink-black input well, as in the
                      // reference composer. Presentation only.
                      Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: MyAgentTokens.glassFrame,
                          borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge + 4),
                          border: Border.all(color: MyAgentTokens.glassBorder),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.22),
                              blurRadius: 34,
                              offset: const Offset(0, 14),
                            ),
                          ],
                        ),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Padding(
                              padding: const EdgeInsets.fromLTRB(12, 6, 12, 10),
                              child: Row(children: [
                                const Icon(Icons.bolt_rounded, size: 15, color: MyAgentTokens.textPrimary),
                                const SizedBox(width: 8),
                                const Expanded(
                                  child: Text(
                                    'Chat with powerful cloud and local ai models',
                                    style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 12, fontWeight: FontWeight.w600),
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                              ]),
                            ),
                            if (!providersLoading && providers.isEmpty)
                              const Padding(
                                padding: EdgeInsets.fromLTRB(16, 0, 16, 10),
                                child: Align(
                                  alignment: Alignment.centerLeft,
                                  child: Text(
                                    'No active providers. Add or enable one in Settings → Providers.',
                                    key: ValueKey<String>('chat-provider-empty-guidance'),
                                    style: TextStyle(
                                      color: MyAgentTokens.textSecondary,
                                      fontSize: 12,
                                    ),
                                  ),
                                ),
                              ),
                            Container(
                          margin: const EdgeInsets.symmetric(horizontal: 14),
                          padding: const EdgeInsets.all(6),
                          decoration: BoxDecoration(
                            color: MyAgentTokens.surfaceInset,
                            borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
                          ),
                          child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            TextField(
                              controller: controller,
                              minLines: 2,
                              maxLines: 6,
                              textCapitalization: TextCapitalization.sentences,
                              decoration: const InputDecoration(
                                hintText: 'Ask me anything…',
                                filled: false,
                                border: InputBorder.none,
                                enabledBorder: InputBorder.none,
                                focusedBorder: InputBorder.none,
                                contentPadding: EdgeInsets.symmetric(
                                  horizontal: 14,
                                  vertical: 8,
                                ),
                              ),
                              onSubmitted: (_) {
                                if (!taskRunning) onSend();
                              },
                            ),
                            const SizedBox(height: 4),
                            LayoutBuilder(
                              builder: (context, constraints) {
                                final compact = constraints.maxWidth < 420;
                                // Round icon buttons as in the reference. The
                                // action, callbacks and enabled state are
                                // unchanged; the label moves to the tooltip.
                                const circle = Size(42, 42);
                                final action = taskRunning
                                    ? Tooltip(
                                        message: 'Cancel',
                                        child: OutlinedButton(
                                          onPressed: onCancel,
                                          style: OutlinedButton.styleFrom(
                                            shape: const CircleBorder(),
                                            side: BorderSide.none,
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.stop_rounded, size: 19),
                                        ),
                                      )
                                    : Tooltip(
                                        message: 'Send',
                                        child: FilledButton(
                                          onPressed: onSend,
                                          style: FilledButton.styleFrom(
                                            shape: const CircleBorder(),
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.arrow_upward_rounded, size: 20),
                                        ),
                                      );
                                // Voice is presentation-only for now (no handler),
                                // so it is rendered disabled.
                                final voice = Tooltip(
                                  message: 'Voice',
                                  child: OutlinedButton(
                                    key: const ValueKey<String>('voice-button'),
                                    onPressed: null,
                                    style: OutlinedButton.styleFrom(
                                      shape: const CircleBorder(),
                                      side: BorderSide.none,
                                      padding: EdgeInsets.zero,
                                      minimumSize: circle,
                                      fixedSize: circle,
                                    ),
                                    child: const Icon(Icons.mic_none_rounded, size: 19),
                                  ),
                                );
                                final toggles = Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    const _ComposerToggle(
                                      key: ValueKey<String>('web-search-toggle'),
                                      tooltip: 'Search the web',
                                      icon: Icons.language_rounded,
                                    ),
                                    const SizedBox(width: 8),
                                    const _ComposerToggle(
                                      key: ValueKey<String>('computer-use-toggle'),
                                      tooltip: 'Computer use',
                                      icon: Icons.desktop_windows_outlined,
                                      label: 'Computer use',
                                    ),
                                    const SizedBox(width: 8),
                                    Flexible(
                                      child: ConstrainedBox(
                                        constraints: const BoxConstraints(maxWidth: 220),
                                        child: DropdownButtonHideUnderline(
                                          child: DropdownButton<String>(
                                            key: const ValueKey<String>('chat-provider-selector'),
                                            value: providers.any((p) => p['id'] == selectedProviderId) ? selectedProviderId : null,
                                            hint: Text(providersLoading ? 'Loading models…' : 'Choose model', overflow: TextOverflow.ellipsis),
                                            isDense: true,
                                            isExpanded: true,
                                            dropdownColor: MyAgentTokens.surfaceRaised,
                                            items: providers.map((provider) => DropdownMenuItem<String>(
                                              value: provider['id'] as String,
                                              child: Text(_providerModelLabel(provider), overflow: TextOverflow.ellipsis, maxLines: 1),
                                            )).toList(growable: false),
                                            onChanged: providersLoading ? null : onProviderChanged,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ],
                                );
                                if (compact) {
                                  return Column(
                                    crossAxisAlignment: CrossAxisAlignment.stretch,
                                    children: [
                                      Row(
                                        children: [
                                          toggles,
                                          const Spacer(),
                                          voice,
                                          const SizedBox(width: 8),
                                          action,
                                        ],
                                      ),
                                    ],
                                  );
                                }
                                return Row(
                                  children: [
                                    toggles,
                                    const Spacer(),
                                    voice,
                                    const SizedBox(width: 8),
                                    action,
                                  ],
                                );
                              },
                            ),
                          ],
                          ),
                        ),
                          ],
                        ),
                      ),
                      if (taskRunning) ...[
                        const SizedBox(height: 16),
                        ActiveTaskProgressView(items: activeProgress),
                      ],
                      const SizedBox(height: 18),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      );
}

/// On/off chip in the composer. Local presentation state only: it is not
/// read by any task, provider or backend logic yet.
class _ComposerToggle extends StatefulWidget {
  const _ComposerToggle({
    super.key,
    required this.tooltip,
    required this.icon,
    this.label,
  });

  final String tooltip;
  final IconData icon;
  final String? label;

  @override
  State<_ComposerToggle> createState() => _ComposerToggleState();
}

class _ComposerToggleState extends State<_ComposerToggle> {
  bool active = false;

  @override
  Widget build(BuildContext context) {
    final color = active ? MyAgentTokens.primaryBright : MyAgentTokens.textSecondary;
    return Tooltip(
      message: widget.tooltip,
      child: Semantics(
        button: true,
        toggled: active,
        label: widget.tooltip,
        child: InkWell(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
          onTap: () => setState(() => active = !active),
          child: AnimatedContainer(
            duration: MyAgentTokens.animationFast,
            height: 36,
            padding: EdgeInsets.symmetric(horizontal: widget.label == null ? 10 : 14),
            decoration: BoxDecoration(
              color: active ? MyAgentTokens.primary.withValues(alpha: 0.16) : MyAgentTokens.glass,
              borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
              border: active
                  ? Border.all(color: MyAgentTokens.primaryBright.withValues(alpha: 0.8))
                  : Border.all(color: Colors.transparent),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(widget.icon, size: 17, color: color),
                if (widget.label != null) ...[
                  const SizedBox(width: 7),
                  Text(widget.label!, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: color)),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class ActiveTaskProgressView extends StatefulWidget {
  final List<Map<String, dynamic>> items;

  const ActiveTaskProgressView({super.key, required this.items});

  @override
  State<ActiveTaskProgressView> createState() => _ActiveTaskProgressViewState();
}

class _ActiveTaskProgressViewState extends State<ActiveTaskProgressView>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Shader _progressShader(Rect bounds) {
    final shift = (_controller.value * 2) - 1;
    return LinearGradient(
      begin: Alignment(shift - 1.4, 0),
      end: Alignment(shift + 1.4, 0),
      colors: const [
        Colors.white38,
        Colors.white,
        primary,
        Colors.white,
        Colors.white38,
      ],
      stops: const [0.0, 0.32, 0.5, 0.68, 1.0],
    ).createShader(bounds);
  }

  @override
  Widget build(BuildContext context) {
    final visibleItems = widget.items.isEmpty
        ? const [
            {'id': 'preparing', 'label': 'Preparing task…'},
          ]
        : widget.items;

    return Container(
      width: double.infinity,
      constraints: const BoxConstraints(maxWidth: 800),
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 15),
      decoration: BoxDecoration(
        color: surface,
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
        border: Border.all(color: primary.withValues(alpha: 0.28)),
        boxShadow: [
          BoxShadow(
            color: primary.withValues(alpha: 0.08),
            blurRadius: 18,
            spreadRadius: 1,
          ),
        ],
      ),
      child: AnimatedSize(
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOut,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                AnimatedBuilder(
                  animation: _controller,
                  builder: (context, child) => Transform.rotate(
                    angle: _controller.value * 6.283185307,
                    child: ShaderMask(
                      blendMode: BlendMode.srcIn,
                      shaderCallback: _progressShader,
                      child: child,
                    ),
                  ),
                  child: const Icon(
                    Icons.auto_awesome_rounded,
                    size: 17,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(width: 9),
                Expanded(
                  child: ShaderMask(
                    blendMode: BlendMode.srcIn,
                    shaderCallback: _progressShader,
                    child: const Text(
                      'Working…',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.4,
                      ),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            for (final item in visibleItems)
              Padding(
                key: ValueKey<String>('active-progress-${item['id']}'),
                padding: const EdgeInsets.symmetric(vertical: 4),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    AnimatedBuilder(
                      animation: _controller,
                      builder: (context, child) => Opacity(
                        opacity: 0.45 +
                            (0.55 *
                                (0.5 +
                                    (0.5 *
                                        (1 -
                                            ((_controller.value - 0.5).abs() *
                                                2))))),
                        child: child,
                      ),
                      child: const Padding(
                        padding: EdgeInsets.only(top: 3),
                        child: Icon(
                          Icons.circle,
                          size: 6,
                          color: primary,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: ShaderMask(
                        blendMode: BlendMode.srcIn,
                        shaderCallback: _progressShader,
                        child: Text(
                          item['label']?.toString() ?? '',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                            height: 1.35,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
class StatusCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String description;
  final String? action;
  final VoidCallback onPressed;

  const StatusCard({
    super.key,
    required this.icon,
    required this.title,
    required this.description,
    required this.action,
    required this.onPressed,
  });

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: surface,
      borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
      border: Border.all(color: border),
    ),
    child: LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 320;
        final content = Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: MyAgentTokens.textMuted),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 12),
                  ),
                ],
              ),
            ),
          ],
        );

        if (action == null) return content;

        if (compact) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              content,
              const SizedBox(height: 12),
              FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: ElevatedButton(
                  onPressed: onPressed,
                  child: Text(action!),
                ),
              ),
            ],
          );
        }

        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(child: content),
            const SizedBox(width: 12),
            ElevatedButton(
              onPressed: onPressed,
              child: Text(action!),
            ),
          ],
        );
      },
    ),
  );
}
class AgentSidebar extends StatelessWidget {
  final VoidCallback onNewChat;
  final VoidCallback onOpenConversations;
  final VoidCallback onOpenProjects;
  final VoidCallback onOpenSettings;

  const AgentSidebar({
    super.key,
    required this.onNewChat,
    required this.onOpenConversations,
    required this.onOpenProjects,
    required this.onOpenSettings,
  });

  Widget _button({
    required String tooltip,
    required IconData icon,
    required VoidCallback onPressed,
    bool selected = false,
  }) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 6),
    child: DecoratedBox(
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        boxShadow: selected
            ? [
                BoxShadow(
                  color: MyAgentTokens.primary.withValues(alpha: 0.38),
                  blurRadius: 16,
                ),
              ]
            : null,
      ),
      child: Tooltip(
        message: tooltip,
        child: IconButton(
          onPressed: onPressed,
          icon: Icon(icon, size: 19),
          style: IconButton.styleFrom(
            fixedSize: const Size(42, 42),
            backgroundColor: selected
                ? MyAgentTokens.primary.withValues(alpha: 0.22)
                : Colors.transparent,
            foregroundColor: selected
                ? MyAgentTokens.primaryBright
                : MyAgentTokens.textSecondary,
            shape: const CircleBorder(),
          ),
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => Container(
    width: 76,
    // Transparent: the icons float over the backdrop like the reference.
    color: Colors.transparent,
    child: Column(
      children: [
        const SizedBox(height: 18),
        const Text('M', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, letterSpacing: -0.5)),
        const SizedBox(height: 12),
        Container(width: 30, height: 1, color: MyAgentTokens.border),
        const SizedBox(height: 14),
        _button(tooltip: 'New chat', icon: Icons.add_comment_outlined, onPressed: onNewChat, selected: true),
        _button(tooltip: 'Chat history', icon: Icons.history_rounded, onPressed: onOpenConversations),
        _button(tooltip: 'Projects', icon: Icons.folder_open_outlined, onPressed: onOpenProjects),
        const Spacer(),
        _button(tooltip: 'Settings', icon: Icons.settings_outlined, onPressed: onOpenSettings),
        const SizedBox(height: 18),
      ],
    ),
  );
}

class TopBar extends StatelessWidget {
  final bool connected;
  final VoidCallback onRefresh;
  final VoidCallback onToggleSidebar;
  const TopBar({super.key, required this.connected, required this.onRefresh, required this.onToggleSidebar});

  @override
  Widget build(BuildContext context) => Container(
    height: 58,
    padding: const EdgeInsets.symmetric(horizontal: 22),
    // Transparent so the backdrop glow shows through, as in the reference.
    color: Colors.transparent,
    child: Row(
      children: [
        const Text('MYAGENT', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 1.4, color: MyAgentTokens.textSecondary)),
        const Spacer(),
        Container(
          width: 7,
          height: 7,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: connected ? MyAgentTokens.success : MyAgentTokens.warning,
          ),
        ),
        const SizedBox(width: 8),
        Text(connected ? 'Connected' : 'Offline', style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 11)),
        const SizedBox(width: 8),
        IconButton(tooltip: 'Refresh connection', onPressed: onRefresh, icon: const Icon(Icons.refresh_rounded, size: 18)),
      ],
    ),
  );
}
, caseSensitive: false),
      '',
    );
    return label.replaceAll(RegExp(r'^[\s·|–—:-]+|[\s·|–—:-]+
          physics: const ClampingScrollPhysics(),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight),
            child: Center(
              child: Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: constraints.maxWidth < 600 ? 20 : 36,
                  vertical: 28,
                ),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 780),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Center(child: MyAgentOrb(size: 112)),
                      const SizedBox(height: 24),
                      Text(
                        'Hi there',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(color: MyAgentTokens.textMuted),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'How can I help today?',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.headlineMedium,
                      ),
                      const SizedBox(height: 10),
                      ConversationTimeline(
                        messages: conversationMessages,
                        isLoading: conversationLoading,
                        error: conversationError,
                        onRetry: onRetryConversation,
                      ),
                      const SizedBox(height: 28),
                      // Glass frame around an ink-black input well, as in the
                      // reference composer. Presentation only.
                      Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: MyAgentTokens.glassFrame,
                          borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge + 4),
                          border: Border.all(color: MyAgentTokens.glassBorder),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.22),
                              blurRadius: 34,
                              offset: const Offset(0, 14),
                            ),
                          ],
                        ),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Padding(
                              padding: const EdgeInsets.fromLTRB(12, 6, 12, 10),
                              child: Row(children: [
                                const Icon(Icons.bolt_rounded, size: 15, color: MyAgentTokens.textPrimary),
                                const SizedBox(width: 8),
                                const Expanded(
                                  child: Text(
                                    'Chat with powerful cloud and local ai models',
                                    style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 12, fontWeight: FontWeight.w600),
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                              ]),
                            ),
                            if (!providersLoading && providers.isEmpty)
                              const Padding(
                                padding: EdgeInsets.fromLTRB(16, 0, 16, 10),
                                child: Align(
                                  alignment: Alignment.centerLeft,
                                  child: Text(
                                    'No active providers. Add or enable one in Settings → Providers.',
                                    key: ValueKey<String>('chat-provider-empty-guidance'),
                                    style: TextStyle(
                                      color: MyAgentTokens.textSecondary,
                                      fontSize: 12,
                                    ),
                                  ),
                                ),
                              ),
                            Container(
                          margin: const EdgeInsets.symmetric(horizontal: 14),
                          padding: const EdgeInsets.all(6),
                          decoration: BoxDecoration(
                            color: MyAgentTokens.surfaceInset,
                            borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
                          ),
                          child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            TextField(
                              controller: controller,
                              minLines: 2,
                              maxLines: 6,
                              textCapitalization: TextCapitalization.sentences,
                              decoration: const InputDecoration(
                                hintText: 'Ask me anything…',
                                filled: false,
                                border: InputBorder.none,
                                enabledBorder: InputBorder.none,
                                focusedBorder: InputBorder.none,
                                contentPadding: EdgeInsets.symmetric(
                                  horizontal: 14,
                                  vertical: 8,
                                ),
                              ),
                              onSubmitted: (_) {
                                if (!taskRunning) onSend();
                              },
                            ),
                            const SizedBox(height: 4),
                            LayoutBuilder(
                              builder: (context, constraints) {
                                final compact = constraints.maxWidth < 420;
                                // Round icon buttons as in the reference. The
                                // action, callbacks and enabled state are
                                // unchanged; the label moves to the tooltip.
                                const circle = Size(42, 42);
                                final action = taskRunning
                                    ? Tooltip(
                                        message: 'Cancel',
                                        child: OutlinedButton(
                                          onPressed: onCancel,
                                          style: OutlinedButton.styleFrom(
                                            shape: const CircleBorder(),
                                            side: BorderSide.none,
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.stop_rounded, size: 19),
                                        ),
                                      )
                                    : Tooltip(
                                        message: 'Send',
                                        child: FilledButton(
                                          onPressed: onSend,
                                          style: FilledButton.styleFrom(
                                            shape: const CircleBorder(),
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.arrow_upward_rounded, size: 20),
                                        ),
                                      );
                                // Voice is presentation-only for now (no handler),
                                // so it is rendered disabled.
                                final voice = Tooltip(
                                  message: 'Voice',
                                  child: OutlinedButton(
                                    key: const ValueKey<String>('voice-button'),
                                    onPressed: null,
                                    style: OutlinedButton.styleFrom(
                                      shape: const CircleBorder(),
                                      side: BorderSide.none,
                                      padding: EdgeInsets.zero,
                                      minimumSize: circle,
                                      fixedSize: circle,
                                    ),
                                    child: const Icon(Icons.mic_none_rounded, size: 19),
                                  ),
                                );
                                final toggles = Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    const _ComposerToggle(
                                      key: ValueKey<String>('web-search-toggle'),
                                      tooltip: 'Search the web',
                                      icon: Icons.language_rounded,
                                    ),
                                    const SizedBox(width: 8),
                                    const _ComposerToggle(
                                      key: ValueKey<String>('computer-use-toggle'),
                                      tooltip: 'Computer use',
                                      icon: Icons.desktop_windows_outlined,
                                      label: 'Computer use',
                                    ),
                                    const SizedBox(width: 8),
                                    Flexible(
                                      child: ConstrainedBox(
                                        constraints: const BoxConstraints(maxWidth: 220),
                                        child: DropdownButtonHideUnderline(
                                          child: DropdownButton<String>(
                                            key: const ValueKey<String>('chat-provider-selector'),
                                            value: providers.any((p) => p['id'] == selectedProviderId) ? selectedProviderId : null,
                                            hint: Text(providersLoading ? 'Loading models…' : 'Choose model', overflow: TextOverflow.ellipsis),
                                            isDense: true,
                                            isExpanded: true,
                                            dropdownColor: MyAgentTokens.surfaceRaised,
                                            items: providers.map((provider) => DropdownMenuItem<String>(
                                              value: provider['id'] as String,
                                              child: Text(_providerModelLabel(provider), overflow: TextOverflow.ellipsis, maxLines: 1),
                                            )).toList(growable: false),
                                            onChanged: providersLoading ? null : onProviderChanged,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ],
                                );
                                if (compact) {
                                  return Column(
                                    crossAxisAlignment: CrossAxisAlignment.stretch,
                                    children: [
                                      Row(
                                        children: [
                                          toggles,
                                          const Spacer(),
                                          voice,
                                          const SizedBox(width: 8),
                                          action,
                                        ],
                                      ),
                                    ],
                                  );
                                }
                                return Row(
                                  children: [
                                    toggles,
                                    const Spacer(),
                                    voice,
                                    const SizedBox(width: 8),
                                    action,
                                  ],
                                );
                              },
                            ),
                          ],
                          ),
                        ),
                          ],
                        ),
                      ),
                      if (taskRunning) ...[
                        const SizedBox(height: 16),
                        ActiveTaskProgressView(items: activeProgress),
                      ],
                      const SizedBox(height: 18),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      );
}

/// On/off chip in the composer. Local presentation state only: it is not
/// read by any task, provider or backend logic yet.
class _ComposerToggle extends StatefulWidget {
  const _ComposerToggle({
    super.key,
    required this.tooltip,
    required this.icon,
    this.label,
  });

  final String tooltip;
  final IconData icon;
  final String? label;

  @override
  State<_ComposerToggle> createState() => _ComposerToggleState();
}

class _ComposerToggleState extends State<_ComposerToggle> {
  bool active = false;

  @override
  Widget build(BuildContext context) {
    final color = active ? MyAgentTokens.primaryBright : MyAgentTokens.textSecondary;
    return Tooltip(
      message: widget.tooltip,
      child: Semantics(
        button: true,
        toggled: active,
        label: widget.tooltip,
        child: InkWell(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
          onTap: () => setState(() => active = !active),
          child: AnimatedContainer(
            duration: MyAgentTokens.animationFast,
            height: 36,
            padding: EdgeInsets.symmetric(horizontal: widget.label == null ? 10 : 14),
            decoration: BoxDecoration(
              color: active ? MyAgentTokens.primary.withValues(alpha: 0.16) : MyAgentTokens.glass,
              borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
              border: active
                  ? Border.all(color: MyAgentTokens.primaryBright.withValues(alpha: 0.8))
                  : Border.all(color: Colors.transparent),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(widget.icon, size: 17, color: color),
                if (widget.label != null) ...[
                  const SizedBox(width: 7),
                  Text(widget.label!, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: color)),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class ActiveTaskProgressView extends StatefulWidget {
  final List<Map<String, dynamic>> items;

  const ActiveTaskProgressView({super.key, required this.items});

  @override
  State<ActiveTaskProgressView> createState() => _ActiveTaskProgressViewState();
}

class _ActiveTaskProgressViewState extends State<ActiveTaskProgressView>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Shader _progressShader(Rect bounds) {
    final shift = (_controller.value * 2) - 1;
    return LinearGradient(
      begin: Alignment(shift - 1.4, 0),
      end: Alignment(shift + 1.4, 0),
      colors: const [
        Colors.white38,
        Colors.white,
        primary,
        Colors.white,
        Colors.white38,
      ],
      stops: const [0.0, 0.32, 0.5, 0.68, 1.0],
    ).createShader(bounds);
  }

  @override
  Widget build(BuildContext context) {
    final visibleItems = widget.items.isEmpty
        ? const [
            {'id': 'preparing', 'label': 'Preparing task…'},
          ]
        : widget.items;

    return Container(
      width: double.infinity,
      constraints: const BoxConstraints(maxWidth: 800),
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 15),
      decoration: BoxDecoration(
        color: surface,
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
        border: Border.all(color: primary.withValues(alpha: 0.28)),
        boxShadow: [
          BoxShadow(
            color: primary.withValues(alpha: 0.08),
            blurRadius: 18,
            spreadRadius: 1,
          ),
        ],
      ),
      child: AnimatedSize(
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOut,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                AnimatedBuilder(
                  animation: _controller,
                  builder: (context, child) => Transform.rotate(
                    angle: _controller.value * 6.283185307,
                    child: ShaderMask(
                      blendMode: BlendMode.srcIn,
                      shaderCallback: _progressShader,
                      child: child,
                    ),
                  ),
                  child: const Icon(
                    Icons.auto_awesome_rounded,
                    size: 17,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(width: 9),
                Expanded(
                  child: ShaderMask(
                    blendMode: BlendMode.srcIn,
                    shaderCallback: _progressShader,
                    child: const Text(
                      'Working…',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.4,
                      ),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            for (final item in visibleItems)
              Padding(
                key: ValueKey<String>('active-progress-${item['id']}'),
                padding: const EdgeInsets.symmetric(vertical: 4),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    AnimatedBuilder(
                      animation: _controller,
                      builder: (context, child) => Opacity(
                        opacity: 0.45 +
                            (0.55 *
                                (0.5 +
                                    (0.5 *
                                        (1 -
                                            ((_controller.value - 0.5).abs() *
                                                2))))),
                        child: child,
                      ),
                      child: const Padding(
                        padding: EdgeInsets.only(top: 3),
                        child: Icon(
                          Icons.circle,
                          size: 6,
                          color: primary,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: ShaderMask(
                        blendMode: BlendMode.srcIn,
                        shaderCallback: _progressShader,
                        child: Text(
                          item['label']?.toString() ?? '',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                            height: 1.35,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
class StatusCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String description;
  final String? action;
  final VoidCallback onPressed;

  const StatusCard({
    super.key,
    required this.icon,
    required this.title,
    required this.description,
    required this.action,
    required this.onPressed,
  });

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: surface,
      borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
      border: Border.all(color: border),
    ),
    child: LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 320;
        final content = Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: MyAgentTokens.textMuted),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 12),
                  ),
                ],
              ),
            ),
          ],
        );

        if (action == null) return content;

        if (compact) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              content,
              const SizedBox(height: 12),
              FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: ElevatedButton(
                  onPressed: onPressed,
                  child: Text(action!),
                ),
              ),
            ],
          );
        }

        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(child: content),
            const SizedBox(width: 12),
            ElevatedButton(
              onPressed: onPressed,
              child: Text(action!),
            ),
          ],
        );
      },
    ),
  );
}
class AgentSidebar extends StatelessWidget {
  final VoidCallback onNewChat;
  final VoidCallback onOpenConversations;
  final VoidCallback onOpenProjects;
  final VoidCallback onOpenSettings;

  const AgentSidebar({
    super.key,
    required this.onNewChat,
    required this.onOpenConversations,
    required this.onOpenProjects,
    required this.onOpenSettings,
  });

  Widget _button({
    required String tooltip,
    required IconData icon,
    required VoidCallback onPressed,
    bool selected = false,
  }) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 6),
    child: DecoratedBox(
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        boxShadow: selected
            ? [
                BoxShadow(
                  color: MyAgentTokens.primary.withValues(alpha: 0.38),
                  blurRadius: 16,
                ),
              ]
            : null,
      ),
      child: Tooltip(
        message: tooltip,
        child: IconButton(
          onPressed: onPressed,
          icon: Icon(icon, size: 19),
          style: IconButton.styleFrom(
            fixedSize: const Size(42, 42),
            backgroundColor: selected
                ? MyAgentTokens.primary.withValues(alpha: 0.22)
                : Colors.transparent,
            foregroundColor: selected
                ? MyAgentTokens.primaryBright
                : MyAgentTokens.textSecondary,
            shape: const CircleBorder(),
          ),
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => Container(
    width: 76,
    // Transparent: the icons float over the backdrop like the reference.
    color: Colors.transparent,
    child: Column(
      children: [
        const SizedBox(height: 18),
        const Text('M', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, letterSpacing: -0.5)),
        const SizedBox(height: 12),
        Container(width: 30, height: 1, color: MyAgentTokens.border),
        const SizedBox(height: 14),
        _button(tooltip: 'New chat', icon: Icons.add_comment_outlined, onPressed: onNewChat, selected: true),
        _button(tooltip: 'Chat history', icon: Icons.history_rounded, onPressed: onOpenConversations),
        _button(tooltip: 'Projects', icon: Icons.folder_open_outlined, onPressed: onOpenProjects),
        const Spacer(),
        _button(tooltip: 'Settings', icon: Icons.settings_outlined, onPressed: onOpenSettings),
        const SizedBox(height: 18),
      ],
    ),
  );
}

class TopBar extends StatelessWidget {
  final bool connected;
  final VoidCallback onRefresh;
  final VoidCallback onToggleSidebar;
  const TopBar({super.key, required this.connected, required this.onRefresh, required this.onToggleSidebar});

  @override
  Widget build(BuildContext context) => Container(
    height: 58,
    padding: const EdgeInsets.symmetric(horizontal: 22),
    // Transparent so the backdrop glow shows through, as in the reference.
    color: Colors.transparent,
    child: Row(
      children: [
        const Text('MYAGENT', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 1.4, color: MyAgentTokens.textSecondary)),
        const Spacer(),
        Container(
          width: 7,
          height: 7,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: connected ? MyAgentTokens.success : MyAgentTokens.warning,
          ),
        ),
        const SizedBox(width: 8),
        Text(connected ? 'Connected' : 'Offline', style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 11)),
        const SizedBox(width: 8),
        IconButton(tooltip: 'Refresh connection', onPressed: onRefresh, icon: const Icon(Icons.refresh_rounded, size: 18)),
      ],
    ),
  );
}
), '').trim();
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
        builder: (context, constraints) => SingleChildScrollView(
          physics: const ClampingScrollPhysics(),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight),
            child: Center(
              child: Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: constraints.maxWidth < 600 ? 20 : 36,
                  vertical: 28,
                ),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 780),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    mainAxisSize: MainAxisSize.min,
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      const Center(child: MyAgentOrb(size: 112)),
                      const SizedBox(height: 24),
                      Text(
                        'Hi there',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(color: MyAgentTokens.textMuted),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'How can I help today?',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.headlineMedium,
                      ),
                      const SizedBox(height: 10),
                      ConversationTimeline(
                        messages: conversationMessages,
                        isLoading: conversationLoading,
                        error: conversationError,
                        onRetry: onRetryConversation,
                      ),
                      const SizedBox(height: 28),
                      // Glass frame around an ink-black input well, as in the
                      // reference composer. Presentation only.
                      Container(
                        padding: const EdgeInsets.all(6),
                        decoration: BoxDecoration(
                          color: MyAgentTokens.glassFrame,
                          borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge + 4),
                          border: Border.all(color: MyAgentTokens.glassBorder),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.22),
                              blurRadius: 34,
                              offset: const Offset(0, 14),
                            ),
                          ],
                        ),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Padding(
                              padding: const EdgeInsets.fromLTRB(12, 6, 12, 10),
                              child: Row(children: [
                                const Icon(Icons.bolt_rounded, size: 15, color: MyAgentTokens.textPrimary),
                                const SizedBox(width: 8),
                                const Expanded(
                                  child: Text(
                                    'Chat with powerful cloud and local ai models',
                                    style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 12, fontWeight: FontWeight.w600),
                                    maxLines: 1,
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                              ]),
                            ),
                            if (!providersLoading && providers.isEmpty)
                              const Padding(
                                padding: EdgeInsets.fromLTRB(16, 0, 16, 10),
                                child: Align(
                                  alignment: Alignment.centerLeft,
                                  child: Text(
                                    'No active providers. Add or enable one in Settings → Providers.',
                                    key: ValueKey<String>('chat-provider-empty-guidance'),
                                    style: TextStyle(
                                      color: MyAgentTokens.textSecondary,
                                      fontSize: 12,
                                    ),
                                  ),
                                ),
                              ),
                            Container(
                          margin: const EdgeInsets.symmetric(horizontal: 14),
                          padding: const EdgeInsets.all(6),
                          decoration: BoxDecoration(
                            color: MyAgentTokens.surfaceInset,
                            borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
                          ),
                          child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            TextField(
                              controller: controller,
                              minLines: 2,
                              maxLines: 6,
                              textCapitalization: TextCapitalization.sentences,
                              decoration: const InputDecoration(
                                hintText: 'Ask me anything…',
                                filled: false,
                                border: InputBorder.none,
                                enabledBorder: InputBorder.none,
                                focusedBorder: InputBorder.none,
                                contentPadding: EdgeInsets.symmetric(
                                  horizontal: 14,
                                  vertical: 8,
                                ),
                              ),
                              onSubmitted: (_) {
                                if (!taskRunning) onSend();
                              },
                            ),
                            const SizedBox(height: 4),
                            LayoutBuilder(
                              builder: (context, constraints) {
                                final compact = constraints.maxWidth < 420;
                                // Round icon buttons as in the reference. The
                                // action, callbacks and enabled state are
                                // unchanged; the label moves to the tooltip.
                                const circle = Size(42, 42);
                                final action = taskRunning
                                    ? Tooltip(
                                        message: 'Cancel',
                                        child: OutlinedButton(
                                          onPressed: onCancel,
                                          style: OutlinedButton.styleFrom(
                                            shape: const CircleBorder(),
                                            side: BorderSide.none,
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.stop_rounded, size: 19),
                                        ),
                                      )
                                    : Tooltip(
                                        message: 'Send',
                                        child: FilledButton(
                                          onPressed: onSend,
                                          style: FilledButton.styleFrom(
                                            shape: const CircleBorder(),
                                            padding: EdgeInsets.zero,
                                            minimumSize: circle,
                                            fixedSize: circle,
                                          ),
                                          child: const Icon(Icons.arrow_upward_rounded, size: 20),
                                        ),
                                      );
                                // Voice is presentation-only for now (no handler),
                                // so it is rendered disabled.
                                final voice = Tooltip(
                                  message: 'Voice',
                                  child: OutlinedButton(
                                    key: const ValueKey<String>('voice-button'),
                                    onPressed: null,
                                    style: OutlinedButton.styleFrom(
                                      shape: const CircleBorder(),
                                      side: BorderSide.none,
                                      padding: EdgeInsets.zero,
                                      minimumSize: circle,
                                      fixedSize: circle,
                                    ),
                                    child: const Icon(Icons.mic_none_rounded, size: 19),
                                  ),
                                );
                                final toggles = Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    const _ComposerToggle(
                                      key: ValueKey<String>('web-search-toggle'),
                                      tooltip: 'Search the web',
                                      icon: Icons.language_rounded,
                                    ),
                                    const SizedBox(width: 8),
                                    const _ComposerToggle(
                                      key: ValueKey<String>('computer-use-toggle'),
                                      tooltip: 'Computer use',
                                      icon: Icons.desktop_windows_outlined,
                                      label: 'Computer use',
                                    ),
                                    const SizedBox(width: 8),
                                    Flexible(
                                      child: ConstrainedBox(
                                        constraints: const BoxConstraints(maxWidth: 220),
                                        child: DropdownButtonHideUnderline(
                                          child: DropdownButton<String>(
                                            key: const ValueKey<String>('chat-provider-selector'),
                                            value: providers.any((p) => p['id'] == selectedProviderId) ? selectedProviderId : null,
                                            hint: Text(providersLoading ? 'Loading models…' : 'Choose model', overflow: TextOverflow.ellipsis),
                                            isDense: true,
                                            isExpanded: true,
                                            dropdownColor: MyAgentTokens.surfaceRaised,
                                            items: providers.map((provider) => DropdownMenuItem<String>(
                                              value: provider['id'] as String,
                                              child: Text(_providerModelLabel(provider), overflow: TextOverflow.ellipsis, maxLines: 1),
                                            )).toList(growable: false),
                                            onChanged: providersLoading ? null : onProviderChanged,
                                          ),
                                        ),
                                      ),
                                    ),
                                  ],
                                );
                                if (compact) {
                                  return Column(
                                    crossAxisAlignment: CrossAxisAlignment.stretch,
                                    children: [
                                      Row(
                                        children: [
                                          toggles,
                                          const Spacer(),
                                          voice,
                                          const SizedBox(width: 8),
                                          action,
                                        ],
                                      ),
                                    ],
                                  );
                                }
                                return Row(
                                  children: [
                                    toggles,
                                    const Spacer(),
                                    voice,
                                    const SizedBox(width: 8),
                                    action,
                                  ],
                                );
                              },
                            ),
                          ],
                          ),
                        ),
                          ],
                        ),
                      ),
                      if (taskRunning) ...[
                        const SizedBox(height: 16),
                        ActiveTaskProgressView(items: activeProgress),
                      ],
                      const SizedBox(height: 18),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      );
}

/// On/off chip in the composer. Local presentation state only: it is not
/// read by any task, provider or backend logic yet.
class _ComposerToggle extends StatefulWidget {
  const _ComposerToggle({
    super.key,
    required this.tooltip,
    required this.icon,
    this.label,
  });

  final String tooltip;
  final IconData icon;
  final String? label;

  @override
  State<_ComposerToggle> createState() => _ComposerToggleState();
}

class _ComposerToggleState extends State<_ComposerToggle> {
  bool active = false;

  @override
  Widget build(BuildContext context) {
    final color = active ? MyAgentTokens.primaryBright : MyAgentTokens.textSecondary;
    return Tooltip(
      message: widget.tooltip,
      child: Semantics(
        button: true,
        toggled: active,
        label: widget.tooltip,
        child: InkWell(
          borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
          onTap: () => setState(() => active = !active),
          child: AnimatedContainer(
            duration: MyAgentTokens.animationFast,
            height: 36,
            padding: EdgeInsets.symmetric(horizontal: widget.label == null ? 10 : 14),
            decoration: BoxDecoration(
              color: active ? MyAgentTokens.primary.withValues(alpha: 0.16) : MyAgentTokens.glass,
              borderRadius: BorderRadius.circular(MyAgentTokens.radiusPill),
              border: active
                  ? Border.all(color: MyAgentTokens.primaryBright.withValues(alpha: 0.8))
                  : Border.all(color: Colors.transparent),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(widget.icon, size: 17, color: color),
                if (widget.label != null) ...[
                  const SizedBox(width: 7),
                  Text(widget.label!, style: TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: color)),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class ActiveTaskProgressView extends StatefulWidget {
  final List<Map<String, dynamic>> items;

  const ActiveTaskProgressView({super.key, required this.items});

  @override
  State<ActiveTaskProgressView> createState() => _ActiveTaskProgressViewState();
}

class _ActiveTaskProgressViewState extends State<ActiveTaskProgressView>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Shader _progressShader(Rect bounds) {
    final shift = (_controller.value * 2) - 1;
    return LinearGradient(
      begin: Alignment(shift - 1.4, 0),
      end: Alignment(shift + 1.4, 0),
      colors: const [
        Colors.white38,
        Colors.white,
        primary,
        Colors.white,
        Colors.white38,
      ],
      stops: const [0.0, 0.32, 0.5, 0.68, 1.0],
    ).createShader(bounds);
  }

  @override
  Widget build(BuildContext context) {
    final visibleItems = widget.items.isEmpty
        ? const [
            {'id': 'preparing', 'label': 'Preparing task…'},
          ]
        : widget.items;

    return Container(
      width: double.infinity,
      constraints: const BoxConstraints(maxWidth: 800),
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 15),
      decoration: BoxDecoration(
        color: surface,
        borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
        border: Border.all(color: primary.withValues(alpha: 0.28)),
        boxShadow: [
          BoxShadow(
            color: primary.withValues(alpha: 0.08),
            blurRadius: 18,
            spreadRadius: 1,
          ),
        ],
      ),
      child: AnimatedSize(
        duration: const Duration(milliseconds: 220),
        curve: Curves.easeOut,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                AnimatedBuilder(
                  animation: _controller,
                  builder: (context, child) => Transform.rotate(
                    angle: _controller.value * 6.283185307,
                    child: ShaderMask(
                      blendMode: BlendMode.srcIn,
                      shaderCallback: _progressShader,
                      child: child,
                    ),
                  ),
                  child: const Icon(
                    Icons.auto_awesome_rounded,
                    size: 17,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(width: 9),
                Expanded(
                  child: ShaderMask(
                    blendMode: BlendMode.srcIn,
                    shaderCallback: _progressShader,
                    child: const Text(
                      'Working…',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w800,
                        letterSpacing: 0.4,
                      ),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            for (final item in visibleItems)
              Padding(
                key: ValueKey<String>('active-progress-${item['id']}'),
                padding: const EdgeInsets.symmetric(vertical: 4),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    AnimatedBuilder(
                      animation: _controller,
                      builder: (context, child) => Opacity(
                        opacity: 0.45 +
                            (0.55 *
                                (0.5 +
                                    (0.5 *
                                        (1 -
                                            ((_controller.value - 0.5).abs() *
                                                2))))),
                        child: child,
                      ),
                      child: const Padding(
                        padding: EdgeInsets.only(top: 3),
                        child: Icon(
                          Icons.circle,
                          size: 6,
                          color: primary,
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: ShaderMask(
                        blendMode: BlendMode.srcIn,
                        shaderCallback: _progressShader,
                        child: Text(
                          item['label']?.toString() ?? '',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                            height: 1.35,
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
class StatusCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String description;
  final String? action;
  final VoidCallback onPressed;

  const StatusCard({
    super.key,
    required this.icon,
    required this.title,
    required this.description,
    required this.action,
    required this.onPressed,
  });

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.all(16),
    decoration: BoxDecoration(
      color: surface,
      borderRadius: BorderRadius.circular(MyAgentTokens.radiusXLarge),
      border: Border.all(color: border),
    ),
    child: LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 320;
        final content = Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: MyAgentTokens.textMuted),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 12),
                  ),
                ],
              ),
            ),
          ],
        );

        if (action == null) return content;

        if (compact) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              content,
              const SizedBox(height: 12),
              FittedBox(
                fit: BoxFit.scaleDown,
                alignment: Alignment.centerLeft,
                child: ElevatedButton(
                  onPressed: onPressed,
                  child: Text(action!),
                ),
              ),
            ],
          );
        }

        return Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Expanded(child: content),
            const SizedBox(width: 12),
            ElevatedButton(
              onPressed: onPressed,
              child: Text(action!),
            ),
          ],
        );
      },
    ),
  );
}
class AgentSidebar extends StatelessWidget {
  final VoidCallback onNewChat;
  final VoidCallback onOpenConversations;
  final VoidCallback onOpenProjects;
  final VoidCallback onOpenSettings;

  const AgentSidebar({
    super.key,
    required this.onNewChat,
    required this.onOpenConversations,
    required this.onOpenProjects,
    required this.onOpenSettings,
  });

  Widget _button({
    required String tooltip,
    required IconData icon,
    required VoidCallback onPressed,
    bool selected = false,
  }) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 6),
    child: DecoratedBox(
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        boxShadow: selected
            ? [
                BoxShadow(
                  color: MyAgentTokens.primary.withValues(alpha: 0.38),
                  blurRadius: 16,
                ),
              ]
            : null,
      ),
      child: Tooltip(
        message: tooltip,
        child: IconButton(
          onPressed: onPressed,
          icon: Icon(icon, size: 19),
          style: IconButton.styleFrom(
            fixedSize: const Size(42, 42),
            backgroundColor: selected
                ? MyAgentTokens.primary.withValues(alpha: 0.22)
                : Colors.transparent,
            foregroundColor: selected
                ? MyAgentTokens.primaryBright
                : MyAgentTokens.textSecondary,
            shape: const CircleBorder(),
          ),
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => Container(
    width: 76,
    // Transparent: the icons float over the backdrop like the reference.
    color: Colors.transparent,
    child: Column(
      children: [
        const SizedBox(height: 18),
        const Text('M', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800, letterSpacing: -0.5)),
        const SizedBox(height: 12),
        Container(width: 30, height: 1, color: MyAgentTokens.border),
        const SizedBox(height: 14),
        _button(tooltip: 'New chat', icon: Icons.add_comment_outlined, onPressed: onNewChat, selected: true),
        _button(tooltip: 'Chat history', icon: Icons.history_rounded, onPressed: onOpenConversations),
        _button(tooltip: 'Projects', icon: Icons.folder_open_outlined, onPressed: onOpenProjects),
        const Spacer(),
        _button(tooltip: 'Settings', icon: Icons.settings_outlined, onPressed: onOpenSettings),
        const SizedBox(height: 18),
      ],
    ),
  );
}

class TopBar extends StatelessWidget {
  final bool connected;
  final VoidCallback onRefresh;
  final VoidCallback onToggleSidebar;
  const TopBar({super.key, required this.connected, required this.onRefresh, required this.onToggleSidebar});

  @override
  Widget build(BuildContext context) => Container(
    height: 58,
    padding: const EdgeInsets.symmetric(horizontal: 22),
    // Transparent so the backdrop glow shows through, as in the reference.
    color: Colors.transparent,
    child: Row(
      children: [
        const Text('MYAGENT', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 1.4, color: MyAgentTokens.textSecondary)),
        const Spacer(),
        Container(
          width: 7,
          height: 7,
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            color: connected ? MyAgentTokens.success : MyAgentTokens.warning,
          ),
        ),
        const SizedBox(width: 8),
        Text(connected ? 'Connected' : 'Offline', style: const TextStyle(color: MyAgentTokens.textMuted, fontSize: 11)),
        const SizedBox(width: 8),
        IconButton(tooltip: 'Refresh connection', onPressed: onRefresh, icon: const Icon(Icons.refresh_rounded, size: 18)),
      ],
    ),
  );
}
