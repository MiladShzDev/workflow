import 'package:desktop/models/chat_image_task_policy.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('ChatImageTaskPolicy', () {
    test('Auto selects generation only when there is no source image', () {
      expect(
        ChatImageTaskPolicy.resolveTask(
          selection: 'auto',
          hasSourceImage: false,
        ),
        'generate',
      );
      expect(
        ChatImageTaskPolicy.resolveTask(
          selection: 'auto',
          hasSourceImage: true,
        ),
        'edit',
      );
    });

    test('explicit Generate does not consume an attached source image', () {
      expect(
        ChatImageTaskPolicy.resolveTask(
          selection: 'generate',
          hasSourceImage: true,
        ),
        'generate',
      );
    });

    test('explicit Edit requires a source image', () {
      expect(
        () => ChatImageTaskPolicy.resolveTask(
          selection: 'edit',
          hasSourceImage: false,
        ),
        throwsStateError,
      );
      expect(
        ChatImageTaskPolicy.resolveTask(
          selection: 'edit',
          hasSourceImage: true,
        ),
        'edit',
      );
    });

    test('prefers edit and uses variation only when edit is unavailable', () {
      expect(
        ChatImageTaskPolicy.resolveSourceEditMode(['edit', 'variation']),
        'edit',
      );
      expect(
        ChatImageTaskPolicy.resolveSourceEditMode(['variation']),
        'variation',
      );
    });

    test(
      'fails closed when the exact model has no source-image capability',
      () {
        expect(
          () => ChatImageTaskPolicy.resolveSourceEditMode([]),
          throwsStateError,
        );
      },
    );
  });
}
