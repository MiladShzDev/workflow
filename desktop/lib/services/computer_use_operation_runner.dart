typedef OperationActionAdmissionCallback =
    Future<Map<String, dynamic>> Function({
      required String action,
      required Map<String, dynamic> parameters,
      required String idempotencyKey,
    });

typedef OperationActionExecutionCallback =
    Future<Map<String, dynamic>> Function(String actionId);

typedef OperationFinalizationCallback = Future<Map<String, dynamic>> Function();

/// Supplies a request-owned semantic target only; never dispatches input or
/// supplies TYPE_TEXT plaintext.
typedef OperationActionParametersCallback =
    Future<Map<String, dynamic>> Function({
      required String actionType,
      required Map<String, dynamic> operation,
      required int sequence,
    });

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

/// Runs the bounded application and semantic interaction Actions in an
/// approved Operation. Backend remains the sole execution authority.
///
/// This class is orchestration only. Backend remains authoritative for Action
/// descriptor construction, intent/policy checks, durable admission, dispatch,
/// evidence and terminal verification. An admitted Action is never replayed
/// automatically when its outcome is ambiguous.
class ComputerUseOperationRunner {
  ComputerUseOperationRunner._();

  static final RegExp _opaqueId = RegExp(r'^[a-f0-9]{32}$');
  static final RegExp _digest = RegExp(r'^[a-f0-9]{64}$');
  static final RegExp _applicationTargetRef = RegExp(
    r'^application-target:v1:[a-f0-9]{64}$',
  );
  static final RegExp _operationTargetRef = RegExp(
    r'^operation-target:v1:[a-f0-9]{64}$',
  );

  static const Map<String, String> _actionNames = {
    'LAUNCH_APPLICATION': 'launch_application',
    'FOCUS_APPLICATION': 'focus_application',
    'CLICK': 'click',
    'PRESS_KEY': 'press_key',
    'TYPE_TEXT': 'type_text',
  };
  static const Map<String, String> _effects = {
    'LAUNCH_APPLICATION': 'application.launch',
    'FOCUS_APPLICATION': 'application.focus',
    'CLICK': 'ui.checkbox.toggle',
    'PRESS_KEY': 'ui.press_key.tab',
    'TYPE_TEXT': 'ui.type_text',
  };
  static const Map<String, String> _postconditions = {
    'LAUNCH_APPLICATION': 'application_running',
    'FOCUS_APPLICATION': 'application_focused',
    'CLICK': 'checkbox_state_toggled',
    'PRESS_KEY': 'focus_moved_to_other_control',
    'TYPE_TEXT': 'target_contains_approved_text',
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
    OperationActionParametersCallback? resolveActionParameters,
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
        final Map<String, dynamic> parameters;
        if (step.isApplicationAction) {
          parameters = {'application': plan.application};
        } else {
          if (resolveActionParameters == null) {
            return ComputerUseOperationRunResult(
              status: ComputerUseOperationRunStatus.stopped,
              resultCode: 'operation_action_parameters_unavailable',
              mayHaveSideEffects: dispatchAttempted,
            );
          }
          try {
            parameters = await resolveActionParameters(
              actionType: step.type,
              operation: operation,
              sequence: index + 1,
            );
          } catch (_) {
            return ComputerUseOperationRunResult(
              status: ComputerUseOperationRunStatus.stopped,
              resultCode: 'operation_action_parameters_unavailable',
              mayHaveSideEffects: dispatchAttempted,
            );
          }
          if (!_validActionParameters(step, plan, parameters)) {
            return ComputerUseOperationRunResult(
              status: ComputerUseOperationRunStatus.stopped,
              resultCode: 'operation_action_parameters_invalid',
              mayHaveSideEffects: dispatchAttempted,
            );
          }
        }
        final admission = await admitAction(
          action: step.action,
          parameters: parameters,
          idempotencyKey:
              plan.operationId + '-action-' + (index + 1).toString(),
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
            _validSuccessfulEntry(
              entry,
              step,
              plan,
              index,
              expectedParameters: parameters,
            )) {
          continue;
        }
        if (admissionStatus != 'admitted' ||
            !_validAdmittedEntry(
              entry,
              step,
              plan,
              index,
              expectedParameters: parameters,
            )) {
          return ComputerUseOperationRunResult(
            status: ComputerUseOperationRunStatus.stopped,
            resultCode: admissionStatus == 'idempotent_replay'
                ? 'operation_action_replay_requires_reconciliation'
                : 'operation_action_admission_not_confirmed',
            mayHaveSideEffects:
                dispatchAttempted || entry['status'] == 'unknown',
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
    if (intent is! Map ||
        scope is! Map ||
        visual is! Map ||
        contentBindings is! List) {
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
      throw const FormatException(
        'Operation scope is outside the Desktop runner contract.',
      );
    }

    final target = rawTargets.single as String;
    final types = _stringSet(rawTypes);
    final effects = _stringSet(rawEffects);
    final conditions = _stringSet(rawConditions);
    if (types == null ||
        effects == null ||
        conditions == null ||
        types.isEmpty ||
        types.length != rawTypes.length ||
        effects.length != rawEffects.length ||
        conditions.length != rawConditions.length ||
        types.keys.any((type) => !_actionNames.containsKey(type))) {
      throw const FormatException('Operation Action catalogue is unsupported.');
    }

    final orderedTypes = rawTypes.cast<String>().toList(growable: false);
    final actionPlan = envelope['action_plan'];
    if (actionPlan == null) {
      if (orderedTypes.any(
        (type) => type != 'LAUNCH_APPLICATION' && type != 'FOCUS_APPLICATION',
      )) {
        throw const FormatException(
          'Interactive Operation lacks its approved target plan.',
        );
      }
    } else if (actionPlan is! List ||
        actionPlan.length != orderedTypes.length ||
        !_validActionPlan(actionPlan, orderedTypes, target)) {
      throw const FormatException('Operation target plan is unsupported.');
    }
    final knownEffects = orderedTypes
        .where(_effects.containsKey)
        .map((type) => _effects[type]!)
        .toSet();
    final knownConditions = orderedTypes
        .where(_postconditions.containsKey)
        .map((type) => _postconditions[type]!)
        .toSet();
    if (effects.length != orderedTypes.length ||
        !effects.keys.toSet().containsAll(knownEffects) ||
        conditions.length != orderedTypes.length ||
        !conditions.keys.toSet().containsAll(knownConditions) ||
        maxActions < orderedTypes.length) {
      throw const FormatException(
        'Operation effects or success conditions do not match its Actions.',
      );
    }
    if (types.containsKey('TYPE_TEXT')) {
      if (!effects.containsKey('ui.type_text') ||
          maxActions < types.length ||
          !_validExactTextBindings(contentBindings)) {
        throw const FormatException(
          'TYPE_TEXT Operation content binding is unsupported.',
        );
      }
    } else if (contentBindings.isNotEmpty) {
      throw const FormatException(
        'Operation content bindings do not match its Actions.',
      );
    }
    final steps = orderedTypes
        .map(
          (type) => _OperationActionStep(
            type: type,
            action: _actionNames[type]!,
            effect: _effects[type],
            postcondition: _postconditions[type],
          ),
        )
        .toList(growable: false);
    return _OperationPlan(
      operationId: operationId,
      application: target,
      steps: steps,
      allowedEffects: effects,
      successConditions: conditions,
      status: operation['status']?.toString() ?? '',
      actionLedger: operation['action_ledger'],
    );
  }

  static Map<String, bool>? _stringSet(dynamic value) {
    if (value is! List ||
        value.any(
          (item) => item is! String || item.isEmpty || item != item.trim(),
        )) {
      return null;
    }
    return {for (final item in value.cast<String>()) item: true};
  }

  static bool _validActionPlan(
    List<dynamic> plan,
    List<String> types,
    String application,
  ) {
    for (var index = 0; index < plan.length; index++) {
      final item = plan[index];
      if (item is! Map ||
          item.length != 2 ||
          item['action_type'] != types[index] ||
          item['target'] is! Map) {
        return false;
      }
      final target = item['target'] as Map;
      if (types[index] == 'LAUNCH_APPLICATION' ||
          types[index] == 'FOCUS_APPLICATION') {
        if (target.length != 2 ||
            target['kind'] != 'application' ||
            target['application_id'] != application) {
          return false;
        }
        continue;
      }
      const roles = <String, Set<String>>{
        'CLICK': {'AXButton', 'AXCheckBox'},
        'PRESS_KEY': {
          'AXButton',
          'AXCheckBox',
          'AXPopUpButton',
          'AXTextArea',
          'AXTextField',
        },
        'TYPE_TEXT': {'AXTextArea', 'AXTextField'},
      };
      final role = target['role'];
      final label = target['label'];
      final identifier = target['identifier'];
      if (target.length != 4 ||
          target['kind'] != 'semantic_element' ||
          role is! String ||
          !(roles[types[index]]?.contains(role) ?? false) ||
          label is! String ||
          identifier is! String ||
          label.length > 256 ||
          identifier.length > 256 ||
          label != label.trim() ||
          identifier != identifier.trim() ||
          label.isEmpty && identifier.isEmpty) {
        return false;
      }
    }
    return true;
  }

  static bool _validAdmittedEntry(
    Map<String, dynamic> entry,
    _OperationActionStep step,
    _OperationPlan plan,
    int index, {
    Map<String, dynamic>? expectedParameters,
  }) {
    final parameters = entry['parameters'];
    final preconditions = entry['preconditions'];
    final postconditions = entry['postconditions'];
    final actionId = entry['action_id'];
    final actionDigest = entry['action_digest'];
    final targetRef = entry['target_binding_ref'];
    final idempotencyKey = entry['idempotency_key'];
    final targetPattern = step.isApplicationAction
        ? _applicationTargetRef
        : _operationTargetRef;
    final requiredPreconditions = step.isApplicationAction
        ? const {
            'request_active',
            'effective_policy_allows_action',
            'operation_approval_bound_to_digest',
          }
        : const {
            'request_active',
            'effective_policy_allows_action',
            'target_revalidated_before_dispatch',
            'operation_approval_bound_to_digest',
          };
    return entry['sequence'] == index + 1 &&
        entry['action_type'] == step.type &&
        entry['effect'] is String &&
        plan.allowedEffects.containsKey(entry['effect']) &&
        (step.effect == null || entry['effect'] == step.effect) &&
        entry['status'] == 'admitted' &&
        actionId is String &&
        _opaqueId.hasMatch(actionId) &&
        actionDigest is String &&
        _digest.hasMatch(actionDigest) &&
        targetRef is String &&
        targetPattern.hasMatch(targetRef) &&
        entry['content_binding_ref'] == null &&
        parameters is Map &&
        parameters.keys.every((key) => key is String) &&
        _validActionParameters(
          step,
          plan,
          Map<String, dynamic>.from(parameters),
        ) &&
        (expectedParameters == null ||
            _deepMapEquals(
              Map<String, dynamic>.from(parameters),
              expectedParameters,
            )) &&
        preconditions is List &&
        preconditions.every((item) => item is String) &&
        preconditions.toSet().length == preconditions.length &&
        preconditions.toSet().containsAll(requiredPreconditions) &&
        postconditions is List &&
        postconditions.length == 1 &&
        postconditions.single is String &&
        plan.successConditions.containsKey(postconditions.single) &&
        (step.postcondition == null ||
            postconditions.single == step.postcondition) &&
        idempotencyKey ==
            plan.operationId + '-action-' + (index + 1).toString() &&
        entry['created_at'] is String;
  }

  static bool _validActionParameters(
    _OperationActionStep step,
    _OperationPlan plan,
    Map<String, dynamic> parameters,
  ) {
    if (step.isApplicationAction) {
      return parameters.length == 1 &&
          parameters['application'] == plan.application;
    }
    bool validTarget(dynamic value) {
      if (value is! Map || value.length != 4) return false;
      const keys = {
        'observation_ref',
        'application_id',
        'window_id',
        'element_id',
      };
      if (!value.keys.toSet().containsAll(keys)) return false;
      for (final key in keys) {
        final item = value[key];
        if (item is! String ||
            item.isEmpty ||
            item != item.trim() ||
            item.length > 256)
          return false;
      }
      return value['application_id'] == plan.application;
    }

    switch (step.type) {
      case 'CLICK':
        return parameters.length == 1 && validTarget(parameters['target']);
      case 'PRESS_KEY':
        return parameters.length == 2 &&
            parameters['key'] == 'tab' &&
            validTarget(parameters['target']);
      case 'TYPE_TEXT':
        if (parameters.containsKey('text') ||
            parameters.containsKey('approved_text'))
          return false;
        return validTarget(
          parameters.length == 1 && parameters.containsKey('target')
              ? parameters['target']
              : parameters,
        );
      default:
        return false;
    }
  }

  static bool _deepMapEquals(
    Map<String, dynamic> left,
    Map<String, dynamic> right,
  ) {
    if (left.length != right.length ||
        !left.keys.toSet().containsAll(right.keys)) {
      return false;
    }
    for (final key in left.keys) {
      final a = left[key];
      final b = right[key];
      if (a is Map && b is Map) {
        if (!_deepMapEquals(
          Map<String, dynamic>.from(a),
          Map<String, dynamic>.from(b),
        ))
          return false;
      } else if (a is List && b is List) {
        if (a.length != b.length) return false;
        for (var index = 0; index < a.length; index++) {
          final itemA = a[index];
          final itemB = b[index];
          if (itemA is Map && itemB is Map) {
            if (!_deepMapEquals(
              Map<String, dynamic>.from(itemA),
              Map<String, dynamic>.from(itemB),
            ))
              return false;
          } else if (itemA != itemB) {
            return false;
          }
        }
      } else if (a != b) {
        return false;
      }
    }
    return true;
  }

  static bool _validExactTextBindings(List<dynamic> bindings) {
    if (bindings.length != 1 || bindings.single is! Map) return false;
    final binding = bindings.single as Map;
    return binding.length == 6 &&
        binding['content_id'] is String &&
        (binding['content_id'] as String).isNotEmpty &&
        (binding['content_id'] as String).length <= 128 &&
        binding['media_type'] == 'text/plain' &&
        binding['encoding'] == 'utf-8' &&
        binding['byte_length'] is int &&
        (binding['byte_length'] as int) >= 1 &&
        (binding['byte_length'] as int) <= 40 &&
        binding['sha256'] is String &&
        _digest.hasMatch(binding['sha256'] as String) &&
        binding['binding_mode'] == 'exact';
  }

  static bool _validSuccessfulEntry(
    Map<String, dynamic> entry,
    _OperationActionStep step,
    _OperationPlan plan,
    int index, {
    Map<String, dynamic>? expectedParameters,
  }) {
    final evidenceId = entry['evidence_id'];
    return _validAdmittedEntry(
          {...entry, 'status': 'admitted'},
          step,
          plan,
          index,
          expectedParameters: expectedParameters,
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
    required this.allowedEffects,
    required this.successConditions,
    required this.status,
    required this.actionLedger,
  });
  final String operationId;
  final String application;
  final List<_OperationActionStep> steps;
  final Map<String, bool> allowedEffects;
  final Map<String, bool> successConditions;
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
  final String? effect;
  final String? postcondition;
  bool get isApplicationAction =>
      type == 'LAUNCH_APPLICATION' || type == 'FOCUS_APPLICATION';
}
