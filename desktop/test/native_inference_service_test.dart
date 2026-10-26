import 'dart:convert';

import 'package:desktop/services/native_inference_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';
import 'package:http/http.dart' as http;

void main() {
  test('returns native inference status when backend contract is valid', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/native-inference/status');
      return http.Response(
        jsonEncode({
          'runtime': {'supported': false, 'reason_code': 'RUNTIME_NOT_INSTALLED'},
          'system': {'os_name': 'macOS', 'architecture': 'arm64'},
          'generation_enabled': false,
          'runtime_acquisition_enabled': false,
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });

    final result = await NativeInferenceService.getStatus(client: client);
    expect((result['runtime'] as Map)['reason_code'], 'RUNTIME_NOT_INSTALLED');
    expect(result['runtime_acquisition_enabled'], isFalse);
  });

  test('rejects non-success status responses', () async {
    final client = MockClient((_) async => http.Response('unavailable', 503));
    await expectLater(
      NativeInferenceService.getStatus(client: client),
      throwsA(isA<Exception>()),
    );
  });

  test('rejects malformed status payloads', () async {
    final client = MockClient((_) async => http.Response('{}', 200));
    await expectLater(
      NativeInferenceService.getStatus(client: client),
      throwsA(isA<FormatException>()),
    );
  });

  test('checks runtime catalog only through explicit POST and returns verified candidates', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/native-inference/runtime-catalog/check');
      return http.Response(
        jsonEncode({
          'status': 'verified',
          'manifest_sequence': 12,
          'manifest_sha256': 'a' * 64,
          'candidates': [
            {
              'runtime_id': 'llama.cpp-cli',
              'version': '1.0.0',
              'os': 'darwin',
              'architecture': 'arm64',
              'backend': 'metal',
              'abi': 'generic',
              'url': 'https://runtime.example.invalid/package.zip',
              'size_bytes': 1024,
              'sha256': 'c' * 64,
              'candidate_fingerprint': 'b' * 64,
            },
          ],
          'download_started': false,
          'installation_started': false,
          'consent_required': true,
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });
    final result = await NativeInferenceService.checkRuntimeCatalog(client: client);
    expect(result['status'], 'verified');
    expect(result['manifest_sequence'], 12);
    expect((result['candidates'] as List).length, 1);
    expect(result['download_started'], isFalse);
  });

  test('accepts signed-manifest candidates excluded by exact target/resource checks', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'status': 'verified',
            'manifest_sequence': 14,
            'manifest_sha256': 'a' * 64,
            'candidates': [],
            'rejected_candidates': [
              {
                'runtime_id': 'llama.cpp-cli',
                'version': '1.0.2',
                'os': 'windows',
                'architecture': 'x86_64',
                'backend': 'cuda',
                'abi': 'windows-x64',
                'minimum_ram_bytes': 8 * 1024 * 1024 * 1024,
                'available_ram_bytes': 2 * 1024 * 1024 * 1024,
                'reason_codes': ['operating_system_mismatch', 'insufficient_available_ram'],
              },
            ],
          }),
          200,
          headers: {'content-type': 'application/json'},
        ));
    final result = await NativeInferenceService.checkRuntimeCatalog(client: client);
    final rejected = (result['rejected_candidates'] as List).single as Map;
    expect(rejected['runtime_id'], 'llama.cpp-cli');
    expect(rejected['reason_codes'], ['operating_system_mismatch', 'insufficient_available_ram']);
  });

  test('rejects malformed runtime catalog exclusion reasons', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'status': 'verified',
            'manifest_sequence': 14,
            'manifest_sha256': 'a' * 64,
            'candidates': [],
            'rejected_candidates': [
              {
                'runtime_id': 'llama.cpp-cli',
                'version': '1.0.2',
                'os': 'windows',
                'architecture': 'x86_64',
                'backend': 'cuda',
                'abi': 'windows-x64',
                'reason_codes': [],
              },
            ],
          }),
          200,
          headers: {'content-type': 'application/json'},
        ));
    await expectLater(
      NativeInferenceService.checkRuntimeCatalog(client: client),
      throwsA(isA<FormatException>()),
    );
  });

  test('rejects a verified catalog with incomplete candidate identity', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'status': 'verified',
            'manifest_sequence': 12,
            'manifest_sha256': 'a' * 64,
            'candidates': [
              {'runtime_id': 'llama.cpp-cli', 'candidate_fingerprint': 'b' * 64},
            ],
          }),
          200,
          headers: {'content-type': 'application/json'},
        ));
    await expectLater(
      NativeInferenceService.checkRuntimeCatalog(client: client),
      throwsA(isA<FormatException>()),
    );
  });

  test('preserves signed license and provenance review metadata', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'status': 'verified',
            'manifest_sequence': 13,
            'manifest_sha256': 'a' * 64,
            'candidates': [
              {
                'runtime_id': 'llama.cpp-cli',
                'version': '1.0.1',
                'os': 'darwin',
                'architecture': 'arm64',
                'backend': 'cpu',
                'abi': 'generic',
                'url': 'https://runtime.example.invalid/package.zip',
                'size_bytes': 2048,
                'sha256': 'c' * 64,
                'candidate_fingerprint': 'b' * 64,
                'license_id': 'MIT',
                'source_url': 'https://github.com/example/runtime',
                'provenance_url': 'https://github.com/example/runtime/attestations/123',
                'source_revision': '0123456789abcdef',
                'review_metadata_complete': true,
              },
            ],
          }),
          200,
          headers: {'content-type': 'application/json'},
        ));
    final result = await NativeInferenceService.checkRuntimeCatalog(client: client);
    final candidate = (result['candidates'] as List).single as Map;
    expect(candidate['license_id'], 'MIT');
    expect(candidate['provenance_url'], 'https://github.com/example/runtime/attestations/123');
    expect(candidate['review_metadata_complete'], isTrue);
  });

  test('rejects unsafe provenance URLs in a verified catalog response', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'status': 'verified',
            'manifest_sequence': 13,
            'manifest_sha256': 'a' * 64,
            'candidates': [
              {
                'runtime_id': 'llama.cpp-cli',
                'version': '1.0.1',
                'os': 'darwin',
                'architecture': 'arm64',
                'backend': 'cpu',
                'abi': 'generic',
                'url': 'https://runtime.example.invalid/package.zip',
                'size_bytes': 2048,
                'sha256': 'c' * 64,
                'candidate_fingerprint': 'b' * 64,
                'provenance_url': 'http://untrusted.example.invalid/build',
              },
            ],
          }),
          200,
          headers: {'content-type': 'application/json'},
        ));
    await expectLater(
      NativeInferenceService.checkRuntimeCatalog(client: client),
      throwsA(isA<FormatException>()),
    );
  });

  test('reviews a pinned Hugging Face artifact and validates returned identity', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/native-inference/hugging-face/review');
      expect(request.url.queryParameters['repo_id'], 'org/model');
      expect(request.url.queryParameters['revision'], 'a' * 40);
      expect(request.url.queryParameters['filename'], 'model.gguf');
      return http.Response(jsonEncode({
        'model_id': 'org/model',
        'revision': 'a' * 40,
        'artifact_filename': 'model.gguf',
        'expected_sha256': 'b' * 64,
        'license_id': 'mit',
        'source_url': 'https://huggingface.co/org/model',
        'provenance_url': 'https://huggingface.co/org/model/commit/${'a' * 40}',
        'review_metadata_complete': true,
        'download_started': false,
        'generation_enabled': false,
      }), 200, headers: {'content-type': 'application/json'});
    });
    final result = await NativeInferenceService.reviewHuggingFaceArtifact(
      repoId: 'org/model',
      revision: 'a' * 40,
      filename: 'model.gguf',
      client: client,
    );
    expect(result['expected_sha256'], 'b' * 64);
    expect(result['review_metadata_complete'], isTrue);
  });

  test('downloads only with explicit consent and enforces verified response contract', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/native-inference/hugging-face/download');
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['consent_granted'], isTrue);
      expect(body['expected_sha256'], 'b' * 64);
      return http.Response(jsonEncode({
        'status': 'downloaded_and_digest_verified',
        'artifact_filename': 'model.gguf',
        'sha256': 'b' * 64,
        'generation_enabled': false,
        'model_loaded': false,
        'installation_enabled': false,
      }), 200, headers: {'content-type': 'application/json'});
    });
    final result = await NativeInferenceService.downloadHuggingFaceArtifact(
      repoId: 'org/model',
      revision: 'a' * 40,
      filename: 'model.gguf',
      expectedSha256: 'b' * 64,
      consentGranted: true,
      client: client,
    );
    expect(result['status'], 'downloaded_and_digest_verified');
    expect(result['model_loaded'], isFalse);
  });

  test('rejects download without consent before sending a request', () async {
    final client = MockClient((_) async {
      fail('A request must not be sent without consent.');
    });
    await expectLater(
      NativeInferenceService.downloadHuggingFaceArtifact(
        repoId: 'org/model',
        revision: 'a' * 40,
        filename: 'model.gguf',
        expectedSha256: 'b' * 64,
        consentGranted: false,
        client: client,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });

  test('reports a stable configuration error when catalog check is unavailable', () async {
    final client = MockClient((_) async => http.Response(
      jsonEncode({'detail': {'code': 'RUNTIME_CATALOG_NOT_CONFIGURED'}}),
      503,
      headers: {'content-type': 'application/json'},
    ));
    await expectLater(
      NativeInferenceService.checkRuntimeCatalog(client: client),
      throwsA(isA<Exception>()),
    );
  });

  test('reads managed storage status without mutating it', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/native-inference/storage/status');
      return http.Response(
        jsonEncode({
          'storage_configured': true,
          'runtime_root_ready': false,
          'model_root_ready': false,
          'setup_required': true,
          'runtime_downloaded': false,
          'runtime_installed': false,
          'runtime_activated': false,
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });

    final result = await NativeInferenceService.getManagedStorageStatus(
      client: client,
    );
    expect(result['storage_configured'], isTrue);
    expect(result['setup_required'], isTrue);
    expect(result['runtime_installed'], isFalse);
  });

  test('requests managed storage setup only through explicit POST', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/native-inference/storage/setup');
      return http.Response(
        jsonEncode({
          'status': 'storage_ready',
          'storage_configured': true,
          'runtime_root_ready': true,
          'model_root_ready': true,
          'setup_required': false,
          'runtime_downloaded': false,
          'runtime_installed': false,
          'runtime_activated': false,
        }),
        200,
        headers: {'content-type': 'application/json'},
      );
    });

    final result = await NativeInferenceService.setupManagedStorage(
      client: client,
    );
    expect(result['status'], 'storage_ready');
    expect(result['setup_required'], isFalse);
    expect(result['runtime_downloaded'], isFalse);
    expect(result['runtime_installed'], isFalse);
    expect(result['runtime_activated'], isFalse);
  });

  test('reports managed storage setup failures without masking backend code', () async {
    final client = MockClient((_) async => http.Response(
          jsonEncode({
            'detail': {'code': 'APPLICATION_STATE_ROOT_UNAVAILABLE'},
          }),
          503,
          headers: {'content-type': 'application/json'},
        ));

    await expectLater(
      NativeInferenceService.setupManagedStorage(client: client),
      throwsA(
        predicate((error) =>
            error.toString().contains('APPLICATION_STATE_ROOT_UNAVAILABLE')),
      ),
    );
  });

  test('lists verified downloaded GGUF models from managed storage', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/native-inference/models');
      return http.Response(jsonEncode({
        'source_kind': 'managed_model_store',
        'generation_enabled': false,
        'models': [{'model_id': 'downloaded.gguf', 'path': '/app/models/downloaded.gguf', 'size_bytes': 4096}],
      }), 200, headers: {'content-type': 'application/json'});
    });
    final models = await NativeInferenceService.listManagedGgufModels(client: client);
    expect(models, hasLength(1));
    expect(models.single['model_id'], 'downloaded.gguf');
    expect(models.single['path'], '/app/models/downloaded.gguf');
  });


  test('prepares runtime security state only through an explicit request', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/native-inference/runtime/security/setup');
      expect(jsonDecode(request.body), {'consent_granted': true});
      return http.Response(jsonEncode({
        'status': 'runtime_security_state_ready',
        'created': true,
        'trust_domain': 'dev-runtime-test',
      }), 200, headers: {'content-type': 'application/json'});
    });
    final result = await NativeInferenceService.setupRuntimeSecurityState(
      consentGranted: true,
      client: client,
    );
    expect(result['status'], 'runtime_security_state_ready');
    expect(result['created'], isTrue);
  });

  test('rejects runtime security setup without consent before network access', () async {
    final client = MockClient((_) async {
      fail('Security-state setup without consent must not send a request.');
    });
    await expectLater(
      NativeInferenceService.setupRuntimeSecurityState(
        consentGranted: false,
        client: client,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });

  test('installs a reviewed runtime with explicit consent and validates activation', () async {
    final fingerprint = 'a' * 64;
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/native-inference/runtime/install');
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['runtime_id'], 'llama.cpp-cli');
      expect(body['version'], '1.2.3');
      expect(body['candidate_fingerprint'], fingerprint);
      expect(body['consent_granted'], isTrue);
      return http.Response(jsonEncode({
        'status': 'installed_and_activated',
        'runtime_id': 'llama.cpp-cli',
        'version': '1.2.3',
        'candidate_fingerprint': fingerprint,
        'download_started': true,
        'installation_enabled': true,
        'runtime_selected_for_inference': true,
      }), 200, headers: {'content-type': 'application/json'});
    });

    final result = await NativeInferenceService.installRuntime(
      runtimeId: 'llama.cpp-cli',
      version: '1.2.3',
      candidateFingerprint: fingerprint,
      consentGranted: true,
      client: client,
    );
    expect(result['status'], 'installed_and_activated');
    expect(result['runtime_selected_for_inference'], isTrue);
  });

  test('rejects runtime install without explicit consent before network access', () async {
    final client = MockClient((_) async {
      fail('Runtime installation without consent must not send a request.');
    });
    await expectLater(
      NativeInferenceService.installRuntime(
        runtimeId: 'llama.cpp-cli',
        version: '1.2.3',
        candidateFingerprint: 'a' * 64,
        consentGranted: false,
        client: client,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });

  test('recovers latest persisted runtime operation after relaunch', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/native-inference/runtime/install/operations/latest');
      return http.Response(jsonEncode({
        'operation': {
          'operation_id': '123e4567-e89b-42d3-a456-426614174000',
          'runtime_id': 'llama.cpp-cli',
          'version': '1.2.3',
          'candidate_fingerprint': 'a' * 64,
          'status': 'failed',
          'stage': 'failed',
          'completed': 2,
          'total': 5,
          'error_code': 'RUNTIME_INSTALL_INTERRUPTED_BY_RESTART',
          'created_at': '2026-10-25T12:00:00+00:00',
          'updated_at': '2026-10-25T12:00:01+00:00',
          'result': null,
          'cancellation_requested': false,
        }
      }), 200, headers: {'content-type': 'application/json'});
    });
    final result = await NativeInferenceService.getLatestRuntimeInstallOperation(client: client);
    expect(result?['status'], 'failed');
    expect(result?['error_code'], 'RUNTIME_INSTALL_INTERRUPTED_BY_RESTART');
  });

  test('starts runtime install operation and validates opaque operation identity', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/native-inference/runtime/install/operations');
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['runtime_id'], 'llama.cpp-cli');
      expect(body['version'], '1.2.3');
      expect(body['candidate_fingerprint'], 'a' * 64);
      expect(body['consent_granted'], isTrue);
      return http.Response(jsonEncode({
        'operation_id': '123e4567-e89b-42d3-a456-426614174000',
        'runtime_id': 'llama.cpp-cli',
        'version': '1.2.3',
        'candidate_fingerprint': 'a' * 64,
        'status': 'running',
        'stage': 'downloading',
        'completed': 2,
        'total': 5,
        'error_code': null,
        'created_at': '2026-10-25T12:00:00+00:00',
        'updated_at': '2026-10-25T12:00:01+00:00',
        'result': null,
        'cancellation_requested': false,
      }), 202, headers: {'content-type': 'application/json'});
    });

    final result = await NativeInferenceService.startRuntimeInstallOperation(
      runtimeId: 'llama.cpp-cli',
      version: '1.2.3',
      candidateFingerprint: 'a' * 64,
      consentGranted: true,
      client: client,
    );
    expect(result['operation_id'], '123e4567-e89b-42d3-a456-426614174000');
    expect(result['stage'], 'downloading');
  });

  test('polls runtime install operation and validates progress contract', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/native-inference/runtime/install/operations/123e4567-e89b-42d3-a456-426614174000');
      return http.Response(jsonEncode({
        'operation_id': '123e4567-e89b-42d3-a456-426614174000',
        'runtime_id': 'llama.cpp-cli',
        'version': '1.2.3',
        'candidate_fingerprint': 'a' * 64,
        'status': 'running',
        'stage': 'staging',
        'completed': 4,
        'total': 5,
        'error_code': null,
        'created_at': '2026-10-25T12:00:00+00:00',
        'updated_at': '2026-10-25T12:00:02+00:00',
        'result': null,
        'cancellation_requested': false,
      }), 200, headers: {'content-type': 'application/json'});
    });

    final result = await NativeInferenceService.getRuntimeInstallOperation(
      operationId: '123e4567-e89b-42d3-a456-426614174000',
      client: client,
    );
    expect(result['stage'], 'staging');
    expect(result['completed'], 4);
  });

  test('sends explicit runtime install cancellation', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/native-inference/runtime/install/operations/123e4567-e89b-42d3-a456-426614174000/cancel');
      return http.Response(jsonEncode({
        'operation_id': '123e4567-e89b-42d3-a456-426614174000',
        'runtime_id': 'llama.cpp-cli',
        'version': '1.2.3',
        'candidate_fingerprint': 'a' * 64,
        'status': 'running',
        'stage': 'downloading',
        'completed': 1,
        'total': 5,
        'error_code': null,
        'created_at': '2026-10-25T12:00:00+00:00',
        'updated_at': '2026-10-25T12:00:03+00:00',
        'result': null,
        'cancellation_requested': true,
      }), 200, headers: {'content-type': 'application/json'});
    });

    final result = await NativeInferenceService.cancelRuntimeInstallOperation(
      operationId: '123e4567-e89b-42d3-a456-426614174000',
      client: client,
    );
    expect(result['cancellation_requested'], isTrue);
  });

  test('rejects malformed runtime install operation IDs before network access', () async {
    final client = MockClient((_) async {
      fail('Malformed operation ID must not send a request.');
    });
    await expectLater(
      NativeInferenceService.getRuntimeInstallOperation(
        operationId: 'not-a-uuid',
        client: client,
      ),
      throwsA(isA<FormatException>()),
    );
  });

  test('sends a local GGUF prompt and validates the generated response envelope', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/native-inference/gguf/generate');
      final body = jsonDecode(request.body) as Map<String, dynamic>;
      expect(body['model_path'], '/app/models/downloaded.gguf');
      expect(body['prompt'], 'Explain local inference');
      expect(body['max_tokens'], 512);
      return http.Response(jsonEncode({
        'status': 'completed',
        'model_path': '/app/models/downloaded.gguf',
        'response': 'Local response',
        'generation_enabled': true,
        'model_loaded': true,
      }), 200, headers: {'content-type': 'application/json'});
    });

    final result = await NativeInferenceService.generateWithLocalGGUF(
      modelPath: '/app/models/downloaded.gguf',
      prompt: 'Explain local inference',
      client: client,
    );
    expect(result['response'], 'Local response');
    expect(result['model_loaded'], isTrue);
  });

  test('rejects local GGUF prompt requests with invalid arguments before network access', () async {
    final client = MockClient((_) async {
      fail('Invalid prompt arguments must be rejected before a request is sent.');
    });
    await expectLater(
      NativeInferenceService.generateWithLocalGGUF(
        modelPath: '/app/models/downloaded.gguf',
        prompt: '   ',
        client: client,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });


  test('searches public Hugging Face catalog without enabling downloads', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/native-inference/hugging-face/catalog/search');
      expect(request.url.queryParameters['q'], 'small model');
      return http.Response(jsonEncode({
        'source_kind': 'hugging_face_catalog',
        'models': [{'model_id': 'org/model', 'revision': 'a' * 40}],
        'download_started': false,
        'generation_enabled': false,
      }), 200, headers: {'content-type': 'application/json'});
    });
    final models = await NativeInferenceService.searchHuggingFaceCatalog(query: 'small model', client: client);
    expect(models.single['model_id'], 'org/model');
  });

  test('rejects catalog response that implies a download started', () async {
    final client = MockClient((_) async => http.Response(jsonEncode({
      'models': [{'model_id': 'org/model'}],
      'download_started': true,
      'generation_enabled': false,
    }), 200, headers: {'content-type': 'application/json'}));
    await expectLater(
      NativeInferenceService.searchOllamaCatalog(query: 'llama', client: client),
      throwsA(isA<FormatException>()),
    );
  });


  test('retains runtime operation ID across navigation and clears it after terminal status', () async {
    const operationId = '123e4567-e89b-42d3-a456-426614174000';
    NativeInferenceService.clearRuntimeInstallOperation();
    final client = MockClient((request) async {
      if (request.method == 'POST' &&
          request.url.path == '/api/v1/native-inference/runtime/install/operations') {
        return http.Response(jsonEncode({
          'operation_id': operationId,
          'runtime_id': 'llama.cpp',
          'version': '1.0.0',
          'candidate_fingerprint': 'a' * 64,
          'status': 'queued',
        }), 202, headers: {'content-type': 'application/json'});
      }
      if (request.method == 'GET' &&
          request.url.path == '/api/v1/native-inference/runtime/install/operations/$operationId') {
        return http.Response(jsonEncode({
          'operation_id': operationId,
          'runtime_id': 'llama.cpp',
          'version': '1.0.0',
          'status': 'completed',
          'stage': 'complete',
          'completed': 12,
          'total': 12,
          'result': {'runtime_selected_for_inference': true},
        }), 200, headers: {'content-type': 'application/json'});
      }
      fail('Unexpected runtime operation request: ${request.method} ${request.url}');
    });

    await NativeInferenceService.startRuntimeInstallOperation(
      runtimeId: 'llama.cpp',
      version: '1.0.0',
      candidateFingerprint: 'a' * 64,
      consentGranted: true,
      client: client,
    );
    expect(NativeInferenceService.activeRuntimeInstallOperationId, operationId);

    final recovered = await NativeInferenceService.getRuntimeInstallOperation(
      operationId: operationId,
      client: client,
    );
    expect(recovered['status'], 'completed');
    expect(NativeInferenceService.activeRuntimeInstallOperationId, isNull);
  });

  test('discovers installed local Ollama models', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.url.path, '/api/v1/native-inference/ollama/models');
      return http.Response(jsonEncode({
        'source_kind': 'ollama',
        'models': [{'model_id': 'qwen2.5:0.5b'}],
        'download_started': false,
        'generation_enabled': false,
      }), 200, headers: {'content-type': 'application/json'});
    });

    final models = await NativeInferenceService.listLocalOllamaModels(client: client);
    expect(models.single['model_id'], 'qwen2.5:0.5b');
  });

  test('pulls an Ollama model only with explicit consent', () async {
    final client = MockClient((request) async {
      expect(request.method, 'POST');
      expect(request.url.path, '/api/v1/native-inference/ollama/pull');
      expect(jsonDecode(request.body), {
        'model': 'qwen2.5:0.5b',
        'consent_granted': true,
      });
      return http.Response(jsonEncode({
        'status': 'completed',
        'model_id': 'qwen2.5:0.5b',
        'source_kind': 'ollama',
        'download_started': true,
        'model_available': true,
        'generation_enabled': false,
      }), 200, headers: {'content-type': 'application/json'});
    });

    final result = await NativeInferenceService.pullOllamaModel(
      model: 'qwen2.5:0.5b',
      consentGranted: true,
      client: client,
    );
    expect(result['model_available'], isTrue);
  });

  test('rejects Ollama model pull without consent before sending a request', () async {
    final client = MockClient((_) async {
      fail('No request should be sent without consent');
    });
    await expectLater(
      NativeInferenceService.pullOllamaModel(
        model: 'qwen2.5:0.5b',
        consentGranted: false,
        client: client,
      ),
      throwsA(isA<ArgumentError>()),
    );
  });

}
