import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/video_generation_driver_policy.dart';

void main() {
  group('VideoGenerationDriverPolicy', () {
    test('admits only the registered Chat execution Driver IDs', () {
      for (final driverId in [
        'wan22-stable-diffusion-cpp',
        'cogvideox-diffusers',
        'comfyui-universal-video',
      ]) {
        expect(VideoGenerationDriverPolicy.blockedReason(driverId), isNull);
      }
    });

    test('blocks null and blank persisted Driver identities', () {
      expect(
        VideoGenerationDriverPolicy.blockedReason(null),
        'VIDEO_DRIVER_UNAVAILABLE',
      );
      expect(
        VideoGenerationDriverPolicy.blockedReason('  '),
        'VIDEO_DRIVER_UNAVAILABLE',
      );
    });

    test('blocks unregistered persisted Driver identities', () {
      expect(
        VideoGenerationDriverPolicy.blockedReason('future-video-driver'),
        'VIDEO_DRIVER_NOT_REGISTERED',
      );
    });
  });
}
