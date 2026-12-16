/// Fail-closed admission policy for Chat video Provider execution.
///
/// Driver registration and readiness are Backend-authoritative, so Desktop
/// only rejects Providers without a persisted Driver identity.
class VideoGenerationDriverPolicy {
  /// Returns a stable blocked reason when no Driver identity is persisted.
  static String? blockedReason(Object? driverId) {
    if (driverId is! String || driverId.trim().isEmpty) {
      return 'VIDEO_DRIVER_UNAVAILABLE';
    }
    return null;
  }
}
