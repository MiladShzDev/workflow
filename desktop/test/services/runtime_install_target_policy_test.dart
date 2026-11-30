import 'package:desktop/services/runtime_install_target_policy.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('accepts the existing Linux x86_64 CUDA target', () {
    expect(
      supportsDiffusersStandaloneReviewTarget({
        'os_name': 'linux',
        'architecture': 'x86_64',
        'backend': 'cuda',
        'abi': 'generic',
      }),
      isTrue,
    );
  });

  test('accepts Apple Silicon macOS Metal target as a host profile and manifest tuple', () {
    expect(
      supportsDiffusersStandaloneReviewTarget({
        'os_name': 'darwin',
        'architecture': 'arm64',
        'backend': 'metal',
        'abi': 'macos-arm64',
      }),
      isTrue,
    );
    expect(
      supportsDiffusersStandaloneReviewTarget([
        'darwin',
        'arm64',
        'metal',
        'macos-arm64',
      ]),
      isTrue,
    );
  });

  test('rejects Intel macOS and Apple Silicon CPU fallback', () {
    expect(
      supportsDiffusersStandaloneReviewTarget({
        'os_name': 'darwin',
        'architecture': 'x86_64',
        'backend': 'cpu',
        'abi': 'generic',
      }),
      isFalse,
    );
    expect(
      supportsDiffusersStandaloneReviewTarget({
        'os_name': 'darwin',
        'architecture': 'arm64',
        'backend': 'cpu',
        'abi': 'generic',
      }),
      isFalse,
    );
  });

  test('rejects Linux CPU, Windows and malformed targets', () {
    expect(
      supportsDiffusersStandaloneReviewTarget({
        'os_name': 'linux',
        'architecture': 'x86_64',
        'backend': 'cpu',
        'abi': 'generic',
      }),
      isFalse,
    );
    expect(
      supportsDiffusersStandaloneReviewTarget({
        'os_name': 'windows',
        'architecture': 'arm64',
        'backend': 'metal',
        'abi': 'macos-arm64',
      }),
      isFalse,
    );
    expect(supportsDiffusersStandaloneReviewTarget(null), isFalse);
    expect(supportsDiffusersStandaloneReviewTarget('darwin/arm64/metal'), isFalse);
    expect(supportsDiffusersStandaloneReviewTarget({}), isFalse);
  });
}
