class ProjectPresentationModel {
  final String projectId;
  final Map<String, dynamic> project;
  final List<Map<String, dynamic>> tasks;
  final dynamic plan;
  final dynamic taskGraph;
  final dynamic lifecycle;
  final dynamic verification;
  final dynamic result;
  final dynamic execution;
  final dynamic revision;
  final dynamic version;
  final List<Map<String, dynamic>> providerHistory;
  final List<Map<String, dynamic>> decisions;
  final List<dynamic> filesChanged;
  final List<dynamic> activity;

  const ProjectPresentationModel({
    required this.projectId,
    required this.project,
    required this.tasks,
    this.plan,
    this.taskGraph,
    this.lifecycle,
    this.verification,
    this.result,
    this.execution,
    this.revision,
    this.version,
    this.providerHistory = const [],
    this.decisions = const [],
    this.filesChanged = const [],
    this.activity = const [],
  });

  factory ProjectPresentationModel.fromPayload(Map<String, dynamic> payload) {
    final metadata = payload['project'];
    var project = metadata is Map
        ? Map<String, dynamic>.from(metadata)
        : <String, dynamic>{};
    if (project['project'] is Map) {
      project = Map<String, dynamic>.from(project['project'] as Map);
    }

    List<Map<String, dynamic>> maps(dynamic value) {
      if (value is! List) return const [];
      return value.whereType<Map>().map((e) => Map<String, dynamic>.from(e)).toList();
    }

    List<dynamic> values(dynamic value) =>
        value is List ? List<dynamic>.from(value) : const [];

    return ProjectPresentationModel(
      projectId: payload['project_id']?.toString() ?? '',
      project: project,
      tasks: maps(payload['tasks']),
      plan: payload['plan'],
      taskGraph: payload['task_graph'],
      lifecycle: payload['lifecycle'],
      verification: payload['verification'],
      result: payload['result'],
      execution: payload['execution'],
      revision: payload['revision'],
      version: payload['version'],
      providerHistory: maps(payload['provider_history']),
      decisions: maps(payload['decisions']),
      filesChanged: values(payload['files_changed']),
      activity: values(payload['activity']),
    );
  }

  bool get hasPlanEvidence => plan != null || taskGraph != null;
  bool get hasVerificationEvidence => verification != null;
  bool get hasResultEvidence => result != null;
  bool get hasLifecycleEvidence => lifecycle != null;
  bool get hasRevisionEvidence => revision != null || version != null;
  bool get hasProviderEvidence => providerHistory.isNotEmpty;
  bool get hasActivityEvidence =>
      activity.isNotEmpty || decisions.isNotEmpty || filesChanged.isNotEmpty;
}
