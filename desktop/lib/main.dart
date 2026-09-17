import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:http/http.dart' as http;
import 'screens/provider_panel.dart';
import 'screens/workspace_explorer.dart';
import 'screens/task_execution_viewer.dart';
import 'screens/task_history.dart';
import 'services/workspace_service.dart';
import 'services/task_service.dart';
import 'services/provider_definition_service.dart';
import 'services/webview_bridge_service.dart';
import 'webviews/ai_webview_manager.dart';
import 'webviews/provider_runtime.dart';
import 'widgets/agent_shell_navigation.dart';
import 'widgets/agent_shell.dart';

const primary = Color(0xFF7C4DFF);
const background = Color(0xFF0B0B0F);
const surface = Color(0xFF15151B);
const sidebar = Color(0xFF101014);
const border = Color(0xFF25252D);

void main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await WebViewBridgeService.initialize();
  runApp(
    ChangeNotifierProvider(
      create: (_) => AIWebViewManager(),
      child: const MyAgentApp(),
    ),
  );
}

class MyAgentApp extends StatelessWidget {
  const MyAgentApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
        debugShowCheckedModeBanner: false,
        title: 'MyAgent',
        theme: ThemeData.dark().copyWith(
          scaffoldBackgroundColor: background,
          colorScheme: ColorScheme.fromSeed(seedColor: primary, brightness: Brightness.dark),
        ),
        home: const ProviderRuntime(
          child: AgentShellNavigation(child: AgentShell()),
        ),
      );
}

class AgentShell extends StatefulWidget {
  const AgentShell({super.key});

  @override
  State<AgentShell> createState() => _AgentShellState();
}

class _AgentShellState extends State<AgentShell> {
  bool connected = false;
  bool sidebarCollapsed = false;
  bool taskRunning = false;
  String workspace = 'No workspace selected';
  String? activeRequestId;
  String? selectedTask;
  String? openedFilePath;
  String? openedFileContent;
  Map<String, dynamic>? selectedExecution;
  List<Map<String, dynamic>> workspaceEntries = [];
  List<Map<String, dynamic>> tasks = [];
  final TextEditingController controller = TextEditingController();
  Timer? _pollTimer;
  int _selectionGeneration = 0;
  int _fileOpenGeneration = 0;

  @override
  void initState() {
    super.initState();
    checkBackend();
    loadTasks();
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    controller.dispose();
    super.dispose();
  }

  Future<void> checkBackend() async {
    try {
      final response = await http.get(Uri.parse('http://127.0.0.1:8765/health'));
      if (mounted) setState(() => connected = response.statusCode == 200);
    } catch (_) {
      if (mounted) setState(() => connected = false);
    }
  }

  Future<void> loadTasks() async {
    final loaded = await TaskService.listTasks();
    if (!mounted) return;
    setState(() => tasks = loaded);
  }

  Future<void> sendMessage() async {
    final task = controller.text.trim();
    if (task.isEmpty || taskRunning) return;
    setState(() {
      taskRunning = true;
      activeRequestId = null;
      selectedExecution = null;
    });
    final result = await TaskService.createTask(task, workspace: workspace);
    if (!mounted) return;
    if (result == null) {
      setState(() => taskRunning = false);
      return;
    }
    final requestId = result['request_id']?.toString();
    setState(() => activeRequestId = requestId);
    if (requestId != null && requestId.isNotEmpty) {
      _pollTimer?.cancel();
      _pollTimer = Timer.periodic(const Duration(milliseconds: 700), (_) => pollTask(requestId));
    }
  }

  Future<void> pollTask(String requestId) async {
    final result = await TaskService.getTask(requestId);
    if (!mounted || result == null) return;
    final status = result['status']?.toString();
    if (status == 'completed' || status == 'failed' || status == 'cancelled') {
      _pollTimer?.cancel();
      setState(() {
        taskRunning = false;
        activeRequestId = null;
        selectedExecution = result;
      });
      await loadTasks();
    }
  }

  Future<void> openRecentTask(String requestId) async {
    final generation = ++_selectionGeneration;
    final result = await TaskService.getTask(requestId);
    if (!mounted || generation != _selectionGeneration || result == null) return;
    setState(() {
      selectedTask = result['task']?.toString();
      selectedExecution = result;
    });
  }

  Future<void> cancelActiveTask() async {
    final requestId = activeRequestId;
    if (requestId == null || requestId.isEmpty) return;
    await TaskService.cancelTask(requestId);
    if (!mounted) return;
    setState(() {
      taskRunning = false;
      activeRequestId = null;
    });
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Task cancellation requested')));
  }

  Future<void> openWorkspace() async {
    final messenger = ScaffoldMessenger.of(context);
    final path = await WorkspaceService.pickFolder();
    if (!mounted || path == null) return;
    final success = await WorkspaceService.sendWorkspace(path);
    if (!mounted) return;
    if (!success) {
      messenger.showSnackBar(const SnackBar(content: Text('Failed to connect workspace')));
      return;
    }
    final entries = await WorkspaceService.scanWorkspace();
    if (!mounted) return;
    setState(() {
      workspace = path;
      workspaceEntries = entries;
    });
    messenger.showSnackBar(const SnackBar(content: Text('Workspace connected successfully')));
  }

  Future<void> openWorkspaceFile(String path) async {
    final generation = ++_fileOpenGeneration;
    final content = await WorkspaceService.readFile(path);
    if (!mounted || generation != _fileOpenGeneration || content == null) return;
    setState(() {
      openedFilePath = path;
      openedFileContent = content;
    });
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        body: SafeArea(
          child: Row(
            children: [
              if (!sidebarCollapsed)
                SizedBox(
                  width: MediaQuery.sizeOf(context).width < 900 ? 220 : 270,
                  child: AgentSidebar(
                    workspace: workspace,
                    onNewChat: () {
                      controller.clear();
                      setState(() {
                        _selectionGeneration++;
                        selectedTask = null;
                        selectedExecution = null;
                      });
                    },
                    workspaceEntries: workspaceEntries,
                    tasks: tasks,
                    onSelectTask: openRecentTask,
                    onOpenWorkspace: openWorkspace,
                    onOpenFile: openWorkspaceFile,
                  ),
                ),
              Expanded(
                child: Column(
                  children: [
                    TopBar(
                      connected: connected,
                      onRefresh: checkBackend,
                      onToggleSidebar: () => setState(() => sidebarCollapsed = !sidebarCollapsed),
                    ),
                    Expanded(
                      child: LayoutBuilder(
                        builder: (context, constraints) {
                          final showExecutionSideBySide = selectedExecution != null && constraints.maxWidth >= 1100;
                          final workspaceAndHome = Expanded(
                            child: Row(
                              children: [
                                Expanded(
                                  flex: 3,
                                  child: AgentHome(
                                    connected: connected,
                                    workspace: workspace,
                                    selectedTask: selectedTask,
                                    controller: controller,
                                    onSend: sendMessage,
                                    onCancel: cancelActiveTask,
                                    taskRunning: taskRunning,
                                    onOpenWorkspace: openWorkspace,
                                  ),
                                ),
                                Expanded(
                                  flex: 2,
                                  child: WorkspaceExplorer(
                                    filePath: openedFilePath,
                                    content: openedFileContent,
                                    onFileOpen: (path, content) => setState(() {
                                      openedFilePath = path;
                                      openedFileContent = content;
                                    }),
                                  ),
                                ),
                              ],
                            ),
                          );

                          if (showExecutionSideBySide) {
                            return Row(
                              children: [
                                workspaceAndHome,
                                Expanded(flex: 2, child: TaskExecutionViewer(execution: selectedExecution!)),
                              ],
                            );
                          }

                          if (selectedExecution != null) {
                            return Column(
                              children: [
                                workspaceAndHome,
                                SizedBox(
                                  height: 260,
                                  child: TaskExecutionViewer(execution: selectedExecution!),
                                ),
                              ],
                            );
                          }

                          return workspaceAndHome;
                        },
                      ),
                    ),
                    const StatusBar(),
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
  final String workspace;
  final String? selectedTask;
  final TextEditingController controller;
  final VoidCallback onSend;
  final VoidCallback onCancel;
  final bool taskRunning;
  final VoidCallback onOpenWorkspace;
  const AgentHome({super.key, required this.connected, required this.workspace, required this.selectedTask, required this.controller, required this.onSend, required this.onCancel, required this.taskRunning, required this.onOpenWorkspace});

  @override
  Widget build(BuildContext context) => LayoutBuilder(builder: (context, constraints) => SingleChildScrollView(
        physics: const BouncingScrollPhysics(),
        child: ConstrainedBox(
          constraints: BoxConstraints(minHeight: constraints.maxHeight),
          child: Center(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 30, vertical: 16),
              child: Column(mainAxisAlignment: MainAxisAlignment.center, mainAxisSize: MainAxisSize.min, children: [
                const Icon(Icons.auto_awesome_rounded, size: 50, color: primary),
                const SizedBox(height: 20),
                Text(selectedTask ?? 'What are we building?', textAlign: TextAlign.center, style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w700)),
                const SizedBox(height: 30),
                Container(
                  constraints: const BoxConstraints(maxWidth: 800),
                  child: TextField(controller: controller, minLines: 3, maxLines: 7, decoration: InputDecoration(hintText: 'Describe a task...', filled: true, fillColor: surface, border: OutlineInputBorder(borderRadius: BorderRadius.circular(16)))),
                ),
                const SizedBox(height: 15),
                FilledButton.icon(onPressed: taskRunning ? null : onSend, icon: Icon(taskRunning ? Icons.hourglass_top_rounded : Icons.arrow_upward), label: Text(taskRunning ? 'Running...' : 'Run task')),
                if (taskRunning) ...[
                  const SizedBox(height: 10),
                  OutlinedButton.icon(onPressed: onCancel, icon: const Icon(Icons.stop_circle_outlined), label: const Text('Cancel task')),
                ],
                const SizedBox(height: 20),
                StatusCard(icon: connected ? Icons.check_circle : Icons.link_off, title: connected ? 'Agent online' : 'Agent offline', description: workspace, action: 'Open workspace', onPressed: onOpenWorkspace),
              ]),
            ),
          ),
        ),
      ));
}

class StatusCard extends StatelessWidget {
  final IconData icon;
  final String title;
  final String description;
  final String? action;
  final VoidCallback onPressed;
  const StatusCard({super.key, required this.icon, required this.title, required this.description, required this.action, required this.onPressed});
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(color: surface, borderRadius: BorderRadius.circular(14), border: Border.all(color: border)),
        child: Row(children: [Icon(icon, color: Colors.white54), const SizedBox(width: 12), Expanded(child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(title, style: const TextStyle(fontWeight: FontWeight.w600)), const SizedBox(height: 4), Text(description, style: const TextStyle(color: Colors.white54, fontSize: 12))])), if (action != null) ElevatedButton(onPressed: onPressed, child: Text(action!))]),
      );
}

class AgentSidebar extends StatelessWidget {
  final String workspace;
  final VoidCallback onNewChat;
  final VoidCallback onOpenWorkspace;
  final List<Map<String, dynamic>> workspaceEntries;
  final List<Map<String, dynamic>> tasks;
  final ValueChanged<String> onSelectTask;
  final Function(String path) onOpenFile;
  const AgentSidebar({super.key, required this.workspace, required this.onNewChat, required this.onOpenWorkspace, required this.workspaceEntries, required this.tasks, required this.onSelectTask, required this.onOpenFile});
  @override
  Widget build(BuildContext context) => Container(
        decoration: const BoxDecoration(color: sidebar, border: Border(right: BorderSide(color: border))),
        child: Column(children: [
          const SizedBox(height: 18),
          Padding(padding: const EdgeInsets.symmetric(horizontal: 18), child: Row(children: [Container(width: 36, height: 36, decoration: BoxDecoration(color: primary, borderRadius: BorderRadius.circular(10)), child: const Icon(Icons.code_rounded, color: Colors.black, size: 22)), const SizedBox(width: 11), const Expanded(child: Text('MyAgent', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)))])),
          const SizedBox(height: 25),
          Padding(padding: const EdgeInsets.symmetric(horizontal: 14), child: SizedBox(width: double.infinity, height: 44, child: FilledButton.icon(onPressed: onNewChat, style: FilledButton.styleFrom(backgroundColor: primary, foregroundColor: Colors.black, shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(11))), icon: const Icon(Icons.add_rounded), label: const Text('New task', style: TextStyle(fontWeight: FontWeight.w700))))),
          const SizedBox(height: 24),
          Expanded(child: ListView(children: [
            const SidebarSectionTitle(title: 'WORKSPACE'),
            SidebarItem(icon: Icons.folder_open_rounded, title: workspace == 'No workspace selected' ? 'Open workspace' : workspace.split('/').last, selected: workspace != 'No workspace selected', onTap: onOpenWorkspace),
            if (workspaceEntries.isNotEmpty) ...workspaceEntries.take(50).map((entry) { final isDirectory = entry['type'] == 'directory'; return SidebarItem(icon: isDirectory ? Icons.folder_outlined : Icons.insert_drive_file_outlined, title: entry['path'] as String? ?? '', onTap: () { if (!isDirectory) onOpenFile(entry['path'] as String); }); }),
            const SizedBox(height: 20),
            const SidebarSectionTitle(title: 'RECENT'),
            if (tasks.isEmpty) const Padding(padding: EdgeInsets.symmetric(horizontal: 18, vertical: 10), child: Text('No tasks yet', style: TextStyle(color: Colors.white38, fontSize: 12))),
            ...tasks.reversed.take(10).map((task) {
              final title = task['task'] as String? ?? 'Untitled task';
              final requestId = task['id']?.toString();
              return SidebarItem(icon: Icons.chat_bubble_outline_rounded, title: title, onTap: requestId == null || requestId.isEmpty ? () {} : () => onSelectTask(requestId));
            }),
          ])),
          Container(margin: const EdgeInsets.all(14), padding: const EdgeInsets.all(13), decoration: BoxDecoration(color: surface, borderRadius: BorderRadius.circular(12), border: Border.all(color: border)), child: const Row(children: [Icon(Icons.smart_toy_outlined, size: 20, color: Colors.white70), SizedBox(width: 10), Expanded(child: Text('Agent', style: TextStyle(fontWeight: FontWeight.w600))), SizedBox(width: 8, height: 8, child: DecoratedBox(decoration: BoxDecoration(shape: BoxShape.circle, color: Colors.green)))])),
        ]),
      );
}

class SidebarSectionTitle extends StatelessWidget {
  final String title;
  const SidebarSectionTitle({super.key, required this.title});
  @override
  Widget build(BuildContext context) => Padding(padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 8), child: Text(title, style: const TextStyle(color: Colors.white38, fontSize: 10, fontWeight: FontWeight.w700, letterSpacing: 1.2)));
}

class SidebarItem extends StatelessWidget {
  final IconData icon;
  final String title;
  final bool selected;
  final VoidCallback onTap;
  const SidebarItem({super.key, required this.icon, required this.title, this.selected = false, required this.onTap});
  @override
  Widget build(BuildContext context) => Material(
        color: Colors.transparent,
        child: ListTile(
          leading: Icon(icon, size: 18, color: selected ? primary : Colors.white54),
          title: Text(title, maxLines: 1, overflow: TextOverflow.ellipsis, style: TextStyle(fontSize: 12, color: selected ? Colors.white : Colors.white70)),
          selected: selected,
          onTap: onTap,
          dense: true,
          visualDensity: VisualDensity.compact,
        ),
      );
}

class TopBar extends StatelessWidget {
  final bool connected;
  final VoidCallback onRefresh;
  final VoidCallback onToggleSidebar;
  const TopBar({super.key, required this.connected, required this.onRefresh, required this.onToggleSidebar});
  @override
  Widget build(BuildContext context) => Container(height: 58, padding: const EdgeInsets.symmetric(horizontal: 16), decoration: const BoxDecoration(color: surface, border: Border(bottom: BorderSide(color: border))), child: Row(children: [IconButton(onPressed: onToggleSidebar, icon: const Icon(Icons.menu_rounded)), const Spacer(), Text(connected ? 'Connected' : 'Offline', style: const TextStyle(color: Colors.white54, fontSize: 12)), const SizedBox(width: 8), IconButton(onPressed: onRefresh, icon: const Icon(Icons.refresh_rounded))]));
}

class StatusBar extends StatelessWidget {
  const StatusBar({super.key});
  @override
  Widget build(BuildContext context) => Container(height: 30, padding: const EdgeInsets.symmetric(horizontal: 14), decoration: const BoxDecoration(color: surface, border: Border(top: BorderSide(color: border))), child: const Row(children: [Text('MyAgent', style: TextStyle(color: Colors.white38, fontSize: 10)), Spacer(), Text('Local agent', style: TextStyle(color: Colors.white38, fontSize: 10))]));
}
