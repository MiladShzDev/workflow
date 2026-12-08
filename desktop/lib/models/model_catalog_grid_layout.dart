/// Shared geometry for Native Inference model grids.
///
/// Keep the viewport calculation aligned with the extents and spacing used by
/// the corresponding GridView so bounded discovery panels cannot overflow.
abstract final class ModelCatalogGridLayout {
  static const int pageSize = 20;
  static const double standardCardExtent = 326;
  static const double dependencyCardExtent = 380;
  static const double mainAxisSpacing = 20;
  static const double emptyStateExtent = 96;

  static double resultsHeight({
    required int itemCount,
    required int columnCount,
    required double itemExtent,
  }) {
    if (columnCount < 1) {
      throw ArgumentError.value(
        columnCount,
        'columnCount',
        'Must be positive.',
      );
    }
    if (itemExtent <= 0) {
      throw ArgumentError.value(
        itemExtent,
        'itemExtent',
        'Must be positive.',
      );
    }

    final visibleItemCount = itemCount.clamp(0, pageSize).toInt();
    if (visibleItemCount == 0) return emptyStateExtent;

    final rows = (visibleItemCount / columnCount).ceil();
    return rows * itemExtent + (rows - 1) * mainAxisSpacing;
  }
}
