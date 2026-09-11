import 'package:desktop/services/filesystem_service.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:provider/provider.dart';

import 'screens/provider_panel.dart';
import 'screens/workspace_explorer.dart';
import 'screens/task_execution_viewer.dart';
import 'services/bridge_server.dart';
import 'services/task_service.dart';
import 'services/workspace_service.dart';
import 'webviews/ai_webview_manager.dart';
import 'webviews/provider_runtime.dart';

const background = Color(0xFF0D0D0F);
const sidebar = Color(0xFF121214);
const surface = Color(0xFF18181B);
const surfaceLight = Color(0xFF202023);
const border = Color(0xFF2A2A2E);
const primary = Color(0xFFB9A0FF);

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  await BridgeServer.start();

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
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,

      title: 'MyAgent',

      theme: ThemeData(
        brightness: Brightness.dark,

        scaffoldBackgroundColor: background,

        fontFamily: 'SF Pro Display',

        colorScheme: ColorScheme.fromSeed(
          seedColor: primary,
          brightness: Brightness.dark,
        ),

        useMaterial3: true,
      ),

      home: const ProviderRuntime(child: AgentShell()),
    );
  }
}

class AgentShell extends StatefulWidget {
  const AgentShell({super.key});

  @override
  State<AgentShell> createState() => _AgentShellState();
}

class _AgentShellState extends State<AgentShell> {
  bool connected = false;

  bool sidebarCollapsed = false;

  String workspace = 'No workspace selected';

  String? selectedTask;

  List<Map<String, dynamic>> workspaceEntries = [];

  List<Map<String, dynamic>> tasks = [];

  final TextEditingController controller = TextEditingController();

  String? openedFilePath;

  String? openedFileContent;

  Map<String, dynamic>? selectedExecution;

  String? activeRequestId;

  bool taskRunning = false;

  @override
  void initState() {
    super.initState();

    checkBackend();

    loadTasks();
  }

  @override
  void dispose() {
    controller.dispose();

    super.dispose();
  }

  Future<void> loadTasks() async {
    final loadedTasks = await TaskService.getTasks();

    if (!mounted) return;

    setState(() {
      tasks = loadedTasks;
    });
  }

  Future<void> checkBackend() async {
    try {
      final response = await http
          .get(Uri.parse('http://127.0.0.1:8765/health'))
          .timeout(const Duration(seconds: 2));

      if (!mounted) return;

      setState(() {
        connected = response.statusCode == 200;
      });
    } catch (_) {
      if (!mounted) return;

      setState(() {
        connected = false;
      });
    }
  }

  Future<void> sendMessage() async {
    final text = controller.text.trim();

    if (text.isEmpty || taskRunning) return;

    controller.clear();

    final queued = await TaskService.queueTask(text);

    if (!mounted) return;

    if (queued == null) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Connection error')));

      return;
    }

    final requestId = queued['id']?.toString();

    if (requestId == null || requestId.isEmpty) {
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(const SnackBar(content: Text('Invalid task request')));

      return;
    }

    setState(() {
      activeRequestId = requestId;
      taskRunning = true;
    });

    final result = await TaskService.waitForCompletion(
      requestId,
      initial: queued,
    );

    if (!mounted) return;

    setState(() {
      activeRequestId = null;
      taskRunning = false;
    });

    if (!mounted) return;

    await loadTasks();

    if (!mounted) return;

    if (result['data'] != null) {
      setState(() {
        selectedExecution = result['data'];
      });
    }

    final status = result['status'] ?? 'unknown';

    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          status == 'completed' ? 'Task completed' : 'Task finished',
        ),
      ),
    );
  }

  Future<void> cancelActiveTask() async {
    final requestId = activeRequestId;

    if (requestId == null || !taskRunning) return;

    final success = await TaskService.cancelTask(requestId);

    if (!mounted) return;

    if (!success) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Failed to cancel task')),
      );
      return;
    }

    setState(() {
      taskRunning = false;
      activeRequestId = null;
    });

    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Task cancellation requested')),
    );
  }

  Future<void> openWorkspace() async {
    final messenger = ScaffoldMessenger.of(context);

    final path = await WorkspaceService.pickFolder();

    if (!mounted || path == null) {
      return;
    }

    final success = await WorkspaceService.sendWorkspace(path);

    if (!mounted) {
      return;
    }

    if (!success) {
      messenger.showSnackBar(
        const SnackBar(content: Text('Failed to connect workspace')),
      );

      return;
    }

    final entries = await WorkspaceService.scanWorkspace();

    if (!mounted) {
      return;
    }

    setState(() {
      workspace = path;

      workspaceEntries = entries;
    });

    messenger.showSnackBar(
      const SnackBar(content: Text('Workspace connected successfully')),
    );
  }

  Future<void> openWorkspaceFile(String path) async {

    final content =
    await FileSystemService.readFile(path);

    if (!mounted || content == null) {
      return;
    }

    setState(() {
      openedFilePath = path;
      openedFileContent = content;
    });
  }


  void openTaskExecution(Map<String, dynamic> execution) {
    setState(() {
      selectedExecution = execution;
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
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
                      selectedTask = null;

                      selectedExecution = null;
                    });
                  },

                  workspaceEntries: workspaceEntries,

                  tasks: tasks,

                  onSelectTask: (task) {
                    setState(() {
                      selectedTask = task;
                    });
                  },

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

                    onToggleSidebar: () {
                      setState(() {
                        sidebarCollapsed = !sidebarCollapsed;
                      });
                    },
                  ),

                  Expanded(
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

                            onFileOpen: (path, content) {
                              setState(() {
                                openedFilePath = path;
                                openedFileContent = content;
                              });
                            },
                          ),

                        ),

                        if (selectedExecution != null)
                          Expanded(
                            flex: 2,

                            child: TaskExecutionViewer(
                              execution: selectedExecution!,
                            ),
                          ),
                      ],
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

  const AgentHome({
    super.key,
    required this.connected,
    required this.workspace,
    required this.selectedTask,
    required this.controller,
    required this.onSend,
    required this.onCancel,
    required this.taskRunning,
    required this.onOpenWorkspace,
  });

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        return SingleChildScrollView(
          physics: const BouncingScrollPhysics(),

          child: ConstrainedBox(
            constraints: BoxConstraints(
              minHeight: constraints.maxHeight,
            ),

            child: Center(
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 30,
                  vertical: 16,
                ),

                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  mainAxisSize: MainAxisSize.min,

                  children: [

                    const Icon(
                      Icons.auto_awesome_rounded,
                      size: 50,
                      color: primary,
                    ),

                    const SizedBox(height: 20),

                    Text(
                      selectedTask ?? 'What are we building?',
                      textAlign: TextAlign.center,

                      style: const TextStyle(
                        fontSize: 28,
                        fontWeight: FontWeight.w700,
                      ),
                    ),


                    const SizedBox(height: 30),


                    Container(
                      constraints: const BoxConstraints(
                        maxWidth: 800,
                      ),

                      child: TextField(
                        controller: controller,

                        minLines: 3,

                        maxLines: 7,

                        decoration: InputDecoration(
                          hintText: 'Describe a task...',

                          filled: true,

                          fillColor: surface,

                          border: OutlineInputBorder(
                            borderRadius:
                            BorderRadius.circular(16),
                          ),
                        ),
                      ),
                    ),


                    const SizedBox(height: 15),


                    FilledButton.icon(

                      onPressed: taskRunning ? null : onSend,

                      icon: Icon(
                        taskRunning
                            ? Icons.hourglass_top_rounded
                            : Icons.arrow_upward,
                      ),

                      label: Text(
                        taskRunning ? 'Running...' : 'Run task',
                      ),

                    ),

                    if (taskRunning) ...[
                      const SizedBox(height: 10),

                      OutlinedButton.icon(
                        onPressed: onCancel,

                        icon: const Icon(
                          Icons.stop_circle_outlined,
                        ),

                        label: const Text(
                          'Cancel task',
                        ),
                      ),
                    ],


                    const SizedBox(height: 20),


                    StatusCard(

                      icon: connected
                          ? Icons.check_circle
                          : Icons.link_off,


                      title: connected
                          ? 'Agent online'
                          : 'Agent offline',


                      description: workspace,


                      action: 'Open workspace',


                      onPressed: onOpenWorkspace,

                    ),

                  ],
                ),
              ),
            ),
          ),
        );
      },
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
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),

      decoration: BoxDecoration(
        color: surface,

        borderRadius: BorderRadius.circular(14),

        border: Border.all(color: border),
      ),

      child: Row(
        children: [
          Icon(icon, color: Colors.white54),

          const SizedBox(width: 12),

          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,

              children: [
                Text(
                  title,
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),

                const SizedBox(height: 4),

                Text(
                  description,
                  style: const TextStyle(color: Colors.white54, fontSize: 12),
                ),
              ],
            ),
          ),

          if (action != null)
            ElevatedButton(onPressed: onPressed, child: Text(action!)),
        ],
      ),
    );
  }
}

class AgentSidebar extends StatelessWidget {
  final String workspace;
  final VoidCallback onNewChat;
  final VoidCallback onOpenWorkspace;
  final List<Map<String, dynamic>> workspaceEntries;
  final List<Map<String, dynamic>> tasks;
  final ValueChanged<String> onSelectTask;
  final Function(String path) onOpenFile;

  const AgentSidebar({
    super.key,
    required this.workspace,
    required this.onNewChat,
    required this.onOpenWorkspace,
    required this.workspaceEntries,
    required this.tasks,
    required this.onSelectTask,
    required this.onOpenFile,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(
        color: sidebar,

        border: Border(right: BorderSide(color: border)),
      ),

      child: Column(
        children: [
          const SizedBox(height: 18),

          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 18),

            child: Row(
              children: [
                Container(
                  width: 36,

                  height: 36,

                  decoration: BoxDecoration(
                    color: primary,

                    borderRadius: BorderRadius.circular(10),
                  ),

                  child: const Icon(
                    Icons.code_rounded,

                    color: Colors.black,

                    size: 22,
                  ),
                ),

                const SizedBox(width: 11),

                const Expanded(
                  child: Text(
                    'MyAgent',

                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(height: 25),

          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14),

            child: SizedBox(
              width: double.infinity,

              height: 44,

              child: FilledButton.icon(
                onPressed: onNewChat,

                style: FilledButton.styleFrom(
                  backgroundColor: primary,

                  foregroundColor: Colors.black,

                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(11),
                  ),
                ),

                icon: const Icon(Icons.add_rounded),

                label: const Text(
                  'New task',

                  style: TextStyle(fontWeight: FontWeight.w700),
                ),
              ),
            ),
          ),

          const SizedBox(height: 24),

          Expanded(
            child: ListView(
              children: [
                const SidebarSectionTitle(title: 'WORKSPACE'),

                SidebarItem(
                  icon: Icons.folder_open_rounded,

                  title: workspace == 'No workspace selected'
                      ? 'Open workspace'
                      : workspace.split('/').last,

                  selected: workspace != 'No workspace selected',

                  onTap: onOpenWorkspace,
                ),

                if (workspaceEntries.isNotEmpty)
                  ...workspaceEntries.take(50).map((entry) {
                    final isDirectory = entry['type'] == 'directory';

                    return SidebarItem(
                      icon: isDirectory
                          ? Icons.folder_outlined
                          : Icons.insert_drive_file_outlined,

                      title: entry['path'] as String? ?? '',

                      onTap: () {
                        if (!isDirectory) {
                          onOpenFile(entry['path'] as String);
                        }
                      },
                    );
                  }),

                const SizedBox(height: 20),

                const SidebarSectionTitle(title: 'RECENT'),

                if (tasks.isEmpty)
                  const Padding(
                    padding: EdgeInsets.symmetric(horizontal: 18, vertical: 10),

                    child: Text(
                      'No tasks yet',

                      style: TextStyle(color: Colors.white38, fontSize: 12),
                    ),
                  ),

                ...tasks.reversed.take(10).map((task) {
                  final title = task['task'] as String? ?? 'Untitled task';

                  return SidebarItem(
                    icon: Icons.chat_bubble_outline_rounded,

                    title: title,

                    onTap: () => onSelectTask(title),
                  );
                }),
              ],
            ),
          ),

          Container(
            margin: const EdgeInsets.all(14),

            padding: const EdgeInsets.all(13),

            decoration: BoxDecoration(
              color: surface,

              borderRadius: BorderRadius.circular(12),

              border: Border.all(color: border),
            ),

            child: const Row(
              children: [
                Icon(Icons.smart_toy_outlined, size: 20, color: Colors.white70),

                SizedBox(width: 10),

                Expanded(
                  child: Text(
                    'Agent',

                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                ),

                SizedBox(
                  width: 8,

                  height: 8,

                  child: DecoratedBox(
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,

                      color: Colors.green,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class TopBar extends StatelessWidget {
  final bool connected;
  final VoidCallback onRefresh;
  final VoidCallback onToggleSidebar;

  const TopBar({
    super.key,
    required this.connected,
    required this.onRefresh,
    required this.onToggleSidebar,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 62,
      decoration: const BoxDecoration(
        color: background,
        border: Border(bottom: BorderSide(color: border)),
      ),
      padding: const EdgeInsets.symmetric(horizontal: 18),
      child: Row(
        children: [
          IconButton(
            onPressed: onToggleSidebar,
            icon: const Icon(Icons.menu_rounded, color: Colors.white60),
          ),

          const SizedBox(width: 8),

          const Text(
            'Coding Agent',
            style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
          ),

          const Spacer(),

          Container(
            padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 7),
            decoration: BoxDecoration(
              color: surface,
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: border),
            ),
            child: Row(
              children: [
                Container(
                  width: 7,
                  height: 7,
                  decoration: BoxDecoration(
                    color: connected ? Colors.green : Colors.orange,
                    shape: BoxShape.circle,
                  ),
                ),

                const SizedBox(width: 8),

                Text(
                  connected ? 'Agent online' : 'Agent offline',
                  style: const TextStyle(fontSize: 12, color: Colors.white70),
                ),
              ],
            ),
          ),

          IconButton(
            onPressed: onRefresh,
            icon: const Icon(Icons.refresh_rounded, color: Colors.white54),
          ),

          IconButton(
            onPressed: () {
              Navigator.push(
                context,
                MaterialPageRoute(builder: (_) => const ProviderPanel()),
              );
            },
            icon: const Icon(Icons.smart_toy_outlined, color: Colors.white54),
          ),
        ],
      ),
    );
  }
}

class StatusBar extends StatelessWidget {
  const StatusBar({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 34,
      padding: const EdgeInsets.symmetric(horizontal: 16),
      decoration: const BoxDecoration(
        color: sidebar,
        border: Border(top: BorderSide(color: border)),
      ),
      child: const Row(
        children: [
          Icon(Icons.smart_toy_outlined, size: 14, color: Colors.white38),

          SizedBox(width: 7),

          Text(
            'MyAgent',
            style: TextStyle(color: Colors.white38, fontSize: 11),
          ),

          SizedBox(width: 16),

          Text(
            'Model: Auto',
            style: TextStyle(color: Colors.white38, fontSize: 11),
          ),

          Spacer(),

          Text(
            'Local Agent',
            style: TextStyle(color: Colors.white38, fontSize: 11),
          ),
        ],
      ),
    );
  }
}

class SidebarSectionTitle extends StatelessWidget {
  final String title;

  const SidebarSectionTitle({super.key, required this.title});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 7),
      child: Align(
        alignment: Alignment.centerLeft,
        child: Text(
          title,
          style: const TextStyle(
            fontSize: 10,
            letterSpacing: 1.2,
            color: Colors.white38,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
    );
  }
}

class SidebarItem extends StatelessWidget {
  final IconData icon;
  final String title;
  final bool selected;
  final VoidCallback onTap;

  const SidebarItem({
    super.key,
    required this.icon,
    required this.title,
    required this.onTap,
    this.selected = false,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
      child: Material(
        color: selected ? surfaceLight : Colors.transparent,

        borderRadius: BorderRadius.circular(9),

        child: InkWell(
          onTap: onTap,

          borderRadius: BorderRadius.circular(9),

          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 10),

            child: Row(
              children: [
                Icon(
                  icon,
                  size: 18,
                  color: selected ? Colors.white : Colors.white54,
                ),

                const SizedBox(width: 11),

                Expanded(
                  child: Text(
                    title,

                    overflow: TextOverflow.ellipsis,

                    style: TextStyle(
                      fontSize: 13,

                      color: selected ? Colors.white : Colors.white70,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
