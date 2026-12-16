import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import '../models/gguf_artifact_policy.dart';

class ProviderDefinitionService {
  static const String baseUrl = 'http://127.0.0.1:8765';
  static const Duration requestTimeout = Duration(seconds: 10);

  static http.Client _client = http.Client();

  static void setHttpClient(http.Client client) {
    _client = client;
  }

  static void resetHttpClient() {
    _client = http.Client();
  }

  static Future<List<Map<String, dynamic>>> list({
    bool includeDisabled = true,
  }) async {
    final response = await _client
        .get(
          Uri.parse(
            '$baseUrl/api/v1/provider-definitions?include_disabled=$includeDisabled',
          ),
        )
        .timeout(requestTimeout);
    if (response.statusCode != 200) {
      final data = _decodeMap(response.body);
      final detail = data?['detail'];
      final message = detail is String && detail.trim().isNotEmpty
          ? detail.trim()
          : 'HTTP ${response.statusCode}';
      throw Exception('Failed to load provider definitions: $message');
    }
    final data = _decodeMap(response.body);
    final providers = data?['providers'];
    if (providers is! List) {
      throw Exception('Invalid provider definitions response');
    }
    return providers.map((item) {
      if (item is! Map) throw Exception('Invalid provider definition entry');
      final value = Map<String, dynamic>.from(item);
      _requireString(value, 'id');
      _requireString(value, 'display_name');
      _requireString(value, 'provider_type');
      if (value['enabled'] is! bool) {
        throw Exception('Invalid provider enabled flag');
      }
      _enrichLocalGgufVisionMetadata(value);
      return value;
    }).toList();
  }

  /// Returns the one unambiguous regular projector inside the model package
  /// directory, including nested package subdirectories.
  ///
  /// Symlinks and paths resolving outside the package directory are rejected.
  /// The projector remains separate and is never treated as model weights.
  static String? findAdjacentProjectorPath(String modelPath) {
    final normalizedPath = modelPath.trim();
    if (normalizedPath.isEmpty || !File(normalizedPath).isAbsolute) {
      return null;
    }
    final directory = File(normalizedPath).parent;
    try {
      if (!directory.existsSync()) return null;
      final packageRoot = directory.resolveSymbolicLinksSync();
      final candidates = directory
          .listSync(recursive: true, followLinks: false)
          .where((entity) {
        final name = entity.path
            .replaceAll(String.fromCharCode(92), '/')
            .split('/')
            .last;
        return name.toLowerCase().endsWith('.gguf') &&
            GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(name);
      }).toList(growable: false);
      final validCandidates = <File>[];
      for (final candidate in candidates) {
        if (FileSystemEntity.typeSync(
              candidate.path,
              followLinks: false,
            ) !=
            FileSystemEntityType.file) {
          continue;
        }
        final file = File(candidate.path);
        if (file.lengthSync() <= 0) continue;
        final resolved = file.resolveSymbolicLinksSync();
        if (resolved.startsWith(packageRoot + Platform.pathSeparator)) {
          validCandidates.add(File(candidate.path));
        }
      }
      return validCandidates.length == 1 ? validCandidates.single.path : null;
    } on FileSystemException {
      return null;
    }
  }

  /// Returns true only when the main GGUF and projector filename identify
  /// the same model family. Package co-location alone is not compatibility.
  ///
  /// Unknown naming patterns fail closed to avoid cross-family pairing.
  static bool isProjectorForModelFamily({
    required String modelPath,
    required String projectorFilename,
  }) {
    String? familyKey(String value, {bool projector = false}) {
      var name = value
          .trim()
          .replaceAll(String.fromCharCode(92), '/')
          .split('/')
          .last
          .toLowerCase();
      if (name.endsWith('.gguf')) {
        name = name.substring(0, name.length - 5);
      }
      if (projector) {
        name = name.replaceFirst(
          RegExp(r'^(mmproj|projector)[-_ ]*'),
          '',
        );
      }
      name = name.replaceFirst(RegExp(r'[-_](ollama|gguf)$'), '');
      final match = RegExp(r'^([a-z]+[0-9]*)').firstMatch(name);
      final key = match?.group(1);
      return key == null || key.isEmpty ? null : key;
    }

    final modelFamily = familyKey(modelPath);
    final projectorFamily = familyKey(projectorFilename, projector: true);
    if (modelFamily == null || projectorFamily == null) return false;
    if (modelFamily == projectorFamily) return true;

    // Generic projector names such as "mmproj-model-f16-4B.gguf" omit
    // the model family but retain the parameter-size marker. Accept that
    // fallback only for the generic "model" family, and only on an exact
    // size match; package containment and inventory membership are checked
    // separately by the caller.
    if (projectorFamily != 'model') return false;
    String? parameterSize(String value) {
      final basename = value
          .trim()
          .replaceAll(String.fromCharCode(92), '/')
          .split('/')
          .last
          .toLowerCase();
      return RegExp(r'(?:^|[-_])(\d+(?:\.\d+)?)[-_]?b(?:[-_.]|$)')
          .firstMatch(basename)
          ?.group(1);
    }

    final modelSize = parameterSize(modelPath);
    final projectorSize = parameterSize(projectorFilename);
    return modelSize != null &&
        projectorSize != null &&
        modelSize == projectorSize;
  }

  /// Unlike automatic discovery, this permits multiple sidecars when the user
  /// has selected the exact projector for this Provider.
  static bool isProjectorPathInPackage(
    String modelPath,
    String projectorPath,
  ) {
    final normalizedModel = modelPath.trim();
    final normalizedProjector = projectorPath.trim();
    if (normalizedModel.isEmpty ||
        normalizedProjector.isEmpty ||
        !File(normalizedModel).isAbsolute ||
        !File(normalizedProjector).isAbsolute) {
      return false;
    }
    try {
      final modelFile = File(normalizedModel);
      final projector = File(normalizedProjector);
      if (FileSystemEntity.typeSync(normalizedProjector, followLinks: false) !=
          FileSystemEntityType.file) {
        return false;
      }
      final filename = projector.uri.pathSegments.last;
      if (!filename.toLowerCase().endsWith('.gguf') ||
          !GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(filename) ||
          !projector.existsSync() ||
          projector.lengthSync() <= 0) {
        return false;
      }
      final packageRoot = modelFile.parent.resolveSymbolicLinksSync();
      final packagePrefix = packageRoot.endsWith(Platform.pathSeparator)
          ? packageRoot
          : packageRoot + Platform.pathSeparator;
      final resolved = projector.resolveSymbolicLinksSync();
      return resolved.startsWith(packagePrefix);
    } on FileSystemException {
      return false;
    }
  }

  /// Returns a stable package-relative identity for one selected projector.
  static String? projectorIdentityInPackage(
    String modelPath,
    String projectorPath,
  ) {
    if (!isProjectorPathInPackage(modelPath, projectorPath)) return null;
    try {
      final packageRoot =
          File(modelPath).parent.resolveSymbolicLinksSync();
      final packagePrefix = packageRoot.endsWith(Platform.pathSeparator)
          ? packageRoot
          : packageRoot + Platform.pathSeparator;
      final resolved = File(projectorPath).resolveSymbolicLinksSync();
      if (!resolved.startsWith(packagePrefix)) return null;
      return resolved
          .substring(packagePrefix.length)
          .replaceAll(String.fromCharCode(92), '/');
    } on FileSystemException {
      return null;
    }
  }

  /// Builds the same Provider ID for the model row and its explicit projector row.
  static String localGgufProviderId({
    required String modelId,
    String? projectorIdentity,
  }) {
    final modelSlug = modelId.toLowerCase().replaceAll(
      RegExp('[^a-z0-9]+'),
      '-',
    );
    if (projectorIdentity == null || projectorIdentity.trim().isEmpty) {
      final slug = modelSlug.length > 70
          ? modelSlug.substring(0, 70)
          : modelSlug;
      return 'local-gguf-${slug.isEmpty ? 'model' : slug}';
    }
    final projectorSlug = projectorIdentity.toLowerCase().replaceAll(
      RegExp('[^a-z0-9]+'),
      '-',
    );
    final modelPrefix = modelSlug.length > 35
        ? modelSlug.substring(0, 35)
        : modelSlug;
    final projectorSuffix = projectorSlug.length > 30
        ? projectorSlug.substring(projectorSlug.length - 30)
        : projectorSlug;
    return 'local-gguf-$modelPrefix-$projectorSuffix';
  }

  static void _enrichLocalGgufVisionMetadata(Map<String, dynamic> provider) {
    if (provider['provider_type'] != 'local') return;
    final rawConfiguration = provider['configuration'];
    if (rawConfiguration is! Map) return;
    final configuration = Map<String, dynamic>.from(rawConfiguration);
    if (configuration['model_kind'] != 'gguf') return;
    final modelPath = configuration['model_path'];
    if (modelPath is! String) return;
    final configuredProjector = configuration['mmproj_path'];
    final hasExplicitProjector = configuredProjector is String &&
        configuredProjector.trim().isNotEmpty;
    final projectorPath = hasExplicitProjector
        ? (isProjectorPathInPackage(modelPath, configuredProjector)
            ? configuredProjector
            : null)
        : findAdjacentProjectorPath(modelPath);
    final capabilities = provider['capabilities'] is List
        ? List<String>.from(
            (provider['capabilities'] as List).whereType<String>(),
          )
        : <String>[];
    if (projectorPath == null) {
      configuration.remove('mmproj_path');
      capabilities.removeWhere(
        (capability) => capability == 'vision' || capability == 'image-input',
      );
    } else {
      configuration['mmproj_path'] = projectorPath;
      for (final capability in const ['vision', 'image-input']) {
        if (!capabilities.contains(capability)) capabilities.add(capability);
      }
    }
    final rawProfile = configuration['capability_profile'];
    if (rawProfile is Map && rawProfile['capabilities'] is List) {
      final profile = Map<String, dynamic>.from(rawProfile);
      final profileCapabilities = List<String>.from(
        (rawProfile['capabilities'] as List).whereType<String>(),
      );
      if (projectorPath == null) {
        profileCapabilities.removeWhere(
          (capability) =>
              capability == 'vision' || capability == 'image-input',
        );
      } else {
        for (final capability in const ['vision', 'image-input']) {
          if (!profileCapabilities.contains(capability)) {
            profileCapabilities.add(capability);
          }
        }
      }
      profile['capabilities'] = profileCapabilities;
      configuration['capability_profile'] = profile;
    }
    provider['configuration'] = configuration;
    provider['capabilities'] = capabilities;
  }

  /// Upgrades an existing, exact local GGUF Provider to the reviewed CU-I
  /// constrained-output route without changing its model package identity.
  static Future<Map<String, dynamic>> configureLocalGgufComputerUse({
    required Map<String, dynamic> provider,
    required String modelId,
    required String modelPath,
    String? projectorPath,
  }) async {
    final id = provider['id'];
    final normalizedId = modelId.trim();
    final normalizedPath = modelPath.trim();
    const inferenceEndpoint =
        'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate';
    if (id is! String ||
        id.trim().isEmpty ||
        provider['provider_type'] != 'local' ||
        provider['endpoint'] != inferenceEndpoint ||
        normalizedId.isEmpty ||
        normalizedId.length > 512 ||
        normalizedPath.isEmpty ||
        !File(normalizedPath).isAbsolute) {
      throw ArgumentError('The existing Provider is not an exact local GGUF destination.');
    }
    final rawConfiguration = provider['configuration'];
    if (rawConfiguration is! Map ||
        rawConfiguration['model_kind'] != 'gguf') {
      throw ArgumentError('Only an existing GGUF Provider can be upgraded.');
    }
    final configuration = Map<String, dynamic>.from(rawConfiguration);
    final existingCapabilities = provider['capabilities'] is List
        ? (provider['capabilities'] as List).whereType<String>().toSet()
        : <String>{};
    final existingProfile = configuration['capability_profile'];
    final existingProfileCapabilities =
        existingProfile is Map && existingProfile['capabilities'] is List
            ? (existingProfile['capabilities'] as List)
                .whereType<String>()
                .toSet()
            : <String>{};
    if (!existingCapabilities.contains('chat') &&
        !existingCapabilities.contains('text-generation') &&
        !existingProfileCapabilities.contains('chat') &&
        !existingProfileCapabilities.contains('text-generation')) {
      throw ArgumentError(
        'Only GGUF Providers already classified for text or conversation can be upgraded.',
      );
    }
    final configuredBody = configuration['body'];
    if (configuration['model_path'] is String &&
        configuredBody is Map &&
        configuredBody['model_path'] is String &&
        configuredBody['model_path'] != configuration['model_path']) {
      throw ArgumentError(
        'The existing Provider inference path does not match its model identity.',
      );
    }
    final existingPath = (configuration['model_path'] ??
            (configuration['body'] is Map
                ? (configuration['body'] as Map)['model_path']
                : null))
        ?.toString()
        .trim();
    if (existingPath == null || existingPath != normalizedPath) {
      throw ArgumentError(
        'The selected model path does not match the existing Provider identity.',
      );
    }
    final filename = normalizedPath.split(Platform.pathSeparator).last;
    if (GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(filename)) {
      throw ArgumentError('A multimodal projector is not a standalone chat model.');
    }

    final configuredProjector = projectorPath?.trim().isNotEmpty == true
        ? projectorPath!.trim()
        : configuration['mmproj_path']?.toString();
    final selectedProjector = configuredProjector?.isNotEmpty == true
        ? configuredProjector
        : findAdjacentProjectorPath(normalizedPath);
    if (selectedProjector != null &&
        !isProjectorPathInPackage(normalizedPath, selectedProjector)) {
      throw ArgumentError(
        'The selected mmproj sidecar must be a readable GGUF projector inside the exact model package.',
      );
    }

    configuration
      ..['model_path'] = normalizedPath
      ..['model_id'] = normalizedId
      ..['protocol'] = 'llama_cpp_chat_completions'
      ..['timeout_seconds'] = 300
      ..['computer_use_tool_adapter'] = 'openai_chat_completions_v1'
      ..['computer_use_tool_mode'] = 'structured_output'
      ..['computer_use_tool_endpoint'] =
          'http://127.0.0.1:8765/api/v1/native-inference/gguf/computer-use';
    if (selectedProjector == null) {
      configuration.remove('mmproj_path');
    } else {
      configuration['mmproj_path'] = selectedProjector;
    }
    configuration['computer_use_tool_body'] = {
      'model_path': normalizedPath,
      ...?(selectedProjector == null ? null : {'mmproj_path': selectedProjector}),
      'max_tokens': 512,
      'threads': 4,
      'gpu_layers': 0,
      'context_size': 4096,
    };
    final body = configuration['body'] is Map
        ? Map<String, dynamic>.from(configuration['body'] as Map)
        : <String, dynamic>{};
    body
      ..['model_path'] = normalizedPath
      ..putIfAbsent('max_tokens', () => 512);
    configuration['body'] = body;

    final capabilities = <String>{
      if (provider['capabilities'] is List)
        ...(provider['capabilities'] as List).whereType<String>(),
      'chat',
      'text-generation',
    };
    if (selectedProjector == null) {
      capabilities.removeAll({'vision', 'image-input'});
    } else {
      capabilities.addAll({'vision', 'image-input'});
    }
    final rawProfile = configuration['capability_profile'];
    if (rawProfile is Map && rawProfile['capabilities'] is List) {
      final profile = Map<String, dynamic>.from(rawProfile);
      final profileCapabilities = <String>{
        ...(rawProfile['capabilities'] as List).whereType<String>(),
        'chat',
        'text-generation',
      };
      if (selectedProjector == null) {
        profileCapabilities.removeAll({'vision', 'image-input'});
      } else {
        profileCapabilities.addAll({'vision', 'image-input'});
      }
      profile['capabilities'] = profileCapabilities.toList(growable: false);
      configuration['capability_profile'] = profile;
    }
    return update(
      id,
      endpoint: inferenceEndpoint,
      capabilities: capabilities.toList(growable: false),
      configuration: configuration,
    );
  }

  /// Idempotently migrates eligible legacy GGUF Providers before they are
  /// offered to Chat or Computer Use model selection.
  static Future<List<Map<String, dynamic>>> upgradeLegacyLocalGgufProviders({
    required List<Map<String, dynamic>> providers,
    bool includeDisabled = true,
  }) async {
    var upgraded = false;
    for (final provider in providers) {
      final rawConfiguration = provider['configuration'];
      if (provider['provider_type'] != 'local' ||
          rawConfiguration is! Map ||
          rawConfiguration['model_kind'] != 'gguf') {
        continue;
      }
      final configuration = Map<String, dynamic>.from(rawConfiguration);
      final modelPath = (configuration['model_path'] ??
              (configuration['body'] is Map
                  ? (configuration['body'] as Map)['model_path']
                  : null))
          ?.toString()
          .trim();
      final modelId = (configuration['model_id'] ?? provider['display_name'])
          ?.toString()
          .trim();
      final toolBody = configuration['computer_use_tool_body'];
      final normalBody = configuration['body'];
      final providerCapabilities = provider['capabilities'] is List
          ? (provider['capabilities'] as List).whereType<String>().toSet()
          : <String>{};
      final profile = configuration['capability_profile'];
      final profileCapabilities =
          profile is Map && profile['capabilities'] is List
              ? (profile['capabilities'] as List).whereType<String>().toSet()
              : null;
      final hasTextCapability = providerCapabilities.contains('chat') ||
          providerCapabilities.contains('text-generation') ||
          (profileCapabilities?.contains('chat') ?? false) ||
          (profileCapabilities?.contains('text-generation') ?? false);
      if (!hasTextCapability) continue;
      final alreadyUpgraded =
          configuration['protocol'] == 'llama_cpp_chat_completions' &&
          configuration['computer_use_tool_adapter'] ==
              'openai_chat_completions_v1' &&
          configuration['computer_use_tool_mode'] == 'structured_output' &&
          configuration['timeout_seconds'] == 300 &&
          configuration['model_id'] == modelId &&
          configuration['model_path'] == modelPath &&
          provider['endpoint'] ==
              'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate' &&
          configuration['computer_use_tool_endpoint'] ==
              'http://127.0.0.1:8765/api/v1/native-inference/gguf/computer-use' &&
          modelPath != null &&
          toolBody is Map &&
          toolBody['model_path'] == modelPath &&
          toolBody['mmproj_path'] == configuration['mmproj_path'] &&
          normalBody is Map &&
          normalBody['model_path'] == modelPath &&
          providerCapabilities.contains('chat') &&
          providerCapabilities.contains('text-generation') &&
          (profileCapabilities == null ||
              (profileCapabilities.contains('chat') &&
                  profileCapabilities.contains('text-generation')));
      if (alreadyUpgraded ||
          modelPath == null ||
          modelPath.isEmpty ||
          modelId == null ||
          modelId.isEmpty) {
        continue;
      }
      try {
        await configureLocalGgufComputerUse(
          provider: provider,
          modelId: modelId,
          modelPath: modelPath,
          projectorPath: configuration['mmproj_path']?.toString(),
        );
        upgraded = true;
      } catch (_) {
        // Non-canonical endpoints, mismatched model paths and unsafe
        // projectors remain unchanged and therefore fail closed.
      }
    }
    return upgraded ? list(includeDisabled: includeDisabled) : providers;
  }

  static Future<Map<String, dynamic>> createLocalGguf({
    required String modelId,
    required String modelPath,
    String? projectorPath,
    String? providerId,
  }) async {
    final normalizedId = modelId.trim();
    final normalizedPath = modelPath.trim();
    if (
      normalizedId.isEmpty ||
      normalizedId.length > 512 ||
      normalizedPath.isEmpty
    ) {
      throw ArgumentError('A model identifier and absolute file path are required.');
    }
    if (!File(normalizedPath).isAbsolute) {
      throw ArgumentError('The GGUF model path must be absolute.');
    }
    final filename = normalizedPath.split(Platform.pathSeparator).last;
    if (GgufArtifactPolicy.isAuxiliaryGgufArtifactPath(filename)) {
      throw ArgumentError(
        'A multimodal projector is not a standalone chat model.',
      );
    }
    final detectedProjector = projectorPath?.trim().isNotEmpty == true
        ? projectorPath!.trim()
        : findAdjacentProjectorPath(normalizedPath);
    if (projectorPath?.trim().isNotEmpty == true) {
      if (!isProjectorPathInPackage(normalizedPath, detectedProjector!)) {
        throw ArgumentError(
          'The selected mmproj sidecar must be a readable, non-empty GGUF projector inside the main model package.',
        );
      }
    }
    final id = providerId?.trim().isNotEmpty == true
        ? providerId!.trim()
        : localGgufProviderId(modelId: normalizedId);
    return create(
      id: id,
      displayName: normalizedId,
      providerType: 'local',
      endpoint: 'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate',
      configuration: {
        'model_kind': 'gguf',
        'model_path': normalizedPath,
        ...?(detectedProjector == null ? null : {'mmproj_path': detectedProjector}),
        'model_id': normalizedId,
        'protocol': 'llama_cpp_chat_completions',
        'timeout_seconds': 300,
        'computer_use_tool_adapter': 'openai_chat_completions_v1',
        'computer_use_tool_mode': 'structured_output',
        'computer_use_tool_endpoint':
            'http://127.0.0.1:8765/api/v1/native-inference/gguf/computer-use',
        'computer_use_tool_body': {
          'model_path': normalizedPath,
          ...?(detectedProjector == null
              ? null
              : {'mmproj_path': detectedProjector}),
          'max_tokens': 512,
          'threads': 4,
          'gpu_layers': 0,
          'context_size': 4096,
        },
        'body': {'model_path': normalizedPath, 'max_tokens': 512},
      },
      capabilities: [
        'chat',
        'text-generation',
        ...? (detectedProjector == null ? null : ['vision', 'image-input']),
      ],
    );
  }

  static Future<Map<String, dynamic>> create({
    required String id,
    required String displayName,
    required String providerType,
    String? endpoint,
    Map<String, dynamic>? configuration,
    List<String> capabilities = const <String>[],
  }) async {
    final response = await _client
        .post(
          Uri.parse('$baseUrl/api/v1/provider-definitions'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode({
            'id': id,
            'display_name': displayName,
            'provider_type': providerType,
            'endpoint': endpoint,
            'capabilities': capabilities,
            'enabled': true,
            'configuration': configuration ?? <String, dynamic>{},
            'secret_refs': <String, String>{},
          }),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to create provider definition');
  }

  static Future<Map<String, dynamic>> update(
    String id, {
    String? displayName,
    String? endpoint,
    List<String>? capabilities,
    bool? enabled,
    Map<String, dynamic>? configuration,
  }) async {
    final body = <String, dynamic>{};
    if (displayName != null) body['display_name'] = displayName;
    if (endpoint != null) body['endpoint'] = endpoint;
    if (capabilities != null) body['capabilities'] = capabilities;
    if (enabled != null) body['enabled'] = enabled;
    if (configuration != null) body['configuration'] = configuration;
    final response = await _client
        .patch(
          Uri.parse('$baseUrl/api/v1/provider-definitions/$id'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode(body),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to update provider definition');
  }

  static Future<Map<String, dynamic>> setEnabled(
    String id,
    bool enabled,
  ) async {
    final response = await _client
        .post(
          Uri.parse(
            '$baseUrl/api/v1/provider-definitions/$id/${enabled ? 'enable' : 'disable'}',
          ),
        )
        .timeout(requestTimeout);
    return _decodeSuccess(response, 'Failed to change provider state');
  }

  static Future<void> delete(String id) async {
    final response = await _client
        .delete(Uri.parse('$baseUrl/api/v1/provider-definitions/$id'))
        .timeout(requestTimeout);
    if (response.statusCode != 204) {
      throw Exception('Failed to delete provider definition');
    }
  }

  static Map<String, dynamic> _decodeSuccess(
    http.Response response,
    String fallback,
  ) {
    Map<String, dynamic>? data;
    try {
      final decoded = jsonDecode(response.body);
      if (decoded is Map) data = Map<String, dynamic>.from(decoded);
    } catch (_) {
      data = null;
    }
    if (response.statusCode < 200 ||
        response.statusCode >= 300 ||
        data == null) {
      final detail = data?['detail'];
      throw Exception(
        detail is String && detail.isNotEmpty ? detail : fallback,
      );
    }
    return data;
  }

  static Map<String, dynamic>? _decodeMap(String body) {
    final decoded = jsonDecode(body);
    if (decoded is! Map) return null;
    return Map<String, dynamic>.from(decoded);
  }

  static void _requireString(Map<String, dynamic> value, String key) {
    if (value[key] is! String || (value[key] as String).trim().isEmpty) {
      throw Exception('Invalid provider definition $key');
    }
  }
}