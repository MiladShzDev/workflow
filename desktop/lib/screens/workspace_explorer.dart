import 'dart:async';

import 'package:flutter/material.dart';

import '../services/workspace_service.dart';
import '../design_system/myagent_tokens.dart';

class WorkspaceExplorer extends StatefulWidget {
  final String? filePath;
  final String? content;
  final Function(String path, String content)? onFileOpen;
  final int refreshToken;
  final String? requestId;

  const WorkspaceExplorer({
    super.key,
    this.filePath,
    this.content,
    this.onFileOpen,
    this.refreshToken = 0,
    this.requestId,
  });

  @override
  State<WorkspaceExplorer> createState() => _WorkspaceExplorerState();
}

class _WorkspaceExplorerState extends State<WorkspaceExplorer> {
  List<Map<String, dynamic>> files = [];
  int _loadGeneration = 0;
  int _openGeneration = 0;
  String _currentDirectory = '.';
  String? _selectedPath;
  String? _selectedType;
  late final TextEditingController _editorController = TextEditingController();
  bool _editing = false;
  bool _busy = false;
  Timer? _visibilityPollTimer;
  bool _checkingVisibility = false;
  static const Duration _initialVisibilityPollDelay = Duration(milliseconds: 750);
  static const Duration _maxVisibilityPollDelay = Duration(seconds: 5);
  Duration _visibilityPollDelay = _initialVisibilityPollDelay;
  final ScrollController _workspaceListController = ScrollController();
  final Map<String, GlobalKey> _visibilityEntryKeys = <String, GlobalKey>{};

  @override
  void initState() {
    super.initState();
    _selectedPath = widget.filePath;
    _editorController.text = widget.content ?? '';
    _selectedType = widget.filePath == null ? null : 'file';
    loadFiles();
    _syncVisibilityPolling();
  }

  @override
  void didUpdateWidget(covariant WorkspaceExplorer oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.requestId != oldWidget.requestId) {
      _visibilityEntryKeys.clear();
      _syncVisibilityPolling();
    }
    if (widget.refreshToken != oldWidget.refreshToken) {
      loadFiles();
    }
    if (widget.filePath != oldWidget.filePath || widget.content != oldWidget.content) {
      _selectedPath = widget.filePath;
      _selectedType = widget.filePath == null ? null : 'file';
      _editorController.text = widget.content ?? '';
      _editing = false;
    }
  }

  @override
  void dispose() {
    _visibilityPollTimer?.cancel();
    _workspaceListController.dispose();
    _editorController.dispose();
    super.dispose();
  }

  Future<void> loadFiles({
    String? path,
    bool Function()? shouldApply,
  }) async {
    final target = path ?? _currentDirectory;
    final generation = ++_loadGeneration;
    final result = await WorkspaceService.scanWorkspace(path: target);
    if (!mounted ||
        generation != _loadGeneration ||
        (shouldApply != null && !shouldApply())) {
      return;
    }
    debugPrint(
      'WORKSPACE EXPLORER load generation=$generation refresh_token=${widget.refreshToken} entries=${result.length}',
    );
    setState(() {
      _currentDirectory = target;
      files = result;
    });
  }

  void _syncVisibilityPolling() {
    _visibilityPollTimer?.cancel();
    _visibilityPollTimer = null;
    _visibilityPollDelay = _initialVisibilityPollDelay;
    if (widget.requestId == null || widget.requestId!.trim().isEmpty) return;
    // Start immediately, then schedule the next check only after the current
    // asynchronous check has settled. This prevents overlapping poll timers.
    unawaited(_checkWorkspaceVisibilityChallenge());
  }

  void _scheduleVisibilityPoll(Duration delay) {
    _visibilityPollTimer?.cancel();
    _visibilityPollTimer = null;
    final requestId = widget.requestId;
    if (requestId == null ||
        requestId.trim().isEmpty ||
        !_isVisibilityRequestActive(requestId)) {
      return;
    }
    _visibilityPollTimer = Timer(delay, () {
      _visibilityPollTimer = null;
      unawaited(_checkWorkspaceVisibilityChallenge());
    });
  }

  bool _isVisibilityRequestActive(String requestId) =>
      mounted && widget.requestId == requestId;

  Future<void> _checkWorkspaceVisibilityChallenge() async {
    final requestId = widget.requestId;
    if (requestId == null ||
        requestId.trim().isEmpty ||
        !_isVisibilityRequestActive(requestId) ||
        _checkingVisibility) {
      return;
    }
    _checkingVisibility = true;
    String? token;
    var hasPendingChallenge = false;
    try {
      final challenge = await WorkspaceService.getVisibilityChallenge(requestId);
      if (!_isVisibilityRequestActive(requestId) || challenge == null) return;
      hasPendingChallenge = true;
      if (challenge['request_id'] != requestId) return;
      token = challenge['token'];
      final rawPaths = challenge['paths'];
      if (token is! String || token.isEmpty || rawPaths is! List) return;
      final reported = challenge['reported_paths'];
      final alreadyReported = <String>{
        if (reported is List)
          for (final item in reported)
            if (item is String) item,
      };

      final expectedPaths = <String>[];
      for (final rawPath in rawPaths) {
        if (rawPath is! String || rawPath.trim().isEmpty) return;
        final path = rawPath.replaceAll(String.fromCharCode(92), '/');
        if (path.startsWith('/') || path.split('/').any((part) => part == '..' || part.isEmpty || part == '.')) {
          return;
        }
        if (!alreadyReported.contains(path)) expectedPaths.add(path);
      }
      if (expectedPaths.isEmpty) return;

      final pathsByDirectory = <String, List<String>>{};
      for (final path in expectedPaths) {
        final separator = path.lastIndexOf('/');
        final parent = separator < 0 ? '.' : path.substring(0, separator);
        pathsByDirectory.putIfAbsent(parent, () => <String>[]).add(path);
      }

      final renderedPaths = <String>[];
      for (final entry in pathsByDirectory.entries) {
        for (final path in entry.value) {
          _visibilityEntryKeys.putIfAbsent(path, () => GlobalKey());
        }
        await loadFiles(
          path: entry.key,
          shouldApply: () => _isVisibilityRequestActive(requestId),
        );
        if (!_isVisibilityRequestActive(requestId)) return;
        // Wait for Flutter to commit the listing before scrolling to each
        // expected row and checking that its RenderBox intersects the viewport.
        await WidgetsBinding.instance.endOfFrame;
        if (!_isVisibilityRequestActive(requestId) ||
            !_workspaceListController.hasClients) {
          return;
        }
        for (final path in entry.value) {
          final index = files.indexWhere((item) => item['path'] == path);
          if (index < 0) continue;
          final position = _workspaceListController.position;
          final targetOffset = (index * 48.0)
              .clamp(0.0, position.maxScrollExtent)
              .toDouble();
          _workspaceListController.jumpTo(targetOffset);
          await WidgetsBinding.instance.endOfFrame;
          if (!mounted || !_isVisibilityRequestActive(requestId)) return;
          final entryContext = _visibilityEntryKeys[path]?.currentContext;
          final entryObject = entryContext?.findRenderObject();
          // State.mounted is the lifecycle guard for the ScrollPosition's
          // context; ScrollContext itself does not expose a mounted getter.
          if (!mounted || !_isVisibilityRequestActive(requestId)) return;
          final storageContext = position.context.storageContext;
          if (!storageContext.mounted) return;
          final viewportObject = storageContext.findRenderObject();
          if (entryObject is! RenderBox ||
              viewportObject is! RenderBox ||
              !entryObject.attached ||
              !viewportObject.attached ||
              !entryObject.hasSize ||
              !viewportObject.hasSize) {
            continue;
          }
          final entryRect = entryObject.localToGlobal(Offset.zero) & entryObject.size;
          final viewportRect = viewportObject.localToGlobal(Offset.zero) & viewportObject.size;
          if (!entryRect.overlaps(viewportRect)) continue;
          if (!_isVisibilityRequestActive(requestId)) return;
          renderedPaths.add(path);
        }
      }
      if (renderedPaths.isNotEmpty &&
          _isVisibilityRequestActive(requestId)) {
        await WorkspaceService.reportVisibilityEvidence(
          requestId: requestId,
          token: token,
          renderedPaths: renderedPaths,
        );
      }
    } catch (error) {
      debugPrint('WORKSPACE VISIBILITY evidence attempt failed reason=${error.runtimeType}');
    } finally {
      _checkingVisibility = false;
      if (_isVisibilityRequestActive(requestId)) {
        if (hasPendingChallenge) {
          _visibilityPollDelay = _initialVisibilityPollDelay;
        } else {
          final doubled = _visibilityPollDelay.inMilliseconds * 2;
          _visibilityPollDelay = Duration(
            milliseconds: doubled
                .clamp(
                  _initialVisibilityPollDelay.inMilliseconds,
                  _maxVisibilityPollDelay.inMilliseconds,
                )
                .toInt(),
          );
        }
        _scheduleVisibilityPoll(_visibilityPollDelay);
      }
    }
  }

  Future<void> _openDirectory(String path) async {
    setState(() {
      _selectedPath = path;
      _selectedType = 'directory';
      _editorController.clear();
      _editing = false;
    });
    await loadFiles(path: path);
  }

  Future<void> _navigateUp() async {
    if (_currentDirectory == '.') return;
    final parts = _currentDirectory.split('/');
    final parent = parts.length <= 1 ? '.' : parts.sublist(0, parts.length - 1).join('/');
    await loadFiles(path: parent);
  }

  Future<void> _openFile(String path) async {
    final generation = ++_openGeneration;
    final content = await WorkspaceService.readFile(path);
    if (!mounted || generation != _openGeneration || content == null) return;
    setState(() {
      _selectedPath = path;
      _selectedType = 'file';
      _editorController.text = content;
      _editing = false;
    });
    widget.onFileOpen?.call(path, content);
  }

  Future<String?> _nameDialog({required String title, String initial = ''}) async {
    final controller = TextEditingController(text: initial);
    final result = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(title),
        content: TextField(
          controller: controller,
          autofocus: true,
          decoration: const InputDecoration(labelText: 'Workspace-relative name'),
          onSubmitted: (_) => Navigator.pop(context, controller.text.trim()),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, controller.text.trim()), child: const Text('Continue')),
        ],
      ),
    );
    controller.dispose();
    if (result == null || result.trim().isEmpty) return null;
    return result.trim();
  }

  Future<void> _createFile() async {
    final path = await _nameDialog(title: 'New file');
    if (!mounted || path == null) return;
    setState(() => _busy = true);
    final success = await WorkspaceService.createFile(path, '');
    if (!mounted) return;
    setState(() => _busy = false);
    if (!success) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Failed to create file; it may already exist')));
      return;
    }
    await loadFiles();
    await _openFile(path);
  }

  Future<void> _createDirectory() async {
    final path = await _nameDialog(title: 'New folder');
    if (!mounted || path == null) return;
    setState(() => _busy = true);
    final success = await WorkspaceService.createDirectory(path);
    if (!mounted) return;
    setState(() => _busy = false);
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(success ? 'Folder created' : 'Failed to create folder')));
    if (success) await loadFiles();
  }

  Future<void> _renameSelected() async {
    final path = _selectedPath;
    if (path == null) return;
    final next = await _nameDialog(title: 'Rename / move', initial: path);
    if (!mounted || next == null || next == path) return;
    setState(() => _busy = true);
    final success = await WorkspaceService.moveEntry(path, next);
    if (!mounted) return;
    setState(() => _busy = false);
    if (!success) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Failed to rename / move entry')));
      return;
    }
    await loadFiles();
    if (_selectedType == 'file') await _openFile(next);
    if (mounted) setState(() => _selectedPath = next);
  }

  Future<void> _deleteSelected() async {
    final path = _selectedPath;
    if (path == null) return;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete workspace entry?'),
        content: Text('Delete "$path"? This cannot be undone.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Delete')),
        ],
      ),
    );
    if (!mounted || confirmed != true) return;
    setState(() => _busy = true);
    final success = await WorkspaceService.deleteEntry(path);
    if (!mounted) return;
    setState(() => _busy = false);
    if (!success) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Delete failed; folders must be empty')));
      return;
    }
    setState(() {
      _selectedPath = null;
      _selectedType = null;
      _editorController.clear();
      _editing = false;
    });
    await loadFiles();
  }

  Future<void> _saveFile() async {
    final path = _selectedPath;
    if (path == null || _selectedType != 'file') return;
    setState(() => _busy = true);
    final success = await WorkspaceService.writeFile(path, _editorController.text);
    if (!mounted) return;
    setState(() => _busy = false);
    if (!success) {
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Failed to save file')));
      return;
    }
    setState(() => _editing = false);
    widget.onFileOpen?.call(path, _editorController.text);
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('File saved')));
  }

  @override
  Widget build(BuildContext context) {
    final selected = _selectedPath;
    final isFile = _selectedType == 'file' && selected != null;
    return Container(
      color: MyAgentTokens.sidebar,
      child: Row(children: [
        Expanded(
          child: Column(children: [
            Container(
              height: 52,
              padding: const EdgeInsets.symmetric(horizontal: 8),
              child: LayoutBuilder(
                builder: (context, constraints) {
                  final narrow = constraints.maxWidth < 240;
                  const actionWidth = 28.0;

                  if (narrow) {
                    return Row(children: [
                      if (_currentDirectory != '.')
                        SizedBox(
                          width: 28,
                          child: IconButton(
                            tooltip: 'Back',
                            padding: EdgeInsets.zero,
                            constraints: const BoxConstraints.tightFor(width: 28, height: 28),
                            onPressed: _busy ? null : _navigateUp,
                            icon: const Icon(Icons.arrow_back, size: 18),
                          ),
                        ),
                      Expanded(
                        child: Text(
                          _currentDirectory == '.' ? 'FILES' : _currentDirectory,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(color: Colors.white54, fontSize: 12, fontWeight: FontWeight.bold),
                        ),
                      ),
                      SizedBox(
                        width: actionWidth,
                        child: PopupMenuButton<String>(
                          tooltip: 'File actions',
                          padding: EdgeInsets.zero,
                          constraints: const BoxConstraints(minWidth: 0, minHeight: 0),
                          enabled: !_busy,
                          onSelected: (value) {
                            if (value == 'new_file') _createFile();
                            if (value == 'new_folder') _createDirectory();
                            if (value == 'refresh') loadFiles();
                          },
                          itemBuilder: (_) => const [
                            PopupMenuItem(value: 'new_file', child: Text('New file')),
                            PopupMenuItem(value: 'new_folder', child: Text('New folder')),
                            PopupMenuItem(value: 'refresh', child: Text('Refresh')),
                          ],
                        ),
                      ),
                    ]);
                  }

                  return Row(children: [
                    if (_currentDirectory != '.')
                      IconButton(tooltip: 'Back', onPressed: _busy ? null : _navigateUp, icon: const Icon(Icons.arrow_back, size: 18)),
                    Expanded(
                      child: Text(
                        _currentDirectory == '.' ? 'FILES' : _currentDirectory,
                        overflow: TextOverflow.ellipsis,
                        style: const TextStyle(color: Colors.white54, fontSize: 12, fontWeight: FontWeight.bold),
                      ),
                    ),
                    IconButton(tooltip: 'New file', onPressed: _busy ? null : _createFile, icon: const Icon(Icons.note_add_outlined, size: 18)),
                    IconButton(tooltip: 'New folder', onPressed: _busy ? null : _createDirectory, icon: const Icon(Icons.create_new_folder_outlined, size: 18)),
                    IconButton(tooltip: 'Refresh', onPressed: _busy ? null : loadFiles, icon: const Icon(Icons.refresh, size: 18)),
                  ]);
                },
              ),
            ),
            Expanded(
              child: ListView.builder(
                controller: _workspaceListController,
                itemExtent: 48,
                itemCount: files.length,
                itemBuilder: (context, index) {
                  final file = files[index];
                  final path = file['path'] as String? ?? '';
                  final type = file['type'] as String? ?? 'file';
                  final active = path == selected;
                  return Material(
                    color: Colors.transparent,
                    child: ListTile(
                      key: _visibilityEntryKeys[path],
                      dense: true,
                      selected: active,
                      leading: Icon(type == 'directory' ? Icons.folder_outlined : Icons.description_outlined, size: 18),
                      title: Text(path, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 13)),
                      trailing: active
                          ? PopupMenuButton<String>(
                              tooltip: 'Manage',
                              onSelected: (value) { if (value == 'rename') _renameSelected(); if (value == 'delete') _deleteSelected(); },
                              itemBuilder: (_) => const [
                                PopupMenuItem(value: 'rename', child: Text('Rename / Move')),
                                PopupMenuItem(value: 'delete', child: Text('Delete')),
                              ],
                            )
                          : null,
                      onTap: () async {
                        if (type == 'directory') {
                          await _openDirectory(path);
                          return;
                        }
                        setState(() { _selectedPath = path; _selectedType = type; });
                        await _openFile(path);
                      },
                    ),
                  );
                },
              ),
            ),
          ]),
        ),
        const VerticalDivider(width: 1, color: MyAgentTokens.border),
        Expanded(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: selected == null
                ? const Center(child: Text('Select a file', style: TextStyle(color: Colors.white38)))
                : Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Row(children: [
                      Expanded(child: Text(selected, style: const TextStyle(color: Colors.white54, fontSize: 13), overflow: TextOverflow.ellipsis)),
                      if (isFile && !_editing) TextButton.icon(onPressed: _busy ? null : () => setState(() => _editing = true), icon: const Icon(Icons.edit_outlined, size: 16), label: const Text('Edit')),
                      if (isFile && _editing) FilledButton.icon(onPressed: _busy ? null : _saveFile, icon: const Icon(Icons.save_outlined, size: 16), label: const Text('Save')),
                    ]),
                    const SizedBox(height: 15),
                    Expanded(
                      child: Container(
                        width: double.infinity,
                        padding: const EdgeInsets.all(16),
                        decoration: BoxDecoration(color: MyAgentTokens.surface, borderRadius: BorderRadius.circular(12)),
                        child: isFile
                            ? TextField(
                                controller: _editorController,
                                enabled: _editing && !_busy,
                                expands: true,
                                maxLines: null,
                                minLines: null,
                                style: const TextStyle(fontFamily: 'monospace', fontSize: 13),
                                decoration: const InputDecoration(border: InputBorder.none, isCollapsed: true),
                              )
                            : const Center(child: Text('Folder selected', style: TextStyle(color: Colors.white38))),
                      ),
                    ),
                  ]),
          ),
        ),
      ]),
    );
  }
}
