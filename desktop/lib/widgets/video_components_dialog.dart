import 'dart:async';

import 'package:flutter/material.dart';

import '../services/native_inference_service.dart';

/// Reviews, downloads and tracks the files a video model needs besides its
/// weights. Pops `true` once nothing is missing.
class VideoComponentsDialog extends StatefulWidget {
  const VideoComponentsDialog({super.key});

  @override
  State<VideoComponentsDialog> createState() => _VideoComponentsDialogState();
}

class _VideoComponentsDialogState extends State<VideoComponentsDialog> {
  List<Map<String, dynamic>> plan = const [];
  List<Map<String, dynamic>> downloads = const [];
  Timer? timer;
  bool busy = true;
  String? error;

  bool get active => downloads.any(
        (item) => const ['queued', 'running', 'cancelling']
            .contains(item['status']),
      );

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    timer?.cancel();
    super.dispose();
  }

  List<Map<String, dynamic>> _maps(Object? value) => (value as List? ?? const [])
      .whereType<Map>()
      .map((item) => Map<String, dynamic>.from(item))
      .toList(growable: false);

  String _message(Object failure) =>
      failure is StateError ? failure.message : failure.toString();

  String _size(Object? bytes) => bytes is int
      ? '${(bytes / (1024 * 1024 * 1024)).toStringAsFixed(2)} GB'
      : '';

  Future<void> _load() async {
    try {
      final state = await NativeInferenceService.videoComponents('GET');
      if (!mounted) return;
      downloads = _maps(state['downloads']);
      if (active) {
        // A download started earlier is still running: just follow it.
        _poll();
      } else {
        final review =
            await NativeInferenceService.videoComponents('GET', suffix: '/plan');
        if (!mounted) return;
        plan = _maps(review['files']);
      }
      setState(() => busy = false);
    } catch (failure) {
      if (!mounted) return;
      setState(() {
        busy = false;
        error = _message(failure);
      });
    }
  }

  Future<void> _start() async {
    setState(() {
      busy = true;
      error = null;
    });
    try {
      final state = await NativeInferenceService.videoComponents(
        'POST',
        suffix: '/download',
        body: {'consent': true},
      );
      if (!mounted) return;
      setState(() {
        busy = false;
        downloads = _maps(state['downloads']);
      });
      _poll();
    } catch (failure) {
      if (!mounted) return;
      setState(() {
        busy = false;
        error = _message(failure);
      });
    }
  }

  void _poll() {
    timer?.cancel();
    timer = Timer.periodic(const Duration(seconds: 2), (_) async {
      try {
        final state = await NativeInferenceService.videoComponents('GET');
        if (!mounted) return;
        if ((state['missing'] as List? ?? const []).isEmpty) {
          timer?.cancel();
          Navigator.pop(context, true);
          return;
        }
        setState(() => downloads = _maps(state['downloads']));
        if (!active) {
          timer?.cancel();
          final failed = downloads
              .map((item) => item['error_code'])
              .whereType<String>()
              .join(', ');
          setState(() => error = 'Download did not finish. $failed');
        }
      } catch (failure) {
        if (mounted) setState(() => error = _message(failure));
      }
    });
  }

  Future<void> _cancel() async {
    timer?.cancel();
    try {
      await NativeInferenceService.videoComponents(
        'DELETE',
        suffix: '/download',
      );
    } catch (_) {
      // Closing the dialog is still safe if cancellation cannot be confirmed.
    }
    if (mounted) Navigator.pop(context, false);
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: const Text('Required video model files'),
      content: SizedBox(
        width: 440,
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (busy) const LinearProgressIndicator(),
            if (downloads.isEmpty)
              for (final file in plan)
                ListTile(
                  title: Text(file['filename'].toString()),
                  subtitle: Text(
                    '${file['repo_id']} · ${_size(file['size_bytes'])}',
                  ),
                ),
            for (final item in downloads) ...[
              Text(
                '${item['artifact_filename']} · ${item['status']} '
                '${item['progress_percent'] ?? 0}%',
              ),
              const SizedBox(height: 4),
              LinearProgressIndicator(
                value: ((item['progress_percent'] as num?) ?? 0) / 100,
              ),
              const SizedBox(height: 12),
            ],
            if (error != null)
              SelectableText(
                error!,
                style: const TextStyle(color: Colors.redAccent),
              ),
          ],
        ),
      ),
      actions: [
        if (active)
          TextButton(onPressed: _cancel, child: const Text('Cancel download')),
        TextButton(
          onPressed: () => Navigator.pop(context, false),
          child: const Text('Close'),
        ),
        if (!active)
          FilledButton(
            onPressed: busy ? null : _start,
            child: const Text('Download'),
          ),
      ],
    );
  }
}
