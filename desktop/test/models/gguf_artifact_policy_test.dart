import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/models/gguf_artifact_policy.dart';

void main() {
  group('GgufArtifactPolicy', () {
    test('recognizes mmproj sidecars by basename', () {
      expect(
        GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(
          '/models/mmproj-model-f16-4B.gguf',
        ),
        isTrue,
      );
      expect(
        GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(
          r'C:\models\gemma-mmproj-f16.gguf',
        ),
        isTrue,
      );
      expect(
        GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(
          '/models/visionmmprojf16.gguf',
        ),
        isTrue,
      );
    });

    test('does not classify ordinary language model files as sidecars', () {
      expect(
        GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(
          '/models/gemma-3-4b-it-q4_0.gguf',
        ),
        isFalse,
      );
      expect(
        GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(null),
        isFalse,
      );
    });
  });
}
