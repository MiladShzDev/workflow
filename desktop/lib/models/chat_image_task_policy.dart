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
    if (normalized.isEmpty ||
        RegExp(r'^(?:how|why|what|when|where)\b').hasMatch(normalized) ||
        RegExp(r'\b(?:how do i|how can i|how to|explain how|teach me how|steps to|what is|why does)\b').hasMatch(normalized) ||
        RegExp(r'^(?:چطور|چگونه|روش|راهنمایی|آموزش)').hasMatch(normalized)) {
      return null;
    }

    final explicitEdit = RegExp(
      r'\b(?:edit|modify|retouch|restyle|upscale|enhance)\b.{0,60}\b(?:image|photo|picture|it|this)\b|'
      r'\b(?:change|transform|make|crop|brighten|darken|remove|replace|blur)\b.{0,60}\b(?:image|photo|picture|background|it|this|person|object)\b|'
      r'\bturn\s+(?:it|this|the image|the photo)\s+into\b',
    ).hasMatch(normalized);
    final explicitPersianEdit = RegExp(
      r'(?:عکس|تصویر|پس‌زمینه|زمینه|سوژه|شخص).{0,40}(?:ویرایش|ادیت|اصلاح|تغییر|تبدیل|بهبود|روشن‌تر|تیره‌تر|برش|حذف|جایگزین|محو|عوض)'
      r'|(?:ویرایش|ادیت|اصلاح|تغییر|تبدیل|بهبود|روشن‌تر|تیره‌تر|برش|حذف|جایگزین|محو|عوض).{0,40}(?:عکس|تصویر|پس‌زمینه|زمینه|سوژه|شخص)',
    ).hasMatch(normalized);
    final contextualEdit = hasSourceImage &&
        (RegExp(
              r'\b(?:make|turn)\s+(?:it|this)\s+(?:look|into|brighter|darker)|'
              r'\b(?:remove|replace|blur|brighten|darken|crop)\s+(?:the\s+)?(?:background|person|object)|'
              r'\b(?:make\s+it|change\s+it|turn\s+it)\b',
            ).hasMatch(normalized) ||
            RegExp(
              r'(?:روشن‌تر|تیره‌تر|واضح‌تر|شفاف‌تر|برش|حذف|جایگزین|تغییرش|تبدیلش|بهبودش|عوضش|عوض).{0,30}(?:کن|بده|کنید)|'
              r'(?:کن|بده|کنید).{0,30}(?:روشن‌تر|تیره‌تر|واضح‌تر|شفاف‌تر)',
            ).hasMatch(normalized));
    if (explicitEdit || explicitPersianEdit || contextualEdit) return 'edit';

    final englishGeneration = RegExp(
      r'\b(?:generate|create|make|draw|paint|render|illustrate|design)\s+(?:(?:me|a|an|the|new)\s+)*(?:image|picture|illustration|wallpaper|logo|poster|artwork|icon)\b',
    ).hasMatch(normalized);
    final persianGeneration = RegExp(
      r'(?:تصویر|عکس|پوستر|لوگو|والپیپر|نقاشی|طرح).{0,40}(?:بساز|ایجاد\s*کن|تولید\s*کن|طراحی\s*کن|بکش|رندر\s*کن)'
      r'|(?:بساز|ایجاد\s*کن|تولید\s*کن|طراحی\s*کن|بکش|رندر\s*کن).{0,40}(?:تصویر|عکس|پوستر|لوگو|والپیپر|نقاشی|طرح)',
    ).hasMatch(normalized);
    return englishGeneration || persianGeneration ? 'generate' : null;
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
