import 'package:flutter/material.dart';

import '../design_system/myagent_components.dart';
import '../design_system/myagent_tokens.dart';
import '../services/workspace_service.dart';
import 'native_inference_screen.dart';
import 'computer_use_permissions_screen.dart';
import 'computer_use_tool_route_screen.dart';
import 'provider_panel.dart';
import 'comfyui_workflows_screen.dart';

class SettingsHubScreen extends StatelessWidget {
  const SettingsHubScreen({
    super.key,
    this.ensureConversation,
    this.onConversationUpdated,
  });

  final Future<String?> Function()? ensureConversation;
  final Future<void> Function()? onConversationUpdated;

  @override
  Widget build(BuildContext context) {
    return MyAgentBackdrop(
      child: Scaffold(
        backgroundColor: Colors.transparent,
        appBar: AppBar(
          title: const Text('Settings'),
          backgroundColor: Colors.transparent,
          elevation: 0,
        ),
        body: LayoutBuilder(
          builder: (context, constraints) {
            final width = constraints.maxWidth.clamp(300.0, 440.0).toDouble();
            final height = constraints.maxHeight.clamp(0.0, 720.0).toDouble();
            return Center(
              child: SizedBox(
                width: width,
                height: height,
                child: Container(
                  padding: const EdgeInsets.all(22),
                  decoration: BoxDecoration(
                    color: MyAgentTokens.surface,
                    borderRadius: BorderRadius.circular(22),
                    border: Border.all(color: MyAgentTokens.glassBorder),
                    boxShadow: [
                      BoxShadow(
                        color: Colors.black.withValues(alpha: 0.28),
                        blurRadius: 32,
                        offset: const Offset(0, 14),
                      ),
                    ],
                  ),
                  child: SingleChildScrollView(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                      const Icon(Icons.tune_rounded, size: 30, color: MyAgentTokens.primary),
                      const SizedBox(height: 10),
                      const Text('Settings', style: TextStyle(fontSize: 21, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 6),
                      const Text(
                        'Manage your providers, local models, and workspace.',
                        textAlign: TextAlign.center,
                        style: TextStyle(color: MyAgentTokens.textSecondary, fontSize: 12),
                      ),
                      const SizedBox(height: 26),
                      _SettingsTile(
                        icon: Icons.hub_rounded,
                        title: 'Providers',
                        subtitle: 'Connect and manage AI providers',
                        color: const Color(0xFF5F8CFF),
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(builder: (_) => const ProviderPanel()),
                        ),
                      ),
                      const SizedBox(height: 13),
                      _SettingsTile(
                        icon: Icons.memory_rounded,
                        title: 'Local AI Setup',
                        subtitle: 'Discover models and configure local inference',
                        color: const Color(0xFF39D6C0),
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(builder: (_) => const NativeInferenceScreen()),
                        ),
                      ),
                      const SizedBox(height: 13),
                      _SettingsTile(
                        icon: Icons.account_tree_rounded,
                        title: 'ComfyUI Workflows',
                        subtitle: 'Inspect native image/video workflow readiness',
                        color: const Color(0xFFB39DDB),
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(
                            builder: (_) => ComfyUIWorkflowsScreen(
                              ensureConversation: ensureConversation,
                              onConversationUpdated: onConversationUpdated,
                            ),
                          ),
                        ),
                      ),
                      const SizedBox(height: 13),
                      _SettingsTile(
                        icon: Icons.accessibility_new_rounded,
                        title: 'Computer Use Permissions',
                        subtitle: 'Review macOS Accessibility access',
                        color: const Color(0xFFB39DDB),
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(builder: (_) => const ComputerUsePermissionsScreen()),
                        ),
                      ),
                      const SizedBox(height: 13),
                      _SettingsTile(
                        icon: Icons.alt_route_rounded,
                        title: 'Computer Use Tool Calling',
                        subtitle: 'Configure explicit mediator compatibility',
                        color: const Color(0xFF64B5F6),
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(builder: (_) => const ComputerUseToolRouteScreen()),
                        ),
                      ),
                      const SizedBox(height: 13),
                      _SettingsTile(
                        icon: Icons.folder_special_rounded,
                        title: 'Workspace Location',
                        subtitle: 'Choose the default workspace folder',
                        color: const Color(0xFFFFB74D),
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute(builder: (_) => const WorkspaceLocationScreen()),
                        ),
                      ),
                      const SizedBox(height: 20),
                      const Text(
                        'MYAGENT  •  SETTINGS',
                        style: TextStyle(color: MyAgentTokens.textMuted, fontSize: 10, letterSpacing: 1.4),
                      ),
                      ],
                    ),
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}

class _SettingsTile extends StatelessWidget {
  final IconData icon;
  final String title;
  final String subtitle;
  final Color color;
  final VoidCallback onTap;

  const _SettingsTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.color,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) => Material(
    color: Colors.transparent,
    child: InkWell(
      borderRadius: BorderRadius.circular(15),
      onTap: onTap,
      child: Ink(
        padding: const EdgeInsets.symmetric(horizontal: 13, vertical: 15),
        decoration: BoxDecoration(
          color: MyAgentTokens.surfaceRaised,
          borderRadius: BorderRadius.circular(15),
          border: Border.all(color: MyAgentTokens.glassBorder),
        ),
        child: Row(
          children: [
            Container(
              width: 42,
              height: 42,
              decoration: BoxDecoration(
                color: color.withValues(alpha: 0.13),
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: color.withValues(alpha: 0.42)),
              ),
              child: Icon(icon, color: color, size: 22),
            ),
            const SizedBox(width: 13),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(title, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 14)),
                  const SizedBox(height: 4),
                  Text(subtitle, style: const TextStyle(color: MyAgentTokens.textSecondary, fontSize: 11)),
                ],
              ),
            ),
            const Icon(Icons.chevron_right_rounded, color: MyAgentTokens.textMuted),
          ],
        ),
      ),
    ),
  );
}

class WorkspaceLocationScreen extends StatefulWidget {
  const WorkspaceLocationScreen({super.key});

  @override
  State<WorkspaceLocationScreen> createState() => _WorkspaceLocationScreenState();
}

class _WorkspaceLocationScreenState extends State<WorkspaceLocationScreen> {
  String? _path;
  bool _loading = true;
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    try {
      final config = await WorkspaceService.getWorkspaceConfig();
      if (!mounted) return;
      final path = config?['default_workspace'] ?? config?['workspace'] ?? config?['active_workspace'];
      setState(() {
        _path = path?.toString();
        _loading = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.toString();
        _loading = false;
      });
    }
  }

  Future<void> _chooseFolder() async {
    if (_saving) return;
    try {
      final selected = await WorkspaceService.pickFolder();
      if (!mounted || selected == null || selected.trim().isEmpty) return;
      setState(() {
        _saving = true;
        _error = null;
      });
      final saved = await WorkspaceService.setDefaultWorkspace(selected);
      if (!mounted) return;
      if (!saved) {
        setState(() => _error = 'Could not save the workspace location.');
        return;
      }
      setState(() => _path = selected);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Workspace location saved. Existing files were not moved.')),
      );
    } catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) => MyAgentBackdrop(
    child: Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(title: const Text('Workspace Location'), backgroundColor: Colors.transparent, elevation: 0),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 620),
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.all(22),
              decoration: BoxDecoration(
                color: MyAgentTokens.surface,
                borderRadius: BorderRadius.circular(18),
                border: Border.all(color: MyAgentTokens.glassBorder),
              ),
              child: _loading
                  ? const Center(child: CircularProgressIndicator())
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const Icon(Icons.folder_special_rounded, size: 34, color: Color(0xFFFFB74D)),
                        const SizedBox(height: 14),
                        const Text('MyAgentWorkspace', style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                        const SizedBox(height: 8),
                        const Text(
                          'Choose the default folder used for workspace files. Changing this location does not move existing files.',
                          style: TextStyle(color: MyAgentTokens.textSecondary, height: 1.45),
                        ),
                        const SizedBox(height: 18),
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(13),
                          decoration: BoxDecoration(
                            color: MyAgentTokens.surfaceRaised,
                            borderRadius: BorderRadius.circular(10),
                            border: Border.all(color: MyAgentTokens.glassBorder),
                          ),
                          child: SelectableText(_path ?? 'Workspace location is not configured'),
                        ),
                        if (_error != null) ...[
                          const SizedBox(height: 12),
                          Text(_error!, style: const TextStyle(color: MyAgentTokens.danger)),
                        ],
                        const SizedBox(height: 18),
                        Align(
                          alignment: Alignment.centerRight,
                          child: FilledButton.icon(
                            onPressed: _saving ? null : _chooseFolder,
                            icon: _saving
                                ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2))
                                : const Icon(Icons.folder_open_rounded),
                            label: Text(_saving ? 'Saving…' : 'Choose folder'),
                          ),
                        ),
                      ],
                    ),
            ),
          ),
        ),
      ),
    ),
  );
}
