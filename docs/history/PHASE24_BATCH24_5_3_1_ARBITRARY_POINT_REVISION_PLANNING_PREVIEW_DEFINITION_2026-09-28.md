# Phase 24.5.3.1 — Arbitrary-point Revision Planning & Preview

## Scope

Close the first bounded slice of item 40 (Arbitrary-point Project Editing): one canonical read-only composition path from an explicit `ProjectChangeRequest` to exact target resolution, dependency impact analysis, immutable revision plan and pre-apply preview.

## Boundary

`ProjectChangeRequest → TargetResolver → ProjectDependencyGraph → ProjectImpactAnalyzer → RevisionPlanBuilder → RevisionPreviewBuilder`

No workspace mutation, artifact mutation, execution-state mutation, revision transaction, regeneration execution or second orchestration authority is introduced.

## Contract

- Every canonical target kind (PROJECT, MISSION, ARCHITECTURE, PHASE, BATCH, TASK, FILE, ARTIFACT, VERIFICATION) is accepted only through exact target resolution.
- `base_project_version` and workspace identity remain authoritative.
- NOT_FOUND, AMBIGUOUS, CROSS_PROJECT, OUTSIDE_WORKSPACE and STALE_REFERENCE do not reach impact planning.
- Dependency impact remains deterministic and semantic.
- `expected_scope` is only a user hint and cannot override analysis.
- Plan and preview remain immutable pre-apply candidates.
- This slice does not apply the plan or claim arbitrary raw mutation capability.
- Existing target resolver, dependency graph, impact analyzer, plan builder and preview builder remain the sole authorities for their respective concerns.

## Acceptance

1. All nine canonical target kinds can reach a pre-apply preview through the same composition path.
2. Stale base version fails closed before impact planning.
3. Missing target fails closed.
4. Deterministic impact scope is preserved despite an `expected_scope` hint.
5. No mutation or execution authority is introduced.

## Validation

Developer-machine validation is required before closure:
- focused planning tests;
- relevant Phase 24 revision regression suite;
- `python -m compileall agent tests`;
- `git diff --check`;
- `git diff main...HEAD --check`.

## Next

The next bounded slice must connect the pre-apply preview to conflict/version admission and transactional revision application, while preserving the canonical mutation and execution boundaries.
