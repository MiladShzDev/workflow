/// Host-target policy for standalone managed Runtime package review.
bool supportsDiffusersStandaloneReviewTarget(Object? rawTarget) {
  Object? os;
  Object? architecture;
  Object? backend;
  Object? abi;

  if (rawTarget is Map<Object?, Object?>) {
    os = rawTarget['os_name'];
    architecture = rawTarget['architecture'];
    backend = rawTarget['backend'];
    abi = rawTarget['abi'];
  } else if (rawTarget is List<Object?> && rawTarget.length == 4) {
    os = rawTarget[0];
    architecture = rawTarget[1];
    backend = rawTarget[2];
    abi = rawTarget[3];
  } else {
    return false;
  }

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
