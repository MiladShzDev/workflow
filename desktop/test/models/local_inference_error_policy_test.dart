import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/models/local_inference_error_policy.dart';

void main() {
  group('LocalInferenceErrorPolicy', () {
    test('reports the GGUF runtime gate as a runtime error for text-only chat', () {
      final message = LocalInferenceErrorPolicy.messageFor(
        StateError('BUNDLED_RUNTIME_NOT_VERIFIED'),
        imageWasAttached: false,
      );

      expect(message, contains('bundled llama.cpp runtime'));
      expect(message, contains('runtime-readiness failure'));
      expect(message, isNot(contains('vision capability is unavailable')));
    });

    test('does not relabel the GGUF runtime gate when an image was attached', () {
      final message = LocalInferenceErrorPolicy.messageFor(
        StateError('BUNDLED_RUNTIME_NOT_VERIFIED'),
        imageWasAttached: true,
      );

      expect(message, contains('runtime-readiness failure'));
      expect(message, isNot(contains('vision capability is unavailable')));
    });

    test('requires an explicit image attachment before mapping vision errors', () {
      final message = LocalInferenceErrorPolicy.messageFor(
        StateError('MODEL_NOT_VISION_CAPABLE'),
        imageWasAttached: false,
      );

      expect(message, startsWith('Local inference failed:'));
      expect(message, contains('MODEL_NOT_VISION_CAPABLE'));
      expect(message, isNot(contains('vision capability is unavailable')));
    });

    test('maps image capability failures only for image-bearing requests', () {
      final message = LocalInferenceErrorPolicy.messageFor(
        StateError('MODEL_NOT_VISION_CAPABLE'),
        imageWasAttached: true,
      );

      expect(
        message,
        'Not supported: the selected model cannot process this image format (vision capability is unavailable).',
      );
    });

    test('does not treat projector errors as attachment errors without an image', () {
      final message = LocalInferenceErrorPolicy.messageFor(
        StateError('MMPROJ_NOT_FOUND'),
        imageWasAttached: false,
      );

      expect(message, startsWith('Local inference failed:'));
      expect(message, contains('MMPROJ_NOT_FOUND'));
    });
  });
}
