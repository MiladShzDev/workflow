import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/models/chat_attachment_policy.dart';

void main() {
  group('ChatAttachmentPolicy', () {
    test(
      'classifies supported text and image formats and leaves other formats selectable',
      () {
        expect(
          ChatAttachmentPolicy.classify('notes.md'),
          ChatAttachmentKind.text,
        );
        expect(
          ChatAttachmentPolicy.classify('data.json'),
          ChatAttachmentKind.text,
        );
        expect(
          ChatAttachmentPolicy.classify('diagram.png'),
          ChatAttachmentKind.image,
        );
        expect(
          ChatAttachmentPolicy.classify('archive.zip'),
          ChatAttachmentKind.unsupported,
        );
        expect(
          ChatAttachmentPolicy.classify('report.pdf'),
          ChatAttachmentKind.unsupported,
        );
        expect(
          ChatAttachmentPolicy.classify('no-extension'),
          ChatAttachmentKind.unsupported,
        );
        expect(
          ChatAttachmentPolicy.classify('Dockerfile'),
          ChatAttachmentKind.text,
        );
        expect(
          ChatAttachmentPolicy.classify('.env'),
          ChatAttachmentKind.text,
        );
        expect(
          ChatAttachmentPolicy.classify('.env.local'),
          ChatAttachmentKind.text,
        );
      },
    );

    test('maps text formats to the exact Computer Use disclosure MIME types', () {
      expect(
        ChatAttachmentPolicy.mediaTypeForTextExtension('txt'),
        'text/plain',
      );
      expect(
        ChatAttachmentPolicy.mediaTypeForTextExtension('md'),
        'text/markdown',
      );
      expect(
        ChatAttachmentPolicy.mediaTypeForTextExtension('markdown'),
        'text/markdown',
      );
      expect(
        ChatAttachmentPolicy.mediaTypeForTextExtension('json'),
        'application/json',
      );
      expect(
        ChatAttachmentPolicy.mediaTypeForTextExtension('csv'),
        'text/csv',
      );
    });

    test(
      'allows text references for local text models and defers Ollama image capability to runtime',
      () {
        for (final modelKind in ['gguf', 'ollama']) {
          expect(
            ChatAttachmentPolicy.isSupported(
              providerType: 'local',
              modelKind: modelKind,
              attachmentKind: ChatAttachmentKind.text,
              computerUseEnabled: false,
            ),
            isTrue,
          );
        }
        expect(
          ChatAttachmentPolicy.isSupported(
            providerType: 'local',
            modelKind: 'gguf',
            attachmentKind: ChatAttachmentKind.image,
            computerUseEnabled: false,
            visionCapable: true,
          ),
          isTrue,
        );
        expect(
          ChatAttachmentPolicy.isSupported(
            providerType: 'local',
            modelKind: 'ollama',
            attachmentKind: ChatAttachmentKind.image,
            computerUseEnabled: false,
          ),
          isTrue,
        );
      },
    );

    test('requires an associated projector before GGUF image attachments are enabled', () {
      expect(
        ChatAttachmentPolicy.isSupported(
          providerType: 'local',
          modelKind: 'gguf',
          attachmentKind: ChatAttachmentKind.image,
          computerUseEnabled: false,
          visionCapable: false,
        ),
        isFalse,
      );
      expect(
        ChatAttachmentPolicy.isSupported(
          providerType: 'local',
          modelKind: 'gguf',
          attachmentKind: ChatAttachmentKind.image,
          computerUseEnabled: false,
          visionCapable: true,
        ),
        isTrue,
      );
    });

    test('returns unsupported for formats without an implemented reader', () {
      for (final filename in [
        'report.pdf',
        'slides.pptx',
        'archive.zip',
        'clip.mp4',
        'voice.wav',
      ]) {
        final kind = ChatAttachmentPolicy.classify(filename);
        expect(kind, ChatAttachmentKind.unsupported, reason: filename);
        expect(
          ChatAttachmentPolicy.isSupported(
            providerType: 'local',
            modelKind: 'ollama',
            attachmentKind: kind,
            computerUseEnabled: false,
          ),
          isFalse,
          reason: filename,
        );
      }
    });

    test('fails closed for unsupported Providers and Computer Use media', () {
      expect(
        ChatAttachmentPolicy.isSupported(
          providerType: 'api',
          modelKind: 'openai',
          attachmentKind: ChatAttachmentKind.text,
          computerUseEnabled: false,
        ),
        isFalse,
      );
      expect(
        ChatAttachmentPolicy.isSupported(
          providerType: 'local',
          modelKind: 'gguf',
          attachmentKind: ChatAttachmentKind.image,
          computerUseEnabled: true,
        ),
        isFalse,
      );
      expect(
        ChatAttachmentPolicy.isSupported(
          providerType: 'local',
          modelKind: 'ollama',
          attachmentKind: ChatAttachmentKind.text,
          computerUseEnabled: true,
        ),
        isTrue,
      );
    });
  });
}
