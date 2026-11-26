import 'dart:convert';
import 'dart:io';

import 'package:desktop/services/local_backend_auth.dart';
import 'package:desktop/services/native_inference_service.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

class _CapturingMultipartClient extends http.BaseClient {
  http.BaseRequest? capturedRequest;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    capturedRequest = request;
    return http.StreamedResponse(
      Stream<List<int>>.value(
        utf8.encode(
          jsonEncode({
            'status': 'completed',
            'task': 'automatic_speech_recognition',
            'text': 'recognized words',
          }),
        ),
      ),
      200,
      request: request,
    );
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const authChannel = MethodChannel('com.myagent/backend-supervisor');
  final authToken = 'a' * 64;
  late Directory tempDirectory;
  late File audioFile;

  setUp(() async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(authChannel, (_) async => authToken);
    expect(await LocalBackendAuth.initialize(), isTrue);
    tempDirectory = await Directory.systemTemp.createTemp('whisper-service-test-');
    audioFile = File('${tempDirectory.path}/sample.wav');
    await audioFile.writeAsBytes(List<int>.filled(64, 1));
  });

  tearDown(() async {
    await tempDirectory.delete(recursive: true);
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(authChannel, null);
  });

  test('lists only the managed Whisper inventory response', () async {
    final client = MockClient((request) async {
      expect(request.method, 'GET');
      expect(request.headers['Authorization'], 'Bearer $authToken');
      expect(request.url.path, '/api/v1/native-inference/whisper/models');
      return http.Response(
        jsonEncode({
          'source_kind': 'managed_model_store',
          'models': [
            {'model_id': 'source@revision#ggml-base.bin', 'format': 'whisper'},
          ],
        }),
        200,
      );
    });

    final models = await NativeInferenceService.listManagedWhisperModels(
      client: client,
    );

    expect(models, hasLength(1));
    expect(models.single['model_id'], 'source@revision#ggml-base.bin');
  });

  test('sends multipart transcription to the authenticated ASR route', () async {
    final client = _CapturingMultipartClient();

    final result = await NativeInferenceService.transcribeManagedWhisper(
      modelId: 'source@revision#ggml-base.bin',
      audioFile: audioFile,
      language: 'en',
      threads: 3,
      timeoutSeconds: 90,
      client: client,
    );

    expect(result['text'], 'recognized words');
    final request = client.capturedRequest;
    expect(request, isA<http.MultipartRequest>());
    final multipart = request! as http.MultipartRequest;
    expect(multipart.method, 'POST');
    expect(multipart.headers['Authorization'], 'Bearer $authToken');
    expect(
      multipart.url.path,
      '/api/v1/native-inference/whisper/transcribe-managed',
    );
    expect(multipart.fields['model_id'], 'source@revision#ggml-base.bin');
    expect(multipart.fields['language'], 'en');
    expect(multipart.fields['threads'], '3');
    expect(multipart.fields['timeout_seconds'], '90');
    expect(multipart.files, hasLength(1));
    expect(multipart.files.single.field, 'audio');
  });

  test('rejects unsupported audio before making a request', () async {
    final unsupported = File('${tempDirectory.path}/sample.m4a');
    await unsupported.writeAsBytes(List<int>.filled(16, 1));
    var requested = false;
    final client = MockClient((request) async {
      requested = true;
      return http.Response('{}', 200);
    });

    await expectLater(
      NativeInferenceService.transcribeManagedWhisper(
        modelId: 'source@revision#ggml-base.bin',
        audioFile: unsupported,
        client: client,
      ),
      throwsArgumentError,
    );
    expect(requested, isFalse);
  });
}
