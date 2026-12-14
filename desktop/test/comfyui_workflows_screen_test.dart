import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/screens/comfyui_workflows_screen.dart';

void main() {
  const disclosure =
      'Custom Nodes run with the current user privileges; no sandbox or filesystem confinement.';
  final graph = <String, dynamic>{
    '1': {'class_type': 'User.CustomLoader', 'inputs': {}},
    '9': {'class_type': 'User.SaveImage', 'inputs': {'images': ['1', 0]}},
  };
  final graphBytes = Uint8List.fromList(utf8.encode(jsonEncode(graph)));

  Map<String, dynamic> status({bool available = false}) => {
    'available': available,
    'supported_tasks': ['image', 'video'],
    'execution_mode': available ? 'user_owned_trusted_local' : 'unavailable',
    'process_lifecycle': available ? 'user_owned_not_managed' : 'not_reported',
    'custom_nodes_disclosure': available ? disclosure : null,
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

  testWidgets('shows unavailable state without inventing a process binding', (tester) async {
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
    expect(find.textContaining('cannot attach to an arbitrary PID'), findsOneWidget);
    expect(find.textContaining('image, video'), findsOneWidget);
    await tapVisible(
      tester,
      find.byKey(const ValueKey('comfyui-import-workflow')),
    );
    expect(
      tester.widget<FilledButton>(
        find.byKey(const ValueKey('comfyui-execute-workflow')),
      ).onPressed,
      isNull,
    );
  });

  testWidgets('shows Trusted Local disclosure before workflow dispatch', (tester) async {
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

  testWidgets('imports and dispatches the exact native graph for image or video', (tester) async {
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
          publishMessage: ({required conversationId, required content, required requestId}) async {
            expect(conversationId, 'conversation-test-id');
            expect(requestId, matches(RegExp(r'^[0-9a-f]{32}
          pickWorkflow: () async => graphBytes,
          executeWorkflow: ({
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
    expect(publishedContent, '[MYAGENT_IMAGE_ASSET:ast_12345678901234567890123456789012]');
    expect(transcriptRefreshed, isTrue);
    expect(find.byKey(const ValueKey('comfyui-output-published')), findsOneWidget);
  });

  testWidgets('retries transcript publication without re-executing workflow', (tester) async {
    var executions = 0;
    var publications = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          ensureConversation: () async => 'conversation-retry-id',
          loadStatus: () async => status(available: true),
          pickWorkflow: () async => graphBytes,
          executeWorkflow: ({required graph, required task, required outputNodeIds, required requestId, required conversationId}) async {
            executions++;
            return {
              'status': 'completed',
              'task': 'image',
              'workflow_fingerprint': List.filled(64, 'f').join(),
              'assets': [
                {'output_node_id': '9', 'asset': {'asset_id': 'ast_12345678901234567890123456789012', 'media_type': 'image/png'}},
              ],
            };
          },
          publishMessage: ({required conversationId, required content, required requestId}) async {
            publications++;
            return publications > 1;
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tapVisible(tester, find.byKey(const ValueKey('comfyui-import-workflow')));
    await enterTextVisible(tester, find.byKey(const ValueKey('comfyui-output-node-ids')), '9');
    await tapVisible(tester, find.byKey(const ValueKey('comfyui-execute-workflow')));
    expect(executions, 1);
    expect(publications, 1);
    expect(find.byKey(const ValueKey('comfyui-publication-error')), findsOneWidget);

    await tapVisible(tester, find.byKey(const ValueKey('comfyui-retry-publication')));
    expect(executions, 1);
    expect(publications, 2);
    expect(find.byKey(const ValueKey('comfyui-output-published')), findsOneWidget);
  });

  testWidgets('rejects duplicate output IDs before dispatch', (tester) async {
    var calls = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => status(available: true),
          pickWorkflow: () async => graphBytes,
          executeWorkflow: ({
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
    expect(find.textContaining('Output node IDs must be unique'), findsOneWidget);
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
  testWidgets('loads and previews request-owned image output bytes', (tester) async {
    var loadedTask = '';
    await tester.pumpWidget(MaterialApp(home: ComfyUIWorkflowsScreen(
      ensureConversation: () async => 'conversation-preview-id',
      publishMessage: ({required conversationId, required content, required requestId}) async => true,
      loadStatus: () async => status(available: true),
      pickWorkflow: () async => graphBytes,
      loadAssetBytes: ({required task, required assetId, required requestId, required conversationId}) async {
        loadedTask = task;
        expect(assetId, 'ast_12345678901234567890123456789012');
        expect(requestId, isNotEmpty);
        expect(conversationId, 'conversation-preview-id');
        return Uint8List.fromList(const [137, 80, 78, 71, 13, 10, 26, 10]);
      },
      executeWorkflow: ({required graph, required task, required outputNodeIds, required requestId, required conversationId}) async => {
        'status': 'completed', 'task': task, 'workflow_fingerprint': List.filled(64, 'e').join(),
        'assets': [{'output_node_id': '9', 'asset': {'asset_id': 'ast_12345678901234567890123456789012', 'media_type': 'image/png', 'size_bytes': 8}}],
      },
    )));
    await tester.pumpAndSettle();
    await tapVisible(tester, find.byKey(const ValueKey('comfyui-import-workflow')));
    await enterTextVisible(tester, find.byKey(const ValueKey('comfyui-output-node-ids')), '9');
    await tapVisible(tester, find.byKey(const ValueKey('comfyui-execute-workflow')));
    await tester.pumpAndSettle();
    expect(loadedTask, 'image');
    expect(find.byType(Image), findsOneWidget);
    expect(find.text('Export image'), findsOneWidget);
  });
}
)));
            publishedContent = content;
            return true;
          },
          onConversationUpdated: () async => transcriptRefreshed = true,
          loadStatus: () async => status(available: true),
          pickWorkflow: () async => graphBytes,
          executeWorkflow: ({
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
            expect(conversationId, startsWith('comfyui-'));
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
  });

  testWidgets('rejects duplicate output IDs before dispatch', (tester) async {
    var calls = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: ComfyUIWorkflowsScreen(
          loadStatus: () async => status(available: true),
          pickWorkflow: () async => graphBytes,
          executeWorkflow: ({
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
    expect(find.textContaining('Output node IDs must be unique'), findsOneWidget);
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
  testWidgets('loads and previews request-owned image output bytes', (tester) async {
    var loadedTask = '';
    await tester.pumpWidget(MaterialApp(home: ComfyUIWorkflowsScreen(
      loadStatus: () async => status(available: true),
      pickWorkflow: () async => graphBytes,
      loadAssetBytes: ({required task, required assetId, required requestId, required conversationId}) async {
        loadedTask = task;
        expect(assetId, 'ast_12345678901234567890123456789012');
        expect(requestId, isNotEmpty);
        expect(conversationId, startsWith('comfyui-'));
        return Uint8List.fromList(const [137, 80, 78, 71, 13, 10, 26, 10]);
      },
      executeWorkflow: ({required graph, required task, required outputNodeIds, required requestId, required conversationId}) async => {
        'status': 'completed', 'task': task, 'workflow_fingerprint': List.filled(64, 'e').join(),
        'assets': [{'output_node_id': '9', 'asset': {'asset_id': 'ast_12345678901234567890123456789012', 'media_type': 'image/png', 'size_bytes': 8}}],
      },
    )));
    await tester.pumpAndSettle();
    await tapVisible(tester, find.byKey(const ValueKey('comfyui-import-workflow')));
    await enterTextVisible(tester, find.byKey(const ValueKey('comfyui-output-node-ids')), '9');
    await tapVisible(tester, find.byKey(const ValueKey('comfyui-execute-workflow')));
    await tester.pumpAndSettle();
    expect(loadedTask, 'image');
    expect(find.byType(Image), findsOneWidget);
    expect(find.text('Export image'), findsOneWidget);
  });
}
