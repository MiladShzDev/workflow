import 'package:desktop/models/model_catalog_grid_layout.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('ModelCatalogGridLayout.resultsHeight', () {
    test(
      'matches the rendered card extent for the reported eight-card case',
      () {
        expect(
          ModelCatalogGridLayout.resultsHeight(
            itemCount: 8,
            columnCount: 4,
            itemExtent: ModelCatalogGridLayout.standardCardExtent,
          ),
          672,
        );
      },
    );

    test('allocates rows from the actual visible item count', () {
      expect(
        ModelCatalogGridLayout.resultsHeight(
          itemCount: 9,
          columnCount: 4,
          itemExtent: ModelCatalogGridLayout.standardCardExtent,
        ),
        1018,
      );
    });

    test('uses the same twenty-item page limit as the model grid', () {
      expect(
        ModelCatalogGridLayout.resultsHeight(
          itemCount: 25,
          columnCount: 4,
          itemExtent: ModelCatalogGridLayout.standardCardExtent,
        ),
        1710,
      );
    });

    test('reserves enough space for the empty-state message', () {
      expect(
        ModelCatalogGridLayout.resultsHeight(
          itemCount: 0,
          columnCount: 4,
          itemExtent: ModelCatalogGridLayout.standardCardExtent,
        ),
        ModelCatalogGridLayout.emptyStateExtent,
      );
    });

    test('rejects invalid column counts and card extents', () {
      expect(
        () => ModelCatalogGridLayout.resultsHeight(
          itemCount: 8,
          columnCount: 0,
          itemExtent: ModelCatalogGridLayout.standardCardExtent,
        ),
        throwsArgumentError,
      );
      expect(
        () => ModelCatalogGridLayout.resultsHeight(
          itemCount: 8,
          columnCount: 4,
          itemExtent: 0,
        ),
        throwsArgumentError,
      );
    });
  });
}
