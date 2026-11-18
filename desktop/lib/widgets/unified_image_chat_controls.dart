import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';

/// Composer controls for the local-only image capability inside ordinary Chat.
/// The exact image model is selected through Chat's Add Model specialty; only
/// the task may be inferred from whether a source image is attached or reused.
class UnifiedImageChatControls extends StatelessWidget {
  const UnifiedImageChatControls({
    super.key,
    required this.enabled,
    required this.onEnabledChanged,
    required this.taskMode,
    required this.onTaskModeChanged,
    required this.selectedSourceLabel,
    required this.onChooseSource,
    required this.onClearSource,
    required this.progressLabel,
  });

  final bool enabled;
  final ValueChanged<bool> onEnabledChanged;
  final String taskMode;
  final ValueChanged<String> onTaskModeChanged;
  final String? selectedSourceLabel;
  final VoidCallback onChooseSource;
  final VoidCallback onClearSource;
  final String? progressLabel;

  @override
  Widget build(BuildContext context) {
    return Container(
      key: const ValueKey<String>('unified-image-chat-controls'),
      margin: const EdgeInsets.fromLTRB(10, 2, 10, 8),
      padding: const EdgeInsets.all(10),
      decoration: BoxDecoration(
        color: MyAgentTokens.surfaceRaised,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: MyAgentTokens.border),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            children: [
              const Icon(Icons.auto_awesome_rounded, size: 17),
              const SizedBox(width: 8),
              const Expanded(
                child: Text(
                  'Local image mode',
                  style: TextStyle(fontWeight: FontWeight.w600),
                ),
              ),
              Switch.adaptive(
                key: const ValueKey<String>('unified-image-mode-toggle'),
                value: enabled,
                onChanged: onEnabledChanged,
              ),
            ],
          ),
          if (enabled) ...[
            const SizedBox(height: 6),
            const Text(
              'Choose the image-generation model in Add Model → Image generation & editing.',
              key: ValueKey<String>('unified-image-model-selection-guidance'),
              style: TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 12,
              ),
            ),
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              key: ValueKey<String>('unified-image-task-selector:$taskMode'),
              initialValue: taskMode,
              isExpanded: true,
              decoration: const InputDecoration(
                labelText: 'Image task',
                isDense: true,
                border: OutlineInputBorder(),
              ),
              items: const [
                DropdownMenuItem(
                  value: 'auto',
                  child: Text('Auto: generate or edit from source'),
                ),
                DropdownMenuItem(
                  value: 'generate',
                  child: Text('Generate a new image'),
                ),
                DropdownMenuItem(
                  value: 'edit',
                  child: Text('Edit the selected source image'),
                ),
              ],
              onChanged: (value) {
                if (value != null) onTaskModeChanged(value);
              },
            ),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: Text(
                    selectedSourceLabel ?? 'No previous image selected',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      color: MyAgentTokens.textSecondary,
                      fontSize: 12,
                    ),
                  ),
                ),
                TextButton.icon(
                  key: const ValueKey<String>('unified-image-reuse-button'),
                  onPressed: onChooseSource,
                  icon: const Icon(Icons.photo_library_outlined, size: 17),
                  label: const Text('Reuse image'),
                ),
                if (selectedSourceLabel != null)
                  IconButton(
                    key: const ValueKey<String>('unified-image-source-clear'),
                    tooltip: 'Clear source image',
                    onPressed: onClearSource,
                    icon: const Icon(Icons.close_rounded, size: 17),
                  ),
              ],
            ),
            if (progressLabel != null) ...[
              const SizedBox(height: 4),
              const LinearProgressIndicator(minHeight: 2),
              const SizedBox(height: 6),
              Text(
                progressLabel!,
                key: const ValueKey<String>('unified-image-progress'),
                style: const TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 12,
                ),
              ),
            ],
          ],
        ],
      ),
    );
  }
}
