import 'package:desktop/models/model_catalog_presentation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('ModelCatalogPresentation Hugging Face gated review', () {
    test('requires review only for an explicit gated boolean', () {
      expect(
        ModelCatalogPresentation.requiresHuggingFaceGateReview({'gated': true}),
        isTrue,
      );
      expect(
        ModelCatalogPresentation.requiresHuggingFaceGateReview({'gated': false}),
        isFalse,
      );
      expect(
        ModelCatalogPresentation.requiresHuggingFaceGateReview({'gated': 'true'}),
        isFalse,
      );
      expect(
        ModelCatalogPresentation.requiresHuggingFaceGateReview(const {}),
        isFalse,
      );
    });

    test('allows only HTTPS Hugging Face review destinations', () {
      expect(
        ModelCatalogPresentation.allowsHuggingFaceReviewNavigation(
          'https://huggingface.co/org/model',
        ),
        isTrue,
      );
      expect(
        ModelCatalogPresentation.allowsHuggingFaceReviewNavigation(
          'https://login.huggingface.co/oauth',
        ),
        isTrue,
      );
      expect(
        ModelCatalogPresentation.allowsHuggingFaceReviewNavigation(
          'https://huggingface.co.evil.example/org/model',
        ),
        isFalse,
      );
      expect(
        ModelCatalogPresentation.allowsHuggingFaceReviewNavigation(
          'http://huggingface.co/org/model',
        ),
        isFalse,
      );
      expect(
        ModelCatalogPresentation.allowsHuggingFaceReviewNavigation(
          'https://example.com/',
        ),
        isFalse,
      );
    });
  });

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
    test('maps every supported specialty to the approved palette', () {
      const approvedArgbValues = <int>{
        0xFFFF5400,
        0xFFDD2D4A,
        0xFF7209B7,
        0xFFFCA311,
        0xFF5F0F40,
        0xFF0F4C5C,
        0xFF1E88E5,
        0xFF38B000,
        0xFFFF7F51,
        0xFFC9184A,
        0xFF80FFDB,
        0xFFAACC00,
      };
      const specialties = <String>[
        'Text generation',
        'Image generation',
        'Code generation',
        'Vision & text',
        'Embeddings',
        'Speech recognition',
        'Speech generation',
        'Video generation',
        'Text completion',
        'Text classification',
        'Image classification',
        'Object detection',
      ];

      final accentArgbValues = specialties
          .map(ModelCatalogPresentation.taskAccentColor)
          .map((color) => color.toARGB32())
          .toSet();

      expect(accentArgbValues, hasLength(specialties.length));
      expect(approvedArgbValues.containsAll(accentArgbValues), isTrue);
      expect(accentArgbValues, hasLength(12));
      expect(
        ModelCatalogPresentation.taskAccentColor('Image understanding'),
        ModelCatalogPresentation.taskAccentColor('Vision & text'),
      );
    });

    test('uses the reference dark pill surface, colored outline and glow colors', () {
      const label = 'Image generation';
      final accent = ModelCatalogPresentation.taskAccentColor(label);
      final background = ModelCatalogPresentation.taskChipBackgroundColor(label);
      final border = ModelCatalogPresentation.taskChipBorderColor(label);
      final text = ModelCatalogPresentation.taskTextColor(label);

      expect(accent, const Color(0xFF38B000));
      expect((background.a * 255).round(), closeTo(0x29, 1));
      expect((border.a * 255).round(), closeTo(0x85, 1));
      expect(text.computeLuminance(), greaterThan(accent.computeLuminance()));
      expect(
        ModelCatalogPresentation.taskAccentColor('Code generation'),
        const Color(0xFF1E88E5),
      );
    });

    test('uses an approved palette color for unknown task labels', () {
      expect(
        ModelCatalogPresentation.taskAccentColor('A future task'),
        const Color(0xFF80FFDB),
      );
    });
  });

  group('ModelCatalogPresentation Discovery filters', () {
    final models = <Map<String, dynamic>>[
      {'model_id': 'text-a', 'task_label': 'Text generation', 'likes': 12, 'downloads': 100},
      {'model_id': 'image-a', 'task_label': 'Image generation', 'likes': 30, 'downloads': 50},
      {'model_id': 'text-b', 'task_label': 'Text generation', 'likes': 5, 'downloads': 500},
    ];

    test('filters models by their specialty label', () {
      final filtered = ModelCatalogPresentation.filterAndSortModels(
        models,
        taskLabel: 'Text generation',
      );
      expect(filtered.map((model) => model['model_id']), ['text-a', 'text-b']);
    });

    test('sorts popular models by likes without mutating the source list', () {
      final sorted = ModelCatalogPresentation.filterAndSortModels(models, sortBy: 'popular');
      expect(sorted.map((model) => model['model_id']), ['image-a', 'text-a', 'text-b']);
      expect(models.first['model_id'], 'text-a');
    });

    test('sorts most downloaded models by download count', () {
      final sorted = ModelCatalogPresentation.filterAndSortModels(
        models,
        sortBy: 'most_downloaded',
      );
      expect(sorted.map((model) => model['model_id']), ['text-b', 'text-a', 'image-a']);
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
