import 'package:desktop/models/model_catalog_presentation.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('ModelCatalogPresentation.taskLabel', () {
    test('uses explicit provider task metadata', () {
      expect(
        ModelCatalogPresentation.taskLabel({'task_label': 'Image generation'}),
        'Image generation',
      );
    });

    test('maps a specialized pipeline tag', () {
      expect(
        ModelCatalogPresentation.taskLabel({'pipeline_tag': 'text-to-image'}),
        'Image generation',
      );
    });

    test('specific code tags override generic text generation pipeline', () {
      expect(
        ModelCatalogPresentation.taskLabel({
          'pipeline_tag': 'text-generation',
          'tags': ['code'],
        }),
        'Code generation',
      );
    });

    test('recognizes vision model families from metadata hints', () {
      expect(
        ModelCatalogPresentation.taskLabel({'model_id': 'org/llava-model'}),
        'Vision & text',
      );
    });

    test('does not guess when task metadata is absent', () {
      expect(
        ModelCatalogPresentation.taskLabel({'model_id': 'org/model'}),
        'Task unspecified',
      );
    });
  });

  group('ModelCatalogPresentation.compactCount', () {
    test('formats counts for compact model cards', () {
      expect(ModelCatalogPresentation.compactCount(12), '12');
      expect(ModelCatalogPresentation.compactCount(1200), '1.2K');
      expect(ModelCatalogPresentation.compactCount(2500000), '2.5M');
    });

    test('shows unavailable for absent or invalid counts', () {
      expect(ModelCatalogPresentation.compactCount(null), '—');
      expect(ModelCatalogPresentation.compactCount(-1), '—');
      expect(ModelCatalogPresentation.compactCount(double.nan), '—');
    });
  });
}
