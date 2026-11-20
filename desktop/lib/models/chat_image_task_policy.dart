import 'dart:convert';

class ChatImageTaskPolicy {
  const ChatImageTaskPolicy._();

  static String? classifyPrompt(
    String prompt, {
    bool hasSourceImage = false,
  }) {
    final normalized = prompt
        .toLowerCase()
        .replaceAll('ي', 'ی')
        .replaceAll('ك', 'ک')
        .replaceAll(RegExp(r'\s+'), ' ')
        .trim();
    if (normalized.isEmpty || _isExplanatoryQuestion(normalized)) {
      return null;
    }

    final explicitEdit = RegExp(
      r'\b(?:edit|modify|retouch|restyle|upscale|enhance)\b'
      r'.{0,60}\b(?:image|photo|picture|it|this)\b|'
      r'\b(?:change|transform|crop|brighten|darken|'
      r'remove|replace|blur)\b.{0,60}\b(?:image|photo|picture|'
      r'background|it|this|person|object)\b|'
      r'\bmake\s+(?:this|that|the)\s+'
      r'(?:image|photo|picture)\b|'
      r'\bmake\b.{0,60}\b(?:background|person|object)\b|'
      r'\bturn\s+(?:it|this|the image|the photo)\s+into\b',
    ).hasMatch(normalized);
    final explicitColorEdit = RegExp(
      r'\b(?:change|set|make|turn)\s+(?:the\s+)?'
      r'(?:color|colour)\b|'
      r'\b(?:change|set)\b.{0,50}\b(?:color|colour)\b',
    ).hasMatch(normalized);
    final explicitPersianEdit = RegExp(
      r'(?:عکس|تصویر|پس‌زمینه|زمینه|سوژه|شخص).{0,40}'
      r'(?:ویرایش|ادیت|اصلاح|تغییر|تبدیل|بهبود|روشن‌تر|تیره‌تر|'
      r'برش|حذف|جایگزین|محو|عوض)|'
      r'(?:ویرایش|ادیت|اصلاح|تغییر|تبدیل|بهبود|روشن‌تر|تیره‌تر|'
      r'برش|حذف|جایگزین|محو|عوض).{0,40}'
      r'(?:عکس|تصویر|پس‌زمینه|زمینه|سوژه|شخص)',
    ).hasMatch(normalized);
    if (explicitEdit || explicitColorEdit || explicitPersianEdit) {
      return 'edit';
    }

    final englishGeneration = RegExp(
      r'\b(?:generate|create|make|draw|paint|render|illustrate|design|produce)'
      r'\s+(?:(?:me|a|an|the|new)\s+)*'
      r'(?:[a-z0-9-]+\s+){0,5}'
      r'(?:image|picture|photo|illustration|wallpaper|logo|poster|artwork|icon)\b',
    ).hasMatch(normalized);
    final persianGeneration = RegExp(
      r'(?:تصویر|عکس|پوستر|لوگو|والپیپر|نقاشی|طرح).{0,40}'
      r'(?:بساز|ایجاد\s*کن|تولید\s*کن|طراحی\s*کن|بکش|رندر\s*کن|'
      r'به\s*من\s*بده|برام\s*بفرست|ارائه\s*بده|نشان\s*بده|'
      r'نمایش\s*بده|در\s*اختیارم\s*بگذار)|'
      r'(?:بساز|ایجاد\s*کن|تولید\s*کن|طراحی\s*کن|بکش|رندر\s*کن)'
      r'.{0,40}(?:تصویر|عکس|پوستر|لوگو|والپیپر|نقاشی|طرح)',
    ).hasMatch(normalized);
    if (englishGeneration || persianGeneration) {
      return 'generate';
    }

    final contextualEdit = hasSourceImage &&
        (RegExp(
              r'\b(?:make|turn)\s+(?:it|this)\s+'
              r'(?:look|into|brighter|darker)|'
              r'\b(?:remove|replace|blur|brighten|darken|crop)\s+'
              r'(?:the\s+)?(?:background|person|object)|'
              r'\b(?:make\s+it|change\s+it|turn\s+it)\b',
            ).hasMatch(normalized) ||
            RegExp(
              r'(?:روشن‌تر|تیره‌تر|واضح‌تر|شفاف‌تر|برش|حذف|جایگزین|'
              r'تغییرش|تبدیلش|بهبودش|عوضش|عوض).{0,30}(?:کن|بده|کنید)|'
              r'(?:کن|بده|کنید).{0,30}'
              r'(?:روشن‌تر|تیره‌تر|واضح‌تر|شفاف‌تر)',
            ).hasMatch(normalized));
    if (contextualEdit) return 'edit';

    return null;
  }

  static String imageTaskHandoffInstruction({
    required String originalPrompt,
  }) {
    final encodedPrompt = jsonEncode(originalPrompt);
    return '''
Image-task handoff protocol:
If and only if the CURRENT user request explicitly asks you to create a new image or edit an existing image, do not answer with prose or claim that image generation is unavailable. Return exactly this three-line control envelope and nothing else:
MYAGENT_IMAGE_TASK_BEGIN
{"schema_version":"1","task":"generate or edit","original_prompt":$encodedPrompt}
MYAGENT_IMAGE_TASK_END
Set task to "generate" for a new image and "edit" only when the user asks to modify an existing image/source. Copy original_prompt exactly; do not paraphrase, translate, expand, summarize, or otherwise change it.
Do not emit this envelope for requests asking how image generation works, asking for an image description, discussing a hypothetical image, or requesting ordinary text that merely mentions an image. Conversation history and attachments may clarify whether an explicit edit has a valid source, but never change the current request's meaning.
The envelope is internal routing metadata, not a user-facing answer. Do not emit any other text when handing off.
'''.trim();
  }

  static String? extractImageTaskHandoff(
    String response, {
    required String originalPrompt,
  }) {
    final lines = response.trim().split(RegExp(r'\\r?\\n'));
    if (lines.length != 3 ||
        lines.first != 'MYAGENT_IMAGE_TASK_BEGIN' ||
        lines.last != 'MYAGENT_IMAGE_TASK_END') {
      return null;
    }
    try {
      final decoded = jsonDecode(lines[1]);
      if (decoded is! Map ||
          decoded['schema_version'] != '1' ||
          decoded['original_prompt'] != originalPrompt) {
        return null;
      }
      final task = decoded['task'];
      return task == 'generate' || task == 'edit' ? task as String : null;
    } on FormatException {
      return null;
    }
  }

  static Map<String, dynamic>? latestUserImageMessage(
    Iterable<Map<String, dynamic>> messages,
  ) {
    final ordered = messages.toList(growable: false);
    for (var index = ordered.length - 1; index >= 0; index--) {
      final message = ordered[index];
      final bytes = message['image_bytes'];
      final mediaType = message['image_media_type'];
      if (message['role'] == 'user' &&
          bytes is List<int> &&
          bytes.isNotEmpty &&
          mediaType is String &&
          mediaType.startsWith('image/')) {
        return message;
      }
    }
    return null;
  }

  static bool _isExplanatoryQuestion(String prompt) {
    return RegExp(r'^(?:how|why|what|when|where)\b').hasMatch(prompt) ||
        RegExp(
          r'\b(?:how do i|how can i|how to|explain how|'
          r'teach me how|steps to|what is|why does)\b',
        ).hasMatch(prompt) ||
        RegExp(r'^(?:چطور|چگونه|روش|راهنمایی|آموزش)').hasMatch(prompt);
  }

  static String resolveTask({
    required String selection,
    required bool hasSourceImage,
  }) {
    switch (selection) {
      case 'auto':
        return hasSourceImage ? 'edit' : 'generate';
      case 'generate':
        return 'generate';
      case 'edit':
        if (!hasSourceImage) {
          throw StateError('A source image is required for an edit task.');
        }
        return 'edit';
      default:
        throw ArgumentError.value(
          selection,
          'selection',
          'Unsupported image task mode.',
        );
    }
  }

  static String resolveSourceEditMode(Iterable<dynamic> supportedModes) {
    if (supportedModes.contains('edit')) return 'edit';
    if (supportedModes.contains('variation')) return 'variation';
    throw StateError(
      'The selected model does not support a source-image operation.',
    );
  }
}
