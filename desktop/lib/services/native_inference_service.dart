import 'dart:convert';

import 'package:http/http.dart' as http;

/// Read-only view of the native inference readiness contract.
///
/// This client deliberately exposes no download/install command until the
/// backend has a configured and trusted runtime release catalog.
class NativeInferenceService {
  NativeInferenceService._();

  static final Uri _statusUri =
      Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/status');
  static final Uri _catalogUri = Uri.parse(
    'http://127.0.0.1:8765/api/v1/native-inference/runtime-catalog/check',
  );
  static final RegExp _sha256Pattern = RegExp(r'^[0-9a-f]{64}
  static Future<Map<String, dynamic>> checkRuntimeCatalog({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(_catalogUri)
          .timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime catalog response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime catalog check unavailable: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'verified' ||
          decoded['manifest_sequence'] is! int ||
          (decoded['manifest_sequence'] as int) < 1 ||
          decoded['manifest_sha256'] is! String ||
          !_sha256Pattern.hasMatch(decoded['manifest_sha256'] as String) ||
          decoded['candidates'] is! List) {
        throw const FormatException('Runtime catalog response did not satisfy the verification contract.');
      }
      final candidates = decoded['candidates'] as List;
      final rawRejectedCandidates = decoded['rejected_candidates'];
      if (rawRejectedCandidates != null) {
        if (rawRejectedCandidates is! List) {
          throw const FormatException('Runtime catalog rejected_candidates must be a list.');
        }
        for (final rawRejected in rawRejectedCandidates) {
          if (rawRejected is! Map) {
            throw const FormatException('Runtime catalog rejection entry is malformed.');
          }
          final rejected = Map<String, dynamic>.from(rawRejected);
          const rejectionStrings = [
            'runtime_id',
            'version',
            'os',
            'architecture',
            'backend',
            'abi',
          ];
          final reasons = rejected['reason_codes'];
          if (rejectionStrings.any((key) =>
                  rejected[key] is! String ||
                  (rejected[key] as String).trim().isEmpty) ||
              reasons is! List ||
              reasons.isEmpty ||
              reasons.any((reason) => reason is! String || reason.trim().isEmpty)) {
            throw const FormatException('Runtime catalog rejection entry is missing identity or reasons.');
          }
        }
      }
      for (final rawCandidate in candidates) {
        if (rawCandidate is! Map) {
          throw const FormatException('Runtime catalog contains a malformed candidate.');
        }
        final candidate = Map<String, dynamic>.from(rawCandidate);
        const requiredStrings = [
          'runtime_id',
          'version',
          'os',
          'architecture',
          'backend',
          'abi',
          'url',
          'sha256',
          'candidate_fingerprint',
        ];
        if (requiredStrings.any((key) =>
                candidate[key] is! String ||
                (candidate[key] as String).trim().isEmpty) ||
            !_sha256Pattern.hasMatch(candidate['sha256'] as String) ||
            !_sha256Pattern.hasMatch(candidate['candidate_fingerprint'] as String) ||
            candidate['size_bytes'] is! int ||
            (candidate['size_bytes'] as int) < 1 ||
            (candidate['review_metadata_complete'] != null &&
                candidate['review_metadata_complete'] is! bool)) {
          throw const FormatException('Runtime catalog candidate is missing required identity fields.');
        }
        for (final key in [
          'license_id',
          'source_url',
          'provenance_url',
          'source_revision',
        ]) {
          final value = candidate[key];
          if (value != null && (value is! String || value.trim().isEmpty)) {
            throw FormatException('Runtime catalog candidate has invalid $key metadata.');
          }
        }
        for (final key in ['source_url', 'provenance_url']) {
          final value = candidate[key];
          if (value is String) {
            final uri = Uri.tryParse(value);
            if (uri == null ||
                uri.scheme != 'https' ||
                uri.host.isEmpty ||
                uri.userInfo.isNotEmpty ||
                uri.hasFragment ||
                (uri.hasPort && uri.port != 443)) {
              throw FormatException('Runtime catalog candidate has an unsafe $key URL.');
            }
          }
        }
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<List<Map<String, dynamic>>> listLocalOllamaModels({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/ollama/models'))
          .timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Local model response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Local model discovery failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      final models = decoded['models'];
      if (models is! List) {
        throw const FormatException('Local model response omitted models.');
      }
      return models.map((value) {
        if (value is! Map) {
          throw const FormatException('Local model entry is malformed.');
        }
        final model = Map<String, dynamic>.from(value);
        if (model['model_id'] is! String || (model['model_id'] as String).trim().isEmpty) {
          throw const FormatException('Local model identifier is missing.');
        }
        return model;
      }).toList(growable: false);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<List<Map<String, dynamic>>> listManagedGgufModels({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/models')).timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Managed model response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Managed model discovery failed: ${code?.toString() ?? 'HTTP_${response.statusCode}'}');
      }
      final rawModels = decoded['models'];
      if (rawModels is! List) throw const FormatException('Managed model response omitted models.');
      return rawModels.map((raw) {
        if (raw is! Map) throw const FormatException('Managed model entry is malformed.');
        final model = Map<String, dynamic>.from(raw);
        if (model['model_id'] is! String || (model['model_id'] as String).trim().isEmpty || model['path'] is! String || (model['path'] as String).trim().isEmpty) throw const FormatException('Managed model identity is missing.');
        return model;
      }).toList(growable: false);
    } finally { if (ownsClient) requestClient.close(); }
  }
  static Future<Map<String, dynamic>> pullOllamaModel({
    required String model,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (model.trim().isEmpty || model.trim().length > 200 || !consentGranted) {
      throw ArgumentError('Enter a model identifier and explicitly consent to downloading it.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/ollama/pull'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'model': model.trim(), 'consent_granted': true}),
          )
          .timeout(const Duration(minutes: 31));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Ollama pull response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Ollama model download failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'completed' ||
          decoded['model_id'] != model.trim() ||
          decoded['model_available'] != true) {
        throw const FormatException('Ollama pull response did not satisfy the download contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> generateWithLocalOllama({
    required String model,
    required String prompt,
    http.Client? client,
  }) async {
    if (model.trim().isEmpty || prompt.trim().isEmpty || prompt.length > 100000) {
      throw ArgumentError('Choose a model and enter a prompt of at most 100,000 characters.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/ollama/generate'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'model': model.trim(), 'prompt': prompt}),
          )
          .timeout(const Duration(seconds: 125));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Inference response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Local inference failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'completed' ||
          decoded['model_id'] != model.trim() ||
          decoded['response'] is! String ||
          decoded['generation_enabled'] != true) {
        throw const FormatException('Inference response did not satisfy the generation contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> generateWithLocalGGUF({
    required String modelPath,
    required String prompt,
    int maxTokens = 512,
    http.Client? client,
  }) async {
    if (modelPath.trim().isEmpty ||
        prompt.trim().isEmpty ||
        prompt.length > 100000 ||
        maxTokens < 1 ||
        maxTokens > 2048) {
      throw ArgumentError('Choose a GGUF file and enter a prompt; max tokens must be 1–2048.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/gguf/generate'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'model_path': modelPath.trim(),
              'prompt': prompt,
              'max_tokens': maxTokens,
            }),
          )
          .timeout(const Duration(minutes: 11));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('GGUF inference response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('GGUF inference failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'completed' ||
          decoded['model_path'] != modelPath.trim() ||
          decoded['response'] is! String ||
          decoded['generation_enabled'] != true ||
          decoded['model_loaded'] != true) {
        throw const FormatException('GGUF inference response did not satisfy the generation contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> reviewHuggingFaceArtifact({
    required String repoId,
    required String revision,
    required String filename,
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/hugging-face/review')
          .replace(queryParameters: {
        'repo_id': repoId.trim(),
        'revision': revision.trim(),
        'filename': filename.trim(),
      });
      final response = await requestClient.get(uri).timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Hugging Face review response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Hugging Face review failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['model_id'] != repoId.trim() ||
          decoded['revision'] != revision.trim() ||
          decoded['artifact_filename'] != filename.trim() ||
          decoded['expected_sha256'] is! String ||
          !_sha256Pattern.hasMatch(decoded['expected_sha256'] as String) ||
          decoded['review_metadata_complete'] is! bool) {
        throw const FormatException('Hugging Face review did not satisfy the pinned artifact contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> downloadHuggingFaceArtifact({
    required String repoId,
    required String revision,
    required String filename,
    required String expectedSha256,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit download consent is required.');
    }
    if (!_sha256Pattern.hasMatch(expectedSha256)) {
      throw const FormatException('A reviewed SHA-256 digest is required before download.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/hugging-face/download'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'repo_id': repoId.trim(),
              'revision': revision.trim(),
              'filename': filename.trim(),
              'expected_sha256': expectedSha256,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(minutes: 30));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Model download response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Model download failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'downloaded_and_digest_verified' ||
          decoded['sha256'] != expectedSha256 ||
          decoded['generation_enabled'] != false ||
          decoded['model_loaded'] != false ||
          decoded['installation_enabled'] != false) {
        throw const FormatException('Model download response did not satisfy the verified-download contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }


  static Future<List<Map<String, dynamic>>> searchHuggingFaceCatalog({
    required String query, int limit = 10, http.Client? client,
  }) async => _catalogListRequest('/hugging-face/catalog/search', {'q': query.trim(), 'limit': '$limit'}, client: client);

  static Future<Map<String, dynamic>> getHuggingFaceCatalogDetail({
    required String repoId, http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/hugging-face/catalog/detail')
          .replace(queryParameters: {'repo_id': repoId.trim()});
      final response = await requestClient.get(uri).timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Model detail response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Model detail unavailable: ${code?.toString() ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['model_id'] != repoId.trim() || decoded['revision'] is! String ||
          (decoded['revision'] as String).length != 40 || decoded['gguf_files'] is! List ||
          decoded['download_started'] != false || decoded['generation_enabled'] != false) {
        throw const FormatException('Model detail response violates the read-only catalog contract.');
      }
      return decoded;
    } finally { if (ownsClient) requestClient.close(); }
  }

  static Future<List<Map<String, dynamic>>> getModelRecommendations({
    String query = 'instruct', int limit = 8, http.Client? client,
  }) async => _catalogListRequest('/models/recommendations', {'q': query.trim(), 'limit': '$limit'}, client: client);

  static Future<List<Map<String, dynamic>>> searchOllamaCatalog({
    required String query, int limit = 10, http.Client? client,
  }) async => _catalogListRequest('/ollama/catalog/search', {'q': query.trim(), 'limit': '$limit'}, client: client);

  static Future<List<Map<String, dynamic>>> _catalogListRequest(
    String path, Map<String, String> query, {http.Client? client}
  ) async {
    if (query['q'] == null || query['q']!.trim().length < 2) {
      throw ArgumentError('Enter at least two characters to search the model catalog.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference$path')
          .replace(queryParameters: query);
      final response = await requestClient.get(uri).timeout(const Duration(seconds: 45));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Model catalog response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Model catalog unavailable: ${code?.toString() ?? 'HTTP_${response.statusCode}'}');
      }
      final models = decoded['models'];
      if (models is! List || decoded['download_started'] != false || decoded['generation_enabled'] != false) {
        throw const FormatException('Model catalog response violates the metadata-only contract.');
      }
      return models.map((raw) {
        if (raw is! Map) throw const FormatException('Model catalog entry is malformed.');
        final model = Map<String, dynamic>.from(raw);
        if (model['model_id'] is! String || (model['model_id'] as String).trim().isEmpty) {
          throw const FormatException('Model catalog entry omitted its identifier.');
        }
        return model;
      }).toList(growable: false);
    } finally { if (ownsClient) requestClient.close(); }
  }

  static Future<Map<String, dynamic>> setupRuntimeSecurityState({
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit runtime security-state setup consent is required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/security/setup'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'consent_granted': true}),
          )
          .timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime security setup response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime security setup failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'runtime_security_state_ready' ||
          decoded['trust_domain'] is! String ||
          decoded['created'] is! bool) {
        throw const FormatException('Runtime security setup response did not satisfy the contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> installRuntime({
    required String runtimeId,
    required String version,
    required String candidateFingerprint,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit runtime installation consent is required.');
    }
    if (runtimeId.trim().isEmpty ||
        version.trim().isEmpty ||
        !_sha256Pattern.hasMatch(candidateFingerprint)) {
      throw const FormatException('A reviewed runtime identity and install fingerprint are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/install'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'runtime_id': runtimeId.trim(),
              'version': version.trim(),
              'candidate_fingerprint': candidateFingerprint,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(minutes: 30));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime install response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime install failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'installed_and_activated' ||
          decoded['runtime_id'] != runtimeId.trim() ||
          decoded['version'] != version.trim() ||
          decoded['candidate_fingerprint'] != candidateFingerprint ||
          decoded['installation_enabled'] != true ||
          decoded['download_started'] != true) {
        throw const FormatException('Runtime install response did not satisfy the activation contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> startRuntimeInstallOperation({
    required String runtimeId,
    required String version,
    required String candidateFingerprint,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit runtime installation consent is required.');
    }
    if (runtimeId.trim().isEmpty ||
        version.trim().isEmpty ||
        !_sha256Pattern.hasMatch(candidateFingerprint)) {
      throw const FormatException('A reviewed runtime identity and install fingerprint are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/install/operations'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'runtime_id': runtimeId.trim(),
              'version': version.trim(),
              'candidate_fingerprint': candidateFingerprint,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime install operation response must be a JSON object.');
      }
      if (response.statusCode != 202) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime install could not start: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['operation_id'] is! String ||
          !_isUuid(decoded['operation_id'] as String) ||
          decoded['runtime_id'] != runtimeId.trim() ||
          decoded['version'] != version.trim() ||
          decoded['candidate_fingerprint'] != candidateFingerprint ||
          !const {'queued', 'running'}.contains(decoded['status'])) {
        throw const FormatException('Runtime install operation identity was invalid.');
      }
      _activeRuntimeInstallOperationId = decoded['operation_id'] as String;
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getRuntimeInstallOperation({
    required String operationId,
    http.Client? client,
  }) async {
    if (!_isUuid(operationId)) {
      throw const FormatException('Runtime install operation ID is invalid.');
    }
    final operation = await _runtimeInstallOperationRequest(
      'GET',
      '/runtime/install/operations/$operationId',
      operationId: operationId,
      client: client,
    );
    if (const {'completed', 'failed', 'cancelled'}.contains(operation['status'])) {
      clearRuntimeInstallOperation(operationId: operationId);
    }
    return operation;
  }

  static Future<Map<String, dynamic>> cancelRuntimeInstallOperation({
    required String operationId,
    http.Client? client,
  }) async {
    if (!_isUuid(operationId)) {
      throw const FormatException('Runtime install operation ID is invalid.');
    }
    return _runtimeInstallOperationRequest(
      'POST',
      '/runtime/install/operations/$operationId/cancel',
      operationId: operationId,
      client: client,
    );
  }

  static bool _isUuid(String value) => RegExp(
        r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$',
      ).hasMatch(value);

  static Future<Map<String, dynamic>> _runtimeInstallOperationRequest(
    String method,
    String path, {
    required String operationId,
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference$path');
      final response = method == 'POST'
          ? await requestClient.post(uri).timeout(const Duration(seconds: 10))
          : await requestClient.get(uri).timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime install operation response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime install operation request failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      const validStatuses = {'queued', 'running', 'completed', 'failed', 'cancelled'};
      const validStages = {'queued', 'validating', 'downloading', 'staging', 'activating', 'complete', 'failed', 'cancelled'};
      if (decoded['operation_id'] != operationId ||
          !validStatuses.contains(decoded['status']) ||
          !validStages.contains(decoded['stage']) ||
          decoded['completed'] is! int ||
          decoded['total'] is! int ||
          (decoded['completed'] as int) < 0 ||
          (decoded['total'] as int) < 0) {
        throw const FormatException('Runtime install operation status did not satisfy the contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getManagedStorageStatus({
    http.Client? client,
  }) async {
    return _managedStorageRequest('GET', '/storage/status', client: client);
  }

  static Future<Map<String, dynamic>> setupManagedStorage({
    http.Client? client,
  }) async {
    return _managedStorageRequest('POST', '/storage/setup', client: client);
  }

  static Future<Map<String, dynamic>> _managedStorageRequest(
    String method,
    String path, {
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference$path');
      final response = method == 'POST'
          ? await requestClient.post(uri).timeout(const Duration(seconds: 15))
          : await requestClient.get(uri).timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Managed storage response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Managed storage operation failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getStatus({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(_statusUri)
          .timeout(const Duration(seconds: 5));
      if (response.statusCode != 200) {
        throw Exception('Native inference status returned HTTP ${response.statusCode}.');
      }
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Native inference status response must be a JSON object.');
      }
      if (decoded['runtime'] is! Map || decoded['system'] is! Map) {
        throw const FormatException('Native inference status is missing runtime or system details.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  // Keeps the opaque operation identity while screens are replaced during navigation.
  // This is process-lifetime recovery only; it is not durable across an app restart.
  static String? _activeRuntimeInstallOperationId;

  static String? get activeRuntimeInstallOperationId =>
      _activeRuntimeInstallOperationId;

  static void clearRuntimeInstallOperation({String? operationId}) {
    if (operationId == null || _activeRuntimeInstallOperationId == operationId) {
      _activeRuntimeInstallOperationId = null;
    }
  }

  static Future<Map<String, dynamic>?> getLatestRuntimeInstallOperation({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/install/operations/latest')).timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Latest runtime operation response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        final errorCode = code?.toString() ?? 'HTTP_${response.statusCode}';
        throw Exception('Could not recover runtime operation: $errorCode');
      }
      final raw = decoded['operation'];
      if (raw == null) return null;
      if (raw is! Map) throw const FormatException('Latest runtime operation is malformed.');
      final operation = Map<String, dynamic>.from(raw);
      final id = operation['operation_id'];
      const statuses = {'queued', 'running', 'completed', 'failed', 'cancelled'};
      const stages = {'queued', 'validating', 'downloading', 'staging', 'activating', 'complete', 'failed', 'cancelled'};
      if (id is! String || !_isUuid(id) || !statuses.contains(operation['status']) || !stages.contains(operation['stage']) || operation['completed'] is! int || operation['total'] is! int || (operation['completed'] as int) < 0 || (operation['total'] as int) < 0) throw const FormatException('Latest runtime operation status is invalid.');
      if (!const {'completed', 'failed', 'cancelled'}.contains(operation['status'])) _activeRuntimeInstallOperationId = id;
      return operation;
    } finally { if (ownsClient) requestClient.close(); }
  }

}
);

  static Future<Map<String, dynamic>> getRuntimeSetupDiagnostics({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse(
        'http://127.0.0.1:8765/api/v1/native-inference/runtime-setup/diagnostics',
      )).timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime setup diagnostics must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime setup diagnostics failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      final tools = decoded['build_tools'];
      final trust = decoded['runtime_trust'];
      if (tools is! Map || trust is! Map ||
          trust['runtime_ready'] != false ||
          trust['signature_verified'] != false ||
          trust['artifact_digest_verified'] != false ||
          trust['real_inference_verified'] != false) {
        throw const FormatException('Runtime setup diagnostics violated the fail-closed contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> discoverOfficialRuntimeSources({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse(
        'http://127.0.0.1:8765/api/v1/native-inference/runtime-catalog/official-sources',
      )).timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Official runtime discovery response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Official runtime discovery failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['install_authorized'] != false ||
          decoded['generation_enabled'] != false ||
          decoded['candidates'] is! List) {
        throw const FormatException('Official runtime discovery must remain non-installable.');
      }
      for (final raw in decoded['candidates'] as List) {
        if (raw is! Map || raw['installable'] != false ||
            raw['trust_tier'] != 'official_source_unverified_artifact') {
          throw const FormatException('Official source candidate violated the untrusted discovery contract.');
        }
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> installRuntimeBuildTools({
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit consent is required to install build tools.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.post(
        Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/build-tools/install'),
        headers: const {'content-type': 'application/json'},
        body: jsonEncode({'consent_granted': true}),
      ).timeout(const Duration(minutes: 31));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Build tools install response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Build tools setup failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['runtime_installed'] != false ||
          decoded['runtime_trusted'] != false ||
          decoded['runtime_ready'] != false) {
        throw const FormatException('Build tools setup must not claim runtime readiness.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> buildRuntimeFromSource({
    required String sourceRevision,
    required String backend,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!RegExp(r'^(?:[0-9a-f]{40}|[0-9a-f]{64})
  static Future<Map<String, dynamic>> checkRuntimeCatalog({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(_catalogUri)
          .timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime catalog response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime catalog check unavailable: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'verified' ||
          decoded['manifest_sequence'] is! int ||
          (decoded['manifest_sequence'] as int) < 1 ||
          decoded['manifest_sha256'] is! String ||
          !_sha256Pattern.hasMatch(decoded['manifest_sha256'] as String) ||
          decoded['candidates'] is! List) {
        throw const FormatException('Runtime catalog response did not satisfy the verification contract.');
      }
      final candidates = decoded['candidates'] as List;
      final rawRejectedCandidates = decoded['rejected_candidates'];
      if (rawRejectedCandidates != null) {
        if (rawRejectedCandidates is! List) {
          throw const FormatException('Runtime catalog rejected_candidates must be a list.');
        }
        for (final rawRejected in rawRejectedCandidates) {
          if (rawRejected is! Map) {
            throw const FormatException('Runtime catalog rejection entry is malformed.');
          }
          final rejected = Map<String, dynamic>.from(rawRejected);
          const rejectionStrings = [
            'runtime_id',
            'version',
            'os',
            'architecture',
            'backend',
            'abi',
          ];
          final reasons = rejected['reason_codes'];
          if (rejectionStrings.any((key) =>
                  rejected[key] is! String ||
                  (rejected[key] as String).trim().isEmpty) ||
              reasons is! List ||
              reasons.isEmpty ||
              reasons.any((reason) => reason is! String || reason.trim().isEmpty)) {
            throw const FormatException('Runtime catalog rejection entry is missing identity or reasons.');
          }
        }
      }
      for (final rawCandidate in candidates) {
        if (rawCandidate is! Map) {
          throw const FormatException('Runtime catalog contains a malformed candidate.');
        }
        final candidate = Map<String, dynamic>.from(rawCandidate);
        const requiredStrings = [
          'runtime_id',
          'version',
          'os',
          'architecture',
          'backend',
          'abi',
          'url',
          'sha256',
          'candidate_fingerprint',
        ];
        if (requiredStrings.any((key) =>
                candidate[key] is! String ||
                (candidate[key] as String).trim().isEmpty) ||
            !_sha256Pattern.hasMatch(candidate['sha256'] as String) ||
            !_sha256Pattern.hasMatch(candidate['candidate_fingerprint'] as String) ||
            candidate['size_bytes'] is! int ||
            (candidate['size_bytes'] as int) < 1 ||
            (candidate['review_metadata_complete'] != null &&
                candidate['review_metadata_complete'] is! bool)) {
          throw const FormatException('Runtime catalog candidate is missing required identity fields.');
        }
        for (final key in [
          'license_id',
          'source_url',
          'provenance_url',
          'source_revision',
        ]) {
          final value = candidate[key];
          if (value != null && (value is! String || value.trim().isEmpty)) {
            throw FormatException('Runtime catalog candidate has invalid $key metadata.');
          }
        }
        for (final key in ['source_url', 'provenance_url']) {
          final value = candidate[key];
          if (value is String) {
            final uri = Uri.tryParse(value);
            if (uri == null ||
                uri.scheme != 'https' ||
                uri.host.isEmpty ||
                uri.userInfo.isNotEmpty ||
                uri.hasFragment ||
                (uri.hasPort && uri.port != 443)) {
              throw FormatException('Runtime catalog candidate has an unsafe $key URL.');
            }
          }
        }
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<List<Map<String, dynamic>>> listLocalOllamaModels({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/ollama/models'))
          .timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Local model response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Local model discovery failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      final models = decoded['models'];
      if (models is! List) {
        throw const FormatException('Local model response omitted models.');
      }
      return models.map((value) {
        if (value is! Map) {
          throw const FormatException('Local model entry is malformed.');
        }
        final model = Map<String, dynamic>.from(value);
        if (model['model_id'] is! String || (model['model_id'] as String).trim().isEmpty) {
          throw const FormatException('Local model identifier is missing.');
        }
        return model;
      }).toList(growable: false);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<List<Map<String, dynamic>>> listManagedGgufModels({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/models')).timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Managed model response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Managed model discovery failed: ${code?.toString() ?? 'HTTP_${response.statusCode}'}');
      }
      final rawModels = decoded['models'];
      if (rawModels is! List) throw const FormatException('Managed model response omitted models.');
      return rawModels.map((raw) {
        if (raw is! Map) throw const FormatException('Managed model entry is malformed.');
        final model = Map<String, dynamic>.from(raw);
        if (model['model_id'] is! String || (model['model_id'] as String).trim().isEmpty || model['path'] is! String || (model['path'] as String).trim().isEmpty) throw const FormatException('Managed model identity is missing.');
        return model;
      }).toList(growable: false);
    } finally { if (ownsClient) requestClient.close(); }
  }
  static Future<Map<String, dynamic>> pullOllamaModel({
    required String model,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (model.trim().isEmpty || model.trim().length > 200 || !consentGranted) {
      throw ArgumentError('Enter a model identifier and explicitly consent to downloading it.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/ollama/pull'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'model': model.trim(), 'consent_granted': true}),
          )
          .timeout(const Duration(minutes: 31));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Ollama pull response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Ollama model download failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'completed' ||
          decoded['model_id'] != model.trim() ||
          decoded['model_available'] != true) {
        throw const FormatException('Ollama pull response did not satisfy the download contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> generateWithLocalOllama({
    required String model,
    required String prompt,
    http.Client? client,
  }) async {
    if (model.trim().isEmpty || prompt.trim().isEmpty || prompt.length > 100000) {
      throw ArgumentError('Choose a model and enter a prompt of at most 100,000 characters.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/ollama/generate'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'model': model.trim(), 'prompt': prompt}),
          )
          .timeout(const Duration(seconds: 125));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Inference response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Local inference failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'completed' ||
          decoded['model_id'] != model.trim() ||
          decoded['response'] is! String ||
          decoded['generation_enabled'] != true) {
        throw const FormatException('Inference response did not satisfy the generation contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> generateWithLocalGGUF({
    required String modelPath,
    required String prompt,
    int maxTokens = 512,
    http.Client? client,
  }) async {
    if (modelPath.trim().isEmpty ||
        prompt.trim().isEmpty ||
        prompt.length > 100000 ||
        maxTokens < 1 ||
        maxTokens > 2048) {
      throw ArgumentError('Choose a GGUF file and enter a prompt; max tokens must be 1–2048.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/gguf/generate'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'model_path': modelPath.trim(),
              'prompt': prompt,
              'max_tokens': maxTokens,
            }),
          )
          .timeout(const Duration(minutes: 11));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('GGUF inference response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('GGUF inference failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'completed' ||
          decoded['model_path'] != modelPath.trim() ||
          decoded['response'] is! String ||
          decoded['generation_enabled'] != true ||
          decoded['model_loaded'] != true) {
        throw const FormatException('GGUF inference response did not satisfy the generation contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> reviewHuggingFaceArtifact({
    required String repoId,
    required String revision,
    required String filename,
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/hugging-face/review')
          .replace(queryParameters: {
        'repo_id': repoId.trim(),
        'revision': revision.trim(),
        'filename': filename.trim(),
      });
      final response = await requestClient.get(uri).timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Hugging Face review response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Hugging Face review failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['model_id'] != repoId.trim() ||
          decoded['revision'] != revision.trim() ||
          decoded['artifact_filename'] != filename.trim() ||
          decoded['expected_sha256'] is! String ||
          !_sha256Pattern.hasMatch(decoded['expected_sha256'] as String) ||
          decoded['review_metadata_complete'] is! bool) {
        throw const FormatException('Hugging Face review did not satisfy the pinned artifact contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> downloadHuggingFaceArtifact({
    required String repoId,
    required String revision,
    required String filename,
    required String expectedSha256,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit download consent is required.');
    }
    if (!_sha256Pattern.hasMatch(expectedSha256)) {
      throw const FormatException('A reviewed SHA-256 digest is required before download.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/hugging-face/download'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'repo_id': repoId.trim(),
              'revision': revision.trim(),
              'filename': filename.trim(),
              'expected_sha256': expectedSha256,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(minutes: 30));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Model download response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Model download failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'downloaded_and_digest_verified' ||
          decoded['sha256'] != expectedSha256 ||
          decoded['generation_enabled'] != false ||
          decoded['model_loaded'] != false ||
          decoded['installation_enabled'] != false) {
        throw const FormatException('Model download response did not satisfy the verified-download contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }


  static Future<List<Map<String, dynamic>>> searchHuggingFaceCatalog({
    required String query, int limit = 10, http.Client? client,
  }) async => _catalogListRequest('/hugging-face/catalog/search', {'q': query.trim(), 'limit': '$limit'}, client: client);

  static Future<Map<String, dynamic>> getHuggingFaceCatalogDetail({
    required String repoId, http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/hugging-face/catalog/detail')
          .replace(queryParameters: {'repo_id': repoId.trim()});
      final response = await requestClient.get(uri).timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Model detail response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Model detail unavailable: ${code?.toString() ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['model_id'] != repoId.trim() || decoded['revision'] is! String ||
          (decoded['revision'] as String).length != 40 || decoded['gguf_files'] is! List ||
          decoded['download_started'] != false || decoded['generation_enabled'] != false) {
        throw const FormatException('Model detail response violates the read-only catalog contract.');
      }
      return decoded;
    } finally { if (ownsClient) requestClient.close(); }
  }

  static Future<List<Map<String, dynamic>>> getModelRecommendations({
    String query = 'instruct', int limit = 8, http.Client? client,
  }) async => _catalogListRequest('/models/recommendations', {'q': query.trim(), 'limit': '$limit'}, client: client);

  static Future<List<Map<String, dynamic>>> searchOllamaCatalog({
    required String query, int limit = 10, http.Client? client,
  }) async => _catalogListRequest('/ollama/catalog/search', {'q': query.trim(), 'limit': '$limit'}, client: client);

  static Future<List<Map<String, dynamic>>> _catalogListRequest(
    String path, Map<String, String> query, {http.Client? client}
  ) async {
    if (query['q'] == null || query['q']!.trim().length < 2) {
      throw ArgumentError('Enter at least two characters to search the model catalog.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference$path')
          .replace(queryParameters: query);
      final response = await requestClient.get(uri).timeout(const Duration(seconds: 45));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Model catalog response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Model catalog unavailable: ${code?.toString() ?? 'HTTP_${response.statusCode}'}');
      }
      final models = decoded['models'];
      if (models is! List || decoded['download_started'] != false || decoded['generation_enabled'] != false) {
        throw const FormatException('Model catalog response violates the metadata-only contract.');
      }
      return models.map((raw) {
        if (raw is! Map) throw const FormatException('Model catalog entry is malformed.');
        final model = Map<String, dynamic>.from(raw);
        if (model['model_id'] is! String || (model['model_id'] as String).trim().isEmpty) {
          throw const FormatException('Model catalog entry omitted its identifier.');
        }
        return model;
      }).toList(growable: false);
    } finally { if (ownsClient) requestClient.close(); }
  }

  static Future<Map<String, dynamic>> setupRuntimeSecurityState({
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit runtime security-state setup consent is required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/security/setup'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'consent_granted': true}),
          )
          .timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime security setup response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime security setup failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'runtime_security_state_ready' ||
          decoded['trust_domain'] is! String ||
          decoded['created'] is! bool) {
        throw const FormatException('Runtime security setup response did not satisfy the contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> installRuntime({
    required String runtimeId,
    required String version,
    required String candidateFingerprint,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit runtime installation consent is required.');
    }
    if (runtimeId.trim().isEmpty ||
        version.trim().isEmpty ||
        !_sha256Pattern.hasMatch(candidateFingerprint)) {
      throw const FormatException('A reviewed runtime identity and install fingerprint are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/install'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'runtime_id': runtimeId.trim(),
              'version': version.trim(),
              'candidate_fingerprint': candidateFingerprint,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(minutes: 30));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime install response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime install failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'installed_and_activated' ||
          decoded['runtime_id'] != runtimeId.trim() ||
          decoded['version'] != version.trim() ||
          decoded['candidate_fingerprint'] != candidateFingerprint ||
          decoded['installation_enabled'] != true ||
          decoded['download_started'] != true) {
        throw const FormatException('Runtime install response did not satisfy the activation contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> startRuntimeInstallOperation({
    required String runtimeId,
    required String version,
    required String candidateFingerprint,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit runtime installation consent is required.');
    }
    if (runtimeId.trim().isEmpty ||
        version.trim().isEmpty ||
        !_sha256Pattern.hasMatch(candidateFingerprint)) {
      throw const FormatException('A reviewed runtime identity and install fingerprint are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/install/operations'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'runtime_id': runtimeId.trim(),
              'version': version.trim(),
              'candidate_fingerprint': candidateFingerprint,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime install operation response must be a JSON object.');
      }
      if (response.statusCode != 202) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime install could not start: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['operation_id'] is! String ||
          !_isUuid(decoded['operation_id'] as String) ||
          decoded['runtime_id'] != runtimeId.trim() ||
          decoded['version'] != version.trim() ||
          decoded['candidate_fingerprint'] != candidateFingerprint ||
          !const {'queued', 'running'}.contains(decoded['status'])) {
        throw const FormatException('Runtime install operation identity was invalid.');
      }
      _activeRuntimeInstallOperationId = decoded['operation_id'] as String;
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getRuntimeInstallOperation({
    required String operationId,
    http.Client? client,
  }) async {
    if (!_isUuid(operationId)) {
      throw const FormatException('Runtime install operation ID is invalid.');
    }
    final operation = await _runtimeInstallOperationRequest(
      'GET',
      '/runtime/install/operations/$operationId',
      operationId: operationId,
      client: client,
    );
    if (const {'completed', 'failed', 'cancelled'}.contains(operation['status'])) {
      clearRuntimeInstallOperation(operationId: operationId);
    }
    return operation;
  }

  static Future<Map<String, dynamic>> cancelRuntimeInstallOperation({
    required String operationId,
    http.Client? client,
  }) async {
    if (!_isUuid(operationId)) {
      throw const FormatException('Runtime install operation ID is invalid.');
    }
    return _runtimeInstallOperationRequest(
      'POST',
      '/runtime/install/operations/$operationId/cancel',
      operationId: operationId,
      client: client,
    );
  }

  static bool _isUuid(String value) => RegExp(
        r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$',
      ).hasMatch(value);

  static Future<Map<String, dynamic>> _runtimeInstallOperationRequest(
    String method,
    String path, {
    required String operationId,
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference$path');
      final response = method == 'POST'
          ? await requestClient.post(uri).timeout(const Duration(seconds: 10))
          : await requestClient.get(uri).timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime install operation response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime install operation request failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      const validStatuses = {'queued', 'running', 'completed', 'failed', 'cancelled'};
      const validStages = {'queued', 'validating', 'downloading', 'staging', 'activating', 'complete', 'failed', 'cancelled'};
      if (decoded['operation_id'] != operationId ||
          !validStatuses.contains(decoded['status']) ||
          !validStages.contains(decoded['stage']) ||
          decoded['completed'] is! int ||
          decoded['total'] is! int ||
          (decoded['completed'] as int) < 0 ||
          (decoded['total'] as int) < 0) {
        throw const FormatException('Runtime install operation status did not satisfy the contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getManagedStorageStatus({
    http.Client? client,
  }) async {
    return _managedStorageRequest('GET', '/storage/status', client: client);
  }

  static Future<Map<String, dynamic>> setupManagedStorage({
    http.Client? client,
  }) async {
    return _managedStorageRequest('POST', '/storage/setup', client: client);
  }

  static Future<Map<String, dynamic>> _managedStorageRequest(
    String method,
    String path, {
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference$path');
      final response = method == 'POST'
          ? await requestClient.post(uri).timeout(const Duration(seconds: 15))
          : await requestClient.get(uri).timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Managed storage response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Managed storage operation failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getStatus({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(_statusUri)
          .timeout(const Duration(seconds: 5));
      if (response.statusCode != 200) {
        throw Exception('Native inference status returned HTTP ${response.statusCode}.');
      }
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Native inference status response must be a JSON object.');
      }
      if (decoded['runtime'] is! Map || decoded['system'] is! Map) {
        throw const FormatException('Native inference status is missing runtime or system details.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  // Keeps the opaque operation identity while screens are replaced during navigation.
  // This is process-lifetime recovery only; it is not durable across an app restart.
  static String? _activeRuntimeInstallOperationId;

  static String? get activeRuntimeInstallOperationId =>
      _activeRuntimeInstallOperationId;

  static void clearRuntimeInstallOperation({String? operationId}) {
    if (operationId == null || _activeRuntimeInstallOperationId == operationId) {
      _activeRuntimeInstallOperationId = null;
    }
  }

  static Future<Map<String, dynamic>?> getLatestRuntimeInstallOperation({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/install/operations/latest')).timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Latest runtime operation response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        final errorCode = code?.toString() ?? 'HTTP_${response.statusCode}';
        throw Exception('Could not recover runtime operation: $errorCode');
      }
      final raw = decoded['operation'];
      if (raw == null) return null;
      if (raw is! Map) throw const FormatException('Latest runtime operation is malformed.');
      final operation = Map<String, dynamic>.from(raw);
      final id = operation['operation_id'];
      const statuses = {'queued', 'running', 'completed', 'failed', 'cancelled'};
      const stages = {'queued', 'validating', 'downloading', 'staging', 'activating', 'complete', 'failed', 'cancelled'};
      if (id is! String || !_isUuid(id) || !statuses.contains(operation['status']) || !stages.contains(operation['stage']) || operation['completed'] is! int || operation['total'] is! int || (operation['completed'] as int) < 0 || (operation['total'] as int) < 0) throw const FormatException('Latest runtime operation status is invalid.');
      if (!const {'completed', 'failed', 'cancelled'}.contains(operation['status'])) _activeRuntimeInstallOperationId = id;
      return operation;
    } finally { if (ownsClient) requestClient.close(); }
  }

}
).hasMatch(sourceRevision) ||
        !const {'cpu', 'metal', 'cuda', 'vulkan'}.contains(backend) ||
        !consentGranted) {
      throw ArgumentError('An immutable source revision, supported backend, and explicit consent are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.post(
        Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/build/source'),
        headers: const {'content-type': 'application/json'},
        body: jsonEncode({
          'source_revision': sourceRevision,
          'backend': backend,
          'consent_granted': true,
        }),
      ).timeout(const Duration(hours: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime source build response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime source build failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'built_untrusted_candidate' ||
          decoded['installable'] != false ||
          decoded['runtime_trusted'] != false ||
          decoded['runtime_ready'] != false) {
        throw const FormatException('Source build response violated the untrusted-candidate contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> checkRuntimeCatalog({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(_catalogUri)
          .timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime catalog response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime catalog check unavailable: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'verified' ||
          decoded['manifest_sequence'] is! int ||
          (decoded['manifest_sequence'] as int) < 1 ||
          decoded['manifest_sha256'] is! String ||
          !_sha256Pattern.hasMatch(decoded['manifest_sha256'] as String) ||
          decoded['candidates'] is! List) {
        throw const FormatException('Runtime catalog response did not satisfy the verification contract.');
      }
      final candidates = decoded['candidates'] as List;
      final rawRejectedCandidates = decoded['rejected_candidates'];
      if (rawRejectedCandidates != null) {
        if (rawRejectedCandidates is! List) {
          throw const FormatException('Runtime catalog rejected_candidates must be a list.');
        }
        for (final rawRejected in rawRejectedCandidates) {
          if (rawRejected is! Map) {
            throw const FormatException('Runtime catalog rejection entry is malformed.');
          }
          final rejected = Map<String, dynamic>.from(rawRejected);
          const rejectionStrings = [
            'runtime_id',
            'version',
            'os',
            'architecture',
            'backend',
            'abi',
          ];
          final reasons = rejected['reason_codes'];
          if (rejectionStrings.any((key) =>
                  rejected[key] is! String ||
                  (rejected[key] as String).trim().isEmpty) ||
              reasons is! List ||
              reasons.isEmpty ||
              reasons.any((reason) => reason is! String || reason.trim().isEmpty)) {
            throw const FormatException('Runtime catalog rejection entry is missing identity or reasons.');
          }
        }
      }
      for (final rawCandidate in candidates) {
        if (rawCandidate is! Map) {
          throw const FormatException('Runtime catalog contains a malformed candidate.');
        }
        final candidate = Map<String, dynamic>.from(rawCandidate);
        const requiredStrings = [
          'runtime_id',
          'version',
          'os',
          'architecture',
          'backend',
          'abi',
          'url',
          'sha256',
          'candidate_fingerprint',
        ];
        if (requiredStrings.any((key) =>
                candidate[key] is! String ||
                (candidate[key] as String).trim().isEmpty) ||
            !_sha256Pattern.hasMatch(candidate['sha256'] as String) ||
            !_sha256Pattern.hasMatch(candidate['candidate_fingerprint'] as String) ||
            candidate['size_bytes'] is! int ||
            (candidate['size_bytes'] as int) < 1 ||
            (candidate['review_metadata_complete'] != null &&
                candidate['review_metadata_complete'] is! bool)) {
          throw const FormatException('Runtime catalog candidate is missing required identity fields.');
        }
        for (final key in [
          'license_id',
          'source_url',
          'provenance_url',
          'source_revision',
        ]) {
          final value = candidate[key];
          if (value != null && (value is! String || value.trim().isEmpty)) {
            throw FormatException('Runtime catalog candidate has invalid $key metadata.');
          }
        }
        for (final key in ['source_url', 'provenance_url']) {
          final value = candidate[key];
          if (value is String) {
            final uri = Uri.tryParse(value);
            if (uri == null ||
                uri.scheme != 'https' ||
                uri.host.isEmpty ||
                uri.userInfo.isNotEmpty ||
                uri.hasFragment ||
                (uri.hasPort && uri.port != 443)) {
              throw FormatException('Runtime catalog candidate has an unsafe $key URL.');
            }
          }
        }
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<List<Map<String, dynamic>>> listLocalOllamaModels({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/ollama/models'))
          .timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Local model response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Local model discovery failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      final models = decoded['models'];
      if (models is! List) {
        throw const FormatException('Local model response omitted models.');
      }
      return models.map((value) {
        if (value is! Map) {
          throw const FormatException('Local model entry is malformed.');
        }
        final model = Map<String, dynamic>.from(value);
        if (model['model_id'] is! String || (model['model_id'] as String).trim().isEmpty) {
          throw const FormatException('Local model identifier is missing.');
        }
        return model;
      }).toList(growable: false);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<List<Map<String, dynamic>>> listManagedGgufModels({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/models')).timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Managed model response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Managed model discovery failed: ${code?.toString() ?? 'HTTP_${response.statusCode}'}');
      }
      final rawModels = decoded['models'];
      if (rawModels is! List) throw const FormatException('Managed model response omitted models.');
      return rawModels.map((raw) {
        if (raw is! Map) throw const FormatException('Managed model entry is malformed.');
        final model = Map<String, dynamic>.from(raw);
        if (model['model_id'] is! String || (model['model_id'] as String).trim().isEmpty || model['path'] is! String || (model['path'] as String).trim().isEmpty) throw const FormatException('Managed model identity is missing.');
        return model;
      }).toList(growable: false);
    } finally { if (ownsClient) requestClient.close(); }
  }
  static Future<Map<String, dynamic>> pullOllamaModel({
    required String model,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (model.trim().isEmpty || model.trim().length > 200 || !consentGranted) {
      throw ArgumentError('Enter a model identifier and explicitly consent to downloading it.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/ollama/pull'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'model': model.trim(), 'consent_granted': true}),
          )
          .timeout(const Duration(minutes: 31));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Ollama pull response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Ollama model download failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'completed' ||
          decoded['model_id'] != model.trim() ||
          decoded['model_available'] != true) {
        throw const FormatException('Ollama pull response did not satisfy the download contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> generateWithLocalOllama({
    required String model,
    required String prompt,
    http.Client? client,
  }) async {
    if (model.trim().isEmpty || prompt.trim().isEmpty || prompt.length > 100000) {
      throw ArgumentError('Choose a model and enter a prompt of at most 100,000 characters.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/ollama/generate'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'model': model.trim(), 'prompt': prompt}),
          )
          .timeout(const Duration(seconds: 125));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Inference response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Local inference failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'completed' ||
          decoded['model_id'] != model.trim() ||
          decoded['response'] is! String ||
          decoded['generation_enabled'] != true) {
        throw const FormatException('Inference response did not satisfy the generation contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> generateWithLocalGGUF({
    required String modelPath,
    required String prompt,
    int maxTokens = 512,
    http.Client? client,
  }) async {
    if (modelPath.trim().isEmpty ||
        prompt.trim().isEmpty ||
        prompt.length > 100000 ||
        maxTokens < 1 ||
        maxTokens > 2048) {
      throw ArgumentError('Choose a GGUF file and enter a prompt; max tokens must be 1–2048.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/gguf/generate'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'model_path': modelPath.trim(),
              'prompt': prompt,
              'max_tokens': maxTokens,
            }),
          )
          .timeout(const Duration(minutes: 11));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('GGUF inference response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('GGUF inference failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'completed' ||
          decoded['model_path'] != modelPath.trim() ||
          decoded['response'] is! String ||
          decoded['generation_enabled'] != true ||
          decoded['model_loaded'] != true) {
        throw const FormatException('GGUF inference response did not satisfy the generation contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> reviewHuggingFaceArtifact({
    required String repoId,
    required String revision,
    required String filename,
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/hugging-face/review')
          .replace(queryParameters: {
        'repo_id': repoId.trim(),
        'revision': revision.trim(),
        'filename': filename.trim(),
      });
      final response = await requestClient.get(uri).timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Hugging Face review response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Hugging Face review failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['model_id'] != repoId.trim() ||
          decoded['revision'] != revision.trim() ||
          decoded['artifact_filename'] != filename.trim() ||
          decoded['expected_sha256'] is! String ||
          !_sha256Pattern.hasMatch(decoded['expected_sha256'] as String) ||
          decoded['review_metadata_complete'] is! bool) {
        throw const FormatException('Hugging Face review did not satisfy the pinned artifact contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> downloadHuggingFaceArtifact({
    required String repoId,
    required String revision,
    required String filename,
    required String expectedSha256,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit download consent is required.');
    }
    if (!_sha256Pattern.hasMatch(expectedSha256)) {
      throw const FormatException('A reviewed SHA-256 digest is required before download.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/hugging-face/download'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'repo_id': repoId.trim(),
              'revision': revision.trim(),
              'filename': filename.trim(),
              'expected_sha256': expectedSha256,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(minutes: 30));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Model download response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Model download failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'downloaded_and_digest_verified' ||
          decoded['sha256'] != expectedSha256 ||
          decoded['generation_enabled'] != false ||
          decoded['model_loaded'] != false ||
          decoded['installation_enabled'] != false) {
        throw const FormatException('Model download response did not satisfy the verified-download contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }


  static Future<List<Map<String, dynamic>>> searchHuggingFaceCatalog({
    required String query, int limit = 10, http.Client? client,
  }) async => _catalogListRequest('/hugging-face/catalog/search', {'q': query.trim(), 'limit': '$limit'}, client: client);

  static Future<Map<String, dynamic>> getHuggingFaceCatalogDetail({
    required String repoId, http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/hugging-face/catalog/detail')
          .replace(queryParameters: {'repo_id': repoId.trim()});
      final response = await requestClient.get(uri).timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Model detail response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Model detail unavailable: ${code?.toString() ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['model_id'] != repoId.trim() || decoded['revision'] is! String ||
          (decoded['revision'] as String).length != 40 || decoded['gguf_files'] is! List ||
          decoded['download_started'] != false || decoded['generation_enabled'] != false) {
        throw const FormatException('Model detail response violates the read-only catalog contract.');
      }
      return decoded;
    } finally { if (ownsClient) requestClient.close(); }
  }

  static Future<List<Map<String, dynamic>>> getModelRecommendations({
    String query = 'instruct', int limit = 8, http.Client? client,
  }) async => _catalogListRequest('/models/recommendations', {'q': query.trim(), 'limit': '$limit'}, client: client);

  static Future<List<Map<String, dynamic>>> searchOllamaCatalog({
    required String query, int limit = 10, http.Client? client,
  }) async => _catalogListRequest('/ollama/catalog/search', {'q': query.trim(), 'limit': '$limit'}, client: client);

  static Future<List<Map<String, dynamic>>> _catalogListRequest(
    String path, Map<String, String> query, {http.Client? client}
  ) async {
    if (query['q'] == null || query['q']!.trim().length < 2) {
      throw ArgumentError('Enter at least two characters to search the model catalog.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference$path')
          .replace(queryParameters: query);
      final response = await requestClient.get(uri).timeout(const Duration(seconds: 45));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Model catalog response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Model catalog unavailable: ${code?.toString() ?? 'HTTP_${response.statusCode}'}');
      }
      final models = decoded['models'];
      if (models is! List || decoded['download_started'] != false || decoded['generation_enabled'] != false) {
        throw const FormatException('Model catalog response violates the metadata-only contract.');
      }
      return models.map((raw) {
        if (raw is! Map) throw const FormatException('Model catalog entry is malformed.');
        final model = Map<String, dynamic>.from(raw);
        if (model['model_id'] is! String || (model['model_id'] as String).trim().isEmpty) {
          throw const FormatException('Model catalog entry omitted its identifier.');
        }
        return model;
      }).toList(growable: false);
    } finally { if (ownsClient) requestClient.close(); }
  }

  static Future<Map<String, dynamic>> setupRuntimeSecurityState({
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit runtime security-state setup consent is required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/security/setup'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({'consent_granted': true}),
          )
          .timeout(const Duration(seconds: 15));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime security setup response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime security setup failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'runtime_security_state_ready' ||
          decoded['trust_domain'] is! String ||
          decoded['created'] is! bool) {
        throw const FormatException('Runtime security setup response did not satisfy the contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> installRuntime({
    required String runtimeId,
    required String version,
    required String candidateFingerprint,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit runtime installation consent is required.');
    }
    if (runtimeId.trim().isEmpty ||
        version.trim().isEmpty ||
        !_sha256Pattern.hasMatch(candidateFingerprint)) {
      throw const FormatException('A reviewed runtime identity and install fingerprint are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/install'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'runtime_id': runtimeId.trim(),
              'version': version.trim(),
              'candidate_fingerprint': candidateFingerprint,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(minutes: 30));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime install response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime install failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['status'] != 'installed_and_activated' ||
          decoded['runtime_id'] != runtimeId.trim() ||
          decoded['version'] != version.trim() ||
          decoded['candidate_fingerprint'] != candidateFingerprint ||
          decoded['installation_enabled'] != true ||
          decoded['download_started'] != true) {
        throw const FormatException('Runtime install response did not satisfy the activation contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> startRuntimeInstallOperation({
    required String runtimeId,
    required String version,
    required String candidateFingerprint,
    required bool consentGranted,
    http.Client? client,
  }) async {
    if (!consentGranted) {
      throw ArgumentError('Explicit runtime installation consent is required.');
    }
    if (runtimeId.trim().isEmpty ||
        version.trim().isEmpty ||
        !_sha256Pattern.hasMatch(candidateFingerprint)) {
      throw const FormatException('A reviewed runtime identity and install fingerprint are required.');
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/install/operations'),
            headers: const {'content-type': 'application/json'},
            body: jsonEncode({
              'runtime_id': runtimeId.trim(),
              'version': version.trim(),
              'candidate_fingerprint': candidateFingerprint,
              'consent_granted': true,
            }),
          )
          .timeout(const Duration(seconds: 20));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime install operation response must be a JSON object.');
      }
      if (response.statusCode != 202) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime install could not start: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      if (decoded['operation_id'] is! String ||
          !_isUuid(decoded['operation_id'] as String) ||
          decoded['runtime_id'] != runtimeId.trim() ||
          decoded['version'] != version.trim() ||
          decoded['candidate_fingerprint'] != candidateFingerprint ||
          !const {'queued', 'running'}.contains(decoded['status'])) {
        throw const FormatException('Runtime install operation identity was invalid.');
      }
      _activeRuntimeInstallOperationId = decoded['operation_id'] as String;
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getRuntimeInstallOperation({
    required String operationId,
    http.Client? client,
  }) async {
    if (!_isUuid(operationId)) {
      throw const FormatException('Runtime install operation ID is invalid.');
    }
    final operation = await _runtimeInstallOperationRequest(
      'GET',
      '/runtime/install/operations/$operationId',
      operationId: operationId,
      client: client,
    );
    if (const {'completed', 'failed', 'cancelled'}.contains(operation['status'])) {
      clearRuntimeInstallOperation(operationId: operationId);
    }
    return operation;
  }

  static Future<Map<String, dynamic>> cancelRuntimeInstallOperation({
    required String operationId,
    http.Client? client,
  }) async {
    if (!_isUuid(operationId)) {
      throw const FormatException('Runtime install operation ID is invalid.');
    }
    return _runtimeInstallOperationRequest(
      'POST',
      '/runtime/install/operations/$operationId/cancel',
      operationId: operationId,
      client: client,
    );
  }

  static bool _isUuid(String value) => RegExp(
        r'^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$',
      ).hasMatch(value);

  static Future<Map<String, dynamic>> _runtimeInstallOperationRequest(
    String method,
    String path, {
    required String operationId,
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference$path');
      final response = method == 'POST'
          ? await requestClient.post(uri).timeout(const Duration(seconds: 10))
          : await requestClient.get(uri).timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Runtime install operation response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Runtime install operation request failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      const validStatuses = {'queued', 'running', 'completed', 'failed', 'cancelled'};
      const validStages = {'queued', 'validating', 'downloading', 'staging', 'activating', 'complete', 'failed', 'cancelled'};
      if (decoded['operation_id'] != operationId ||
          !validStatuses.contains(decoded['status']) ||
          !validStages.contains(decoded['stage']) ||
          decoded['completed'] is! int ||
          decoded['total'] is! int ||
          (decoded['completed'] as int) < 0 ||
          (decoded['total'] as int) < 0) {
        throw const FormatException('Runtime install operation status did not satisfy the contract.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getManagedStorageStatus({
    http.Client? client,
  }) async {
    return _managedStorageRequest('GET', '/storage/status', client: client);
  }

  static Future<Map<String, dynamic>> setupManagedStorage({
    http.Client? client,
  }) async {
    return _managedStorageRequest('POST', '/storage/setup', client: client);
  }

  static Future<Map<String, dynamic>> _managedStorageRequest(
    String method,
    String path, {
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final uri = Uri.parse('http://127.0.0.1:8765/api/v1/native-inference$path');
      final response = method == 'POST'
          ? await requestClient.post(uri).timeout(const Duration(seconds: 15))
          : await requestClient.get(uri).timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Managed storage response must be a JSON object.');
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw Exception('Managed storage operation failed: ${code ?? 'HTTP_${response.statusCode}'}');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getStatus({
    http.Client? client,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(_statusUri)
          .timeout(const Duration(seconds: 5));
      if (response.statusCode != 200) {
        throw Exception('Native inference status returned HTTP ${response.statusCode}.');
      }
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException('Native inference status response must be a JSON object.');
      }
      if (decoded['runtime'] is! Map || decoded['system'] is! Map) {
        throw const FormatException('Native inference status is missing runtime or system details.');
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  // Keeps the opaque operation identity while screens are replaced during navigation.
  // This is process-lifetime recovery only; it is not durable across an app restart.
  static String? _activeRuntimeInstallOperationId;

  static String? get activeRuntimeInstallOperationId =>
      _activeRuntimeInstallOperationId;

  static void clearRuntimeInstallOperation({String? operationId}) {
    if (operationId == null || _activeRuntimeInstallOperationId == operationId) {
      _activeRuntimeInstallOperationId = null;
    }
  }

  static Future<Map<String, dynamic>?> getLatestRuntimeInstallOperation({http.Client? client}) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient.get(Uri.parse('http://127.0.0.1:8765/api/v1/native-inference/runtime/install/operations/latest')).timeout(const Duration(seconds: 10));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) throw const FormatException('Latest runtime operation response must be a JSON object.');
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        final errorCode = code?.toString() ?? 'HTTP_${response.statusCode}';
        throw Exception('Could not recover runtime operation: $errorCode');
      }
      final raw = decoded['operation'];
      if (raw == null) return null;
      if (raw is! Map) throw const FormatException('Latest runtime operation is malformed.');
      final operation = Map<String, dynamic>.from(raw);
      final id = operation['operation_id'];
      const statuses = {'queued', 'running', 'completed', 'failed', 'cancelled'};
      const stages = {'queued', 'validating', 'downloading', 'staging', 'activating', 'complete', 'failed', 'cancelled'};
      if (id is! String || !_isUuid(id) || !statuses.contains(operation['status']) || !stages.contains(operation['stage']) || operation['completed'] is! int || operation['total'] is! int || (operation['completed'] as int) < 0 || (operation['total'] as int) < 0) throw const FormatException('Latest runtime operation status is invalid.');
      if (!const {'completed', 'failed', 'cancelled'}.contains(operation['status'])) _activeRuntimeInstallOperationId = id;
      return operation;
    } finally { if (ownsClient) requestClient.close(); }
  }

}
