import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:desktop/services/provider_definition_service.dart';

void main() {
  test('matches projector by family or exact generic-projector parameter size', () {
    expect(
      ProviderDefinitionService.isProjectorForModelFamily(
        modelPath: '/models/dolphin3-ollama.gguf',
        projectorFilename: 'mmproj-Qwen3.8-27B-F16.gguf',
      ),
      isFalse,
    );
    expect(
      ProviderDefinitionService.isProjectorForModelFamily(
        modelPath: '/models/Qwen3.8-27B.gguf',
        projectorFilename: 'mmproj-Qwen3.8-27B-F16.gguf',
      ),
      isTrue,
    );
    expect(
      ProviderDefinitionService.isProjectorForModelFamily(
        modelPath: '/models/gemma-3-4b-it-q4_0.gguf',
        projectorFilename: 'mmproj-model-f16-4B.gguf',
      ),
      isTrue,
    );
    expect(
      ProviderDefinitionService.isProjectorForModelFamily(
        modelPath: '/models/gemma-3-8b-it-q4_0.gguf',
        projectorFilename: 'mmproj-model-f16-4B.gguf',
      ),
      isFalse,
    );
    expect(
      ProviderDefinitionService.isProjectorForModelFamily(
        modelPath: '/models/unknown.gguf',
        projectorFilename: 'mmproj.gguf',
      ),
      isFalse,
    );
  });

  tearDown(ProviderDefinitionService.resetHttpClient);

  test('createLocalGguf creates an enabled local chat provider with exact model path', () async {
    final directory = await Directory.systemTemp.createTemp('gguf-text-provider-');
    addTearDown(() => directory.delete(recursive: true));
    final model = File('${directory.path}/gemma-main.gguf');
    await model.writeAsBytes([1, 2, 3]);

    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        expect(request.method, 'POST');
        expect(request.url.path, '/api/v1/provider-definitions');
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['id'], 'local-gguf-gemma-3-4b');
        expect(body['display_name'], 'Gemma 3 4B');
        expect(body['provider_type'], 'local');
        expect(body['endpoint'], 'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate');
        expect(body['enabled'], isTrue);
        expect(body['capabilities'], ['chat', 'text-generation']);
        expect(body['configuration'], {
          'model_kind': 'gguf',
          'model_path': model.path,
          'model_id': 'Gemma 3 4B',
          'protocol': 'llama_cpp_chat_completions',
          'timeout_seconds': 300,
          'computer_use_tool_adapter': 'openai_chat_completions_v1',
          'computer_use_tool_mode': 'structured_output',
          'computer_use_tool_endpoint':
              'http://127.0.0.1:8765/api/v1/native-inference/gguf/computer-use',
          'computer_use_tool_body': {
            'model_path': model.path,
            'max_tokens': 512,
            'threads': 4,
            'gpu_layers': 0,
            'context_size': 4096,
          },
          'body': {
            'model_path': model.path,
            'max_tokens': 512,
          },
        });
        return http.Response(jsonEncode(body), 201);
      }),
    );

    final result = await ProviderDefinitionService.createLocalGguf(
      modelId: 'Gemma 3 4B',
      modelPath: model.path,
    );
    expect(result['id'], 'local-gguf-gemma-3-4b');
  });

  test('configureLocalGgufComputerUse upgrades only the exact existing package', () async {
    final directory = await Directory.systemTemp.createTemp('gguf-cu-upgrade-');
    addTearDown(() => directory.delete(recursive: true));
    final model = File('${directory.path}/gemma-main.gguf');
    await model.writeAsBytes([1, 2, 3]);

    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        expect(request.method, 'PATCH');
        expect(request.url.path, '/api/v1/provider-definitions/local-gguf');
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['endpoint'],
            'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate');
        expect(body['configuration']['protocol'], 'llama_cpp_chat_completions');
        expect(body['configuration']['model_id'], 'Gemma 3 4B');
        expect(body['configuration']['computer_use_tool_mode'], 'structured_output');
        expect(body['capabilities'], containsAll(['chat', 'text-generation']));
        return http.Response(jsonEncode({'id': 'local-gguf'}), 200);
      }),
    );

    await ProviderDefinitionService.configureLocalGgufComputerUse(
      provider: {
        'id': 'local-gguf',
        'provider_type': 'local',
        'endpoint':
            'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate',
        'capabilities': ['chat', 'text-generation'],
        'configuration': {
          'model_kind': 'gguf',
          'model_path': model.path,
          'body': {'model_path': model.path, 'max_tokens': 512},
        },
      },
      modelId: 'Gemma 3 4B',
      modelPath: model.path,
    );
  });

  test('upgradeLegacyLocalGgufProviders migrates existing provider before selection', () async {
    final directory = await Directory.systemTemp.createTemp('gguf-cu-migrate-');
    addTearDown(() => directory.delete(recursive: true));
    final model = File('${directory.path}/gemma-main.gguf');
    await model.writeAsBytes([1, 2, 3]);
    final legacy = <String, dynamic>{
      'id': 'local-gguf',
      'display_name': 'Gemma 3 4B',
      'provider_type': 'local',
      'endpoint':
          'http://127.0.0.1:8765/api/v1/native-inference/gguf/generate',
      'capabilities': ['chat', 'text-generation'],
      'enabled': true,
      'configuration': {
        'model_kind': 'gguf',
        'model_path': model.path,
        'body': {'model_path': model.path, 'max_tokens': 512},
      },
    };
    Map<String, dynamic>? patch;
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        if (request.method == 'PATCH') {
          patch = jsonDecode(request.body) as Map<String, dynamic>;
          return http.Response(jsonEncode({'id': 'local-gguf'}), 200);
        }
        if (request.method == 'GET') {
          return http.Response(
            jsonEncode({
              'providers': [{
                ...legacy,
                'endpoint': patch!['endpoint'],
                'capabilities': patch!['capabilities'],
                'configuration': patch!['configuration'],
              }],
            }),
            200,
          );
        }
        return http.Response('{}', 405);
      }),
    );

    final upgraded =
        await ProviderDefinitionService.upgradeLegacyLocalGgufProviders(
      providers: [legacy],
    );

    expect(patch?['configuration']['protocol'], 'llama_cpp_chat_completions');
    expect(
      patch?['configuration']['computer_use_tool_mode'],
      'structured_output',
    );
    expect(patch?['configuration']['model_path'], model.path);
    expect(
      patch?['configuration']['computer_use_tool_body']['model_path'],
      model.path,
    );
    expect(upgraded.single['configuration']['computer_use_tool_adapter'],
        'openai_chat_completions_v1');
  });

  test('createLocalGguf rejects projector sidecars and relative paths', () async {
    await expectLater(
      ProviderDefinitionService.createLocalGguf(
        modelId: 'Gemma projector',
        modelPath: '/Volumes/SSD/myagent/models/mmproj-model-f16-4B.gguf',
      ),
      throwsArgumentError,
    );
    await expectLater(
      ProviderDefinitionService.createLocalGguf(
        modelId: 'Gemma',
        modelPath: 'models/gemma.gguf',
      ),
      throwsArgumentError,
    );
  });

  test('createLocalGguf keeps mmproj separate and declares vision capability', () async {
    final directory = await Directory.systemTemp.createTemp('gguf-vision-provider-');
    addTearDown(() => directory.delete(recursive: true));
    final model = File('${directory.path}/gemma-main.gguf');
    final projector = File('${directory.path}/mmproj-model-f16.gguf');
    await model.writeAsBytes([1, 2, 3]);
    await projector.writeAsBytes([4, 5, 6]);

    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(
          body['capabilities'],
          ['chat', 'text-generation', 'vision', 'image-input'],
        );
        expect(body['configuration']['model_path'], model.path);
        expect(body['configuration']['mmproj_path'], projector.path);
        expect(body['configuration']['body']['model_path'], model.path);
        expect(
          (body['configuration']['body'] as Map).containsKey('mmproj_path'),
          isFalse,
        );
        return http.Response(jsonEncode(body), 201);
      }),
    );

    await ProviderDefinitionService.createLocalGguf(
      modelId: 'Gemma Vision',
      modelPath: model.path,
    );
  });

  test(
    'createLocalGguf accepts the unique projector in a nested package folder',
    () async {
      final directory = await Directory.systemTemp.createTemp(
        'gguf-nested-vision-',
      );
      addTearDown(() => directory.delete(recursive: true));
      final model = File('${directory.path}/gemma-main.gguf')
        ..writeAsBytesSync([1, 2, 3]);
      final visionDirectory = Directory('${directory.path}/vision')
        ..createSync();
      final projector = File('${visionDirectory.path}/visionmmprojf16.gguf')
        ..writeAsBytesSync([4, 5, 6]);

      ProviderDefinitionService.setHttpClient(
        MockClient((request) async {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(
            body['capabilities'],
            ['chat', 'text-generation', 'vision', 'image-input'],
          );
          expect(body['configuration']['model_path'], model.path);
          expect(body['configuration']['mmproj_path'], projector.path);
          return http.Response(jsonEncode(body), 201);
        }),
      );

      await ProviderDefinitionService.createLocalGguf(
        modelId: 'Gemma Nested Vision',
        modelPath: model.path,
        projectorPath: projector.path,
      );
    });

  test(
    'createLocalGguf accepts an explicitly selected projector among multiple package sidecars',
    () async {
      final directory = await Directory.systemTemp.createTemp(
        'gguf-explicit-multi-projector-',
      );
      addTearDown(() => directory.delete(recursive: true));
      final model = File('${directory.path}/qwen-main.gguf')
        ..writeAsBytesSync([1, 2, 3]);
      final selected = File('${directory.path}/mmproj-qwen.gguf')
        ..writeAsBytesSync([4, 5, 6]);
      File('${directory.path}/mmproj-other.gguf')
        ..writeAsBytesSync([7, 8, 9]);

      ProviderDefinitionService.setHttpClient(
        MockClient((request) async {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body['configuration']['model_path'], model.path);
          expect(body['configuration']['mmproj_path'], selected.path);
          expect(body['capabilities'], containsAll(['vision', 'image-input']));
          return http.Response(jsonEncode(body), 201);
        }),
      );

      await ProviderDefinitionService.createLocalGguf(
        modelId: 'Qwen Vision · mmproj-qwen.gguf',
        modelPath: model.path,
        projectorPath: selected.path,
      );
    },
  );

  test(
    'list preserves a valid explicitly configured projector when package has multiple sidecars',
    () async {
      final directory = await Directory.systemTemp.createTemp(
        'gguf-explicit-list-',
      );
      addTearDown(() => directory.delete(recursive: true));
      final model = File('${directory.path}/qwen-main.gguf')
        ..writeAsBytesSync([1]);
      final selected = File('${directory.path}/mmproj-qwen.gguf')
        ..writeAsBytesSync([2]);
      File('${directory.path}/mmproj-other.gguf')
        ..writeAsBytesSync([3]);

      ProviderDefinitionService.setHttpClient(
        MockClient((request) async => http.Response(jsonEncode({
          'providers': [{
            'id': 'qwen-vision',
            'display_name': 'Qwen Vision',
            'provider_type': 'local',
            'enabled': true,
            'capabilities': ['chat', 'text-generation', 'vision', 'image-input'],
            'configuration': {
              'model_kind': 'gguf',
              'model_path': model.path,
              'mmproj_path': selected.path,
            },
          }],
        }), 200)),
      );

      final provider = (await ProviderDefinitionService.list()).single;
      expect(provider['capabilities'], containsAll(['vision', 'image-input']));
      expect(provider['configuration']['mmproj_path'], selected.path);
    },
  );

  test('list enriches legacy GGUF providers when one adjacent projector exists', () async {
    final directory = await Directory.systemTemp.createTemp('gguf-vision-list-');
    addTearDown(() => directory.delete(recursive: true));
    final model = File('${directory.path}/model.gguf');
    final projector = File('${directory.path}/mmproj-model.gguf');
    await model.writeAsBytes([1]);
    await projector.writeAsBytes([2]);

    ProviderDefinitionService.setHttpClient(
      MockClient((request) async => http.Response(jsonEncode({
        'providers': [{
          'id': 'legacy-gguf',
          'display_name': 'Legacy GGUF',
          'provider_type': 'local',
          'enabled': true,
          'capabilities': ['chat', 'text-generation'],
          'configuration': {'model_kind': 'gguf', 'model_path': model.path},
        }],
      }), 200)),
    );

    final provider = (await ProviderDefinitionService.list()).single;
    expect(provider['capabilities'], containsAll(['vision', 'image-input']));
    expect(provider['configuration']['mmproj_path'], projector.path);
  });

  test(
    'list enriches GGUF providers from a nested package projector',
    () async {
      final directory = await Directory.systemTemp.createTemp(
        'gguf-nested-vision-list-',
      );
      addTearDown(() => directory.delete(recursive: true));
      final model = File('${directory.path}/model.gguf')
        ..writeAsBytesSync([1]);
      final visionDirectory = Directory('${directory.path}/vision')
        ..createSync();
      final projector = File('${visionDirectory.path}/mmproj-model.gguf')
        ..writeAsBytesSync([2]);

      ProviderDefinitionService.setHttpClient(
        MockClient((request) async => http.Response(jsonEncode({
          'providers': [{
            'id': 'nested-gguf',
            'display_name': 'Nested GGUF',
            'provider_type': 'local',
            'enabled': true,
            'capabilities': ['chat', 'text-generation'],
            'configuration': {'model_kind': 'gguf', 'model_path': model.path},
          }],
        }), 200)),
      );

      final provider = (await ProviderDefinitionService.list()).single;
      expect(provider['capabilities'], containsAll(['vision', 'image-input']));
      expect(provider['configuration']['mmproj_path'], projector.path);
    });

  test('list does not advertise vision when adjacent projector files are ambiguous', () async {
    final directory = await Directory.systemTemp.createTemp('gguf-vision-ambiguous-');
    addTearDown(() => directory.delete(recursive: true));
    final model = File('${directory.path}/model.gguf');
    await model.writeAsBytes([1]);
    await File('${directory.path}/mmproj-a.gguf').writeAsBytes([2]);
    await File('${directory.path}/mmproj-b.gguf').writeAsBytes([3]);

    ProviderDefinitionService.setHttpClient(
      MockClient((request) async => http.Response(jsonEncode({
        'providers': [{
          'id': 'ambiguous-gguf',
          'display_name': 'Ambiguous GGUF',
          'provider_type': 'local',
          'enabled': true,
          'capabilities': ['chat', 'text-generation', 'vision', 'image-input'],
          'configuration': {
            'model_kind': 'gguf',
            'model_path': model.path,
            'capability_profile': {
              'source': 'manual',
              'capabilities': ['chat', 'text-generation', 'vision', 'image-input'],
            },
          },
        }],
      }), 200)),
    );

    final provider = (await ProviderDefinitionService.list()).single;
    expect(provider['capabilities'], isNot(contains('vision')));
    expect(provider['capabilities'], isNot(contains('image-input')));
    final configuration = provider['configuration'] as Map;
    expect(configuration.containsKey('mmproj_path'), isFalse);
    expect(
      (configuration['capability_profile'] as Map)['capabilities'],
      isNot(contains('vision')),
    );
  });

  test('list validates dynamic provider definitions', () async {
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        expect(request.url.path, '/api/v1/provider-definitions');
        expect(request.url.queryParameters['include_disabled'], 'true');
        return http.Response(
          jsonEncode({
            'providers': [
              {
                'id': 'google_ai_studio',
                'display_name': 'Google AI Studio',
                'provider_type': 'web',
                'endpoint': 'https://aistudio.google.com',
                'enabled': true,
              },
            ],
          }),
          200,
        );
      }),
    );

    final providers = await ProviderDefinitionService.list();
    expect(providers.single['id'], 'google_ai_studio');
  });

  test('list reports provider definition HTTP failures', () async {
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async => http.Response(
        jsonEncode({'detail': 'Provider registry unavailable'}),
        503,
      )),
    );

    await expectLater(
      ProviderDefinitionService.list(),
      throwsA(predicate((error) => error.toString().contains('Provider registry unavailable'))),
    );
  });

  test('list rejects malformed provider entries', () async {
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        return http.Response(
          jsonEncode({
            'providers': [{}],
          }),
          200,
        );
      }),
    );

    expect(ProviderDefinitionService.list(), throwsA(isA<Exception>()));
  });

  test('create sends strict dynamic provider payload', () async {
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        expect(request.method, 'POST');
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['id'], 'google_ai_studio');
        expect(body['provider_type'], 'web');
        expect(body['secret_refs'], isEmpty);
        return http.Response(jsonEncode(body), 201);
      }),
    );

    final result = await ProviderDefinitionService.create(
      id: 'google_ai_studio',
      displayName: 'Google AI Studio',
      providerType: 'web',
      endpoint: 'https://aistudio.google.com',
    );
    expect(result['id'], 'google_ai_studio');
  });

  test('create preserves catalog capabilities and metadata', () async {
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['capabilities'], ['text-generation']);
        expect(body['configuration'], {
          'catalog_provider_id': 'chatgpt',
          'catalog_schema_version': 1,
          'capability_profile': {
            'source': 'bundled',
            'version': 1,
            'capabilities': ['text-generation'],
          },
        });
        return http.Response(jsonEncode(body), 201);
      }),
    );

    await ProviderDefinitionService.create(
      id: 'chatgpt',
      displayName: 'ChatGPT',
      providerType: 'web',
      endpoint: 'https://chatgpt.com/',
      capabilities: const ['text-generation'],
      configuration: {
        'catalog_provider_id': 'chatgpt',
        'catalog_schema_version': 1,
        'capability_profile': {
          'source': 'bundled',
          'version': 1,
          'capabilities': ['text-generation'],
        },
      },
    );
  });

  test('update sends catalog capabilities when reconciling metadata', () async {
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        expect(request.method, 'PATCH');
        expect(request.url.path, '/api/v1/provider-definitions/chatgpt');
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['capabilities'], ['text-generation', 'reasoning']);
        expect(body['configuration'], {
          'catalog_provider_id': 'chatgpt',
          'catalog_schema_version': 2,
          'capability_profile': {
            'source': 'bundled',
            'version': 2,
            'capabilities': ['text-generation', 'reasoning'],
          },
        });
        return http.Response(
          jsonEncode({
            'id': 'chatgpt',
            'capabilities': body['capabilities'],
            'configuration': body['configuration'],
          }),
          200,
        );
      }),
    );

    final result = await ProviderDefinitionService.update(
      'chatgpt',
      capabilities: const ['text-generation', 'reasoning'],
      configuration: {
        'catalog_provider_id': 'chatgpt',
        'catalog_schema_version': 2,
        'capability_profile': {
          'source': 'bundled',
          'version': 2,
          'capabilities': ['text-generation', 'reasoning'],
        },
      },
    );

    expect(result['capabilities'], ['text-generation', 'reasoning']);
  });

  test('update can persist non-secret authentication confirmation', () async {
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        expect(request.method, 'PATCH');
        expect(
          request.url.path,
          '/api/v1/provider-definitions/google_ai_studio',
        );
        final body = jsonDecode(request.body) as Map<String, dynamic>;
        expect(body['configuration'], {'authenticated': true});
        return http.Response(jsonEncode({'id': 'google_ai_studio'}), 200);
      }),
    );

    await ProviderDefinitionService.update(
      'google_ai_studio',
      configuration: {'authenticated': true},
    );
  });

  test('delete requires 204 response', () async {
    ProviderDefinitionService.setHttpClient(
      MockClient((request) async {
        expect(request.method, 'DELETE');
        expect(
          request.url.path,
          '/api/v1/provider-definitions/google_ai_studio',
        );
        return http.Response('', 204);
      }),
    );

    await ProviderDefinitionService.delete('google_ai_studio');
  });

  test(
    'non-success responses expose only server detail or stable fallback',
    () async {
      ProviderDefinitionService.setHttpClient(
        MockClient((request) async {
          return http.Response(
            jsonEncode({'detail': 'Provider already exists'}),
            409,
          );
        }),
      );

      expect(
        ProviderDefinitionService.create(
          id: 'duplicate',
          displayName: 'Duplicate',
          providerType: 'web',
        ),
        throwsA(
          predicate(
            (error) => error.toString().contains('Provider already exists'),
          ),
        ),
      );
    },
  );
}
