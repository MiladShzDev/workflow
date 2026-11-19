import 'package:desktop/models/chat_image_task_policy.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('ChatImageTaskPolicy', () {
    test(
      'classifies explicit English and Persian image-generation commands',
      () {
        expect(
          ChatImageTaskPolicy.classifyPrompt('Create an image of a red fox'),
          'generate',
        );
        expect(
          ChatImageTaskPolicy.classifyPrompt('یک تصویر از روباه قرمز بساز'),
          'generate',
        );
      },
    );

    test('classifies image edits only when the prompt requests an edit', () {
      expect(
        ChatImageTaskPolicy.classifyPrompt(
          'Edit this photo to remove the background',
        ),
        'edit',
      );
      expect(
        ChatImageTaskPolicy.classifyPrompt(
          'Make this photo black and white',
        ),
        'edit',
      );
      expect(
        ChatImageTaskPolicy.classifyPrompt(
          'این عکس را به سبک انیمه تبدیل کن',
          hasSourceImage: true,
        ),
        'edit',
      );
      expect(
        ChatImageTaskPolicy.classifyPrompt(
          'Make it brighter',
          hasSourceImage: true,
        ),
        'edit',
      );
    });

    test(
      'does not route image analysis or explanatory questions to image generation',
      () {
        expect(
          ChatImageTaskPolicy.classifyPrompt('Describe this image'),
          isNull,
        );
        expect(
          ChatImageTaskPolicy.classifyPrompt('How do I create an image?'),
          isNull,
        );
        expect(
          ChatImageTaskPolicy.classifyPrompt(
            'Please explain how to create an image?',
          ),
          isNull,
        );
      },
    );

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

    test(
      'prefers edit and uses variation only when edit is unavailable',
      () {
        expect(
          ChatImageTaskPolicy.resolveSourceEditMode(['edit', 'variation']),
          'edit',
        );
        expect(
          ChatImageTaskPolicy.resolveSourceEditMode(['variation']),
          'variation',
        );
      },
    );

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
