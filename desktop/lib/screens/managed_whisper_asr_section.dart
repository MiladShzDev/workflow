import 'package:flutter/material.dart';

import '../design_system/myagent_tokens.dart';

/// Desktop controls for the managed whisper.cpp ASR vertical.
///
/// Runtime installation/activation and model acquisition remain owned by the
/// existing UMRP and managed model-package flows; this widget only dispatches
/// transcription for an already active Runtime and inventoried model.
class ManagedWhisperAsrSection extends StatelessWidget {
  const ManagedWhisperAsrSection({
    super.key,
    required this.models,
    required this.selectedModelId,
    required this.audioFileName,
    required this.loadingModels,
    required this.busy,
    required this.runtimeActive,
    required this.onRefresh,
    required this.onSelectModel,
    required this.onPickAudio,
    required this.onTranscribe,
    this.error,
    this.response,
  });

  final List<Map<String, dynamic>> models;
  final String? selectedModelId;
  final String? audioFileName;
  final bool loadingModels;
  final bool busy;
  final bool runtimeActive;
  final VoidCallback onRefresh;
  final ValueChanged<String?> onSelectModel;
  final VoidCallback onPickAudio;
  final VoidCallback onTranscribe;
  final String? error;
  final String? response;

  @override
  Widget build(BuildContext context) {
    final availableModels = models
        .where(
          (model) =>
              model['model_id'] is String &&
              (model['model_id'] as String).isNotEmpty,
        )
        .toList(growable: false);
    final selectedModelExists =
        availableModels.any((model) => model['model_id'] == selectedModelId);

    return Card(
      key: const ValueKey('managed-whisper-asr-panel'),
      color: MyAgentTokens.surface,
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text(
              'Whisper.cpp · Speech to text',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 5),
            Text(
              runtimeActive
                  ? 'Transcribe a local audio file with the active managed whisper.cpp Runtime. Supported formats: WAV, MP3, FLAC and OGG. Only already-managed verified models are selectable; model acquisition is not exposed here yet.'
                  : 'Activate the managed whisper.cpp Runtime before starting a transcription. Only already-managed verified models are selectable; model acquisition is not exposed here yet.',
              style: const TextStyle(
                color: MyAgentTokens.textSecondary,
                fontSize: 12,
              ),
            ),
            const SizedBox(height: 12),
            Row(
              children: [
                Expanded(
                  child: DropdownButtonFormField<String>(
                    key: const ValueKey('managed-whisper-model-select'),
                    initialValue: selectedModelExists ? selectedModelId : null,
                    isExpanded: true,
                    decoration: const InputDecoration(
                      labelText: 'Managed Whisper model',
                      border: OutlineInputBorder(),
                    ),
                    hint: const Text('Select a verified model'),
                    items: availableModels
                        .map(
                          (model) => DropdownMenuItem<String>(
                            value: model['model_id'] as String,
                            child: Text(
                              model['model_id'] as String,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        )
                        .toList(growable: false),
                    onChanged: busy ? null : onSelectModel,
                  ),
                ),
                const SizedBox(width: 8),
                IconButton(
                  key: const ValueKey('managed-whisper-refresh-models'),
                  tooltip: 'Refresh managed Whisper models',
                  onPressed: loadingModels || busy ? null : onRefresh,
                  icon: loadingModels
                      ? const SizedBox(
                          width: 18,
                          height: 18,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.refresh_rounded),
                ),
              ],
            ),
            if (availableModels.isEmpty && !loadingModels) ...[
              const SizedBox(height: 8),
              const Text(
                'No completed, digest-verified Whisper models are available in managed storage.',
                key: ValueKey('managed-whisper-no-models'),
                style: TextStyle(
                  color: MyAgentTokens.textSecondary,
                  fontSize: 12,
                ),
              ),
            ],
            const SizedBox(height: 10),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    key: const ValueKey('managed-whisper-pick-audio'),
                    onPressed: busy ? null : onPickAudio,
                    icon: const Icon(Icons.audio_file_rounded),
                    label: Text(
                      audioFileName ?? 'Choose audio file',
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                FilledButton.icon(
                  key: const ValueKey('managed-whisper-transcribe'),
                  onPressed: busy ||
                          !runtimeActive ||
                          !selectedModelExists ||
                          audioFileName == null
                      ? null
                      : onTranscribe,
                  icon: busy
                      ? const SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      : const Icon(Icons.graphic_eq_rounded),
                  label: Text(
                    busy
                        ? 'Transcribing…'
                        : runtimeActive
                            ? 'Transcribe'
                            : 'Runtime inactive',
                  ),
                ),
              ],
            ),
            if (error != null) ...[
              const SizedBox(height: 8),
              Text(
                error!,
                key: const ValueKey('managed-whisper-error'),
                style: const TextStyle(
                  color: MyAgentTokens.danger,
                  fontSize: 12,
                ),
              ),
            ],
            if (response != null) ...[
              const SizedBox(height: 12),
              const Text(
                'Transcription',
                style: TextStyle(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 5),
              SelectableText(
                response!,
                key: const ValueKey('managed-whisper-response'),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
