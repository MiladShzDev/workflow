# Phase 17 — General Computer & IDE Agent — Implementation Handoff

## Status

**Phase 17 implementation is reconciled.** Phase 16 is complete and locally validated. The planned Phase 17 implementation batches are merged to `main`; PR #120 execution orchestration is also merged. Current main is `24032fe992c2fc4a8f7e0ae6863c43d43c7bf3cc`.

Implementation branch:
`phase17-general-computer-ide`

## Batch 6 — Cross-Platform Adapter Hardening — Completed

PR #121 — `Phase 17 Batch 6: cross-platform adapter hardening`.

- Merge commit: `24032fe992c2fc4a8f7e0ae6863c43d43c7bf3cc`.
- Validated head: `2cc468d381dc17b6d962e9cf577ccfd2720ff426`.
- Focused validation: **38/38 PASS**.
- Full backend: **745 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.
- Validation record: `docs/history/PHASE17_BATCH6_ADAPTER_HARDENING_VALIDATION_2026-09-20.md`.

Batch 6 hardens the trusted macOS adapter boundary and keeps unsupported capabilities fail-closed. It does not introduce a Windows adapter or a second execution authority.

## Phase 17 Closure Gate — Next Scope

There is no Batch 8 in the current Phase 17 decomposition. The next work is **Phase 17 Closure / Real Acceptance Evidence**: reconcile the complete Computer Use capability matrix on the actual supported host, record host-level acceptance separately from mocked contract tests, verify fail-closed behavior for unsupported actions, synchronize the closure record and canonical documentation, and only then open Phase 18.

## Batch 7 — Bounded Computer Use Execution Orchestration — Locally Validated

PR #120 is the current Batch 7 closure boundary.

- Branch: `phase17-batch7-execution-orchestration`.
- Validated implementation/documentation head: `02621c812d92ca13f94e1ddcf43d5384a1130967`.
- Contract: `docs/backend/COMPUTER_USE_EXECUTION_ORCHESTRATION_CONTRACT.md`.
- Validation record: `docs/history/PHASE17_BATCH7_EXECUTION_ORCHESTRATION_VALIDATION_2026-09-20.md`.
- Focused validation: **37/37 PASS**.
- Full backend: **744 PASS, 2 skipped**.
- Compileall: **PASS**.
- Git diff check: **PASS**.

The batch defines bounded sequential workflow orchestration over the canonical ActionExecutor path. Complete validation/translation occurs before execution; total and remaining timeout budgets are enforced; failure/cancellation/timeout terminates the workflow; unsupported capabilities fail closed. Cancellation and adapter selection remain trusted execution concerns rather than provider-controlled inputs. No second execution authority, scheduler, retry/recovery loop, provider-selection authority, Workspace authority or direct platform/process authority was introduced.

## Objective

Extend the existing guarded Computer Use boundary into a general, platform-neutral Computer & IDE Agent capability covering:

1. application discovery and lifecycle;
2. window discovery and targeting;
3. screen observation;
4. guarded pointer/keyboard input;
5. terminal/process interaction;
6. IDE-agnostic developer workflows;
7. platform-specific adapters without coupling Agent Core to macOS, Windows, an IDE vendor, or a UI toolkit.

Phase 17 must build on the existing Computer Use and ProcessManager boundaries rather than replacing them.

## Existing baseline

The repository already contains:

- `backend/agent/computer_use/models.py`
- `backend/agent/computer_use/engine.py`
- `backend/agent/computer_use/adapter.py`
- `backend/agent/computer_use/macos_adapter.py`
- `backend/agent/computer_use/macos_screen_observer.py`
- canonical ActionProtocol → ActionValidator → ActionExecutor execution;
- bounded ProcessManager with non-shell argv execution, workspace-scoped cwd, timeout, cancellation and process-group cleanup;
- Phase 11 Computer Use contract/integration/semantic tests;
- real macOS Computer Use smoke-test evidence.

Current Computer Use is intentionally narrower than Phase 17: `FIND_WINDOW`, `DOUBLE_CLICK`, `HOTKEY`, `SCROLL`, `DRAG`, and `WAIT_FOR` are present in the enum but are not yet implemented by the macOS adapter.

## Architectural references

- `docs/03_ARCHITECTURE_DECISIONS.md` — especially ADR-014 Cross-Platform Computer Use Boundary and ADR-012 Bounded Local Process Execution Boundary.
- `docs/roadmap/AUTONOMOUS_ROADMAP_PHASE12-19.md`
- `docs/roadmap/PHASE11_COMPUTER_USE.md`
- `docs/protocols/ACTION_PROTOCOL.md`
- `docs/protocols/REQUEST_LIFECYCLE.md`
- `docs/backend/PROJECT_LIFECYCLE_CONTRACT.md`
- `docs/history/PHASE16_CLOSURE_2026-09-19.md`

## First bounded batch — Application / Window Discovery Boundary

### Scope

Define and implement a typed, bounded, platform-neutral discovery contract for:

- application descriptors;
- window descriptors;
- application discovery;
- window discovery;
- deterministic targeting by explicit identifiers or validated attributes;
- fail-closed behavior when a target is missing, ambiguous, inaccessible or unsupported.

The batch may add a trusted platform adapter implementation for macOS where repository evidence supports it.

### Required properties

- immutable/bounded discovery records;
- explicit stable identity within the adapter boundary;
- no provider-controlled adapter selection;
- no arbitrary AppleScript/shell passthrough;
- no credential or secret extraction;
- no implicit focus/launch side effect during discovery;
- deterministic ordering of returned records;
- bounded result counts and text fields;
- explicit permission/error semantics;
- cancellation/timeout awareness where an OS call can block.

### Non-goals

- OCR or semantic visual understanding;
- unrestricted UI automation;
- arbitrary shell execution;
- automatic permission escalation;
- IDE-vendor-specific logic;
- autonomous retry loops;
- provider selection;
- Workspace mutation;
- TaskGraph mutation;
- a second execution authority.

## Subsequent bounded batches

The order must be selected from repository evidence after each completed batch, but the Phase 17 target decomposition is:

1. Application / Window Discovery Boundary
2. General Screen Observation Boundary
3. Guarded Pointer / Keyboard Interaction Boundary
4. Terminal / Process Interaction Integration
5. IDE-Agnostic Workflow Composition
6. Cross-platform adapter hardening and real acceptance evidence

A later batch must not be started merely because it appears in this list; its exact scope must be revalidated against the repository after the preceding batch closes.

## Batch 5 closure

Batch 5 — IDE-Agnostic Workflow Composition — is locally validated on PR #119. The bounded composer validates/translates the complete workflow before execution, executes sequentially through the canonical ActionExecutor, stops after unsuccessful results, bounds step timeouts by the remaining workflow budget, and fails closed for unsupported capabilities. RUN_PROCESS remains behind the existing TerminalProcessBoundary and ProcessManager. Cancellation remains inherited from the existing request/execution lifecycle; no new cancellation API was introduced.

Local evidence: focused Batch 5 + terminal/process regression **32/32 PASS**, full backend **739 PASS, 2 skipped**, compileall **PASS**, git diff check **PASS**. Validation record: `docs/history/PHASE17_BATCH5_IDE_WORKFLOW_COMPOSITION_VALIDATION_2026-09-19.md`.

PR #119 is merged to main as `6be61d612c2cca86c7a0a0ab80eb20087f53a47c`. Batch 5 is reconciled.

## Batch 4 closure

Batch 4 — Terminal / Process Interaction Integration — is complete and merged via PR #118. The validated path is `ComputerUseAction.RUN_PROCESS → TerminalProcessBoundary → ProcessManager`, with trusted macOS adapter routing. Local validation passed at 42/42 focused regression tests, compileall PASS and git diff check PASS. The next batch must be selected from fresh repository and contract evidence.

## Acceptance criteria for Batch 1

- Typed discovery contracts are immutable and bounded.
- Platform adapters expose discovery through an explicit trusted interface.
- macOS implementation, if added, uses non-shell/bounded OS interaction.
- Discovery cannot mutate application/window state.
- Ambiguous or malformed target data fails closed.
- Focused discovery contract tests pass locally.
- Relevant existing Computer Use regression tests pass.
- Backend compileall passes.
- `git diff --check` passes.
- Documentation is synchronized only after real local validation.

## Validation policy

Local developer execution is authoritative. GitHub Actions is not the acceptance criterion.

Required evidence format:

```text
Command:
...

Result:
...

Tests:
...

Status:
PASS / FAIL
```

On successful batch closure, record evidence in `docs/history/VALIDATION_LOG.md`, update `docs/00_PROJECT_CONTEXT.md`, relevant backend/contract documentation, roadmap state and `docs/history/CHANGELOG.md`, then commit the bounded batch.

## Guardrails

The canonical path remains:

`LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted platform adapter`

Computer Use must not become a parallel raw-command execution path.

Process execution remains behind ProcessManager and its existing security/resource lifecycle.

Phase 17 must preserve the existing Workspace, Provider, RequestWorker, ExecutionEngine, VerificationEngine and RecoveryManager authorities.