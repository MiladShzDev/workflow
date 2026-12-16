import 'package:desktop/services/computer_use_operation_runner.dart';
import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> _operation({
  List<String> actionTypes = const ['LAUNCH_APPLICATION', 'FOCUS_APPLICATION'],
  String status = 'approved',
  List<Map<String, dynamic>> ledger = const [],
  List<String>? effects,
  List<String>? conditions,
  String target = 'Calculator',
  List<Map<String, dynamic>> contentBindings = const [],
}) {
  final expectedEffects =
      effects ??
      [
        if (actionTypes.contains('LAUNCH_APPLICATION')) 'application.launch',
        if (actionTypes.contains('FOCUS_APPLICATION')) 'application.focus',
        if (actionTypes.contains('CLICK')) 'ui.checkbox.toggle',
        if (actionTypes.contains('PRESS_KEY')) 'ui.press_key.tab',
        if (actionTypes.contains('TYPE_TEXT')) 'ui.type_text',
      ];
  final expectedConditions =
      conditions ??
      [
        if (actionTypes.contains('LAUNCH_APPLICATION')) 'application_running',
        if (actionTypes.contains('FOCUS_APPLICATION')) 'application_focused',
        if (actionTypes.contains('CLICK')) 'checkbox_state_toggled',
        if (actionTypes.contains('PRESS_KEY')) 'focus_moved_to_other_control',
        if (actionTypes.contains('TYPE_TEXT')) 'target_contains_approved_text',
      ];
  final actionPlan = actionTypes
      .map((type) {
        if (type == 'LAUNCH_APPLICATION' || type == 'FOCUS_APPLICATION') {
          return {
            'action_type': type,
            'target': {'kind': 'application', 'application_id': target},
          };
        }
        return {
          'action_type': type,
          'target': {
            'kind': 'semantic_element',
            'role': type == 'CLICK' ? 'AXCheckBox' : 'AXTextField',
            'label': type == 'CLICK' ? 'Enable feature' : 'Input',
            'identifier': type == 'CLICK' ? 'enable-feature' : 'input',
          },
        };
      })
      .toList(growable: false);
  return {
    'operation_id': 'd' * 32,
    'approval_id': 'a' * 32,
    'operation_digest': 'b' * 64,
    'request_id': 'request-076-runner',
    'conversation_id': 'c' * 32,
    'status': status,
    'action_ledger': ledger,
    'envelope': {
      'schema_version': '1.0',
      'operation_id': 'd' * 32,
      'request_id': 'request-076-runner',
      'conversation_id': 'c' * 32,
      'intent': {
        'goal': 'Open Calculator and focus it',
        'success_conditions': expectedConditions,
      },
      'scope': {
        'application_targets': [target],
        'allowed_paths': [],
        'allowed_effects': expectedEffects,
        'allowed_action_types': actionTypes,
        'max_action_count': actionTypes.length,
        'deadline_seconds': 120,
      },
      'action_plan': actionPlan,
      'content_bindings': contentBindings,
      'visual_observation': {
        'local_capture_allowed': false,
        'remote_provider_disclosure_allowed': false,
      },
    },
  };
}

Map<String, dynamic> _entry({
  required int sequence,
  required String actionType,
  required String actionId,
  required String status,
}) {
  final postcondition = actionType == 'LAUNCH_APPLICATION'
      ? 'application_running'
      : 'application_focused';
  return {
    'action_id': actionId,
    'sequence': sequence,
    'action_type': actionType,
    'effect': actionType == 'LAUNCH_APPLICATION'
        ? 'application.launch'
        : 'application.focus',
    'target_binding_ref': 'application-target:v1:' + ('d' * 64),
    'content_binding_ref': null,
    'parameters': {'application': 'Calculator'},
    'preconditions': [
      'request_active',
      'effective_policy_allows_action',
      'operation_approval_bound_to_digest',
    ],
    'postconditions': [postcondition],
    'action_digest': 'e' * 64,
    'idempotency_key': 'd' * 32 + '-action-' + sequence.toString(),
    'status': status,
    'created_at': '2026-11-10T12:00:00+00:00',
    if (status == 'succeeded') ...{
      'outcome_verified': true,
      'outcome_at': '2026-11-10T12:00:01+00:00',
      'evidence_id': 'f' * 32,
    },
  };
}

void main() {
  test(
    'runs launch then focus and independently finalizes after verified Actions',
    () async {
      final calls = <String>[];
      final operation = _operation();
      final result = await ComputerUseOperationRunner.run(
        operation: operation,
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async {
              calls.add('admit:' + action);
              expect(parameters, {'application': 'Calculator'});
              expect(
                idempotencyKey,
                'd' * 32 +
                    '-action-' +
                    (calls.where((item) => item.startsWith('admit:')).length)
                        .toString(),
              );
              final sequence = action == 'launch_application' ? 1 : 2;
              final actionId = action == 'launch_application'
                  ? '1' * 32
                  : '2' * 32;
              return {
                'status': 'admitted',
                'action': _entry(
                  sequence: sequence,
                  actionType: action == 'launch_application'
                      ? 'LAUNCH_APPLICATION'
                      : 'FOCUS_APPLICATION',
                  actionId: actionId,
                  status: 'admitted',
                ),
              };
            },
        executeAction: (actionId) async {
          calls.add('execute:' + actionId);
          return {
            'success': true,
            'operation_id': 'd' * 32,
            'action_id': actionId,
            'status': 'succeeded',
          };
        },
        finalizeOperation: () async {
          calls.add('finalize');
          return {
            'success': true,
            'operation_id': 'd' * 32,
            'status': 'succeeded',
          };
        },
      );

      expect(result.succeeded, isTrue);
      expect(calls, [
        'admit:launch_application',
        'execute:' + ('1' * 32),
        'admit:focus_application',
        'execute:' + ('2' * 32),
        'finalize',
      ]);
    },
  );

  test(
    'runs launch, focus, and exact bound text entry under one approved Operation',
    () async {
      final operation = _operation(
        target: 'com.example.editor',
        actionTypes: const [
          'LAUNCH_APPLICATION',
          'FOCUS_APPLICATION',
          'TYPE_TEXT',
        ],
        contentBindings: [
          {
            'content_id': 'text-1',
            'media_type': 'text/plain',
            'encoding': 'utf-8',
            'byte_length': 5,
            'sha256': 'c' * 64,
            'binding_mode': 'exact',
          },
        ],
      );
      final calls = <String>[];
      final target = {
        'observation_ref': 'o' * 43,
        'application_id': 'com.example.editor',
        'window_id': 'Document',
        'element_id': 'text-field',
      };
      final actionTypes = {
        'launch_application': 'LAUNCH_APPLICATION',
        'focus_application': 'FOCUS_APPLICATION',
        'type_text': 'TYPE_TEXT',
      };
      final effects = {
        'LAUNCH_APPLICATION': 'application.launch',
        'FOCUS_APPLICATION': 'application.focus',
        'TYPE_TEXT': 'ui.type_text',
      };
      final conditions = {
        'LAUNCH_APPLICATION': 'application_running',
        'FOCUS_APPLICATION': 'application_focused',
        'TYPE_TEXT': 'target_contains_approved_text',
      };

      final result = await ComputerUseOperationRunner.run(
        operation: operation,
        resolveActionParameters:
            ({
              required actionType,
              required operation,
              required sequence,
            }) async {
              expect(actionType, 'TYPE_TEXT');
              expect(sequence, 3);
              return target;
            },
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async {
              final sequence = calls.length + 1;
              calls.add(action);
              final type = actionTypes[action]!;
              return {
                'status': 'admitted',
                'action': {
                  'action_id': sequence.toString() * 32,
                  'sequence': sequence,
                  'action_type': type,
                  'effect': effects[type],
                  'target_binding_ref':
                      type == 'LAUNCH_APPLICATION' ||
                          type == 'FOCUS_APPLICATION'
                      ? 'application-target:v1:${'d' * 64}'
                      : 'operation-target:v1:${'d' * 64}',
                  'content_binding_ref': null,
                  'parameters': parameters,
                  'preconditions': [
                    'request_active',
                    'effective_policy_allows_action',
                    if (type == 'TYPE_TEXT')
                      'target_revalidated_before_dispatch',
                    'operation_approval_bound_to_digest',
                  ],
                  'postconditions': [conditions[type]],
                  'action_digest': 'e' * 64,
                  'idempotency_key': '${'d' * 32}-action-$sequence',
                  'status': 'admitted',
                  'created_at': '2026-11-10T12:00:00+00:00',
                },
              };
            },
        executeAction: (actionId) async => {
          'success': true,
          'operation_id': 'd' * 32,
          'action_id': actionId,
          'status': 'succeeded',
        },
        finalizeOperation: () async => {
          'success': true,
          'operation_id': 'd' * 32,
          'status': 'succeeded',
        },
      );

      expect(result.succeeded, isTrue);
      expect(calls, ['launch_application', 'focus_application', 'type_text']);
    },
  );

  test(
    'stops after an unverified Action and never dispatches dependent Actions',
    () async {
      final calls = <String>[];
      final result = await ComputerUseOperationRunner.run(
        operation: _operation(),
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async {
              calls.add('admit:' + action);
              return {
                'status': 'admitted',
                'action': _entry(
                  sequence: 1,
                  actionType: 'LAUNCH_APPLICATION',
                  actionId: '1' * 32,
                  status: 'admitted',
                ),
              };
            },
        executeAction: (_) async {
          calls.add('execute');
          return {
            'success': false,
            'operation_id': 'd' * 32,
            'action_id': '1' * 32,
            'status': 'unknown',
          };
        },
        finalizeOperation: () async {
          calls.add('finalize');
          return {
            'success': true,
            'operation_id': 'd' * 32,
            'status': 'succeeded',
          };
        },
      );

      expect(result.succeeded, isFalse);
      expect(result.mayHaveSideEffects, isTrue);
      expect(calls, ['admit:launch_application', 'execute']);
    },
  );

  test(
    'does not report side effects for invalid admission before dispatch',
    () async {
      var executed = false;
      final result = await ComputerUseOperationRunner.run(
        operation: _operation(actionTypes: ['LAUNCH_APPLICATION']),
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async {
              final entry = _entry(
                sequence: 1,
                actionType: 'LAUNCH_APPLICATION',
                actionId: '1' * 32,
                status: 'admitted',
              );
              entry['effect'] = 'application.focus';
              return {'status': 'admitted', 'action': entry};
            },
        executeAction: (_) async {
          executed = true;
          return {};
        },
        finalizeOperation: () async => {},
      );

      expect(result.succeeded, isFalse);
      expect(result.resultCode, 'operation_action_admission_not_confirmed');
      expect(result.mayHaveSideEffects, isFalse);
      expect(executed, isFalse);
    },
  );

  test(
    'does not replay an admitted Action with an ambiguous outcome',
    () async {
      final operation = _operation(
        status: 'executing',
        ledger: [
          _entry(
            sequence: 1,
            actionType: 'LAUNCH_APPLICATION',
            actionId: '1' * 32,
            status: 'admitted',
          ),
        ],
      );
      expect(ComputerUseOperationRunner.canResume(operation), isFalse);
      var calls = 0;
      final result = await ComputerUseOperationRunner.run(
        operation: operation,
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async {
              calls++;
              return {};
            },
        executeAction: (_) async {
          calls++;
          return {};
        },
        finalizeOperation: () async {
          calls++;
          return {};
        },
      );
      expect(result.succeeded, isFalse);
      expect(result.mayHaveSideEffects, isTrue);
      expect(calls, 0);
    },
  );

  test(
    'resumes only after the previous Action has a verified durable success',
    () async {
      final operation = _operation(
        status: 'executing',
        ledger: [
          _entry(
            sequence: 1,
            actionType: 'LAUNCH_APPLICATION',
            actionId: '1' * 32,
            status: 'succeeded',
          ),
        ],
      );
      expect(ComputerUseOperationRunner.canResume(operation), isTrue);
      final calls = <String>[];
      final result = await ComputerUseOperationRunner.run(
        operation: operation,
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async {
              calls.add('admit:' + action);
              return {
                'status': 'admitted',
                'action': _entry(
                  sequence: 2,
                  actionType: 'FOCUS_APPLICATION',
                  actionId: '2' * 32,
                  status: 'admitted',
                ),
              };
            },
        executeAction: (actionId) async {
          calls.add('execute:' + actionId);
          return {
            'success': true,
            'operation_id': 'd' * 32,
            'action_id': actionId,
            'status': 'succeeded',
          };
        },
        finalizeOperation: () async {
          calls.add('finalize');
          return {
            'success': true,
            'operation_id': 'd' * 32,
            'status': 'succeeded',
          };
        },
      );
      expect(result.succeeded, isTrue);
      expect(calls, [
        'admit:focus_application',
        'execute:' + ('2' * 32),
        'finalize',
      ]);
    },
  );

  test(
    'accepts a verified idempotent admission replay without re-executing it',
    () async {
      final operation = _operation(actionTypes: ['LAUNCH_APPLICATION']);
      final calls = <String>[];
      final result = await ComputerUseOperationRunner.run(
        operation: operation,
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async {
              calls.add('admit');
              return {
                'status': 'idempotent_replay',
                'action': _entry(
                  sequence: 1,
                  actionType: 'LAUNCH_APPLICATION',
                  actionId: '1' * 32,
                  status: 'succeeded',
                ),
              };
            },
        executeAction: (_) async {
          calls.add('execute');
          return {};
        },
        finalizeOperation: () async {
          calls.add('finalize');
          return {
            'success': true,
            'operation_id': 'd' * 32,
            'status': 'succeeded',
          };
        },
      );
      expect(result.succeeded, isTrue);
      expect(calls, ['admit', 'finalize']);
    },
  );

  test('rejects unsupported Action types and malformed effect sets', () {
    expect(
      ComputerUseOperationRunner.canResume(_operation(actionTypes: ['SCROLL'])),
      isFalse,
    );
    expect(
      ComputerUseOperationRunner.canResume(
        _operation(
          actionTypes: ['CLICK'],
          effects: ['ui.checkbox.toggle', 'extra.effect'],
        ),
      ),
      isFalse,
    );
    expect(
      ComputerUseOperationRunner.canResume(
        _operation(
          effects: ['application.launch', 'application.focus', 'ui.click'],
        ),
      ),
      isFalse,
    );
    final captureRequest = _operation();
    (captureRequest['envelope'] as Map)['visual_observation'] = {
      'local_capture_allowed': true,
      'remote_provider_disclosure_allowed': false,
    };
    // The runner does not authorize or perform capture. Desktop requires the
    // separate Backend-authenticated consent before calling the native client.
    expect(ComputerUseOperationRunner.canResume(captureRequest), isTrue);

    final remoteDisclosure = _operation();
    (remoteDisclosure['envelope'] as Map)['visual_observation'] = {
      'local_capture_allowed': true,
      'remote_provider_disclosure_allowed': true,
    };
    expect(ComputerUseOperationRunner.canResume(remoteDisclosure), isFalse);
  });

  test(
    'refuses interactive Operations without a digest-bound target plan',
    () async {
      final operation = _operation(
        target: 'com.example.editor',
        actionTypes: ['TYPE_TEXT'],
        contentBindings: [
          {
            'content_id': 'text-1',
            'media_type': 'text/plain',
            'encoding': 'utf-8',
            'byte_length': 5,
            'sha256': 'c' * 64,
            'binding_mode': 'exact',
          },
        ],
      );
      (operation['envelope'] as Map).remove('action_plan');

      final result = await ComputerUseOperationRunner.run(
        operation: operation,
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async => fail('an unplanned Action must not be admitted'),
        executeAction: (actionId) async =>
            fail('an unplanned Action must not execute'),
        finalizeOperation: () async =>
            fail('an unplanned Operation must not finalize'),
      );

      expect(result.status, ComputerUseOperationRunStatus.stopped);
      expect(result.mayHaveSideEffects, isFalse);
    },
  );

  test(
    'runs independent observation after verified Actions and before finalization',
    () async {
      final calls = <String>[];
      final result = await ComputerUseOperationRunner.run(
        operation: _operation(actionTypes: ['LAUNCH_APPLICATION']),
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async => {
              'status': 'admitted',
              'action': _entry(
                sequence: 1,
                actionType: 'LAUNCH_APPLICATION',
                actionId: '1' * 32,
                status: 'admitted',
              ),
            },
        executeAction: (actionId) async => {
          'success': true,
          'operation_id': 'd' * 32,
          'action_id': actionId,
          'status': 'succeeded',
        },
        observeOperation: () async {
          calls.add('observe');
        },
        finalizeOperation: () async {
          calls.add('finalize');
          return {
            'success': true,
            'operation_id': 'd' * 32,
            'status': 'succeeded',
          };
        },
      );
      expect(result.succeeded, isTrue);
      expect(calls, ['observe', 'finalize']);
    },
  );

  test(
    'observation callback failure does not erase verified Action success',
    () async {
      var finalized = false;
      final result = await ComputerUseOperationRunner.run(
        operation: _operation(actionTypes: ['LAUNCH_APPLICATION']),
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async => {
              'status': 'admitted',
              'action': _entry(
                sequence: 1,
                actionType: 'LAUNCH_APPLICATION',
                actionId: '2' * 32,
                status: 'admitted',
              ),
            },
        executeAction: (actionId) async => {
          'success': true,
          'operation_id': 'd' * 32,
          'action_id': actionId,
          'status': 'succeeded',
        },
        observeOperation: () async {
          throw StateError('local observation unavailable');
        },
        finalizeOperation: () async {
          finalized = true;
          return {
            'success': true,
            'operation_id': 'd' * 32,
            'status': 'succeeded',
          };
        },
      );
      expect(finalized, isTrue);
      expect(result.succeeded, isTrue);
    },
  );

  final semanticTarget = {
    'observation_ref': 'o' * 43,
    'application_id': 'com.example.editor',
    'window_id': 'Document',
    'element_id': 'consent-checkbox',
  };

  Map<String, dynamic> semanticEntry(
    String type,
    String actionId,
    Map<String, dynamic> parameters,
  ) => {
    'action_id': actionId,
    'sequence': 1,
    'action_type': type,
    'effect': type == 'CLICK'
        ? 'ui.checkbox.toggle'
        : type == 'PRESS_KEY'
        ? 'ui.press_key.tab'
        : 'ui.type_text',
    'target_binding_ref': 'operation-target:v1:' + ('d' * 64),
    'content_binding_ref': null,
    'parameters': parameters,
    'preconditions': [
      'request_active',
      'effective_policy_allows_action',
      'target_revalidated_before_dispatch',
      'operation_approval_bound_to_digest',
    ],
    'postconditions': [
      type == 'CLICK'
          ? 'checkbox_state_toggled'
          : type == 'PRESS_KEY'
          ? 'focus_moved_to_other_control'
          : 'target_contains_approved_text',
    ],
    'action_digest': 'e' * 64,
    'idempotency_key': 'd' * 32 + '-action-1',
    'status': 'admitted',
    'created_at': '2026-11-11T12:00:00+00:00',
  };

  test(
    'rejects semantic Actions with non-canonical effects or postconditions',
    () {
      expect(
        ComputerUseOperationRunner.canResume(
          _operation(actionTypes: ['CLICK'], effects: ['ui.click']),
        ),
        isFalse,
      );
      expect(
        ComputerUseOperationRunner.canResume(
          _operation(actionTypes: ['PRESS_KEY'], effects: ['ui.press_key']),
        ),
        isFalse,
      );
      expect(
        ComputerUseOperationRunner.canResume(
          _operation(
            actionTypes: ['TYPE_TEXT'],
            conditions: ['application_focused'],
          ),
        ),
        isFalse,
      );
    },
  );

  test('resolves and admits semantic CLICK target before dispatch', () async {
    final params = {'target': semanticTarget};
    final order = <String>[];
    final result = await ComputerUseOperationRunner.run(
      operation: _operation(
        actionTypes: ['CLICK'],
        target: 'com.example.editor',
      ),
      resolveActionParameters:
          ({required actionType, required operation, required sequence}) async {
            order.add('resolve:$actionType:$sequence');
            return params;
          },
      admitAction:
          ({
            required action,
            required parameters,
            required idempotencyKey,
          }) async {
            order.add('admit:$action');
            return {
              'status': 'admitted',
              'action': semanticEntry('CLICK', '1' * 32, params),
            };
          },
      executeAction: (id) async {
        order.add('execute');
        return {
          'success': true,
          'operation_id': 'd' * 32,
          'action_id': id,
          'status': 'succeeded',
        };
      },
      finalizeOperation: () async => {
        'success': true,
        'operation_id': 'd' * 32,
        'status': 'succeeded',
      },
    );
    expect(result.succeeded, isTrue);
    expect(order, ['resolve:CLICK:1', 'admit:click', 'execute']);
  });

  test(
    'PRESS_KEY resolver cannot widen the key allowlist beyond Tab',
    () async {
      var admitted = false;
      final params = {'target': semanticTarget, 'key': 'Return'};
      final result = await ComputerUseOperationRunner.run(
        operation: _operation(
          actionTypes: ['PRESS_KEY'],
          target: 'com.example.editor',
        ),
        resolveActionParameters:
            ({
              required actionType,
              required operation,
              required sequence,
            }) async => params,
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async {
              admitted = true;
              return {};
            },
        executeAction: (_) async => {},
        finalizeOperation: () async => {},
      );
      expect(result.resultCode, 'operation_action_parameters_invalid');
      expect(result.mayHaveSideEffects, isFalse);
      expect(admitted, isFalse);
    },
  );

  test(
    'TYPE_TEXT admits only exact bounded binding and target locator, never plaintext',
    () async {
      final binding = {
        'content_id': 'payload-reference',
        'media_type': 'text/plain',
        'encoding': 'utf-8',
        'byte_length': 5,
        'sha256': 'c' * 64,
        'binding_mode': 'exact',
      };
      final params = Map<String, dynamic>.from(semanticTarget);
      var executed = false;
      final result = await ComputerUseOperationRunner.run(
        operation: _operation(
          actionTypes: ['TYPE_TEXT'],
          target: 'com.example.editor',
          contentBindings: [binding],
        ),
        resolveActionParameters:
            ({
              required actionType,
              required operation,
              required sequence,
            }) async => params,
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async => {
              'status': 'admitted',
              'action': semanticEntry('TYPE_TEXT', '2' * 32, params),
            },
        executeAction: (id) async {
          executed = true;
          return {
            'success': true,
            'operation_id': 'd' * 32,
            'action_id': id,
            'status': 'succeeded',
          };
        },
        finalizeOperation: () async => {
          'success': true,
          'operation_id': 'd' * 32,
          'status': 'succeeded',
        },
      );
      expect(result.succeeded, isTrue);
      expect(executed, isTrue);
    },
  );

  test('interactive Action fails closed without a target resolver', () async {
    var admitted = false;
    final result = await ComputerUseOperationRunner.run(
      operation: _operation(
        actionTypes: ['CLICK'],
        target: 'com.example.editor',
      ),
      admitAction:
          ({
            required action,
            required parameters,
            required idempotencyKey,
          }) async {
            admitted = true;
            return {};
          },
      executeAction: (_) async => {},
      finalizeOperation: () async => {},
    );
    expect(result.resultCode, 'operation_action_parameters_unavailable');
    expect(result.mayHaveSideEffects, isFalse);
    expect(admitted, isFalse);
  });

  test(
    'rejects TYPE_TEXT content on other Actions and plaintext target parameters',
    () async {
      final binding = {
        'content_id': 'payload-reference',
        'media_type': 'text/plain',
        'encoding': 'utf-8',
        'byte_length': 5,
        'sha256': 'c' * 64,
        'binding_mode': 'exact',
      };
      expect(
        ComputerUseOperationRunner.canResume(
          _operation(
            actionTypes: ['CLICK'],
            target: 'com.example.editor',
            contentBindings: [binding],
          ),
        ),
        isFalse,
      );
      var admitted = false;
      final result = await ComputerUseOperationRunner.run(
        operation: _operation(
          actionTypes: ['TYPE_TEXT'],
          target: 'com.example.editor',
          contentBindings: [binding],
        ),
        resolveActionParameters:
            ({
              required actionType,
              required operation,
              required sequence,
            }) async => {...semanticTarget, 'text': 'Hello'},
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async {
              admitted = true;
              return {};
            },
        executeAction: (_) async => {},
        finalizeOperation: () async => {},
      );
      expect(result.resultCode, 'operation_action_parameters_invalid');
      expect(result.mayHaveSideEffects, isFalse);
      expect(admitted, isFalse);
    },
  );

  test(
    'rejects a Backend admission receipt that changes the resolved target',
    () async {
      final requested = {
        'target': {
          'observation_ref': 'o' * 43,
          'application_id': 'com.example.editor',
          'window_id': 'Document',
          'element_id': 'checkbox-1',
        },
      };
      final returned = {
        'target': {
          'observation_ref': 'o' * 43,
          'application_id': 'com.example.editor',
          'window_id': 'Document',
          'element_id': 'different-checkbox',
        },
      };
      var executed = false;
      final result = await ComputerUseOperationRunner.run(
        operation: _operation(
          actionTypes: ['CLICK'],
          target: 'com.example.editor',
        ),
        resolveActionParameters:
            ({
              required actionType,
              required operation,
              required sequence,
            }) async => requested,
        admitAction:
            ({
              required action,
              required parameters,
              required idempotencyKey,
            }) async => {
              'status': 'admitted',
              'action': {
                'action_id': '1' * 32,
                'sequence': 1,
                'action_type': 'CLICK',
                'effect': 'ui.checkbox.toggle',
                'target_binding_ref': 'operation-target:v1:' + ('d' * 64),
                'content_binding_ref': null,
                'parameters': returned,
                'preconditions': [
                  'request_active',
                  'effective_policy_allows_action',
                  'target_revalidated_before_dispatch',
                  'operation_approval_bound_to_digest',
                ],
                'postconditions': ['checkbox_state_toggled'],
                'action_digest': 'e' * 64,
                'idempotency_key': 'd' * 32 + '-action-1',
                'status': 'admitted',
                'created_at': '2026-11-11T12:00:00+00:00',
              },
            },
        executeAction: (_) async {
          executed = true;
          return {};
        },
        finalizeOperation: () async => {},
      );
      expect(result.resultCode, 'operation_action_admission_not_confirmed');
      expect(result.mayHaveSideEffects, isFalse);
      expect(executed, isFalse);
    },
  );
}
