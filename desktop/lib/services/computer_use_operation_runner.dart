typedef OperationActionAdmissionCallback = Future<Map<String, dynamic>> Function({
  required String action,
  required Map<String, dynamic> parameters,
  required String idempotencyKey,
});

typedef OperationActionExecutionCallback = Future<Map<String, dynamic>> Function(
  String actionId,
);

typedef OperationFinalizationCallback = Future<Map<String, dynamic>> Function();

enum ComputerUseOperationRunStatus { succeeded, stopped }

class ComputerUseOperationRunResult {
  const ComputerUseOperationRunResult({
    required this.status,
    required this.resultCode,
    required this.mayHaveSideEffects,
  });

  final ComputerUseOperationRunStatus status;
  final String resultCode;
  final bool mayHaveSideEffects;

  bool get succeeded => status == ComputerUseOperationRunStatus.succeeded;
}

/// Runs only the closed launch/focus Action subset already catalogued by Backend.
///
/// This class is orchestration only. Backend remains authoritative for Action
/// descriptor construction, intent/policy checks, durable admission, dispatch,
/// evidence and terminal verification. An admitted Action is never replayed
/// automatically when its outcome is ambiguous.
class ComputerUseOperationRunner {
  ComputerUseOperationRunner._();

  static final RegExp _opaqueId = RegExp(r'^[a-f0-9]{32}$');
  static final RegExp _digest = RegExp(r'^[a-f0-9]{64}$');
  static final RegExp _targetRef = RegExp(r'^application-target:v1:[a-f0-9]{64}$');

  static const Map<String, String> _actionNames = {
    'LAUNCH_APPLICATION': 'launch_application',
    'FOCUS_APPLICATION': 'focus_application',
  };
  static const Map<String, String> _effects = {
    'LAUNCH_APPLICATION': 'application.launch',
    'FOCUS_APPLICATION': 'application.focus',
  };
  static const Map<String, String> _postconditions = {
    'LAUNCH_APPLICATION': 'application_running',
    'FOCUS_APPLICATION': 'application_focused',
  };

  static bool canResume(Map<String, dynamic> operation) {
    try {
      final plan = _readPlan(operation);
      return _readCompletedPrefix(plan) != null;
    } catch (_) {
      return false;
    }
  }

  static Future<ComputerUseOperationRunResult> run({
    required Map<String, dynamic> operation,
    required OperationActionAdmissionCallback admitAction,
    required OperationActionExecutionCallback executeAction,
    required OperationFinalizationCallback finalizeOperation,
    Future<void> Function()? observeOperation,
  }) async {
    var dispatchAttempted = false;
    try {
      final plan = _readPlan(operation);
      final completedPrefix = _readCompletedPrefix(plan);
      if (completedPrefix == null) {
        return const ComputerUseOperationRunResult(
          status: ComputerUseOperationRunStatus.stopped,
          resultCode: 'operation_action_requires_reconciliation',
          mayHaveSideEffects: true,
        );
      }

      for (var index = completedPrefix; index < plan.steps.length; index++) {
        final step = plan.steps[index];
        final admission = await admitAction(
          action: step.action,
          parameters: {'application': plan.application},
          idempotencyKey: plan.operationId + '-action-' + (index + 1).toString(),
        );
        final admissionStatus = admission['status'];
        final rawEntry = admission['action'];
        if (rawEntry is! Map) {
          return ComputerUseOperationRunResult(
            status: ComputerUseOperationRunStatus.stopped,
            resultCode: 'operation_action_admission_response_invalid',
            mayHaveSideEffects: dispatchAttempted,
          );
        }
        final entry = Map<String, dynamic>.from(rawEntry);

        if (admissionStatus == 'idempotent_replay' &&
            _validSuccessfulEntry(entry, step, plan, index)) {
          continue;
        }
        if (admissionStatus != 'admitted' ||
            !_validAdmittedEntry(entry, step, plan, index)) {
          return ComputerUseOperationRunResult(
            status: ComputerUseOperationRunStatus.stopped,
            resultCode: admissionStatus == 'idempotent_replay'
                ? 'operation_action_replay_requires_reconciliation'
                : 'operation_action_admission_not_confirmed',
            mayHaveSideEffects: dispatchAttempted || entry['status'] == 'unknown',
          );
        }

        final actionId = entry['action_id'];
        if (actionId is! String || !_opaqueId.hasMatch(actionId)) {
          return ComputerUseOperationRunResult(
            status: ComputerUseOperationRunStatus.stopped,
            resultCode: 'operation_action_identity_invalid',
            mayHaveSideEffects: dispatchAttempted,
          );
        }

        // From this point a transport failure is ambiguous: Backend may have
        // dispatched the native Action. Never retry it from the Desktop.
        dispatchAttempted = true;
        final execution = await executeAction(actionId);
        if (execution['operation_id'] != plan.operationId ||
            execution['action_id'] != actionId) {
          return const ComputerUseOperationRunResult(
            status: ComputerUseOperationRunStatus.stopped,
            resultCode: 'operation_action_execution_identity_mismatch',
            mayHaveSideEffects: true,
          );
        }
        if (execution['success'] != true ||
            execution['status'] != 'succeeded') {
          return const ComputerUseOperationRunResult(
            status: ComputerUseOperationRunStatus.stopped,
            resultCode: 'operation_action_outcome_not_verified',
            mayHaveSideEffects: true,
          );
        }
      }

      // Observation modalities are independent from Action verification. The
      // callback owns their fail-closed lifecycle and must not dispatch Actions.
      if (observeOperation != null) {
        try {
          await observeOperation();
        } catch (_) {
          // Observation is an independent modality. Its local failure must
          // never rewrite the verified outcome of the approved Action ledger.
        }
      }
      final finalization = await finalizeOperation();
      if (finalization['success'] == true &&
          finalization['operation_id'] == plan.operationId &&
          finalization['status'] == 'succeeded') {
        return const ComputerUseOperationRunResult(
          status: ComputerUseOperationRunStatus.succeeded,
          resultCode: 'operation_terminal_verified',
          mayHaveSideEffects: true,
        );
      }
      return ComputerUseOperationRunResult(
        status: ComputerUseOperationRunStatus.stopped,
        resultCode: 'operation_terminal_verification_not_confirmed',
        mayHaveSideEffects: dispatchAttempted,
      );
    } catch (_) {
      // A transport exception after dispatch is not evidence of non-execution.
      return ComputerUseOperationRunResult(
        status: ComputerUseOperationRunStatus.stopped,
        resultCode: 'operation_lifecycle_request_failed',
        mayHaveSideEffects: dispatchAttempted,
      );
    }
  }

  static _OperationPlan _readPlan(Map<String, dynamic> operation) {
    final operationId = operation['operation_id'];
    final approvalId = operation['approval_id'];
    final digest = operation['operation_digest'];
    final requestId = operation['request_id'];
    final conversationId = operation['conversation_id'];
    if (operationId is! String ||
        !_opaqueId.hasMatch(operationId) ||
        approvalId is! String ||
        !_opaqueId.hasMatch(approvalId) ||
        digest is! String ||
        !_digest.hasMatch(digest) ||
        requestId is! String ||
        requestId.trim().isEmpty ||
        requestId.length > 256 ||
        conversationId is! String ||
        !_opaqueId.hasMatch(conversationId)) {
      throw const FormatException('Operation identity is invalid.');
    }

    final envelope = operation['envelope'];
    if (envelope is! Map ||
        envelope['schema_version'] != '1.0' ||
        envelope['operation_id'] != operationId ||
        envelope['request_id'] != requestId ||
        envelope['conversation_id'] != conversationId) {
      throw const FormatException('Operation envelope identity is invalid.');
    }
    final intent = envelope['intent'];
    final scope = envelope['scope'];
    final visual = envelope['visual_observation'];
    final contentBindings = envelope['content_bindings'];
    if (intent is! Map || scope is! Map || visual is! Map ||
        contentBindings is! List || contentBindings.isNotEmpty) {
      throw const FormatException('Operation envelope is unsupported.');
    }

    final rawTargets = scope['application_targets'];
    final rawTypes = scope['allowed_action_types'];
    final rawEffects = scope['allowed_effects'];
    final rawConditions = intent['success_conditions'];
    final rawPaths = scope['allowed_paths'];
    final maxActions = scope['max_action_count'];
    final deadline = scope['deadline_seconds'];
    if (rawTargets is! List ||
        rawTargets.length != 1 ||
        rawTargets.single is! String ||
        (rawTargets.single as String).trim().isEmpty ||
        rawTargets.single != (rawTargets.single as String).trim() ||
        rawTypes is! List ||
        rawEffects is! List ||
        rawConditions is! List ||
        rawPaths is! List ||
        rawPaths.isNotEmpty ||
        maxActions is! int ||
        maxActions < 1 ||
        maxActions > 64 ||
        deadline is! int ||
        deadline < 1 ||
        deadline > 900 ||
        visual['local_capture_allowed'] is! bool ||
        visual['remote_provider_disclosure_allowed'] != false) {
      throw const FormatException('Operation scope is outside the Desktop runner contract.');
    }

    final target = rawTargets.single as String;
    final types = _stringSet(rawTypes);
    final effects = _stringSet(rawEffects);
    final conditions = _stringSet(rawConditions);
    if (types == null || effects == null || conditions == null ||
        types.isEmpty ||
        types.length != rawTypes.length ||
        effects.length != rawEffects.length ||
        conditions.length != rawConditions.length ||
        types.keys.any((type) => !_actionNames.containsKey(type))) {
      throw const FormatException('Operation Action catalogue is unsupported.');
    }

    // A launch must precede focus when both are in the approved envelope.
    final orderedTypes = const ['LAUNCH_APPLICATION', 'FOCUS_APPLICATION']
        .where(types.containsKey)
        .toList(growable: false);
    final expectedEffects = orderedTypes.map((type) => _effects[type]!).toSet();
    final expectedConditions =
        orderedTypes.map((type) => _postconditions[type]!).toSet();
    if (effects.length != expectedEffects.length ||
        !effects.keys.toSet().containsAll(expectedEffects) ||
        conditions.length != expectedConditions.length ||
        !conditions.keys.toSet().containsAll(expectedConditions) ||
        maxActions < orderedTypes.length) {
      throw const FormatException('Operation effects or success conditions do not match its Actions.');
    }

    final steps = orderedTypes
        .map((type) => _OperationActionStep(
              type: type,
              action: _actionNames[type]!,
              effect: _effects[type]!,
              postcondition: _postconditions[type]!,
            ))
        .toList(growable: false);
    return _OperationPlan(
      operationId: operationId,
      application: target,
      steps: steps,
      status: operation['status']?.toString() ?? '',
      actionLedger: operation['action_ledger'],
    );
  }

  static Map<String, bool>? _stringSet(dynamic value) {
    if (value is! List || value.any((item) => item is! String || item.isEmpty || item != item.trim())) {
      return null;
    }
    return {for (final item in value.cast<String>()) item: true};
  }

  static bool _validAdmittedEntry(
    Map<String, dynamic> entry,
    _OperationActionStep step,
    _OperationPlan plan,
    int index,
  ) {
    final parameters = entry['parameters'];
    final preconditions = entry['preconditions'];
    final postconditions = entry['postconditions'];
    final actionId = entry['action_id'];
    final actionDigest = entry['action_digest'];
    final targetRef = entry['target_binding_ref'];
    final idempotencyKey = entry['idempotency_key'];
    return entry['sequence'] == index + 1 &&
        entry['action_type'] == step.type &&
        entry['effect'] == step.effect &&
        entry['status'] == 'admitted' &&
        actionId is String && _opaqueId.hasMatch(actionId) &&
        actionDigest is String && _digest.hasMatch(actionDigest) &&
        targetRef is String && _targetRef.hasMatch(targetRef) &&
        entry['content_binding_ref'] == null &&
        parameters is Map && parameters.length == 1 &&
        parameters['application'] == plan.application &&
        preconditions is List &&
        preconditions.length == 3 &&
        preconditions[0] == 'request_active' &&
        preconditions[1] == 'effective_policy_allows_action' &&
        preconditions[2] == 'explicit_user_intent_matches_target' &&
        postconditions is List &&
        postconditions.length == 1 &&
        postconditions.single == step.postcondition &&
        idempotencyKey == plan.operationId + '-action-' + (index + 1).toString() &&
        entry['created_at'] is String;
  }

  static bool _validSuccessfulEntry(
    Map<String, dynamic> entry,
    _OperationActionStep step,
    _OperationPlan plan,
    int index,
  ) {
    final evidenceId = entry['evidence_id'];
    return _validAdmittedEntry(
          {...entry, 'status': 'admitted'},
          step,
          plan,
          index,
        ) &&
        entry['status'] == 'succeeded' &&
        entry['outcome_verified'] == true &&
        evidenceId is String &&
        _opaqueId.hasMatch(evidenceId) &&
        entry['outcome_at'] is String;
  }

  static int? _readCompletedPrefix(_OperationPlan plan) {
    if (plan.status != 'approved' && plan.status != 'executing') return null;
    final ledger = plan.actionLedger;
    if (ledger is! List || ledger.length > plan.steps.length) return null;
    if (plan.status == 'approved' && ledger.isNotEmpty) return null;
    if (plan.status == 'executing' && ledger.isEmpty) return null;

    for (var index = 0; index < ledger.length; index++) {
      final rawEntry = ledger[index];
      if (rawEntry is! Map) return null;
      final entry = Map<String, dynamic>.from(rawEntry);
      final step = plan.steps[index];
      if (!_validSuccessfulEntry(entry, step, plan, index)) return null;
    }
    return ledger.length;
  }
}

class _OperationPlan {
  const _OperationPlan({
    required this.operationId,
    required this.application,
    required this.steps,
    required this.status,
    required this.actionLedger,
  });

  final String operationId;
  final String application;
  final List<_OperationActionStep> steps;
  final String status;
  final dynamic actionLedger;
}

class _OperationActionStep {
  const _OperationActionStep({
    required this.type,
    required this.action,
    required this.effect,
    required this.postcondition,
  });

  final String type;
  final String action;
  final String effect;
  final String postcondition;
}

