import 'package:flutter/material.dart';

import '../design_system/myagent_components.dart';
import '../design_system/myagent_tokens.dart';
import '../services/comfyui_workflow_service.dart';

class ComfyUIWorkflowsScreen extends StatefulWidget {
  const ComfyUIWorkflowsScreen({
    super.key,
    this.loadStatus = ComfyUIWorkflowService.getStatus,
  });

  final Future<Map<String, dynamic>> Function() loadStatus;

  @override
  State<ComfyUIWorkflowsScreen> createState() => _ComfyUIWorkflowsScreenState();
}

class _ComfyUIWorkflowsScreenState extends State<ComfyUIWorkflowsScreen> {
  Map<String, dynamic>? _status;
  Object? _error;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _refresh();
  }

  Future<void> _refresh() async {
    if (_loading && _status != null) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final status = await widget.loadStatus();
      if (!mounted) return;
      setState(() {
        _status = status;
        _loading = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error;
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) => MyAgentBackdrop(
    child: Scaffold(
      backgroundColor: Colors.transparent,
      appBar: AppBar(
        title: const Text('ComfyUI Workflows'),
        backgroundColor: Colors.transparent,
        elevation: 0,
        actions: [
          IconButton(
            key: const ValueKey('comfyui-status-refresh'),
            tooltip: 'Refresh status',
            onPressed: _loading ? null : _refresh,
            icon: const Icon(Icons.refresh_rounded),
          ),
        ],
      ),
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 760),
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: _loading && _status == null
                ? const Center(child: CircularProgressIndicator())
                : _content(),
          ),
        ),
      ),
    ),
  );

  Widget _content() {
    final status = _status;
    if (status == null) {
      return _Panel(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'ComfyUI status unavailable',
              style: TextStyle(fontSize: 19, fontWeight: FontWeight.w800),
            ),
            const SizedBox(height: 10),
            Text(
              _error?.toString() ?? 'The Backend did not return a status.',
              style: const TextStyle(color: MyAgentTokens.textSecondary),
            ),
            const SizedBox(height: 18),
            FilledButton.icon(
              onPressed: _loading ? null : _refresh,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Retry'),
            ),
          ],
        ),
      );
    }

    final available = status['available'] == true;
    final tasks = (status['supported_tasks'] as List).cast<String>();
    final disclosure = status['custom_nodes_disclosure'] as String?;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _Panel(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  Icon(
                    available ? Icons.check_circle_outline : Icons.pause_circle_outline,
                    color: available ? MyAgentTokens.success : MyAgentTokens.warning,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      available ? 'ComfyUI Product is available' : 'ComfyUI Product is not configured',
                      style: const TextStyle(fontSize: 19, fontWeight: FontWeight.w800),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              _StatusRow(label: 'Execution mode', value: status['execution_mode'].toString()),
              _StatusRow(label: 'Process lifecycle', value: status['process_lifecycle'].toString()),
              _StatusRow(label: 'Supported tasks', value: tasks.join(', ')),
              if (!available) ...[
                const SizedBox(height: 12),
                const Text(
                  'The Backend has no verified user-owned ComfyUI process attached. Configure the Backend process binding and restart it; Desktop cannot attach to an arbitrary PID or endpoint through this status view.',
                  style: TextStyle(color: MyAgentTokens.textSecondary),
                ),
              ],
            ],
          ),
        ),
        if (disclosure != null) ...[
          const SizedBox(height: 16),
          _Panel(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Row(
                  children: [
                    Icon(Icons.warning_amber_rounded, color: MyAgentTokens.warning),
                    SizedBox(width: 9),
                    Expanded(
                      child: Text(
                        'Trusted Local execution disclosure',
                        style: TextStyle(fontSize: 16, fontWeight: FontWeight.w800),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 10),
                Text(disclosure, style: const TextStyle(color: MyAgentTokens.textSecondary)),
              ],
            ),
          ),
        ],
        const SizedBox(height: 16),
        const _Panel(
          child: Text(
            'Model selection, workflow graphs, core/custom nodes and their dependencies remain under your control in ComfyUI. MYAGENT does not impose a model-family or workflow-template catalog on this native workflow path. Workflow execution from Desktop is the next integration increment; this screen currently reports readiness only.',
            style: TextStyle(color: MyAgentTokens.textSecondary),
          ),
        ),
        if (_error != null) ...[
          const SizedBox(height: 12),
          Text('Last refresh failed: $_error', style: const TextStyle(color: MyAgentTokens.warning)),
        ],
      ],
    );
  }
}

class _Panel extends StatelessWidget {
  const _Panel({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(
      color: MyAgentTokens.surface,
      borderRadius: BorderRadius.circular(18),
      border: Border.all(color: MyAgentTokens.glassBorder),
    ),
    child: child,
  );
}

class _StatusRow extends StatelessWidget {
  const _StatusRow({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(
      children: [
        SizedBox(
          width: 150,
          child: Text(label, style: const TextStyle(color: MyAgentTokens.textSecondary)),
        ),
        Expanded(child: Text(value)),
      ],
    ),
  );
}
