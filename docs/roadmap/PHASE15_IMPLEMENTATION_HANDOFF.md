# Phase 15 — Implementation Handoff

## Status

Phase 14 is complete and locally validated. Phase 15 is the current implementation phase.

Phase 14 final merge:
- PR #107 — Bounded Provider Failover / Multi-Attempt Orchestration
- merge commit: `140f90f0412e549f3be4e3b576b1064dfb51c64e`

Local Phase 14 evidence:
- focused routing/runtime/session tests: 22/22 PASS
- full backend: 573 PASS, 2 skipped
- compileall: PASS
- git diff --check: PASS

## Phase 15 Objective

Implement the bounded autonomous execution lifecycle:

```
Execute
  ↓
Verify
  ↓
Diagnose
  ↓
Recover
  ↓
Retry / Replan
```

The governing architecture is ADR-020 / ADR-021:
- Mission is the high-level orchestration unit.
- Task is the small, verifiable execution unit.
- Every Task has acceptance/verification criteria.
- VerificationEngine determines terminal success.
- RecoveryManager may diagnose, retry, replace a provider or replan the TaskGraph only within explicit retry/recovery/Mission budgets.
- Unbounded autonomous loops are prohibited.

## Repository Evidence to Re-inspect

Before implementation, read:
1. `MYAGENT_PROJECT_RULES.md`
2. `MYAGENT_PROJECT_CONTEXT_UPDATED.md`
3. `docs/00_PROJECT_CONTEXT.md`
4. `docs/roadmap/CURRENT_PHASE.md`
5. `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`
6. `docs/03_ARCHITECTURE_DECISIONS.md`
7. `docs/backend/MULTI_PROVIDER_ORCHESTRATION_CONTRACTS.md`
8. `backend/agent/domain/models.py`
9. `backend/agent/providers/orchestration.py`
10. `backend/agent/providers/runtime.py`
11. relevant TaskGraph / ExecutionEngine / Action execution contracts and tests

Confirm whether any verification/evidence implementation already exists before creating new types.

## First Bounded Batch

### Verification Contract + VerificationEngine Boundary

Define and implement only the verification boundary first.

Expected contract concerns:
- Mission/Project/Task identity preservation;
- Task acceptance criteria as the source of verification requirements;
- typed verification input;
- bounded, ordered verification evidence;
- explicit verification result/status;
- deterministic/fail-closed malformed-input behavior;
- no provider selection;
- no retry/recovery loop;
- no TaskGraph mutation;
- no persistence;
- no Workspace/filesystem mutation;
- no bypass of the canonical Action pipeline.

### Suggested boundary

```
Task
  ↓
Execution / Orchestration Result
  ↓
VerificationEngine
  ↓
Typed VerificationResult + Evidence
  ↓
Terminal Task decision
```

The VerificationEngine must consume structured execution/evidence, not raw LLM text.

## Explicitly Out of Scope for the First Batch

- RecoveryManager
- autonomous retry loop
- provider replacement/failover implementation
- TaskGraph replan mutation
- scheduler
- persistence
- credentials/secrets
- direct Workspace/filesystem mutation
- new provider-selection authority
- unbounded loops
- Phase 16/17/18 work
- UI/UX Phase 19

## Acceptance Criteria for the First Batch

- Contract is documented before implementation.
- Verification input/evidence/result types are immutable and bounded.
- Task identity cannot be mismatched silently.
- Acceptance criteria are required and cannot yield success when verification input is malformed or incomplete.
- Verification evidence has deterministic ordering and bounded size/count.
- Terminal verification status is explicit.
- Focused tests cover success, failure, malformed input, identity mismatch and budget limits.
- Full backend regression passes locally.
- `compileall` and `git diff --check` pass.
- Only after real local validation succeeds: update context, roadmap, validation log and changelog.

## Phase 15 Exit Sequence

```
Repository inspection
        ↓
Contract definition
        ↓
Contract documentation / ADR review
        ↓
Implementation
        ↓
Focused tests
        ↓
Full local regression
        ↓
Documentation sync
        ↓
Commit / PR / merge
        ↓
Next bounded Phase 15 batch
```

## Important Boundary

Phase 14 already owns:
- TaskRouter provider selection;
- ProviderSession lifecycle;
- ProviderRuntimeCoordinator;
- bounded provider failover / multi-attempt execution.

Phase 15 must build verification/recovery above those boundaries. It must not duplicate provider selection or turn ProviderRuntimeCoordinator into a recovery engine.

## Canonical References

- `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-18.md`
- `docs/03_ARCHITECTURE_DECISIONS.md`
- `docs/backend/MULTI_PROVIDER_ORCHESTRATION_CONTRACTS.md`
- `docs/history/PHASE14_BOUNDED_FAILOVER_MULTI_ATTEMPT_VALIDATION_2026-09-19.md`
