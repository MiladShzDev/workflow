import 'package:desktop/models/model_catalog_presentation.dart';
import 'package:flutter/material.dart';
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

  group('ModelCatalogPresentation task colors', () {
    test('uses distinct semantic accents for image and text generation', () {
      expect(
        ModelCatalogPresentation.taskAccentColor('Image generation'),
        const Color(0xFF62D39A),
      );
      expect(
        ModelCatalogPresentation.taskAccentColor('Text generation'),
        const Color(0xFF4DA8FF),
      );
      expect(
        ModelCatalogPresentation.taskAccentColor('Image generation'),
        isNot(ModelCatalogPresentation.taskAccentColor('Text generation')),
      );
    });

    test('uses an opaque dark task fill and near-white text in the same hue', () {
      final accent = ModelCatalogPresentation.taskAccentColor('Image generation');
      final background = ModelCatalogPresentation.taskBackgroundColor('Image generation');
      final textColor = ModelCatalogPresentation.taskTextColor('Image generation');

      expect(background.alpha, 0xFF);
      expect(background.computeLuminance(), lessThan(accent.computeLuminance()));
      expect(textColor.red, greaterThan(accent.red));
      expect(textColor.green, greaterThan(accent.green));
      expect(textColor.blue, greaterThan(accent.blue));
      expect(textColor.computeLuminance(), greaterThan(background.computeLuminance()));
    });

    test('uses a neutral accent for unknown task labels', () {
      expect(
        ModelCatalogPresentation.taskAccentColor('Task unspecified'),
        const Color(0xFF9AA4B2),
      );
      expect(
        ModelCatalogPresentation.taskAccentColor('A future task'),
        const Color(0xFF9AA4B2),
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
