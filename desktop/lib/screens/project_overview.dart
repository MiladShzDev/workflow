import 'package:flutter/material.dart';

import '../design_system/myagent_components.dart';
import '../design_system/myagent_tokens.dart';
import '../models/project_presentation_model.dart';
import '../services/project_service.dart';
import 'task_history_viewer.dart';
import 'workspace_explorer.dart';

class ProjectOverviewScreen extends StatefulWidget {
  const ProjectOverviewScreen({super.key});
  @override State<ProjectOverviewScreen> createState() => _ProjectOverviewScreenState();
}

class _ProjectOverviewScreenState extends State<ProjectOverviewScreen> {
  bool loading = true;
  List<Map<String, dynamic>> projects = const [];
  String? selectedProjectId;
  ProjectPresentationModel? selectedProject;
  String? listError;
  String? detailError;
  bool resuming = false;

  @override void initState() { super.initState(); _loadProjects(); }

  Future<void> _loadProjects() async {
    setState(() {
      loading = true;
      listError = null;
      detailError = null;
    });
    try {
      final loaded = await ProjectService.getProjects();
      if (!mounted) return;
      setState(() { projects = loaded; loading = false; });
      if (selectedProjectId == null && loaded.isNotEmpty) {
        await _selectProject(loaded.first['id']?.toString());
      }
    } catch (error) {
      if (!mounted) return;
      setState(() {
        projects = const [];
        selectedProject = null;
        loading = false;
        listError = error.toString();
      });
    }
  }

  Future<void> _editSelectedProject() async {
    final id = selectedProjectId;
    final current = selectedProject;
    if (id == null || current == null) return;
    final nameController = TextEditingController(text: current.project['name']?.toString() ?? '');
    final objectiveController = TextEditingController(text: current.project['objective']?.toString() ?? '');
    final values = await showDialog<Map<String, String>>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Edit project'),
        content: SizedBox(
          width: 460,
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            TextField(controller: nameController, autofocus: true, maxLength: 200, decoration: const InputDecoration(labelText: 'Project name')),
            TextField(controller: objectiveController, minLines: 2, maxLines: 5, maxLength: 10000, decoration: const InputDecoration(labelText: 'Objective')),
          ]),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext), child: const Text('Cancel')),
          FilledButton(onPressed: () {
            if (nameController.text.trim().isEmpty || objectiveController.text.trim().isEmpty) return;
            Navigator.pop(dialogContext, {'name': nameController.text.trim(), 'objective': objectiveController.text.trim()});
          }, child: const Text('Save')),
        ],
      ),
    );
    nameController.dispose();
    objectiveController.dispose();
    if (!mounted || values == null) return;
    try {
      await ProjectService.updateProject(id, name: values['name']!, objective: values['objective']!);
      await _loadProjects();
      await _selectProject(id);
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Project updated; workspace files were preserved.')));
    } catch (error) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Could not update project: $error')));
    }
  }

  Future<void> _deleteSelectedProject() async {
    final id = selectedProjectId;
    if (id == null) return;
    final name = selectedProject?.project['name']?.toString() ?? id;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Delete project record?'),
        content: Text('Delete "$name" from the Projects list? This removes the saved project record only. Files and folders in MyAgentWorkspace will NOT be deleted. This cannot be undone.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(dialogContext, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(dialogContext, true), child: const Text('Delete record')),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      await ProjectService.deleteProject(id);
      if (!mounted) return;
      setState(() { selectedProjectId = null; selectedProject = null; detailError = null; });
      await _loadProjects();
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Project record deleted; workspace files were preserved.')));
    } catch (error) {
      if (mounted) ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Could not delete project: $error')));
    }
  }

  Future<void> _resumeBuild() async {
    final projectId = selectedProjectId;
    if (projectId == null || projectId.isEmpty || resuming) return;
    setState(() => resuming = true);
    try {
      final result = await ProjectService.resumeProject(projectId);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(result['message']?.toString() ?? 'Resume Build queued')),
      );
      await Future<void>.delayed(const Duration(milliseconds: 500));
      await _selectProject(projectId);
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('Resume Build failed: $error')),
      );
    } finally {
      if (mounted) setState(() => resuming = false);
    }
  }

  Future<void> _selectProject(String? projectId) async {
    if (projectId == null || projectId.isEmpty) return;
    setState(() {
      selectedProjectId = projectId;
      selectedProject = null;
      detailError = null;
    });
    try {
      final detail = await ProjectService.getProject(projectId);
      if (!mounted || selectedProjectId != projectId) return;
      setState(() => selectedProject = ProjectPresentationModel.fromPayload(detail));
    } catch (error) {
      if (!mounted || selectedProjectId != projectId) return;
      setState(() => detailError = error.toString());
    }
  }

  @override Widget build(BuildContext context) => MyAgentBackdrop(child: Scaffold(
    backgroundColor: Colors.transparent,
    appBar: AppBar(title: const Text('Projects'), actions: [
      IconButton(key: const ValueKey<String>('project-edit-button'), tooltip: 'Edit selected project', onPressed: selectedProject == null ? null : _editSelectedProject, icon: const Icon(Icons.edit_outlined)),
      IconButton(key: const ValueKey<String>('project-delete-button'), tooltip: 'Delete selected project record', onPressed: selectedProjectId == null ? null : _deleteSelectedProject, icon: const Icon(Icons.delete_outline_rounded)),
      IconButton(
        key: const ValueKey<String>('project-task-history-button'),
        tooltip: 'Task history',
        onPressed: () => Navigator.of(context).push<void>(
          MaterialPageRoute(builder: (_) => const TaskHistoryViewer()),
        ),
        icon: const Icon(Icons.history_rounded),
      ),
      IconButton(tooltip: 'Refresh projects', onPressed: loading ? null : _loadProjects, icon: const Icon(Icons.refresh_rounded)),
    ]),
    body: loading && projects.isEmpty
        ? const Center(child: CircularProgressIndicator())
        : listError != null
            ? _ErrorState(message: listError!, onRetry: _loadProjects)
            : projects.isEmpty
                ? const _EmptyProjects()
                : Row(children: [
                    SizedBox(width: 300, child: ListView.separated(
                      padding: const EdgeInsets.all(16), itemCount: projects.length + 1,
                      separatorBuilder: (context, index) => const SizedBox(height: 8),
                      itemBuilder: (context, index) {
                        if (index == 0) {
                          return const Padding(
                            padding: EdgeInsets.only(bottom: 8),
                            child: ListTile(
                              key: ValueKey<String>('myagent-workspace-root'),
                              leading: Icon(Icons.folder_open_rounded),
                              title: Text('MyAgentWorkspace', style: TextStyle(fontWeight: FontWeight.w700)),
                              subtitle: Text('Project records'),
                            ),
                          );
                        }
                        final project = projects[index - 1]; final id = project['id']?.toString() ?? '';
                        final name = project['name']?.toString();
                        return ListTile(
                          selected: id == selectedProjectId, shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                          leading: const Icon(Icons.folder_special_outlined),
                          title: Text(name == null || name.isEmpty ? id : name, maxLines: 1, overflow: TextOverflow.ellipsis),
                          subtitle: Text(id, maxLines: 1, overflow: TextOverflow.ellipsis), onTap: () => _selectProject(id),
                        );
                      },
                    )),
                    const VerticalDivider(width: 1),
                    Expanded(
                      child: selectedProject != null
                          ? _ProjectDetail(project: selectedProject!, onResume: _resumeBuild, resuming: resuming)
                          : detailError != null
                              ? _ErrorState(message: detailError!, onRetry: () => _selectProject(selectedProjectId))
                              : const Center(child: Text('Loading project context…')),
                    ),
                  ]),
  ));
}

class _ProjectDetail extends StatelessWidget {
  final ProjectPresentationModel project;
  final VoidCallback onResume;
  final bool resuming;
  const _ProjectDetail({required this.project, required this.onResume, required this.resuming});
  @override Widget build(BuildContext context) {
    final name = project.project['name']?.toString();
    final objective = project.project['objective']?.toString();
    final lifecycle = project.lifecycle is Map ? (project.lifecycle as Map)['status']?.toString() : null;
    final canResume = {'planning_review_required', 'failed', 'partial', 'recovery_required', 'blocked', 'cancelled'}.contains(lifecycle);
    return SingleChildScrollView(padding: const EdgeInsets.fromLTRB(28, 24, 28, 32), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Row(crossAxisAlignment: CrossAxisAlignment.center, children: [
        Expanded(child: Text(name == null || name.isEmpty ? 'Project' : name, style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w700))),
        if (canResume)
          FilledButton.icon(onPressed: resuming ? null : onResume, icon: const Icon(Icons.play_arrow_rounded), label: Text(resuming ? 'Starting…' : 'Resume Build')),
      ]),
      const SizedBox(height: 8), Text('Project ID: ${project.projectId.isEmpty ? 'unknown' : project.projectId}', style: const TextStyle(color: MyAgentTokens.textSecondary)),
      if (lifecycle != null) ...[const SizedBox(height: 8), Text('Lifecycle: $lifecycle', style: const TextStyle(color: MyAgentTokens.textPrimary))],
      const SizedBox(height: 24),
      _Section(title: 'MISSION / INTENT', child: Text(objective == null || objective.isEmpty ? 'Unavailable from canonical project context.' : objective)),
      const SizedBox(height: 16),
      _Section(title: 'PROJECT CONTEXT', child: Wrap(spacing: 10, runSpacing: 10, children: [
        _MetadataChip(label: 'Workspace', value: project.project['workspace_id']),
        _MetadataChip(label: 'Mission', value: project.project['mission_id']),
        _MetadataChip(label: 'Workspace path', value: project.project['workspace_path']),
      ])),
      const SizedBox(height: 16), _PlanSection(project: project),
      const SizedBox(height: 16), _ExecutionSection(tasks: project.tasks, execution: project.execution),
      const SizedBox(height: 16), _VerificationSection(project: project),
      const SizedBox(height: 16), _ObservabilitySection(project: project),
      const SizedBox(height: 16),
      const _Section(
        title: 'MYAGENT WORKSPACE FILES',
        child: SizedBox(
          height: 460,
          child: WorkspaceExplorer(),
        ),
      ),
    ]));
  }
}

class _PlanSection extends StatelessWidget {
  final ProjectPresentationModel project;
  const _PlanSection({required this.project});

  @override
  Widget build(BuildContext context) {
    if (!project.hasPlanEvidence) {
      return const _Section(
        title: 'PLAN / TASK GRAPH',
        child: Text('Plan and TaskGraph evidence is unavailable from the canonical project payload.'),
      );
    }
    final plan = project.plan is Map
        ? Map<String, dynamic>.from(project.plan as Map)
        : <String, dynamic>{};
    final architecture = plan['architecture_plan'] is Map
        ? Map<String, dynamic>.from(plan['architecture_plan'] as Map)
        : <String, dynamic>{};
    List<Map<String, dynamic>> maps(dynamic value) => value is List
        ? value.whereType<Map>().map((item) => Map<String, dynamic>.from(item)).toList()
        : const [];
    final phases = maps(plan['phases']);
    final batches = maps(plan['batches']);
    final technologies = maps(architecture['technology_selections']);
    final routing = maps(plan['routing_requirements']);
    final architectureIntent = plan['architecture_intent'] is List
        ? (plan['architecture_intent'] as List).map((value) => value.toString()).toList()
        : const <String>[];
    return _Section(
      title: 'PLAN / TASK GRAPH',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text('Plan ID: ${plan['plan_id'] ?? 'unavailable'}'),
          if (plan['project_intent'] != null) ...[
            const SizedBox(height: 8),
            Text('Intent: ${plan['project_intent']}'),
          ],
          if (plan['mission_objective'] != null) ...[
            const SizedBox(height: 8),
            Text('Objective: ${plan['mission_objective']}'),
          ],
          const SizedBox(height: 14),
          const Text('TECHNOLOGY DECISIONS', style: TextStyle(fontWeight: FontWeight.w700)),
          if (technologies.isEmpty)
            const Text('No structured technology selections were returned; review this before resuming.')
          else
            ...technologies.map((technology) => Padding(
              padding: const EdgeInsets.only(top: 5),
              child: Text(
                '${technology['category'] ?? 'technology'}: ${technology['name'] ?? 'unspecified'}'
                '${technology['version'] == null ? '' : ' (${technology['version']})'}',
              ),
            )),
          if (architectureIntent.isNotEmpty) ...[
            const SizedBox(height: 14),
            const Text('ARCHITECTURE', style: TextStyle(fontWeight: FontWeight.w700)),
            ...architectureIntent.map((item) => Padding(
              padding: const EdgeInsets.only(top: 5),
              child: Text('• $item'),
            )),
          ],
          const SizedBox(height: 14),
          const Text('PHASES', style: TextStyle(fontWeight: FontWeight.w700)),
          if (phases.isEmpty)
            const Text('No phases recorded.')
          else
            ...phases.map((phase) => Padding(
              padding: const EdgeInsets.only(top: 5),
              child: Text(
                'Phase ${phase['order'] ?? '?'} — ${phase['id'] ?? 'unknown'}'
                ' | batches: ${(phase['batch_ids'] as List? ?? const []).join(', ')}',
              ),
            )),
          const SizedBox(height: 14),
          const Text('BATCHES', style: TextStyle(fontWeight: FontWeight.w700)),
          if (batches.isEmpty)
            const Text('No batches recorded.')
          else
            ...batches.map((batch) => Padding(
              padding: const EdgeInsets.only(top: 5),
              child: Text(
                'Batch ${batch['order'] ?? '?'} — ${batch['id'] ?? 'unknown'}'
                ' | phase: ${batch['phase_id'] ?? 'unknown'}'
                ' | tasks: ${(batch['task_ids'] as List? ?? const []).join(', ')}',
              ),
            )),
          const SizedBox(height: 14),
          const Text('TASK ROUTING REQUIREMENTS', style: TextStyle(fontWeight: FontWeight.w700)),
          if (routing.isEmpty)
            const Text('No task routing requirements recorded.')
          else
            ...routing.map((item) => Padding(
              padding: const EdgeInsets.only(top: 5),
              child: Text(
                'Task ${item['task_id'] ?? 'unknown'}: '
                '${(item['required_capabilities'] as List? ?? const []).join(', ')}'
                ' | modality: ${item['modality'] ?? 'unspecified'}',
              ),
            )),
        ],
      ),
    );
  }
}

class _ExecutionSection extends StatelessWidget {
  final List<Map<String, dynamic>> tasks;
  final dynamic execution;
  const _ExecutionSection({required this.tasks, required this.execution});

  @override
  Widget build(BuildContext context) {
    final state = execution is Map
        ? Map<String, dynamic>.from(execution as Map)
        : <String, dynamic>{};
    return _Section(
      title: 'TASKS / EXECUTION',
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (state.isNotEmpty) ...[
            Text('Execution status: ${state['status'] ?? 'unknown'}'),
            Text('Current phase: ${state['current_phase_id'] ?? '—'}'),
            Text('Current batch: ${state['current_batch_id'] ?? '—'}'),
            Text('Active task: ${state['active_task_id'] ?? '—'}'),
            Text('Recovery attempts: ${state['recovery_attempts'] ?? 0}'),
            const SizedBox(height: 12),
          ],
          if (tasks.isEmpty)
            const Text('No tasks are stored in the canonical project plan.')
          else
            ...tasks.map((task) {
              final dependencies = task['depends_on'] is List
                  ? (task['depends_on'] as List).join(', ')
                  : 'none';
              final description = task['description']?.toString() ?? '';
              final error = task['last_error']?.toString();
              return ListTile(
                contentPadding: EdgeInsets.zero,
                leading: const Icon(Icons.task_alt_rounded),
                title: Text(task['title']?.toString() ?? task['id']?.toString() ?? 'Untitled task'),
                subtitle: Text(
                  '$description\nDependencies: $dependencies'
                  '${error == null || error.isEmpty ? '' : '\nLast error: $error'}',
                ),
                isThreeLine: true,
                trailing: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(task['status']?.toString() ?? 'pending'),
                    Text('Attempts: ${task['attempt_count'] ?? 0}', style: const TextStyle(fontSize: 10)),
                  ],
                ),
              );
            }),
        ],
      ),
    );
  }
}

class _VerificationSection extends StatelessWidget {
  final ProjectPresentationModel project;
  const _VerificationSection({required this.project});
  @override Widget build(BuildContext context) => _Section(title: 'VERIFICATION / RESULT', child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
    Text(project.hasVerificationEvidence ? 'Verification evidence: ${project.verification}' : 'Verification evidence is unavailable from the canonical project payload.'),
    const SizedBox(height: 10),
    Text(project.hasResultEvidence ? 'Result evidence: ${project.result}' : 'Result evidence is unavailable from the canonical project payload.'),
    const SizedBox(height: 10), const Text('Execution completion is not treated as verification success.'),
  ]));
}

class _ObservabilitySection extends StatelessWidget {
  final ProjectPresentationModel project;
  const _ObservabilitySection({required this.project});
  @override Widget build(BuildContext context) => _Section(title: 'LIFECYCLE / REVISION / ACTIVITY', child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
    _EvidenceLine(label: 'Lifecycle', available: project.hasLifecycleEvidence),
    _EvidenceLine(label: 'Revision / version', available: project.hasRevisionEvidence),
    _EvidenceLine(label: 'Provider routing/session', available: project.hasProviderEvidence),
    _EvidenceLine(label: 'Activity/history', available: project.hasActivityEvidence),
  ]));
}

class _EvidenceLine extends StatelessWidget {
  final String label; final bool available;
  const _EvidenceLine({required this.label, required this.available});
  @override Widget build(BuildContext context) {
    final state = available ? 'available' : 'unavailable';
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(children: [
        Icon(available ? Icons.visibility_outlined : Icons.visibility_off_outlined, size: 18),
        const SizedBox(width: 8),
        Expanded(child: Text('$label: $state')),
      ]),
    );
  }
}

class _Section extends StatelessWidget {
  final String title; final Widget child;
  const _Section({required this.title, required this.child});
  @override Widget build(BuildContext context) => Container(width: double.infinity, padding: const EdgeInsets.all(18), decoration: BoxDecoration(color: MyAgentTokens.surface, borderRadius: BorderRadius.circular(14), border: Border.all(color: MyAgentTokens.border)), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [Text(title, style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w700, letterSpacing: 1.1, color: MyAgentTokens.textSecondary)), const SizedBox(height: 12), child]));
}

class _MetadataChip extends StatelessWidget {
  final String label; final dynamic value;
  const _MetadataChip({required this.label, required this.value});
  @override Widget build(BuildContext context) {
    final text = value == null || value.toString().isEmpty ? 'Unavailable' : value.toString();
    return Container(constraints: const BoxConstraints(maxWidth: 360), padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10), decoration: BoxDecoration(color: MyAgentTokens.surfaceRaised, borderRadius: BorderRadius.circular(10)), child: RichText(text: TextSpan(children: [TextSpan(text: '$label  ', style: const TextStyle(color: MyAgentTokens.textSecondary, fontSize: 11)), TextSpan(text: text, style: const TextStyle(fontSize: 12))])));
  }
}

class _ErrorState extends StatelessWidget {
  final String message;
  final VoidCallback onRetry;
  const _ErrorState({required this.message, required this.onRetry});

  @override Widget build(BuildContext context) => Center(
    child: Column(mainAxisSize: MainAxisSize.min, children: [
      const Icon(Icons.cloud_off_rounded, size: 48),
      const SizedBox(height: 14),
      const Text('Project data is unavailable'),
      const SizedBox(height: 6),
      Text(message, textAlign: TextAlign.center),
      const SizedBox(height: 14),
      OutlinedButton.icon(onPressed: onRetry, icon: const Icon(Icons.refresh_rounded), label: const Text('Retry')),
    ]),
  );
}

class _EmptyProjects extends StatelessWidget {
  const _EmptyProjects();
  @override Widget build(BuildContext context) => const Center(child: Column(mainAxisSize: MainAxisSize.min, children: [Icon(Icons.folder_open_rounded, size: 48, color: MyAgentTokens.textMuted), SizedBox(height: 14), Text('No projects available'), SizedBox(height: 6), Text('Projects appear here when canonical project context has been initialized.', style: TextStyle(color: MyAgentTokens.textSecondary))]));
}
