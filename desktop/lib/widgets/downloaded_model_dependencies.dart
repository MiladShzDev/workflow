import 'dart:async';

import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';
import '../services/native_inference_service.dart';

class DownloadedModelDependencies extends StatefulWidget {
  const DownloadedModelDependencies({
    super.key,
    required this.repoId,
    required this.revision,
    this.architecture,
  });

  final String repoId;
  final String revision;
  final String? architecture;

  @override
  State<DownloadedModelDependencies> createState() =>
      _DownloadedModelDependenciesState();
}

class _DownloadedModelDependenciesState extends State<DownloadedModelDependencies> {
  Map<String, dynamic>? _plan;
  List<Map<String, dynamic>> _tasks = const [];
  bool _loading = true;
  bool _starting = false;
  bool _cancelling = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadPlan();
  }

  Future<void> _loadPlan() async {
    try {
      final result = await NativeInferenceService.modelDependencyPlan(
        repoId: widget.repoId,
        revision: widget.revision,
        architecture: widget.architecture,
      );
      if (!mounted) return;
      setState(() {
        _plan = result;
        _error = null;
        _loading = false;
      });
    } catch (error) {
      if (mounted) setState(() {
        _error = error.toString();
        _loading = false;
      });
    }
  }

  String _humanBytes(dynamic value) {
    if (value is! num || value < 0) return 'Unknown';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    var amount = value.toDouble();
    var index = 0;
    while (amount >= 1024 && index < units.length - 1) {
      amount /= 1024;
      index++;
    }
    return '${amount.toStringAsFixed(index == 0 ? 0 : 1)} ${units[index]}';
  }

  Future<void> _start() async {
    final files = (_plan?['files'] as List? ?? const [])
        .whereType<Map>()
        .map((item) => Map<String, dynamic>.from(item))
        .toList(growable: false);
    if (files.isEmpty || _starting) return;
    final accepted = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Download model dependencies?'),
        content: SizedBox(
          width: 520,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Total dependency size: ${_humanBytes(_plan?['dependency_size_bytes'])}'),
              const SizedBox(height: 10),
              ...files.map((file) => Padding(
                padding: const EdgeInsets.only(bottom: 6),
                child: Text(
                  '${file['role']} · ${file['repo_id']}\n${file['source_path']} · ${_humanBytes(file['size_bytes'])}',
                  style: const TextStyle(fontSize: 12),
                ),
              )),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            child: const Text('Download'),
          ),
        ],
      ),
    );
    if (accepted != true || !mounted) return;
    setState(() {
      _starting = true;
      _error = null;
      _tasks = const [];
    });
    try {
      final tasks = await NativeInferenceService.startModelDependencyDownload(
        repoId: widget.repoId,
        revision: widget.revision,
        architecture: widget.architecture,
      );
      if (!mounted) return;
      setState(() => _tasks = tasks);
      await _poll();
    } catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _starting = false);
    }
  }

  Future<void> _poll() async {
    final ids = _tasks.map((task) => task['task_id']).whereType<String>().toSet();
    while (mounted && ids.isNotEmpty) {
      final all = await NativeInferenceService.listModelDependencyDownloads();
      final current = all.where((task) => ids.contains(task['task_id'])).toList();
      if (!mounted) return;
      setState(() => _tasks = current);
      if (current.length == ids.length &&
          current.every((task) => const {'completed', 'failed', 'cancelled'}.contains(task['status']))) {
        break;
      }
      await Future<void>.delayed(const Duration(milliseconds: 750));
    }
    if (mounted) await _loadPlan();
  }

  Future<void> _cancel() async {
    if (_cancelling) return;
    setState(() => _cancelling = true);
    try {
      for (final task in _tasks) {
        if (const {'queued', 'running', 'cancelling'}.contains(task['status']) &&
            task['task_id'] is String) {
          await NativeInferenceService.cancelModelDependencyDownload(task['task_id'] as String);
        }
      }
    } catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _cancelling = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final files = _plan?['files'] as List? ?? const [];
    final size = _plan?['dependency_size_bytes'];
    final active = _tasks.any((task) =>
        const {'queued', 'running', 'cancelling'}.contains(task['status']));
    if (!_loading && !_starting && !active && files.isEmpty && _error == null) {
      return const SizedBox.shrink();
    }
    final total = _tasks.fold<int>(0, (sum, task) =>
        sum + ((task['total_bytes'] is num) ? (task['total_bytes'] as num).toInt() : 0));
    final received = _tasks.fold<int>(0, (sum, task) =>
        sum + ((task['bytes_received'] is num) ? (task['bytes_received'] as num).toInt() : 0));
    final progress = total > 0 ? (received / total).clamp(0.0, 1.0) : null;
    return Padding(
      padding: const EdgeInsets.only(top: 5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (_loading)
            const LinearProgressIndicator(minHeight: 2)
          else if (size is num && size > 0)
            Text(
              'Dependency Size: ${_humanBytes(size)}',
              style: const TextStyle(fontSize: 11, color: MyAgentTokens.textSecondary),
            ),
          if (_error != null)
            Text(
              'Dependencies unavailable: $_error',
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(fontSize: 10, color: MyAgentTokens.danger),
            ),
          if (active) ...[
            const SizedBox(height: 5),
            LinearProgressIndicator(value: progress, minHeight: 4),
            Text(
              progress == null
                  ? 'Downloading dependencies…'
                  : 'Downloading dependencies · ${(progress * 100).toStringAsFixed(0)}% · ${_humanBytes(received)} / ${_humanBytes(total)}',
              style: const TextStyle(fontSize: 10, color: MyAgentTokens.textSecondary),
            ),
            TextButton(
              onPressed: _cancelling ? null : _cancel,
              child: Text(_cancelling ? 'Cancelling…' : 'Cancel download'),
            ),
          ] else if (files.isNotEmpty)
            Align(
              alignment: Alignment.centerLeft,
              child: OutlinedButton.icon(
                key: ValueKey('get-dependencies-${widget.repoId}-${widget.revision}'),
                onPressed: _starting ? null : _start,
                icon: _starting
                    ? const SizedBox(width: 12, height: 12, child: CircularProgressIndicator(strokeWidth: 1.5))
                    : const Icon(Icons.download_rounded, size: 14),
                label: Text(_starting ? 'Starting…' : 'Get Dependencies'),
                style: OutlinedButton.styleFrom(
                  visualDensity: VisualDensity.compact,
                  padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
              ),
            ),
          if (_tasks.any((task) => task['status'] == 'failed'))
            const Text(
              'One or more dependency files failed verification. Retry after checking the connection.',
              style: TextStyle(fontSize: 10, color: MyAgentTokens.danger),
            ),
        ],
      ),
    );
  }
}
