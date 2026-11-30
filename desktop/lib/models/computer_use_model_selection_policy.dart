/// Resolves the exact selected Providers that have an implemented
/// Computer Use proposal-inference adapter.
///
/// Local GGUF and Ollama both have text-only Computer Use dispatch paths.
/// API Providers remain restricted to the exact protocol/model pairs accepted
/// by the typed API inference adapter; this policy does not infer capability
/// from a model name or select a fallback Provider.
class ComputerUseModelSelectionPolicy {
  ComputerUseModelSelectionPolicy._();

  static List<Map<String, dynamic>> selectedEligibleProviders({
    required List<Map<String, dynamic>> providers,
    required Set<String> selectedProviderIds,
    required Set<String> apiVisionProviderModels,
  }) {
    return providers.where((provider) {
      final id = provider['id']?.toString();
      if (id == null || id.isEmpty || !selectedProviderIds.contains(id)) {
        return false;
      }
      final type = provider['provider_type']?.toString();
      final configuration = provider['configuration'];
      if (type == 'local') {
        if (configuration is! Map) return false;
        final modelKind =
            configuration['model_kind']?.toString() ?? 'ollama';
        return modelKind == 'ollama' || modelKind == 'gguf';
      }
      if (type == 'api') {
        if (configuration is! Map) return false;
        final body = configuration['body'];
        final modelId =
            configuration['model_id']?.toString() ??
            (body is Map ? body['model']?.toString() : null);
        return modelId != null &&
            modelId.trim().isNotEmpty &&
            apiVisionProviderModels.contains('$id::$modelId');
      }
      return false;
    }).toList(growable: false);
  }
}
