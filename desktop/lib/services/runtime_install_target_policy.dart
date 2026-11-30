/// Host-target policy for standalone managed Runtime package review.
bool supportsDiffusersStandaloneReviewTarget(Object? rawTarget) {
  if (rawTarget is! Map<Object?, Object?>) return false;

  final os = rawTarget['os_name'];
  final architecture = rawTarget['architecture'];
  final backend = rawTarget['backend'];
  final abi = rawTarget['abi'];

  final isLinuxCuda = os == 'linux' &&
      architecture == 'x86_64' &&
      backend == 'cuda' &&
      abi == 'generic';
  final isAppleSiliconMetal = os == 'darwin' &&
      architecture == 'arm64' &&
      backend == 'metal' &&
      abi == 'macos-arm64';

  return isLinuxCuda || isAppleSiliconMetal;
}
