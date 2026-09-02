import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'services/workspace_service.dart';
import 'services/task_service.dart';
import 'screens/provider_panel.dart';
import 'package:provider/provider.dart';

import 'services/bridge_server.dart';
import 'webviews/ai_webview_manager.dart';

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
      home: const AgentShell(),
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

  @override
  void initState() {
    super.initState();
    checkBackend();
    loadTasks();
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

  void sendMessage() async {
    final text = controller.text.trim();

    if (text.isEmpty) return;

    controller.clear();

    try {
      final result = await TaskService.createTask(text);

      if (!mounted) return;

      if (result == null) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Connection error'),
            behavior: SnackBarBehavior.floating,
          ),
        );
        return;
      }

      await loadTasks();

      if (!mounted) return;

      final status = result['status'] as String? ?? 'unknown';
      final message = result['message'] as String? ?? 'Task processed';

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          behavior: SnackBarBehavior.floating,
          width: 420,
          content: Row(
            children: [
              Icon(
                status == 'completed'
                    ? Icons.check_circle_outline
                    : Icons.error_outline,
                color: status == 'completed'
                    ? Colors.greenAccent
                    : Colors.redAccent,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  message,
                  maxLines: 3,
                  overflow: TextOverflow.ellipsis,
                ),
              ),
            ],
          ),
        ),
      );
    } catch (_) {
      if (!mounted) return;

      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Connection error'),
          behavior: SnackBarBehavior.floating,
        ),
      );
    }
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
                  },
                  workspaceEntries: workspaceEntries,
                  tasks: tasks,
                  onSelectTask: (task) {
                    setState(() {
                      selectedTask = task;
                    });
                  },
                  onOpenWorkspace: () async {
                  final messenger = ScaffoldMessenger.of(context);

                  final path = await WorkspaceService.pickFolder();

                  if (path == null || !mounted) return;

                  final success =
                      await WorkspaceService.sendWorkspace(path);

                  if (!mounted) return;

                  if (success) {
                    setState(() {
                      workspace = path;
                    });

                    messenger.showSnackBar(
                      const SnackBar(
                        content: Text('Workspace connected successfully'),
                        behavior: SnackBarBehavior.floating,
                      ),
                    );
                  } else {
                    messenger.showSnackBar(
                      const SnackBar(
                        content: Text('Failed to connect workspace'),
                        behavior: SnackBarBehavior.floating,
                      ),
                    );
                  }
                  },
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
                    child: AgentHome(
                      connected: connected,
                      workspace: workspace,
                      selectedTask: selectedTask,
                      controller: controller,
                      onSend: sendMessage,
                      onOpenWorkspace: () async {
                        final messenger = ScaffoldMessenger.of(context);

                        final path = await WorkspaceService.pickFolder();

                        if (path == null || !mounted) return;

                        final success =
                            await WorkspaceService.sendWorkspace(path);

                        if (!mounted) return;

                        if (success) {
                          final entries =
                              await WorkspaceService.scanWorkspace();

                          if (!mounted) return;

                          setState(() {
                            workspace = path;
                            workspaceEntries = entries;
                          });

                          messenger.showSnackBar(
                            const SnackBar(
                              content: Text('Workspace connected successfully'),
                              behavior: SnackBarBehavior.floating,
                            ),
                          );
                        } else {
                          messenger.showSnackBar(
                            const SnackBar(
                              content: Text('Failed to connect workspace'),
                              behavior: SnackBarBehavior.floating,
                            ),
                          );
                        }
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
}

class _WorkspaceNode {
  final String name;
  final String path;
  final bool isDirectory;
  final List<_WorkspaceNode> children;

  _WorkspaceNode({
    required this.name,
    required this.path,
    required this.isDirectory,
    List<_WorkspaceNode>? children,
  }) : children = children ?? [];
}

class AgentSidebar extends StatefulWidget {
  final String workspace;
  final VoidCallback onNewChat;
  final VoidCallback onOpenWorkspace;
  final List<Map<String, dynamic>> workspaceEntries;
  final List<Map<String, dynamic>> tasks;
  final ValueChanged<String> onSelectTask;

  const AgentSidebar({
    super.key,
    required this.workspace,
    required this.onNewChat,
    required this.onOpenWorkspace,
    required this.workspaceEntries,
    required this.tasks,
    required this.onSelectTask,
  });

  @override
  State<AgentSidebar> createState() => _AgentSidebarState();
}

class _AgentSidebarState extends State<AgentSidebar> {
  final Set<String> _expandedPaths = <String>{};

  List<_WorkspaceNode> _buildTreeProperly() {
    final root = _WorkspaceNode(
      name: '',
      path: '',
      isDirectory: true,
    );

    final sortedEntries = [...widget.workspaceEntries]
      ..sort((a, b) {
        final aDir = a['type'] == 'directory';
        final bDir = b['type'] == 'directory';

        if (aDir != bDir) return aDir ? -1 : 1;

        final aPath = a['path'] as String? ?? '';
        final bPath = b['path'] as String? ?? '';

        return aPath.toLowerCase().compareTo(bPath.toLowerCase());
      });

    for (final entry in sortedEntries) {
      final rawPath = entry['path'] as String? ?? '';
      if (rawPath.isEmpty) continue;

      final parts = rawPath
          .split('/')
          .where((part) => part.isNotEmpty)
          .toList();

      var parent = root;
      var currentPath = '';

      for (var i = 0; i < parts.length; i++) {
        final part = parts[i];
        currentPath = currentPath.isEmpty
            ? part
            : '$currentPath/$part';

        final isLast = i == parts.length - 1;
        final isDirectory = isLast
            ? entry['type'] == 'directory'
            : true;

        var child = parent.children.cast<_WorkspaceNode?>().firstWhere(
          (node) => node?.name == part,
          orElse: () => null,
        );

        if (child == null) {
          child = _WorkspaceNode(
            name: part,
            path: currentPath,
            isDirectory: isDirectory,
          );
          parent.children.add(child);
        }

        parent = child;
      }
    }

    void sortChildren(_WorkspaceNode node) {
      node.children.sort((a, b) {
        if (a.isDirectory != b.isDirectory) {
          return a.isDirectory ? -1 : 1;
        }
        return a.name.toLowerCase().compareTo(b.name.toLowerCase());
      });

      for (final child in node.children) {
        sortChildren(child);
      }
    }

    sortChildren(root);
    return root.children;
  }

  Widget _buildNode(_WorkspaceNode node, int depth) {
    final expanded = _expandedPaths.contains(node.path);

    if (!node.isDirectory) {
      return Padding(
        padding: EdgeInsets.only(left: depth * 16.0),
        child: SidebarItem(
          icon: Icons.insert_drive_file_outlined,
          title: node.name,
          onTap: () {},
        ),
      );
    }

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Padding(
          padding: EdgeInsets.only(left: depth * 16.0),
          child: SidebarItem(
            icon: expanded
                ? Icons.keyboard_arrow_down_rounded
                : Icons.keyboard_arrow_right_rounded,
            title: node.name,
            onTap: () {
              setState(() {
                if (expanded) {
                  _expandedPaths.remove(node.path);
                } else {
                  _expandedPaths.add(node.path);
                }
              });
            },
          ),
        ),

        if (expanded)
          ...node.children.map(
            (child) => _buildNode(child, depth + 1),
          ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final tree = _buildTreeProperly();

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
                    style: TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),

                IconButton(
                  onPressed: () {},
                  icon: const Icon(
                    Icons.more_horiz_rounded,
                    color: Colors.white54,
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
                onPressed: widget.onNewChat,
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
              padding: EdgeInsets.zero,
              children: [
                const SidebarSectionTitle(title: 'WORKSPACE'),

                SidebarItem(
                  icon: Icons.folder_open_rounded,
                  title: widget.workspace == 'No workspace selected'
                      ? 'Open workspace'
                      : widget.workspace.split('/').last,
                  selected:
                      widget.workspace != 'No workspace selected',
                  onTap: widget.onOpenWorkspace,
                ),

                if (tree.isNotEmpty)
                  ...tree.map(
                    (node) => _buildNode(node, 1),
                  ),

                const SizedBox(height: 20),

                const SidebarSectionTitle(title: 'RECENT'),

                if (widget.tasks.isEmpty)
                  const Padding(
                    padding: EdgeInsets.symmetric(
                      horizontal: 18,
                      vertical: 10,
                    ),
                    child: Align(
                      alignment: Alignment.centerLeft,
                      child: Text(
                        'No tasks yet',
                        style: TextStyle(
                          fontSize: 12,
                          color: Colors.white38,
                        ),
                      ),
                    ),
                  ),

                ...widget.tasks.reversed.take(8).map(
                  (task) {
                    final title = task['task'] as String? ?? 'Untitled task';

                    return SidebarItem(
                      icon: Icons.chat_bubble_outline_rounded,
                      title: title,
                      onTap: () => widget.onSelectTask(title),
                    );
                  },
                ),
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
            child: Row(
              children: [
                const Icon(
                  Icons.smart_toy_outlined,
                  size: 20,
                  color: Colors.white70,
                ),

                const SizedBox(width: 10),

                const Expanded(
                  child: Text(
                    'Agent',
                    style: TextStyle(fontWeight: FontWeight.w600),
                  ),
                ),

                Container(
                  width: 8,
                  height: 8,
                  decoration: const BoxDecoration(
                    shape: BoxShape.circle,
                    color: Colors.green,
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

          const SizedBox(width: 8),

          IconButton(
            tooltip: 'Reconnect',
            onPressed: onRefresh,
            icon: const Icon(Icons.refresh_rounded, color: Colors.white54),
          ),

          IconButton(
            tooltip: 'AI Providers',
            onPressed: () {

              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => const ProviderPanel(),
                ),
              );

            },
            icon: const Icon(
              Icons.smart_toy_outlined,
              color: Colors.white54,
            ),
          ),
        ],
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
  final VoidCallback onOpenWorkspace;

  const AgentHome({
    super.key,
    required this.connected,
    required this.workspace,
    required this.selectedTask,
    required this.controller,
    required this.onSend,
    required this.onOpenWorkspace,
  });

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        return SingleChildScrollView(
          physics: const BouncingScrollPhysics(),
          child: ConstrainedBox(
            constraints: BoxConstraints(minHeight: constraints.maxHeight),
            child: Center(
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 30,
                  vertical: 30,
                ),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 820),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      if (selectedTask != null) ...[
                        Align(
                          alignment: Alignment.centerLeft,
                          child: IconButton(
                            tooltip: 'Back',
                            onPressed: () {
                              Navigator.of(context).maybePop();
                            },
                            icon: const Icon(Icons.arrow_back_rounded),
                          ),
                        ),
                        const SizedBox(height: 10),
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(22),
                          decoration: BoxDecoration(
                            color: surface,
                            borderRadius: BorderRadius.circular(17),
                            border: Border.all(color: border),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Text(
                                'Task',
                                style: TextStyle(
                                  fontSize: 12,
                                  color: Colors.white38,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                              const SizedBox(height: 10),
                              Text(
                                selectedTask!,
                                style: const TextStyle(
                                  fontSize: 20,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                              const SizedBox(height: 18),
                              const Row(
                                children: [
                                  Icon(
                                    Icons.schedule_rounded,
                                    size: 16,
                                    color: Colors.orangeAccent,
                                  ),
                                  SizedBox(width: 8),
                                  Text(
                                    'Queued',
                                    style: TextStyle(
                                      color: Colors.white60,
                                      fontSize: 13,
                                    ),
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ] else ...[
                        Container(
                          width: 64,
                          height: 64,
                          decoration: BoxDecoration(
                            color: surface,
                            borderRadius: BorderRadius.circular(18),
                            border: Border.all(color: border),
                          ),
                          child: const Icon(
                            Icons.auto_awesome_rounded,
                            size: 30,
                            color: primary,
                          ),
                        ),
                        const SizedBox(height: 22),
                        const Text(
                          'What are we building?',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 30,
                            fontWeight: FontWeight.w700,
                            letterSpacing: -0.5,
                          ),
                        ),
                        const SizedBox(height: 10),
                        const Text(
                          'Your autonomous coding agent for macOS',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 14,
                            color: Colors.white54,
                          ),
                        ),
                        const SizedBox(height: 34),
                        TaskComposer(
                          controller: controller,
                          onSend: onSend,
                        ),
                        const SizedBox(height: 14),
                        Wrap(
                          alignment: WrapAlignment.center,
                          spacing: 8,
                          runSpacing: 8,
                          children: [
                            SuggestionChip(
                              icon: Icons.bug_report_outlined,
                              label: 'Fix a bug',
                              onTap: () {
                                controller.text =
                                    'Find and fix the current bug';
                              },
                            ),
                            SuggestionChip(
                              icon: Icons.code_rounded,
                              label: 'Write code',
                              onTap: () {
                                controller.text =
                                    'Implement this feature';
                              },
                            ),
                            SuggestionChip(
                              icon: Icons.rate_review_outlined,
                              label: 'Review code',
                              onTap: () {
                                controller.text =
                                    'Review the current project';
                              },
                            ),
                          ],
                        ),
                      ],

                      const SizedBox(height: 38),

                      StatusCard(
                        icon: connected
                            ? Icons.check_circle_outline_rounded
                            : Icons.link_off_rounded,
                        title: connected
                            ? 'Agent is ready'
                            : 'Agent backend is offline',
                        description: connected
                            ? 'Workspace, terminal and Git tools will appear here.'
                            : 'Start the local FastAPI service to enable coding tasks.',
                        action: 'Open workspace',
                        onPressed: onOpenWorkspace,
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        );
      },
    );
  }
}

class TaskComposer extends StatelessWidget {
  final TextEditingController controller;
  final VoidCallback onSend;

  const TaskComposer({
    super.key,
    required this.controller,
    required this.onSend,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: surface,
        borderRadius: BorderRadius.circular(17),
        border: Border.all(color: const Color(0xFF3A3A40)),
        boxShadow: const [
          BoxShadow(
            blurRadius: 25,
            spreadRadius: -15,
            offset: Offset(0, 10),
            color: Colors.black54,
          ),
        ],
      ),
      child: Stack(
        children: [
          Padding(
            padding: const EdgeInsets.only(
              left: 18,
              top: 14,
              right: 70,
              bottom: 58,
            ),
            child: TextField(
              controller: controller,
              minLines: 3,
              maxLines: 7,
              keyboardType: TextInputType.multiline,
              textInputAction: TextInputAction.newline,
              textAlign: TextAlign.start,
              textAlignVertical: TextAlignVertical.top,
              decoration: const InputDecoration(
                hintText:
                    'Describe a task... e.g. "Fix the authentication bug"',
                hintStyle: TextStyle(
                  color: Colors.white38,
                  fontSize: 14,
                ),
                border: InputBorder.none,
                isCollapsed: true,
              ),
            ),
          ),

          Positioned(
            right: 10,
            bottom: 10,
            child: IconButton.filled(
              onPressed: onSend,
              style: IconButton.styleFrom(
                backgroundColor: primary,
                foregroundColor: Colors.black,
              ),
              icon: const Icon(
                Icons.arrow_upward_rounded,
                size: 20,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class SuggestionChip extends StatelessWidget {
  final IconData icon;
  final String label;
  final VoidCallback onTap;

  const SuggestionChip({
    super.key,
    required this.icon,
    required this.label,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return ActionChip(
      onPressed: onTap,
      backgroundColor: surface,
      side: const BorderSide(color: border),
      avatar: Icon(icon, size: 15, color: Colors.white60),
      label: Text(
        label,
        style: const TextStyle(fontSize: 12, color: Colors.white70),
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
  Widget build(BuildContext context) {
    return Container(
      constraints: const BoxConstraints(maxWidth: 650),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: surface,
        borderRadius: BorderRadius.circular(13),
        border: Border.all(color: border),
      ),
      child: Row(
        children: [
          Icon(icon, color: Colors.white54, size: 22),

          const SizedBox(width: 13),

          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: const TextStyle(
                    fontWeight: FontWeight.w600,
                    fontSize: 13,
                  ),
                ),

                const SizedBox(height: 4),

                Text(
                  description,
                  style: const TextStyle(color: Colors.white54, fontSize: 12),
                ),
              ],
            ),
          ),

          if (action != null) ...[
            const SizedBox(width: 12),
            SizedBox(
              height: 38,
              child: ElevatedButton(
                onPressed: onPressed,
                child: Text(action!),
              ),
            ),
          ],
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
