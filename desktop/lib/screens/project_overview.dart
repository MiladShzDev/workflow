import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';
import '../services/project_service.dart';

class ProjectOverviewScreen extends StatefulWidget {
  const ProjectOverviewScreen({super.key});

  @override
  State<ProjectOverviewScreen> createState() => _ProjectOverviewScreenState();
}

class _ProjectOverviewScreenState extends State<ProjectOverviewScreen> {
  bool loading = true;
  List<Map<String, dynamic>> projects = const [];
  String? selectedProjectId;
  Map<String, dynamic>? selectedProject;

  @override
  void initState() {
    super.initState();
    _loadProjects();
  }

  Future<void> _loadProjects() async {
    setState(() => loading = true);
    final loaded = await ProjectService.getProjects();
    if (!mounted) return;
    setState(() {
      projects = loaded;
      loading = false;
    });
    if (selectedProjectId == null && loaded.isNotEmpty) {
      await _selectProject(loaded.first['id']?.toString());
    }
  }

  Future<void> _selectProject(String? projectId) async {
    if (projectId == null || projectId.isEmpty) return;
    setState(() {
      selectedProjectId = projectId;
      selectedProject = null;
    });
    final detail = await ProjectService.getProject(projectId);
    if (!mounted || selectedProjectId != projectId) return;
    setState(() => selectedProject = detail);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: MyAgentTokens.background,
      appBar: AppBar(
        title: const Text('Projects'),
        actions: [
          IconButton(tooltip: 'Refresh projects', onPressed: loading ? null : _loadProjects, icon: const Icon(Icons.refresh_rounded)),
        ],
      ),
      body: loading && projects.isEmpty
          ? const Center(child: CircularProgressIndicator())
          : projects.isEmpty
              ? const _EmptyProjects()
              : Row(children: [
                  SizedBox(
                    width: 300,
                    child: ListView.separated(
                      padding: const EdgeInsets.all(16),
                      itemCount: projects.length,
                      separatorBuilder: (_, __) => const SizedBox(height: 8),
                      itemBuilder: (context, index) {
                        final project = projects[index];
                        final id = project['id']?.toString() ?? '';
                        final name = project['name']?.toString();
                        return ListTile(
                          selected: id == selectedProjectId,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          leading: const Icon(Icons.folder_special_outlined),
                          title: Text(name == null || name.isEmpty ? id : name, maxLines: 1, overflow: TextOverflow.ellipsis),
                          subtitle: Text(id, maxLines: 1, overflow: TextOverflow.ellipsis),
                          onTap: () => _selectProject(id),
                        );
                      },
                    ),
                  ),
                  const VerticalDivider(width: 1),
                  Expanded(child: selectedProject == null ? const Center(child: Text('Loading project context…')) : _ProjectDetail(project: selectedProject!)),
                ]),
    );
  }
}

class _ProjectDetail extends StatelessWidget {
  final Map<String, dynamic> project;
  const _ProjectDetail({required this.project});

  @override
  Widget build(BuildContext context) {
    final metadata = project['project'];
    final tasks = project['tasks'];
    final projectData = metadata is Map ? Map<String, dynamic>.from(metadata) : <String, dynamic>{};
    final taskList = tasks is List ? tasks.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList() : <Map<String, dynamic>>[];
    final name = projectData['name']?.toString();
    final objective = projectData['objective']?.toString();

    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(28, 24, 28, 32),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(name == null || name.isEmpty ? 'Project' : name, style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w700)),
        const SizedBox(height: 8),
        Text('Project ID: ' + (project['project_id']?.toString() ?? 'unknown'), style: const TextStyle(color: Colors.white54)),
        const SizedBox(height: 24),
        _Section(title: 'MISSION / INTENT', child: Text(objective == null || objective.isEmpty ? 'Unavailable from canonical project context.' : objective)),
        const SizedBox(height: 16),
        _Section(title: 'PROJECT CONTEXT', child: Wrap(spacing: 10, runSpacing: 10, children: [
          _MetadataChip(label: 'Workspace', value: projectData['workspace_id']),
          _MetadataChip(label: 'Mission', value: projectData['mission_id']),
          _MetadataChip(label: 'Workspace path', value: projectData['workspace_path']),
          _MetadataChip(label: 'Updated', value: project['updated_at']),
        ])),
        const SizedBox(height: 16),
        _Section(
          title: 'EXECUTION / TASK EVIDENCE',
          child: taskList.isEmpty
              ? const Text('No task execution evidence is stored in the project context.')
              : Column(children: taskList.map((task) => ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.task_alt_rounded),
                  title: Text(task['task']?.toString() ?? 'Untitled task'),
                  subtitle: Text(task['message']?.toString() ?? ''),
                  trailing: Text(task['status']?.toString() ?? 'unknown'),
                )).toList()),
        ),
        const SizedBox(height: 16),
        const _Section(title: 'VERIFICATION', child: Text('Verification is shown only when canonical verification evidence is available; project completion is not inferred from execution state.')),
      ]),
    );
  }
}

class _Section extends StatelessWidget {
  final String title;
  final Widget child;
  const _Section({required this.title, required this.child});

  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        padding: const EdgeInsets.all(18),
        decoration: BoxDecoration(color: MyAgentTokens.surface, borderRadius: BorderRadius.circular(14), border: Border.all(color: MyAgentTokens.border)),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(title, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, letterSpacing: 1.1, color: Colors.white54)),
          const SizedBox(height: 12),
          child,
        ]),
      );
}

class _MetadataChip extends StatelessWidget {
  final String label;
  final dynamic value;
  const _MetadataChip({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    final text = value == null || value.toString().isEmpty ? 'Unavailable' : value.toString();
    return Container(
      constraints: const BoxConstraints(maxWidth: 360),
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
      decoration: BoxDecoration(color: MyAgentTokens.surfaceRaised, borderRadius: BorderRadius.circular(10)),
      child: RichText(text: TextSpan(children: [
        TextSpan(text: label + '  ', style: const TextStyle(color: Colors.white54, fontSize: 11)),
        TextSpan(text: text, style: const TextStyle(fontSize: 12)),
      ])),
    );
  }
}

class _EmptyProjects extends StatelessWidget {
  const _EmptyProjects();

  @override
  Widget build(BuildContext context) => const Center(child: Column(mainAxisSize: MainAxisSize.min, children: [
    Icon(Icons.folder_open_rounded, size: 48, color: Colors.white38),
    SizedBox(height: 14),
    Text('No projects available'),
    SizedBox(height: 6),
    Text('Projects appear here when canonical project context has been initialized.', style: TextStyle(color: Colors.white54)),
  ]));
}
