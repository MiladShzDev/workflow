import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:desktop/services/capability_profile_service.dart';

void main() {
  tearDown(CapabilityProfileService.resetHttpClient);

  test('get loads a capability profile', () async {
    CapabilityProfileService.setHttpClient(
      MockClient((request) async {
        expect(
          request.url.path,
          '/api/v1/provider-definitions/chatgpt/capability-profile',
        );
        return http.Response(
          jsonEncode({
            'provider_id': 'chatgpt',
            'capabilities': ['text-generation'],
            'evidence_count': 1,
            'automatic_updates': true,
          }),
          200,
        );
      }),
    );

    final profile = await CapabilityProfileService.get('chatgpt');
    expect(profile['capabilities'], ['text-generation']);
    expect(profile['evidence_count'], 1);
  });

  test('update sends manual capabilities and automatic update setting', () async {
    CapabilityProfileService.setHttpClient(
      MockClient((request) async {
        expect(request.method, 'PATCH');
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['capabilities'], ['coding', 'reasoning']);
        expect(body['automatic_updates'], false);
        return http.Response(
          jsonEncode({
            'provider_id': 'chatgpt',
            'capabilities': ['coding', 'reasoning'],
          }),
          200,
        );
      }),
    );

    final profile = await CapabilityProfileService.update(
      'chatgpt',
      capabilities: const ['coding', 'reasoning'],
      automaticUpdates: false,
    );
    expect(profile['capabilities'], ['coding', 'reasoning']);
  });

  test('probe sends capability and request id', () async {
    CapabilityProfileService.setHttpClient(
      MockClient((request) async {
        expect(request.method, 'POST');
        expect(
          request.url.path,
          '/api/v1/provider-definitions/chatgpt/capability-profile/probe',
        );
        expect(jsonDecode(request.body), {
          'capability': 'text-generation',
          'request_id': 'probe-1',
        });
        return http.Response(
          jsonEncode({
            'provider_id': 'chatgpt',
            'probe': {
              'capability': 'text-generation',
              'verified': true,
            },
          }),
          200,
        );
      }),
    );

    final profile = await CapabilityProfileService.probe(
      'chatgpt',
      capability: 'text-generation',
      requestId: 'probe-1',
    );
    expect(profile['probe']['verified'], true);
  });

  test('refresh and reset manual override use dedicated endpoints', () async {
    var calls = 0;
    CapabilityProfileService.setHttpClient(
      MockClient((request) async {
        calls++;
        if (calls == 1) {
          expect(request.method, 'POST');
          expect(
            request.url.path,
            '/api/v1/provider-definitions/chatgpt/capability-profile/refresh',
          );
        } else {
          expect(request.method, 'POST');
          expect(
            request.url.path,
            '/api/v1/provider-definitions/chatgpt/capability-profile/reset-manual',
          );
        }
        return http.Response(
          jsonEncode({'provider_id': 'chatgpt', 'capabilities': []}),
          200,
        );
      }),
    );

    await CapabilityProfileService.refresh('chatgpt');
    await CapabilityProfileService.resetManual('chatgpt');
  });
}
