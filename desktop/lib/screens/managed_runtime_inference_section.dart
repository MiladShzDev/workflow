import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';

class ManagedRuntimeInferenceSection extends StatefulWidget {
  const ManagedRuntimeInferenceSection({
    super.key,
    required this.modelId,
    required this.task,
    required this.runtimeId,
    required this.runtimeVersion,
    required this.busy,
    required this.onGenerate,
    this.error,
    this.response,
  });

  final String modelId;
  final String task;
  final String runtimeId;
  final String runtimeVersion;
  final bool busy;
  final String? error;
  final String? response;
  final ValueChanged<String> onGenerate;

  @override
  State<ManagedRuntimeInferenceSection> createState() =>
      _ManagedRuntimeInferenceSectionState();
}

class _ManagedRuntimeInferenceSectionState
    extends State<ManagedRuntimeInferenceSection> {
  final TextEditingController _promptController = TextEditingController();

  @override
  void dispose() {
    _promptController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      key: const ValueKey('managed-runtime-inference-panel'),
      color: MyAgentTokens.surface,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Run model on managed Runtime',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 5),
            Text(
              '${widget.modelId} · ${widget.task} · ${widget.runtimeId} ${widget.runtimeVersion}',
              style: const TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 12,
              ),
            ),
            const SizedBox(height: 10),
            TextField(
              key: const ValueKey('managed-runtime-inference-prompt'),
              controller: _promptController,
              onChanged: (_) => setState(() {}),
              minLines: 2,
              maxLines: 5,
              maxLength: 100000,
              enabled: !widget.busy,
              decoration: const InputDecoration(
                labelText: 'Prompt',
                hintText: 'Enter a prompt for the active managed model',
                border: OutlineInputBorder(),
              ),
            ),
            const SizedBox(height: 8),
            Align(
              alignment: Alignment.centerRight,
              child: FilledButton.icon(
                key: const ValueKey('managed-runtime-inference-generate'),
                onPressed: widget.busy || _promptController.text.trim().isEmpty
                    ? null
                    : () => widget.onGenerate(_promptController.text.trim()),
                icon: widget.busy
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.play_arrow_rounded),
                label: Text(widget.busy ? 'Generating…' : 'Generate'),
              ),
            ),
            if (widget.error != null) ...[
              const SizedBox(height: 8),
              Text(
                widget.error!,
                key: const ValueKey('managed-runtime-inference-error'),
                style: const TextStyle(
                  color: MyAgentTokens.danger,
                  fontSize: 12,
                ),
              ),
            ],
            if (widget.response != null) ...[
              const SizedBox(height: 12),
              const Text(
                'Model response',
                style: TextStyle(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 5),
              SelectableText(
                widget.response!,
                key: const ValueKey('managed-runtime-inference-response'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
