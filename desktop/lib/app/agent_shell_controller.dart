import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import '../services/task_service.dart';
import '../services/workspace_service.dart';

/// Presentation controller for the application shell.
/// Backend authority and filesystem mutation remain behind service/API boundaries.
class AgentShellController extends ChangeNotifier {
  AgentShellController({
    List<Map<String, dynamic>> initialWorkspaceEntries = const [],
    http.Client? httpClient,
  }) : workspaceEntries =
            List<Map<String, dynamic>>.from(initialWorkspaceEntries),
       _httpClient = httpClient;

  bool connected = false;
  bool sidebarCollapsed = false;
  String workspace = 'No workspace selected';
  String? selectedTask;
  List<Map<String, dynamic>> workspaceEntries;
  List<Map<String, dynamic>> tasks = [];
  String? openedFilePath;
  String? openedFileContent;
  Map<String, dynamic>? selectedExecution;
  String? activeRequestId;
  bool taskRunning = false;

  int _selectionGeneration = 0;
  int _tasksGeneration = 0;
  int _fileOpenGeneration = 0;
  http.Client? _httpClient;

  Future<void> initialize() async {
    await Future.wait<void>([checkBackend(), loadTasks()]);
  }

  Future<void> loadTasks() async {
    final generation = ++_tasksGeneration;
    final loadedTasks = await TaskService.getTasks(limit: 10);
    if (generation != _tasksGeneration) return;
    tasks = loadedTasks.tasks;
    notifyListeners();
  }

  Future<void> checkBackend() async {
    try {
      final client = _httpClient ?? http.Client();
      final response = await client
          .get(Uri.parse('http://127.0.0.1:8765/health'))
          .timeout(const Duration(seconds: 2));
      if (_httpClient == null) client.close();
      connected = response.statusCode == 200;
    } catch (_) {
      connected = false;
    }
    notifyListeners();
  }

  Future<String?> openRecentTask(String requestId) async {
    if (requestId.isEmpty) return null;
    final generation = ++_selectionGeneration;
    final detail = await TaskService.getTaskStatus(requestId);
    if (generation != _selectionGeneration) return null;
    if (detail == null) return 'Failed to load task details';
    if (detail['id'] is! String || detail['id'] != requestId) {
      return 'Failed to load task details';
    }
    selectedTask = detail['task']?.toString() ?? 'Untitled task';
    selectedExecution = detail;
    notifyListeners();
    return null;
  }

  Future<String?> submitTask(String text) async {
    final normalized = text.trim();
    if (normalized.isEmpty || taskRunning) return null;

    final queued = await TaskService.queueTask(normalized);
    if (queued == null) return 'Connection error';
    if (queued['success'] != true) {
      final message = queued['message']?.toString();
      return message == null || message.isEmpty ? 'Task was rejected' : message;
    }

    final requestId = queued['id']?.toString();
    if (requestId == null || requestId.isEmpty) return 'Invalid task request';

    activeRequestId = requestId;
    taskRunning = true;
    notifyListeners();

    final result =
        await TaskService.waitForCompletion(requestId, initial: queued);

    activeRequestId = null;
    taskRunning = false;
    await loadTasks();

    if (result['data'] != null) {
      _selectionGeneration++;
      selectedExecution = result['data'];
    }
    notifyListeners();

    final status = result['status'] ?? 'unknown';
    return status == 'completed' ? 'Task completed' : 'Task finished';
  }

  Future<String> cancelActiveTask() async {
    final requestId = activeRequestId;
    if (requestId == null || !taskRunning) return 'No active task';
    final success = await TaskService.cancelTask(requestId);
    if (!success) return 'Failed to cancel task';
    taskRunning = false;
    activeRequestId = null;
    notifyListeners();
    return 'Task cancellation requested';
  }

  Future<String> openWorkspace() async {
    final path = await WorkspaceService.pickFolder();
    if (path == null) return 'Workspace selection cancelled';
    final success = await WorkspaceService.sendWorkspace(path);
    if (!success) return 'Failed to connect workspace';
    workspaceEntries = await WorkspaceService.scanWorkspace();
    workspace = path;
    notifyListeners();
    return 'Workspace connected successfully';
  }

  Future<void> openWorkspaceFile(String path) async {
    final generation = ++_fileOpenGeneration;
    final content = await WorkspaceService.readFile(path);
    if (generation != _fileOpenGeneration || content == null) return;
    openedFilePath = path;
    openedFileContent = content;
    notifyListeners();
  }

  void setOpenedFile(String path, String content) {
    openedFilePath = path;
    openedFileContent = content;
    notifyListeners();
  }

  void clearSelection() {
    _selectionGeneration++;
    selectedTask = null;
    selectedExecution = null;
    notifyListeners();
  }

  void toggleSidebar() {
    sidebarCollapsed = !sidebarCollapsed;
    notifyListeners();
  }

  @override
  void dispose() {
    _httpClient?.close();
    super.dispose();
  }
}
