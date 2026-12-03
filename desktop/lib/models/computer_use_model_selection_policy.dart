/// Resolves exact selected Providers that have the reviewed Computer Use
/// Provider Tool adapter and declare both required application Tools.
///
/// Local GGUF, model-name guesses, generic vision support and fallback
/// Providers do not establish Tool Calling capability.
class ComputerUseModelSelectionPolicy {
  ComputerUseModelSelectionPolicy._();

  static const _requiredTools = <String>{
    'observe_application',
    'propose_operation',
  };

  static List<Map<String, dynamic>> selectedEligibleProviders({
    required List<Map<String, dynamic>> providers,
    required Set<String> selectedProviderIds,
  }) {
    return providers.where((provider) {
      final id = provider['id']?.toString();
      if (id == null || id.isEmpty || !selectedProviderIds.contains(id)) {
        return false;
      }
      final type = provider['provider_type']?.toString();
      final configuration = provider['configuration'];
      if (configuration is! Map) return false;

      final expectedAdapter = switch (type) {
        'local' => 'ollama_chat_v1',
        'api' => 'openai_chat_completions_v1',
        _ => null,
      };
      if (expectedAdapter == null ||
          configuration['computer_use_tool_adapter'] != expectedAdapter) {
        return false;
      }

      final body = configuration['body'];
      final modelId =
          configuration['model_id']?.toString() ??
          (body is Map ? body['model']?.toString() : null);
      if (modelId == null || modelId.trim().isEmpty) return false;

      final declarations = configuration['computer_use_tool_capabilities'];
      if (declarations is! Map) return false;
      final declaration = declarations[modelId];
      if (declaration is! Map || declaration['schema_version'] != '1.0') {
        return false;
      }
      final tools = declaration['tools'];
      if (tools is! List) return false;
      final declaredTools = <String>{};
      for (final tool in tools) {
        if (tool is! Map || tool['schema_version'] != '1.0') continue;
        final name = tool['name'];
        if (name is String && name.isNotEmpty) declaredTools.add(name);
      }
      return declaredTools.containsAll(_requiredTools);
    }).toList(growable: false);
  }
}
