/// Fail-closed admission policy for Chat video Provider execution.
class VideoGenerationDriverPolicy {
  static const Set<String> _chatExecutionDriverIds = {
    'wan22-stable-diffusion-cpp',
    'cogvideox-diffusers',
    'comfyui-universal-video',
  };

  /// Returns a stable blocked reason when the persisted Driver is not admitted.
  static String? blockedReason(Object? driverId) {
    if (driverId is! String || driverId.trim().isEmpty) {
      return 'VIDEO_DRIVER_UNAVAILABLE';
    }
    if (!_chatExecutionDriverIds.contains(driverId)) {
      return 'VIDEO_DRIVER_NOT_REGISTERED';
    }
    return null;
  }
}
