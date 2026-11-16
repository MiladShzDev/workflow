enum ChatAttachmentKind { image, text, unsupported }

/// Conservative local-chat attachment capability policy.
///
/// Selection is intentionally broader than execution: the picker accepts any
/// file, while this policy only advertises formats with an implemented
/// extraction/inference path. Runtime vision capability is verified by the
/// selected inference engine before image bytes are dispatched.
class ChatAttachmentPolicy {
  ChatAttachmentPolicy._();

  static const Set<String> textExtensions = {
    'txt', 'md', 'markdown', 'json', 'csv', 'xml', 'yaml', 'yml',
    'html', 'htm', 'css', 'js', 'ts', 'py', 'dart', 'java', 'c',
    'h', 'cpp', 'hpp', 'sh', 'toml', 'ini', 'log', 'sql',
  };

  static const Set<String> imageExtensions = {'jpg', 'jpeg', 'png', 'webp'};

  static String extensionOf(String filename) {
    final name = filename.trim();
    final dot = name.lastIndexOf('.');
    if (dot <= 0 || dot == name.length - 1) return '';
    return name.substring(dot + 1).toLowerCase();
  }

  static ChatAttachmentKind classify(String filename) {
    final extension = extensionOf(filename);
    if (textExtensions.contains(extension)) return ChatAttachmentKind.text;
    if (imageExtensions.contains(extension)) return ChatAttachmentKind.image;
    return ChatAttachmentKind.unsupported;
  }

  static bool isSupported({
    required String providerType,
    required String modelKind,
    required ChatAttachmentKind attachmentKind,
    required bool computerUseEnabled,
  }) {
    if (providerType != 'local') return false;
    if (computerUseEnabled) {
      return modelKind == 'ollama' &&
          attachmentKind == ChatAttachmentKind.text;
    }
    return (modelKind == 'gguf' || modelKind == 'ollama') &&
        (attachmentKind == ChatAttachmentKind.text ||
            ((modelKind == 'gguf' || modelKind == 'ollama') &&
                attachmentKind == ChatAttachmentKind.image));
  }
}
