import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:provider/provider.dart';

import 'screens/task_execution_viewer.dart';
import 'screens/task_history_viewer.dart';
import 'screens/project_overview.dart';
import 'screens/provider_panel.dart';
import 'widgets/conversation_timeline.dart';
import 'screens/agent_shell_navigation.dart';
import 'design_system/myagent_theme.dart';
import 'design_system/myagent_tokens.dart';
import 'services/bridge_server.dart';
import 'services/task_service.dart';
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
  const AgentShell({super.key, this.initialWorkspaceEntries = const []});

  @visibleForTesting
  final List<Map<String, dynamic>> initialWorkspaceEntries;

  @override
  State<AgentShell> createState() => _AgentShellState();
}

class _AgentShellState extends State<AgentShell> {
  bool connected = false;
  bool sidebarCollapsed = false;
  String? selectedTask;
  List<Map<String, dynamic>> tasks = [];
  List<Map<String, dynamic>> conversations = [];
  String? activeConversationId;
  List<Map<String, dynamic>> conversationMessages = const [];
  bool conversationLoading = false;
  String? conversationError;
  int _conversationLoadGeneration = 0;
  final TextEditingController controller = TextEditingController();
  Map<String, dynamic>? selectedExecution;
  String? activeRequestId;
  TaskPollingCancellation? _activeTaskPollingCancellation;
  bool taskRunning = false;
  List<Map<String, dynamic>> activeProgress = const [];
  int _selectionGeneration = 0;
  int _tasksGeneration = 0;

  @override
  void initState() {
    super.initState();
    checkBackend();
    loadConversations();
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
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
      _selectionGeneration++;
      selectedTask = null;
      selectedExecution = null;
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
      selectedTask = null;
      selectedExecution = null;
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
      _selectionGeneration++;
      selectedTask = null;
      selectedExecution = null;
    });
  }

  Future<void> loadTasks() async {
    final generation = ++_tasksGeneration;
    final loadedTasks = await TaskService.getTasks(limit: 10);
    if (!mounted || generation != _tasksGeneration) return;
    setState(() => tasks = loadedTasks.tasks);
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

  Future<void> openRecentTask(String requestId) async {
    if (requestId.isEmpty) return;

    final selectionGeneration = ++_selectionGeneration;
    final detail = await TaskService.getTaskStatus(requestId);
    if (!mounted || selectionGeneration != _selectionGeneration) return;

    if (detail == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Failed to load task details')),
      );
      return;
    }

    final returnedRequestId = detail['id'];
    if (returnedRequestId is! String || returnedRequestId != requestId) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Failed to load task details')),
      );
      return;
    }

    setState(() {
      selectedTask = detail['task']?.toString() ?? 'Untitled task';
      selectedExecution = detail;
    });
  }

  Future<void> sendMessage() async {
    final text = controller.text.trim();
    if (text.isEmpty || taskRunning) return;
    final submittedConversationId = activeConversationId;
    controller.clear();
    final queued = await TaskService.queueTask(text, conversationId: submittedConversationId);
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
    await loadTasks();
    await refreshWorkspaceEntries();
    if (submittedConversationId != null && activeConversationId == submittedConversationId) {
      await openConversation(submittedConversationId);
    }
    if (!mounted) return;
    if (result['data'] != null) {
      setState(() {
        _selectionGeneration++;
        selectedExecution = result;
      });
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
      MaterialPageRoute(builder: (_) => const ProviderPanel()),
    );
  }

  Future<void> openProjectTaskHistory() async {
    await Navigator.of(context).push<void>(
      MaterialPageRoute(builder: (_) => const TaskHistoryViewer()),
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: MyAgentTokens.background,
    body: SafeArea(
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
                    selectedTask: selectedTask,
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

class AgentHome extends StatelessWidget {
  final bool connected;
  final String? selectedTask;
  final List<Map<String, dynamic>> conversationMessages;
  final bool conversationLoading;
  final String? conversationError;
  final VoidCallback? onRetryConversation;
  final TextEditingController controller;
  final VoidCallback onSend;
  final VoidCallback onCancel;
  final bool taskRunning;
  final List<Map<String, dynamic>> activeProgress;

  const AgentHome({
    super.key,
    required this.connected,
    required this.selectedTask,
    required this.conversationMessages,
    required this.conversationLoading,
    required this.conversationError,
    required this.onRetryConversation,
    required this.controller,
    required this.onSend,
    required this.onCancel,
    required this.taskRunning,
    required this.activeProgress,
  });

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
                      Center(
                        child: Container(
                          width: 56,
                          height: 56,
                          decoration: BoxDecoration(
                            gradient: const LinearGradient(
                              begin: Alignment.topLeft,
                              end: Alignment.bottomRight,
                              colors: [Color(0xFFD4C4FF), MyAgentTokens.primary],
                            ),
                            borderRadius: BorderRadius.circular(18),
                            boxShadow: [
                              BoxShadow(
                                color: MyAgentTokens.primary.withValues(alpha: 0.18),
                                blurRadius: 28,
                                offset: const Offset(0, 8),
                              ),
                            ],
                          ),
                          child: const Icon(
                            Icons.auto_awesome_rounded,
                            size: 27,
                            color: MyAgentTokens.onPrimary,
                          ),
                        ),
                      ),
                      const SizedBox(height: 22),
                      Text(
                        selectedTask ?? 'What are we building?',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.headlineMedium,
                      ),
                      const SizedBox(height: 10),
                      Text(
                        'Describe a question, a task, or a project. MyAgent will route it through the configured workflow.',
                        textAlign: TextAlign.center,
                        style: Theme.of(context).textTheme.bodyMedium,
                      ),
                      const SizedBox(height: 28),
                      ConversationTimeline(
                        messages: conversationMessages,
                        isLoading: conversationLoading,
                        error: conversationError,
                        onRetry: onRetryConversation,
                      ),
                      const SizedBox(height: 20),
                      Container(
                        padding: const EdgeInsets.all(8),
                        decoration: BoxDecoration(
                          color: MyAgentTokens.surface,
                          borderRadius: BorderRadius.circular(20),
                          border: Border.all(color: MyAgentTokens.borderStrong),
                          boxShadow: [
                            BoxShadow(
                              color: Colors.black.withValues(alpha: 0.12),
                              blurRadius: 30,
                              offset: const Offset(0, 12),
                            ),
                          ],
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            TextField(
                              controller: controller,
                              minLines: 3,
                              maxLines: 7,
                              textCapitalization: TextCapitalization.sentences,
                              decoration: const InputDecoration(
                                hintText: 'Ask a question or describe what you want to accomplish…',
                                filled: false,
                                border: InputBorder.none,
                                enabledBorder: InputBorder.none,
                                focusedBorder: InputBorder.none,
                                contentPadding: EdgeInsets.symmetric(
                                  horizontal: 16,
                                  vertical: 14,
                                ),
                              ),
                              onSubmitted: (_) {
                                if (!taskRunning) onSend();
                              },
                            ),
                            const Divider(height: 1),
                            const SizedBox(height: 8),
                            LayoutBuilder(
                              builder: (context, constraints) {
                                final compact = constraints.maxWidth < 420;
                                final status = Row(
                                  mainAxisSize: MainAxisSize.min,
                                  children: [
                                    Icon(
                                      connected
                                          ? Icons.cloud_done_outlined
                                          : Icons.cloud_off_outlined,
                                      size: 16,
                                      color: connected
                                          ? MyAgentTokens.success
                                          : MyAgentTokens.warning,
                                    ),
                                    const SizedBox(width: 7),
                                    Flexible(
                                      child: Text(
                                        connected
                                            ? 'Backend connected'
                                            : 'Backend unavailable',
                                        style: Theme.of(context).textTheme.bodySmall,
                                      ),
                                    ),
                                  ],
                                );
                                final action = taskRunning
                                    ? OutlinedButton.icon(
                                        onPressed: onCancel,
                                        icon: const Icon(Icons.stop_rounded, size: 17),
                                        label: const Text('Cancel'),
                                      )
                                    : FilledButton.icon(
                                        onPressed: onSend,
                                        icon: const Icon(Icons.arrow_upward_rounded, size: 18),
                                        label: const Text('Send'),
                                      );
                                if (compact) {
                                  return Column(
                                    crossAxisAlignment: CrossAxisAlignment.stretch,
                                    children: [
                                      status,
                                      const SizedBox(height: 8),
                                      Align(
                                        alignment: Alignment.centerRight,
                                        child: action,
                                      ),
                                    ],
                                  );
                                }
                                return Row(
                                  children: [
                                    Expanded(child: status),
                                    const SizedBox(width: 8),
                                    action,
                                  ],
                                );
                              },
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
        borderRadius: BorderRadius.circular(14),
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
      borderRadius: BorderRadius.circular(14),
      border: Border.all(color: border),
    ),
    child: LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 320;
        final content = Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: Colors.white54),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(fontWeight: FontWeight.w600)),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(color: Colors.white54, fontSize: 12),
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
    padding: const EdgeInsets.symmetric(vertical: 5),
    child: Tooltip(
      message: tooltip,
      child: IconButton(
        onPressed: onPressed,
        icon: Icon(icon, size: 19),
        style: IconButton.styleFrom(
          fixedSize: const Size(42, 42),
          backgroundColor: selected ? const Color(0xFF159ED0) : Colors.transparent,
          foregroundColor: selected ? Colors.white : MyAgentTokens.textSecondary,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(13)),
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => Container(
    width: 76,
    decoration: const BoxDecoration(
      color: MyAgentTokens.sidebar,
      border: Border(right: BorderSide(color: MyAgentTokens.border)),
    ),
    child: Column(
      children: [
        const SizedBox(height: 18),
        const Text('M', style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800)),
        const SizedBox(height: 22),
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
    decoration: const BoxDecoration(
      color: MyAgentTokens.background,
      border: Border(bottom: BorderSide(color: MyAgentTokens.border)),
    ),
    child: Row(
      children: [
        const Text('MYAGENT', style: TextStyle(fontSize: 12, fontWeight: FontWeight.w800, letterSpacing: 1.4)),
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
