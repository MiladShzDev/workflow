import 'package:flutter_test/flutter_test.dart';

import 'package:desktop/models/project_presentation_model.dart';

void main() {
  test('projection preserves canonical optional lifecycle evidence without inference', () {
    final model = ProjectPresentationModel.fromPayload({
      'project_id': 'project-1',
      'project': {'objective': 'Build example'},
      'tasks': [
        {'task': 'A', 'status': 'completed'},
      ],
      'plan': {'plan_id': 'plan-1'},
      'task_graph': {'nodes': ['A'], 'dependencies': {'A': []}},
      'lifecycle': {'status': 'running'},
      'verification': {'status': 'pending'},
      'result': {'artifacts': ['artifact-1']},
      'revision': {'revision_id': 'revision-2'},
      'provider_history': [
        {'provider': 'local', 'status': 'completed'},
      ],
      'decisions': [
        {'decision': 'keep'},
      ],
      'files_changed': ['example.txt'],
      'activity': [
        {'event': 'task_started'},
      ],
    });

    expect(model.projectId, 'project-1');
    expect(model.tasks.single['status'], 'completed');
    expect(model.hasPlanEvidence, isTrue);
    expect(model.hasLifecycleEvidence, isTrue);
    expect(model.hasVerificationEvidence, isTrue);
    expect(model.hasResultEvidence, isTrue);
    expect(model.hasRevisionEvidence, isTrue);
    expect(model.hasProviderEvidence, isTrue);
    expect(model.hasActivityEvidence, isTrue);
  });

  test('projection reports missing evidence instead of deriving lifecycle semantics', () {
    final model = ProjectPresentationModel.fromPayload({
      'project_id': 'project-2',
      'project': {'objective': 'Build example'},
      'tasks': [
        {'task': 'A', 'status': 'completed'},
      ],
    });

    expect(model.hasPlanEvidence, isFalse);
    expect(model.hasLifecycleEvidence, isFalse);
    expect(model.hasVerificationEvidence, isFalse);
    expect(model.hasResultEvidence, isFalse);
    expect(model.hasRevisionEvidence, isFalse);
    expect(model.hasProviderEvidence, isFalse);
    expect(model.hasActivityEvidence, isFalse);
  });
}
