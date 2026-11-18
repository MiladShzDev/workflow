class ChatImageTaskPolicy {
  const ChatImageTaskPolicy._();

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
