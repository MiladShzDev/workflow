import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:desktop/screens/comfyui_workflows_screen.dart';
import 'package:desktop/services/comfyui_workflow_service.dart';
import 'package:desktop/services/local_backend_auth.dart';

class TrackingMockClient extends MockClient {
  TrackingMockClient(super.handler);

  bool closed = false;

  @override
  void close() {
    closed = true;
    super.close();
  }
}

void main() {
  const disclosure =
      'Custom Nodes run with the current user privileges; no sandbox or filesystem confinement.';
  final graph = <String, dynamic>{
    '1': {'class_type': 'User.CustomLoader', 'inputs': {}},
    '9': {
      'class_type': 'User.SaveImage',
      'inputs': {
        'images': ['1', 0],
      },
    },
  };
  final graphBytes = Uint8List.fromList(utf8.encode(jsonEncode(graph)));

  Map<String, dynamic> status({
    bool available = false,
    bool bindingLost = false,
  }) => {
    'available': available,
    'supported_tasks': ['image', 'video'],
    'execution_mode': available || bindingLost
        ? 'user_owned_trusted_local'
        : 'unavailable',
    'binding_state': bindingLost
        ? 'lost'
        : available
        ? 'verified'
        : 'not_applicable',
    'process_lifecycle': available || bindingLost
        ? 'user_owned_not_managed'
        : 'not_reported',
    'custom_nodes_disclosure': available || bindingLost ? disclosure : null,
  };

  Future<void> tapVisible(WidgetTester tester, Finder finder) async {
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.tap(finder);
    await tester.pumpAndSettle();
  }

  Future<void> enterTextVisible(
    WidgetTester tester,
    Finder finder,
    String value,
  ) async {
    await tester.ensureVisible(finder);
    await tester.pumpAndSettle();
    await tester.enterText(finder, value);
  }

  testWidgets('shows the Backend execution phase while a native workflow runs', (
    tester,
  ) async {
    final pendingExecution = Completer<Map<String, dynamic>>();
    var progressCalls = 0;

    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => status(available: true),
          pickWorkflow: () async => graphBytes,
          ensureConversation: () async => 'conversation-progress',
          loadProgress:
              ({required requestId, required conversationId}) async {
                progressCalls++;
                return {
                  'request_id': requestId,
                  'conversation_id': conversationId,
                  'task': 'video',
                  'status': 'running',
                  'stage': 'executing_user_workflow',
                };
              },
          executeWorkflow:
              ({
                required graph,
                required task,
                required outputNodeIds,
                required requestId,
                required conversationId,
              }) => pendingExecution.future,
        ),
      ),
    );
    await tester.pumpAndSettle();

    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-import-workflow')),
    );
    await enterTextVisible(
      tester,
      find.byKey(const ValueKey('comfyui-output-node-ids')),
      '9',
    );
    final executeButton = find.byKey(
      const ValueKey('comfyui-execute-workflow'),
    );
    await tester.ensureVisible(executeButton);
    await tester.pumpAndSettle();
    await tester.tap(executeButton);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 20));

    expect(progressCalls, 1);
    expect(
      find.byKey(const ValueKey('comfyui-execution-stage')),
      findsOneWidget,
    );
    expect(
      find.text('ComfyUI is executing the selected workflow…'),
      findsOneWidget,
    );

    pendingExecution.complete({
      'task': 'video',
      'assets': [],
      'workflow_fingerprint': 'a' * 64,
    });
    await tester.pump();
    await tester.pumpAndSettle();
  });

  testWidgets('shows unavailable state without inventing a process binding', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => status(),
          pickWorkflow: () async => graphBytes,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('ComfyUI Product is not configured'), findsOneWidget);
    expect(find.text('Attach your running ComfyUI process'), findsOneWidget);
    expect(find.textContaining('no OS sandbox'), findsOneWidget);
    expect(find.textContaining('image, video'), findsOneWidget);
    expect(
      tester
          .widget<FilledButton>(
            find.byKey(const ValueKey('comfyui-attach-process')),
          )
          .onPressed,
      isNull,
    );
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-import-workflow')),
    );
    expect(
      tester
          .widget<FilledButton>(
            find.byKey(const ValueKey('comfyui-execute-workflow')),
          )
          .onPressed,
      isNull,
    );
  });

  testWidgets(
    'attaches selected process only after explicit Trusted Local consent',
    (tester) async {
      var statusCalls = 0;
      var attachedPid = 0;
      var attachedPort = 0;
      var acknowledged = false;
      await tester.pumpWidget(
        MaterialApp(
          home: ComfyUIWorkflowsScreen(
            loadStatus: () async {
              statusCalls++;
              return status(available: statusCalls > 1);
            },
            attachProcess:
                ({
                  required processId,
                  required port,
                  required trustedLocalAcknowledged,
                }) async {
                  attachedPid = processId;
                  attachedPort = port;
                  acknowledged = trustedLocalAcknowledged;
                  return {
                    'available': true,
                    'execution_mode': 'user_owned_trusted_local',
                    'process_lifecycle': 'user_owned_not_managed',
                    'supported_tasks': ['image', 'video'],
                  };
                },
          ),
        ),
      );
      await tester.pumpAndSettle();
      await enterTextVisible(
        tester,
        find.byKey(const ValueKey('comfyui-process-id')),
        '4321',
      );
      await enterTextVisible(
        tester,
        find.byKey(const ValueKey('comfyui-process-port')),
        '8188',
      );
      final attachButton = tester.widget<FilledButton>(
        find.byKey(const ValueKey('comfyui-attach-process')),
      );
      expect(attachButton.onPressed, isNull);
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-trusted-local-ack')),
      );
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-attach-process')),
      );
      expect(attachedPid, 4321);
      expect(attachedPort, 8188);
      expect(acknowledged, isTrue);
      expect(statusCalls, 2);
      expect(find.text('ComfyUI Product is available'), findsOneWidget);
      expect(find.text('Trusted Local execution disclosure'), findsOneWidget);
    },
  );

  testWidgets(
    'lost process binding requires fresh Trusted Local consent before reattach',
    (tester) async {
      var statusCalls = 0;
      var attachCalls = 0;
      var acknowledged = false;
      await tester.pumpWidget(
        MaterialApp(
          home: ComfyUIWorkflowsScreen(
            loadStatus: () async {
              statusCalls++;
              if (statusCalls == 1) return status();
              if (statusCalls == 2) return status(available: true);
              if (statusCalls == 3) return status(bindingLost: true);
              return status(available: true);
            },
            attachProcess:
                ({
                  required processId,
                  required port,
                  required trustedLocalAcknowledged,
                }) async {
                  attachCalls++;
                  acknowledged = trustedLocalAcknowledged;
                  expect(processId, 4321);
                  expect(port, 8188);
                  return {
                    'available': true,
                    'execution_mode': 'user_owned_trusted_local',
                    'process_lifecycle': 'user_owned_not_managed',
                    'supported_tasks': ['image', 'video'],
                  };
                },
          ),
        ),
      );
      await tester.pumpAndSettle();

      await enterTextVisible(
        tester,
        find.byKey(const ValueKey('comfyui-process-id')),
        '4321',
      );
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-trusted-local-ack')),
      );
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-attach-process')),
      );
      expect(attachCalls, 1);
      expect(acknowledged, isTrue);
      expect(statusCalls, 2);
      expect(
        find.byKey(const ValueKey('comfyui-trusted-local-ack')),
        findsNothing,
      );

      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-status-refresh')),
      );
      expect(statusCalls, 3);
      expect(find.text('ComfyUI process connection was lost'), findsOneWidget);
      expect(
        find.text('Reattach to your running ComfyUI process'),
        findsOneWidget,
      );
      expect(
        tester
            .widget<CheckboxListTile>(
              find.byKey(const ValueKey('comfyui-trusted-local-ack')),
            )
            .value,
        isFalse,
      );
      expect(
        tester
            .widget<FilledButton>(
              find.byKey(const ValueKey('comfyui-attach-process')),
            )
            .onPressed,
        isNull,
      );

      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-trusted-local-ack')),
      );
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-attach-process')),
      );
      expect(attachCalls, 2);
      expect(acknowledged, isTrue);
      expect(statusCalls, 4);
      expect(find.text('ComfyUI Product is available'), findsOneWidget);
    },
  );

  testWidgets('detaches user-owned ComfyUI without stopping its process', (
    tester,
  ) async {
    var statusCalls = 0;
    var detachCalls = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async {
            statusCalls++;
            return status(available: statusCalls == 1);
          },
          detachProcess: () async {
            detachCalls++;
            return {
              'detached': true,
              'available': false,
              'execution_mode': 'unavailable',
              'process_lifecycle': 'user_owned_not_managed',
            };
          },
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(
      find.byKey(const ValueKey('comfyui-detach-process')),
      findsOneWidget,
    );
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-detach-process')),
    );

    expect(detachCalls, 1);
    expect(statusCalls, 2);
    expect(find.text('ComfyUI Product is not configured'), findsOneWidget);
    expect(find.text('Attach your running ComfyUI process'), findsOneWidget);
    expect(find.byKey(const ValueKey('comfyui-detach-process')), findsNothing);
    expect(
      tester
          .widget<CheckboxListTile>(
            find.byKey(const ValueKey('comfyui-trusted-local-ack')),
          )
          .value,
      isFalse,
    );
    expect(
      tester
          .widget<FilledButton>(
            find.byKey(const ValueKey('comfyui-attach-process')),
          )
          .onPressed,
      isNull,
    );
  });

  testWidgets('shows Trusted Local disclosure before workflow dispatch', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => status(available: true),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('ComfyUI Product is available'), findsOneWidget);
    expect(find.text('Trusted Local execution disclosure'), findsOneWidget);
    expect(find.text(disclosure), findsOneWidget);
    expect(find.textContaining('image, video'), findsOneWidget);
  });

  testWidgets(
    'imports and dispatches the exact native graph for image or video',
    (tester) async {
      Map<String, dynamic>? dispatchedGraph;
      String? dispatchedTask;
      List<String>? dispatchedOutputs;
      var calls = 0;
      String? publishedContent;
      var transcriptRefreshed = false;
      await tester.pumpWidget(
        MaterialApp(
          home: ComfyUIWorkflowsScreen(
            ensureConversation: () async => 'conversation-test-id',
            publishMessage:
                ({
                  required conversationId,
                  required content,
                  required requestId,
                }) async {
                  expect(conversationId, 'conversation-test-id');
                  expect(requestId, matches(RegExp(r'^[0-9a-f]{32}$')));
                  publishedContent = content;
                  return true;
                },
            onConversationUpdated: () async => transcriptRefreshed = true,
            loadStatus: () async => status(available: true),
            pickWorkflow: () async => graphBytes,
            executeWorkflow:
                ({
                  required graph,
                  required task,
                  required outputNodeIds,
                  required requestId,
                  required conversationId,
                }) async {
                  calls++;
                  dispatchedGraph = graph;
                  dispatchedTask = task;
                  dispatchedOutputs = outputNodeIds;
                  expect(requestId, isNotEmpty);
                  expect(conversationId, 'conversation-test-id');
                  return {
                    'status': 'completed',
                    'task': task,
                    'workflow_fingerprint': List.filled(64, 'd').join(),
                    'assets': [
                      {
                        'output_node_id': outputNodeIds.single,
                        'asset': {
                          'asset_id': 'ast_12345678901234567890123456789012',
                          'media_type': 'image/png',
                          'size_bytes': 128,
                        },
                      },
                    ],
                    'saved': false,
                  };
                },
          ),
        ),
      );
      await tester.pumpAndSettle();

      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-import-workflow')),
      );
      expect(find.textContaining('2 nodes'), findsOneWidget);

      await enterTextVisible(
        tester,
        find.byKey(const ValueKey('comfyui-output-node-ids')),
        '9',
      );
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-execute-workflow')),
      );

      expect(calls, 1);
      expect(dispatchedGraph, graph);
      expect(dispatchedTask, 'image');
      expect(dispatchedOutputs, ['9']);
      expect(find.text('Workflow execution completed'), findsOneWidget);
      expect(find.text('ast_12345678901234567890123456789012'), findsOneWidget);
      expect(
        publishedContent,
        '[MYAGENT_IMAGE_ASSET:ast_12345678901234567890123456789012]',
      );
      expect(transcriptRefreshed, isTrue);
      expect(
        find.byKey(const ValueKey('comfyui-output-published')),
        findsOneWidget,
      );
    },
  );

  testWidgets('retries transcript publication without re-executing workflow', (
    tester,
  ) async {
    var executions = 0;
    var publications = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          ensureConversation: () async => 'conversation-retry-id',
          loadStatus: () async => status(available: true),
          pickWorkflow: () async => graphBytes,
          executeWorkflow:
              ({
                required graph,
                required task,
                required outputNodeIds,
                required requestId,
                required conversationId,
              }) async {
                executions++;
                return {
                  'status': 'completed',
                  'task': 'image',
                  'workflow_fingerprint': List.filled(64, 'f').join(),
                  'assets': [
                    {
                      'output_node_id': '9',
                      'asset': {
                        'asset_id': 'ast_12345678901234567890123456789012',
                        'media_type': 'image/png',
                      },
                    },
                  ],
                };
              },
          publishMessage:
              ({
                required conversationId,
                required content,
                required requestId,
              }) async {
                publications++;
                return publications > 1;
              },
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-import-workflow')),
    );
    await enterTextVisible(
      tester,
      find.byKey(const ValueKey('comfyui-output-node-ids')),
      '9',
    );
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-execute-workflow')),
    );
    expect(executions, 1);
    expect(publications, 1);
    expect(
      find.byKey(const ValueKey('comfyui-publication-error')),
      findsOneWidget,
    );
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-retry-publication')),
    );
    expect(executions, 1);
    expect(publications, 2);
    expect(
      find.byKey(const ValueKey('comfyui-output-published')),
      findsOneWidget,
    );
  });
  testWidgets(
    'retries a thrown transcript publication without re-executing workflow',
    (tester) async {
      var executions = 0;
      var publications = 0;
      final publicationRequestIds = <String>[];
      await tester.pumpWidget(
        MaterialApp(
          home: ComfyUIWorkflowsScreen(
            ensureConversation: () async => 'conversation-throw-retry',
            loadStatus: () async => status(available: true),
            pickWorkflow: () async => graphBytes,
            executeWorkflow:
                ({
                  required graph,
                  required task,
                  required outputNodeIds,
                  required requestId,
                  required conversationId,
                }) async {
                  executions++;
                  return {
                    'status': 'completed',
                    'task': 'image',
                    'workflow_fingerprint': List.filled(64, 'e').join(),
                    'assets': [
                      {
                        'output_node_id': '9',
                        'asset': {
                          'asset_id': 'ast_12345678901234567890123456789012',
                          'media_type': 'image/png',
                        },
                      },
                    ],
                  };
                },
            publishMessage:
                ({
                  required conversationId,
                  required content,
                  required requestId,
                }) async {
                  publications++;
                  publicationRequestIds.add(requestId);
                  if (publications == 1) {
                    throw StateError('temporary transcript write failure');
                  }
                  return true;
                },
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-import-workflow')),
      );
      await enterTextVisible(
        tester,
        find.byKey(const ValueKey('comfyui-output-node-ids')),
        '9',
      );
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-execute-workflow')),
      );

      expect(executions, 1);
      expect(publications, 1);
      expect(
        find.byKey(const ValueKey('comfyui-publication-error')),
        findsOneWidget,
      );
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-retry-publication')),
      );

      expect(executions, 1);
      expect(publications, 2);
      expect(publicationRequestIds.first, publicationRequestIds.last);
      expect(
        find.byKey(const ValueKey('comfyui-output-published')),
        findsOneWidget,
      );
      expect(
        find.byKey(const ValueKey('comfyui-publication-error')),
        findsNothing,
      );
    },
  );

  testWidgets(
    'retries transcript refresh without republishing or re-executing',
    (tester) async {
      var executions = 0;
      var publications = 0;
      var refreshes = 0;
      await tester.pumpWidget(
        MaterialApp(
          home: ComfyUIWorkflowsScreen(
            ensureConversation: () async => 'conversation-refresh-retry',
            loadStatus: () async => status(available: true),
            pickWorkflow: () async => graphBytes,
            executeWorkflow:
                ({
                  required graph,
                  required task,
                  required outputNodeIds,
                  required requestId,
                  required conversationId,
                }) async {
                  executions++;
                  return {
                    'status': 'completed',
                    'task': 'image',
                    'workflow_fingerprint': List.filled(64, 'c').join(),
                    'assets': [
                      {
                        'output_node_id': '9',
                        'asset': {
                          'asset_id': 'ast_12345678901234567890123456789012',
                          'media_type': 'image/png',
                        },
                      },
                    ],
                  };
                },
            publishMessage:
                ({
                  required conversationId,
                  required content,
                  required requestId,
                }) async {
                  publications++;
                  return true;
                },
            onConversationUpdated: () async {
              refreshes++;
              if (refreshes == 1) {
                throw StateError('temporary transcript refresh failure');
              }
            },
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-import-workflow')),
      );
      await enterTextVisible(
        tester,
        find.byKey(const ValueKey('comfyui-output-node-ids')),
        '9',
      );
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-execute-workflow')),
      );

      expect(executions, 1);
      expect(publications, 1);
      expect(refreshes, 1);
      expect(
        find.byKey(const ValueKey('comfyui-output-published')),
        findsOneWidget,
      );
      expect(
        find.byKey(const ValueKey('comfyui-conversation-refresh-error')),
        findsOneWidget,
      );
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-retry-conversation-refresh')),
      );

      expect(executions, 1);
      expect(publications, 1);
      expect(refreshes, 2);
      expect(
        find.byKey(const ValueKey('comfyui-conversation-refresh-error')),
        findsNothing,
      );
      expect(
        find.byKey(const ValueKey('comfyui-output-published')),
        findsOneWidget,
      );
    },
  );

  testWidgets('rejects duplicate output IDs before dispatch', (tester) async {
    var calls = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => status(available: true),
          pickWorkflow: () async => graphBytes,
          executeWorkflow:
              ({
                required graph,
                required task,
                required outputNodeIds,
                required requestId,
                required conversationId,
              }) async {
                calls++;
                return {};
              },
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-import-workflow')),
    );
    await enterTextVisible(
      tester,
      find.byKey(const ValueKey('comfyui-output-node-ids')),
      '9, 9',
    );
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-execute-workflow')),
    );

    expect(calls, 0);
    expect(
      find.textContaining('Output node IDs must be unique'),
      findsOneWidget,
    );
  });

  testWidgets('refreshes status on explicit request', (tester) async {
    var calls = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async {
            calls++;
            return status();
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(calls, 1);

    await tester.tap(find.byKey(const ValueKey('comfyui-status-refresh')));
    await tester.pumpAndSettle();
    expect(calls, 2);
  });
  testWidgets('loads and previews request-owned image output bytes', (
    tester,
  ) async {
    var loadedTask = '';
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          ensureConversation: () async => 'conversation-preview-id',
          publishMessage:
              ({
                required conversationId,
                required content,
                required requestId,
              }) async => true,
          loadStatus: () async => status(available: true),
          pickWorkflow: () async => graphBytes,
          loadAssetBytes:
              ({
                required task,
                required assetId,
                required requestId,
                required conversationId,
              }) async {
                loadedTask = task;
                expect(assetId, 'ast_12345678901234567890123456789012');
                expect(requestId, isNotEmpty);
                expect(conversationId, 'conversation-preview-id');
                return Uint8List.fromList(const [
                  137,
                  80,
                  78,
                  71,
                  13,
                  10,
                  26,
                  10,
                ]);
              },
          executeWorkflow:
              ({
                required graph,
                required task,
                required outputNodeIds,
                required requestId,
                required conversationId,
              }) async => {
                'status': 'completed',
                'task': task,
                'workflow_fingerprint': List.filled(64, 'e').join(),
                'assets': [
                  {
                    'output_node_id': '9',
                    'asset': {
                      'asset_id': 'ast_12345678901234567890123456789012',
                      'media_type': 'image/png',
                      'size_bytes': 8,
                    },
                  },
                ],
              },
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-import-workflow')),
    );
    await enterTextVisible(
      tester,
      find.byKey(const ValueKey('comfyui-output-node-ids')),
      '9',
    );
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-execute-workflow')),
    );
    await tester.pumpAndSettle();
    expect(loadedTask, 'image');
    expect(find.byType(Image), findsOneWidget);
    expect(find.text('Export image'), findsOneWidget);
  });
  testWidgets(
    'closes the active asset download HTTP client when the screen is disposed',
    (tester) async {
      const authChannel = MethodChannel('com.myagent/backend-supervisor');
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(authChannel, (call) async {
            if (call.method == 'getLocalClientToken') {
              return List.filled(64, 'a').join();
            }
            return null;
          });
      addTearDown(() {
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(authChannel, null);
      });
      expect(await LocalBackendAuth.initialize(), isTrue);

      const assetId = 'ast_12345678901234567890123456789012';
      final started = Completer<void>();
      final pendingResponse = Completer<http.Response>();
      final client = TrackingMockClient((request) {
        expect(request.method, 'GET');
        expect(request.url.path, '/api/v1/chat-assets/$assetId/content');
        expect(request.url.queryParameters['request_id'], isNotEmpty);
        expect(
          request.url.queryParameters['conversation_id'],
          'conversation-asset-dispose-id',
        );
        started.complete();
        return pendingResponse.future;
      });

      await tester.pumpWidget(
        MaterialApp(
          home: ComfyUIWorkflowsScreen(
            loadStatus: () async => status(available: true),
            ensureConversation: () async => 'conversation-asset-dispose-id',
            pickWorkflow: () async => graphBytes,
            createExecutionClient: () => client,
            executeWorkflow:
                ({
                  required graph,
                  required task,
                  required outputNodeIds,
                  required requestId,
                  required conversationId,
                }) async => {
                  'status': 'completed',
                  'task': task,
                  'workflow_fingerprint': List.filled(64, 'b').join(),
                  'assets': [
                    {
                      'output_node_id': '9',
                      'asset': {
                        'asset_id': assetId,
                        'media_type': 'image/png',
                        'size_bytes': 8,
                      },
                    },
                  ],
                },
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-import-workflow')),
      );
      await enterTextVisible(
        tester,
        find.byKey(const ValueKey('comfyui-output-node-ids')),
        '9',
      );
      final executeButton = find.byKey(
        const ValueKey('comfyui-execute-workflow'),
      );
      await tester.ensureVisible(executeButton);
      await tester.pumpAndSettle();
      await tester.tap(executeButton);
      await tester.pump();
      await tester.runAsync(
        () => started.future.timeout(const Duration(seconds: 5)),
      );

      await tester.pumpWidget(const SizedBox.shrink());
      expect(client.closed, isTrue);

      pendingResponse.complete(http.Response('asset unavailable', 503));
      await tester.pump();
    },
  );

  testWidgets(
    'defers video asset download until export and closes it on screen disposal',
    (tester) async {
      const authChannel = MethodChannel('com.myagent/backend-supervisor');
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(authChannel, (call) async {
            if (call.method == 'getLocalClientToken') {
              return List.filled(64, 'a').join();
            }
            return null;
          });
      addTearDown(() {
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(authChannel, null);
      });
      expect(await LocalBackendAuth.initialize(), isTrue);

      const assetId = 'vid_12345678901234567890123456789012';
      final started = Completer<void>();
      final pendingResponse = Completer<http.Response>();
      final client = TrackingMockClient((request) {
        expect(request.method, 'GET');
        expect(request.url.path, '/api/v1/video-generation/assets/$assetId');
        expect(request.url.queryParameters['request_id'], isNotEmpty);
        expect(
          request.url.queryParameters['conversation_id'],
          'conversation-video-asset-dispose-id',
        );
        started.complete();
        return pendingResponse.future;
      });

      await tester.pumpWidget(
        MaterialApp(
          home: ComfyUIWorkflowsScreen(
            loadStatus: () async => status(available: true),
            ensureConversation: () async =>
                'conversation-video-asset-dispose-id',
            pickWorkflow: () async => graphBytes,
            createExecutionClient: () => client,
            publishMessage:
                ({
                  required conversationId,
                  required content,
                  required requestId,
                }) async => true,
            executeWorkflow:
                ({
                  required graph,
                  required task,
                  required outputNodeIds,
                  required requestId,
                  required conversationId,
                }) async {
                  expect(task, 'video');
                  return {
                    'status': 'completed',
                    'task': task,
                    'workflow_fingerprint': List.filled(64, 'c').join(),
                    'assets': [
                      {
                        'output_node_id': '9',
                        'asset': {
                          'asset_id': assetId,
                          'media_type': 'video/mp4',
                          'size_bytes': 8,
                        },
                      },
                    ],
                  };
                },
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-import-workflow')),
      );
      final taskDropdown = find.byType(DropdownButtonFormField<String>);
      await tester.ensureVisible(taskDropdown);
      await tester.tap(taskDropdown);
      await tester.pumpAndSettle();
      await tester.tap(find.text('Video').last);
      await tester.pumpAndSettle();
      await enterTextVisible(
        tester,
        find.byKey(const ValueKey('comfyui-output-node-ids')),
        '9',
      );
      final executeButton = find.byKey(
        const ValueKey('comfyui-execute-workflow'),
      );
      await tester.ensureVisible(executeButton);
      await tester.pumpAndSettle();
      await tester.tap(executeButton);
      await tester.pumpAndSettle();

      expect(started.isCompleted, isFalse);
      final exportButton = find.byKey(
        const ValueKey('comfyui-export-$assetId'),
      );
      await tester.ensureVisible(exportButton);
      await tester.pumpAndSettle();
      expect(find.text('Export video'), findsOneWidget);
      await tester.tap(exportButton);
      await tester.pump();
      await tester.runAsync(
        () => started.future.timeout(const Duration(seconds: 5)),
      );

      await tester.pumpWidget(const SizedBox.shrink());
      expect(client.closed, isTrue);

      pendingResponse.complete(http.Response('asset unavailable', 503));
      await tester.pump();
    },
  );

  testWidgets(
    'closes the active workflow HTTP client when the screen is disposed',
    (tester) async {
      const authChannel = MethodChannel('com.myagent/backend-supervisor');
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(authChannel, (call) async {
            if (call.method == 'getLocalClientToken') {
              return List.filled(64, 'a').join();
            }
            return null;
          });
      addTearDown(() {
        TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
            .setMockMethodCallHandler(authChannel, null);
      });
      expect(await LocalBackendAuth.initialize(), isTrue);

      final started = Completer<void>();
      final response = Completer<http.Response>();
      final client = TrackingMockClient((request) {
        expect(request.method, 'POST');
        started.complete();
        return response.future;
      });

      await tester.pumpWidget(
        MaterialApp(
          home: ComfyUIWorkflowsScreen(
            loadStatus: () async => status(available: true),
            ensureConversation: () async => 'conversation-dispose-id',
            pickWorkflow: () async => graphBytes,
            createExecutionClient: () => client,
            publishMessage:
                ({
                  required conversationId,
                  required content,
                  required requestId,
                }) async => true,
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tapVisible(
        tester,
        find.byKey(const ValueKey('comfyui-import-workflow')),
      );
      await enterTextVisible(
        tester,
        find.byKey(const ValueKey('comfyui-output-node-ids')),
        '9',
      );
      // The execution intentionally remains pending until after disposal. Do not
      // use tapVisible here: its pumpAndSettle waits forever on the indeterminate
      // progress indicator while the HTTP request is outstanding.
      final executeButton = find.byKey(
        const ValueKey('comfyui-execute-workflow'),
      );
      // The output field is above the button in the scroll view. Make the
      // action target visible before tapping; otherwise the pointer can miss
      // the off-screen button and the request-start future never completes.
      await tester.ensureVisible(executeButton);
      await tester.pumpAndSettle();
      expect(
        tester.widget<FilledButton>(executeButton).onPressed,
        isNotNull,
        reason: 'Workflow must be imported and execution must be enabled.',
      );
      await tester.tap(executeButton);
      await tester.pump();
      await tester.runAsync(
        () => started.future.timeout(const Duration(seconds: 5)),
      );

      await tester.pumpWidget(const SizedBox.shrink());
      expect(client.closed, isTrue);

      response.complete(http.Response('{}', 503));
      await tester.pump();
    },
  );

  testWidgets('retries an ambiguous execution with the same request identity', (
    tester,
  ) async {
    final requestIds = <String>[];
    var attempts = 0;
    var conversationLookups = 0;
    var publications = 0;

    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => status(available: true),
          ensureConversation: () async {
            conversationLookups++;
            return 'conversation-idempotent-retry';
          },
          pickWorkflow: () async => graphBytes,
          loadProgress:
              ({required requestId, required conversationId}) async => {
                'request_id': requestId,
                'conversation_id': conversationId,
                'task': 'image',
                'status': 'running',
                'stage': 'executing_user_workflow',
              },
          executeWorkflow:
              ({
                required graph,
                required task,
                required outputNodeIds,
                required requestId,
                required conversationId,
              }) async {
                requestIds.add(requestId);
                attempts++;
                if (attempts == 1) {
                  throw const ComfyUIWorkflowRetryableException(
                    'simulated lost HTTP response',
                  );
                }
                return {
                  'status': 'completed',
                  'task': task,
                  'workflow_fingerprint': List.filled(64, 'd').join(),
                  'assets': [
                    {
                      'output_node_id': '9',
                      'asset': {
                        'asset_id': 'ast_12345678901234567890123456789012',
                        'media_type': 'image/png',
                        'size_bytes': 8,
                      },
                    },
                  ],
                };
              },
          publishMessage:
              ({
                required conversationId,
                required content,
                required requestId,
              }) async {
                publications++;
                expect(conversationId, 'conversation-idempotent-retry');
                expect(
                  content,
                  contains('ast_12345678901234567890123456789012'),
                );
                expect(requestId, requestIds.first);
                return true;
              },
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-import-workflow')),
    );
    await enterTextVisible(
      tester,
      find.byKey(const ValueKey('comfyui-output-node-ids')),
      '9',
    );
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-execute-workflow')),
    );

    expect(requestIds, hasLength(1));
    expect(conversationLookups, 1);
    expect(
      find.byKey(const ValueKey('comfyui-retry-execution')),
      findsOneWidget,
    );
    expect(
      find.byKey(const ValueKey('comfyui-retry-execution-disclosure')),
      findsOneWidget,
    );

    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-retry-execution')),
    );

    expect(requestIds, hasLength(2));
    expect(requestIds[1], requestIds[0]);
    expect(conversationLookups, 1);
    expect(publications, 1);
    expect(
      find.byKey(const ValueKey('comfyui-output-published')),
      findsOneWidget,
    );
    expect(find.byKey(const ValueKey('comfyui-retry-execution')), findsNothing);
  });

  testWidgets('cancels a running workflow by closing only its request client', (
    tester,
  ) async {
    final started = Completer<void>();
    final execution = Completer<Map<String, dynamic>>();
    final firstClient = TrackingMockClient(
      (request) async => http.Response('{}', 500),
    );
    final replacementClient = TrackingMockClient(
      (request) async => http.Response('{}', 500),
    );
    final clients = <TrackingMockClient>[firstClient, replacementClient];
    var published = 0;

    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => status(available: true),
          ensureConversation: () async => 'conversation-cancel-id',
          pickWorkflow: () async => graphBytes,
          createExecutionClient: () => clients.removeAt(0),
          executeWorkflow:
              ({
                required graph,
                required task,
                required outputNodeIds,
                required requestId,
                required conversationId,
              }) {
                started.complete();
                return execution.future;
              },
          publishMessage:
              ({
                required conversationId,
                required content,
                required requestId,
              }) async {
                published++;
                return true;
              },
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-import-workflow')),
    );
    await enterTextVisible(
      tester,
      find.byKey(const ValueKey('comfyui-output-node-ids')),
      '9',
    );
    final executeButton = find.byKey(
      const ValueKey('comfyui-execute-workflow'),
    );
    await tester.ensureVisible(executeButton);
    await tester.pumpAndSettle();
    await tester.tap(executeButton);
    await tester.pump();
    await tester.runAsync(
      () => started.future.timeout(const Duration(seconds: 5)),
    );

    final cancelButton = find.byKey(const ValueKey('comfyui-cancel-execution'));
    await tester.ensureVisible(cancelButton);
    await tester.tap(cancelButton);
    await tester.pump();
    expect(firstClient.closed, isTrue);
    expect(find.text('Cancelling workflow…'), findsOneWidget);

    execution.complete({
      'status': 'completed',
      'task': 'image',
      'workflow_fingerprint': List.filled(64, 'a').join(),
      'assets': const [],
    });
    await tester.pumpAndSettle();

    expect(published, 0);
    expect(cancelButton, findsNothing);
    expect(replacementClient.closed, isFalse);

    await tester.pumpWidget(const SizedBox.shrink());
    expect(replacementClient.closed, isTrue);
  });
}
