/// Identifies GGUF sidecar artifacts that cannot run as standalone chat models.
class GgufArtifactPolicy {
  static final RegExp _auxiliaryName = RegExp(
    r'(?:^|_)(?:mmproj|projector)(?:_|$)',
  );

  static bool isAuxiliaryGgufArtifactPath(String? value) {
    if (value == null || value.trim().isEmpty) return false;
    final basename = value.replaceAll('\\', '/').split('/').last.toLowerCase();
    final normalized = basename.replaceAll(RegExp(r'[^a-z0-9]+'), '_');
    return basename.contains('mmproj') || _auxiliaryName.hasMatch(normalized);
  }
}
