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
        expect(
          ChatImageTaskPolicy.classifyPrompt(
            'یک تصویر از یک آرمان شهر در هزار سال دیگر به من بده',
          ),
          'generate',
        );
        expect(
          ChatImageTaskPolicy.classifyPrompt(
            'لطفاً یک تصویر از شهر آینده برایم نمایش بده',
          ),
          'generate',
        );
      },
    );

    test('accepts only an exact, structured image-task handoff', () {
      const originalPrompt = 'یک تصویر از یک آرمان شهر در هزار سال دیگر به من بده';
      const validResponse =
          'MYAGENT_IMAGE_TASK_BEGIN\\n'
          '{"schema_version":"1","task":"generate","original_prompt":"یک تصویر از یک آرمان شهر در هزار سال دیگر به من بده"}\\n'
          'MYAGENT_IMAGE_TASK_END';

      expect(
        ChatImageTaskPolicy.extractImageTaskHandoff(
          validResponse,
          originalPrompt: originalPrompt,
        ),
        'generate',
      );
      expect(
        ChatImageTaskPolicy.extractImageTaskHandoff(
          validResponse,
          originalPrompt: 'یک تصویر متفاوت بساز',
        ),
        isNull,
      );
      expect(
        ChatImageTaskPolicy.extractImageTaskHandoff(
          'Here is the answer.\\n$validResponse',
          originalPrompt: originalPrompt,
        ),
        isNull,
      );
      expect(
        ChatImageTaskPolicy.extractImageTaskHandoff(
          validResponse.replaceFirst('"generate"', '"delete_file"'),
          originalPrompt: originalPrompt,
        ),
        isNull,
      );
    });

    test('handoff instruction preserves the exact original prompt', () {
      const originalPrompt = 'Create an image of a future city';
      final instruction = ChatImageTaskPolicy.imageTaskHandoffInstruction(
        originalPrompt: originalPrompt,
      );

      expect(instruction, contains('"original_prompt":"Create an image of a future city"'));
      expect(instruction, contains('do not paraphrase'));
      expect(instruction, contains('MYAGENT_IMAGE_TASK_BEGIN'));
    });

    test(
      'classifies noun-qualified make-picture prompts as generation even with prior images',
      () {
        expect(
          ChatImageTaskPolicy.classifyPrompt(
            'make a car picture',
            hasSourceImage: true,
          ),
          'generate',
        );
        expect(
          ChatImageTaskPolicy.classifyPrompt(
            'Create an image of a car',
            hasSourceImage: true,
          ),
          'generate',
        );
        expect(
          ChatImageTaskPolicy.classifyPrompt(
            'Draw a red sports car picture',
            hasSourceImage: true,
          ),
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

    test('classifies named-object color changes as image edits', () {
      expect(
        ChatImageTaskPolicy.classifyPrompt(
          'change color M to gold',
          hasSourceImage: true,
        ),
        'edit',
      );
      expect(
        ChatImageTaskPolicy.classifyPrompt(
          'change the color of the M to gold',
        ),
        'edit',
      );
      expect(
        ChatImageTaskPolicy.classifyPrompt(
          'How do I change color M to gold?',
        ),
        isNull,
      );
    });

    test('finds the latest reusable image from a prior user turn', () {
      final source = ChatImageTaskPolicy.latestUserImageMessage([
        {
          'role': 'user',
          'content': 'Describe this image',
          'image_bytes': <int>[1, 2],
          'image_media_type': 'image/png',
        },
        {
          'role': 'assistant',
          'content': 'Generated image',
          'image_bytes': <int>[3, 4],
          'image_media_type': 'image/png',
        },
        {
          'role': 'user',
          'content': 'A later text-only turn',
        },
        {
          'role': 'user',
          'content': 'Latest image',
          'image_bytes': <int>[5, 6],
          'image_media_type': 'image/jpeg',
        },
      ]);

      expect(source?['content'], 'Latest image');
      expect(source?['image_media_type'], 'image/jpeg');
    });

    test('ignores prior image messages without usable bytes or media type', () {
      expect(
        ChatImageTaskPolicy.latestUserImageMessage([
          {
            'role': 'user',
            'content': 'No media type',
            'image_bytes': <int>[1, 2],
          },
          {
            'role': 'user',
            'content': 'Empty bytes',
            'image_bytes': <int>[],
            'image_media_type': 'image/png',
          },
        ]),
        isNull,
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
