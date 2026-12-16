/// Keeps local inference readiness failures distinct from image capability errors.
class LocalInferenceErrorPolicy {
  LocalInferenceErrorPolicy._();

  static const _runtimeNotVerifiedCode = 'BUNDLED_RUNTIME_NOT_VERIFIED';

  static const _unsupportedImageCodes = {
    'MMPROJ_NOT_FOUND',
    'MMPROJ_AMBIGUOUS',
    'MMPROJ_INVALID',
    'MMPROJ_PATH_UNSAFE',
    'MULTIMODAL_RUNTIME_NOT_AVAILABLE',
    'MODEL_NOT_VISION_CAPABLE',
    'INVALID_IMAGE_DIMENSIONS',
    'INVALID_IMAGE_SIZE',
    'IMAGE_DIMENSIONS_OUT_OF_BOUNDS',
    'IMAGE_CONTENT_TYPE_MISMATCH',
    'UNSUPPORTED_IMAGE_MEDIA_TYPE',
  };

  /// Maps image-specific failures only when this Request carried an explicit
  /// image attachment. Runtime verification applies to text and vision routes.
  static String messageFor(
    Object error, {
    required bool imageWasAttached,
  }) {
    final diagnostic = error.toString();
    if (diagnostic.contains(_runtimeNotVerifiedCode)) {
      return 'Local GGUF inference is unavailable: the bundled llama.cpp runtime has not passed verification. This is a runtime-readiness failure, not a Vision-capability failure. Update or rebuild the macOS app with a verified bundled inference engine, or choose a ready Local Ollama Provider if available.';
    }
    if (imageWasAttached &&
        _unsupportedImageCodes.any(diagnostic.contains)) {
      return 'Not supported: the selected model cannot process this image format (vision capability is unavailable).';
    }
    return 'Local inference failed: $error';
  }
}
