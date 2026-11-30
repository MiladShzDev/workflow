import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:desktop/services/provider_service.dart';

void main() {
  tearDown(ProviderService.resetHttpClient);

  test('sendPrompt rejects blank provider before HTTP', () async {
    var requests = 0;
    ProviderService.setHttpClient(
      MockClient((_) async {
        requests++;
        return http.Response('{"success":true,"request_id":"request-1"}', 200);
      }),
    );

    expect(
      ProviderService.sendPrompt('   ', 'hello'),
      throwsA(isA<ArgumentError>()),
    );
    expect(requests, 0);
  });

  test('sendPrompt rejects blank prompt before HTTP', () async {
    var requests = 0;
    ProviderService.setHttpClient(
      MockClient((_) async {
        requests++;
        return http.Response('{"success":true,"request_id":"request-1"}', 200);
      }),
    );

    expect(
      ProviderService.sendPrompt('chatgpt_web', '   '),
      throwsA(isA<ArgumentError>()),
    );
    expect(requests, 0);
  });

  test('registerProvider fails closed on malformed JSON', () async {
    ProviderService.setHttpClient(
      MockClient((_) async => http.Response('not-json', 200)),
    );

    expect(await ProviderService.registerProvider('chatgpt_web'), isFalse);
  });

  test('registerProvider rejects blank provider before HTTP', () async {
    var requests = 0;
    ProviderService.setHttpClient(
      MockClient((_) async {
        requests++;
        return http.Response('{"success":true}', 200);
      }),
    );

    expect(await ProviderService.registerProvider('   '), isFalse);
    expect(requests, 0);
  });

  test('disconnectProvider rejects blank provider before HTTP', () async {
    var requests = 0;
    ProviderService.setHttpClient(
      MockClient((_) async {
        requests++;
        return http.Response('{"success":true}', 200);
      }),
    );

    expect(await ProviderService.disconnectProvider('   '), isFalse);
    expect(requests, 0);
  });

  test('updateController fails closed when success is not true', () async {
    ProviderService.setHttpClient(
      MockClient((_) async => http.Response('{"success":"true"}', 200)),
    );

    expect(await ProviderService.updateController('chatgpt_web'), isFalse);
  });

  test('updateController rejects blank provider before HTTP', () async {
    var requests = 0;
    ProviderService.setHttpClient(
      MockClient((_) async {
        requests++;
        return http.Response('{"success":true}', 200);
      }),
    );

    expect(await ProviderService.updateController('   '), isFalse);
    expect(requests, 0);
  });

  test('getProviders rejects malformed providers payload', () async {
    ProviderService.setHttpClient(
      MockClient((_) async => http.Response('{"providers":{}}', 200)),
    );

    expect(
      ProviderService.getProviders(),
      throwsA(isA<Exception>()),
    );
  });

  test('getProviders rejects malformed provider entries', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response('{"providers":[1]}', 200),
      ),
    );

    expect(
      ProviderService.getProviders(),
      throwsA(isA<Exception>()),
    );
  });

  test('sendPrompt rejects non-object response payload', () async {
    ProviderService.setHttpClient(
      MockClient((_) async => http.Response('[]', 200)),
    );

    expect(
      ProviderService.sendPrompt('chatgpt_web', 'hello'),
      throwsA(isA<Exception>()),
    );
  });

  test('sendPrompt rejects application-level prompt failure', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":false,"request_id":"request-1","status":"failed","reason":"Request could not be queued"}',
          200,
        ),
      ),
    );

    expect(
      ProviderService.sendPrompt('chatgpt_web', 'hello'),
      throwsA(isA<Exception>()),
    );
  });

  test('sendPrompt rejects missing request id', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response('{"success":true}', 200),
      ),
    );

    expect(
      ProviderService.sendPrompt('chatgpt_web', 'hello'),
      throwsA(isA<Exception>()),
    );
  });

  test('sendPrompt rejects non-string request id', () async {
    ProviderService.setHttpClient(
      MockClient((_) async => http.Response('{"success":true,"request_id":123}', 200)),
    );

    expect(
      ProviderService.sendPrompt('chatgpt_web', 'hello'),
      throwsA(isA<Exception>()),
    );
  });

  test('getRequestStatus rejects non-object request payload', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response('{"success":true,"request":[]}', 200),
      ),
    );

    expect(
      ProviderService.getRequestStatus('request-1'),
      throwsA(isA<Exception>()),
    );
  });

  test('getRequestStatus rejects blank request id before HTTP', () async {
    var requests = 0;
    ProviderService.setHttpClient(
      MockClient((_) async {
        requests++;
        return http.Response('{"success":true,"request":{}}', 200);
      }),
    );

    expect(
      ProviderService.getRequestStatus('   '),
      throwsA(isA<Exception>()),
    );
    expect(requests, 0);
  });

  test('getRequestStatus rejects mismatched request identity', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request":{"request_id":"request-2","status":"completed"}}',
          200,
        ),
      ),
    );

    expect(
      ProviderService.getRequestStatus('request-1'),
      throwsA(isA<Exception>()),
    );
  });

  test('getRequestStatus rejects the legacy request id field', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request":{"id":"request-1","status":"completed"}}',
          200,
        ),
      ),
    );

    expect(
      ProviderService.getRequestStatus('request-1'),
      throwsA(isA<Exception>()),
    );
  });

  test('getRequestStatus accepts the canonical backend request_id field', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request":{"request_id":"request-1","status":"completed"}}',
          200,
        ),
      ),
    );

    final result = await ProviderService.getRequestStatus('request-1');

    expect(result['request_id'], 'request-1');
    expect(result['status'], 'completed');
  });

  test('sendPromptAndWait rejects non-string request id', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response('{"success":true,"request_id":123}', 200),
      ),
    );

    expect(
      ProviderService.sendPromptAndWait('chatgpt_web', 'hello'),
      throwsA(isA<Exception>()),
    );
  });

  test('sendPromptAndWait rejects blank request id', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response('{"success":true,"request_id":"   "}', 200),
      ),
    );

    expect(
      ProviderService.sendPromptAndWait('chatgpt_web', 'hello'),
      throwsA(isA<Exception>()),
    );
  });

  test('sendPromptAndWait rejects application-level prompt failure before polling', () async {
    var requests = 0;
    ProviderService.setHttpClient(
      MockClient((request) async {
        requests++;
        if (request.url.path.endsWith('/send')) {
          return http.Response(
            '{"success":false,"request_id":"request-1","status":"failed","reason":"Request could not be queued"}',
            200,
          );
        }
        return http.Response(
          '{"success":true,"request":{"request_id":"request-1","status":"completed"}}',
          200,
        );
      }),
    );

    await expectLater(
      ProviderService.sendPromptAndWait(
        'chatgpt_web',
        'hello',
        timeout: const Duration(seconds: 1),
      ),
      throwsA(isA<Exception>()),
    );
    expect(requests, 1);
  });

  test('waitForCompletion rejects blank request id before HTTP', () async {
    var requests = 0;
    ProviderService.setHttpClient(
      MockClient((_) async {
        requests++;
        return http.Response('{"success":true,"request":{}}', 200);
      }),
    );

    expect(
      ProviderService.waitForCompletion(
        '   ',
        timeout: const Duration(seconds: 1),
      ),
      throwsA(isA<Exception>()),
    );
    expect(requests, 0);
  });

  test('waitForCompletion treats cancelled as terminal', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request":{"request_id":"request-1","status":"cancelled"}}',
          200,
        ),
      ),
    );

    final result = await ProviderService.waitForCompletion(
      'request-1',
      timeout: const Duration(seconds: 1),
      interval: Duration.zero,
    );

    expect(result['status'], 'cancelled');
  });

  test('waitForCompletion retries a transient status poll timeout', () async {
    var statusReads = 0;
    ProviderService.setHttpClient(
      MockClient((_) async {
        statusReads++;
        if (statusReads == 1) {
          await Future<void>.delayed(const Duration(milliseconds: 20));
        }
        return http.Response(
          '{"success":true,"request":{"request_id":"request-1","status":"completed"}}',
          200,
        );
      }),
    );

    final result = await ProviderService.waitForCompletion(
      'request-1',
      timeout: const Duration(seconds: 1),
      statusRequestTimeout: const Duration(milliseconds: 5),
      interval: Duration.zero,
    );

    expect(statusReads, 2);
    expect(result['status'], 'completed');
  });

  test('waitForCompletion times out while request remains non-terminal', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request":{"request_id":"request-1","status":"running"}}',
          200,
        ),
      ),
    );

    expect(
      ProviderService.waitForCompletion(
        'request-1',
        timeout: const Duration(milliseconds: 20),
        interval: Duration.zero,
      ),
      throwsA(isA<TimeoutException>()),
    );
  });

  test('waitForCompletion returns completed request', () async {
    ProviderService.setHttpClient(
      MockClient(
        (_) async => http.Response(
          '{"success":true,"request":{"request_id":"request-1","status":"completed","response":{"text":"done"}}}',
          200,
        ),
      ),
    );

    final result = await ProviderService.waitForCompletion(
      'request-1',
      timeout: const Duration(seconds: 1),
      interval: Duration.zero,
    );

    expect(result['status'], 'completed');
  });
}
