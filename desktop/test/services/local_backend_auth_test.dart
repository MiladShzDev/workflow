import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/services/local_backend_auth.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('com.myagent/backend-supervisor');
  const token = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';

  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null);
  });

  test('loads a valid native credential and attaches bearer header', () async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async {
      expect(call.method, 'getLocalClientToken');
      return token;
    });

    expect(await LocalBackendAuth.initialize(), isTrue);
    expect(LocalBackendAuth.isReady, isTrue);
    expect(LocalBackendAuth.headers({'content-type': 'application/json'}), {
      'content-type': 'application/json',
      'Authorization': 'Bearer $token',
    });
  });

  test('rejects malformed native credential and clears readiness', () async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, (call) async => 'not-a-token');

    expect(await LocalBackendAuth.initialize(), isFalse);
    expect(LocalBackendAuth.isReady, isFalse);
    expect(LocalBackendAuth.headers, throwsStateError);
  });
}
