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
}
