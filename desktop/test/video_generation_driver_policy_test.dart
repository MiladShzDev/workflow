import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/video_generation_driver_policy.dart';

void main() {
  group('VideoGenerationDriverPolicy', () {
    test('admits any persisted Driver identity', () {
      for (final driverId in [
        'wan22-stable-diffusion-cpp',
        'cogvideox-diffusers',
        'comfyui-universal-video',
        'future-video-driver',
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

  });
}
