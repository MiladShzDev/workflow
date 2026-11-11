import 'package:desktop/services/computer_use_operation_runner.dart';
import 'package:flutter_test/flutter_test.dart';

Map<String, dynamic> _operation({
  List<String> actionTypes = const ['LAUNCH_APPLICATION', 'FOCUS_APPLICATION'],
  String status = 'approved',
  List<Map<String, dynamic>> ledger = const [],
  List<String>? effects,
  List<String>? conditions,
}) {
  final expectedEffects = effects ??
      [
        if (actionTypes.contains('LAUNCH_APPLICATION')) 'application.launch',
        if (actionTypes.contains('FOCUS_APPLICATION')) 'application.focus',
      ];
  final expectedConditions = conditions ??
      [
        if (actionTypes.contains('LAUNCH_APPLICATION')) 'application_running',
        if (actionTypes.contains('FOCUS_APPLICATION')) 'application_focused',
      ];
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
        'application_targets': ['Calculator'],
        'allowed_paths': [],
        'allowed_effects': expectedEffects,
        'allowed_action_types': actionTypes,
        'max_action_count': actionTypes.length,
        'deadline_seconds': 120,
      },
      'content_bindings': [],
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
      'explicit_user_intent_matches_target',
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
  test('runs launch then focus and independently finalizes after verified Actions', () async {
    final calls = <String>[];
    final operation = _operation();
    final result = await ComputerUseOperationRunner.run(
      operation: operation,
      admitAction: ({
        required action,
        required parameters,
        required idempotencyKey,
      }) async {
        calls.add('admit:' + action);
        expect(parameters, {'application': 'Calculator'});
        expect(idempotencyKey, 'd' * 32 + '-action-' + (calls.where((item) => item.startsWith('admit:')).length).toString());
        final sequence = action == 'launch_application' ? 1 : 2;
        final actionId = action == 'launch_application' ? '1' * 32 : '2' * 32;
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
  });

  test('stops after an unverified Action and never dispatches dependent Actions', () async {
    final calls = <String>[];
    final result = await ComputerUseOperationRunner.run(
      operation: _operation(),
      admitAction: ({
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
  });

  test('does not report side effects for invalid admission before dispatch', () async {
    var executed = false;
    final result = await ComputerUseOperationRunner.run(
      operation: _operation(actionTypes: ['LAUNCH_APPLICATION']),
      admitAction: ({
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
  });

  test('does not replay an admitted Action with an ambiguous outcome', () async {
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
      admitAction: ({required action, required parameters, required idempotencyKey}) async {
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
  });

  test('resumes only after the previous Action has a verified durable success', () async {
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
      admitAction: ({required action, required parameters, required idempotencyKey}) async {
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
  });

  test('accepts a verified idempotent admission replay without re-executing it', () async {
    final operation = _operation(actionTypes: ['LAUNCH_APPLICATION']);
    final calls = <String>[];
    final result = await ComputerUseOperationRunner.run(
      operation: operation,
      admitAction: ({required action, required parameters, required idempotencyKey}) async {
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
  });

  test('rejects unsupported Action types and effects but treats visual flag as request metadata', () {
    expect(
      ComputerUseOperationRunner.canResume(
        _operation(actionTypes: ['LAUNCH_APPLICATION', 'CLICK']),
      ),
      isFalse,
    );
    expect(
      ComputerUseOperationRunner.canResume(
        _operation(effects: ['application.launch', 'application.focus', 'ui.click']),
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

  test('runs independent observation after verified Actions and before finalization', () async {
    final calls = <String>[];
    final result = await ComputerUseOperationRunner.run(
      operation: _operation(actionTypes: ['LAUNCH_APPLICATION']),
      admitAction: ({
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
  });


  test('observation callback failure does not erase verified Action success', () async {
    var finalized = false;
    final result = await ComputerUseOperationRunner.run(
      operation: _operation(actionTypes: ['LAUNCH_APPLICATION']),
      admitAction: ({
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
  });

}
