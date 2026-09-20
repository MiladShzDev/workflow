# Phase 17 — General Computer & IDE Agent — Implementation Handoff

## Status

**Phase 17 is closed and ready for Phase 18.**

- Closure record: `docs/history/PHASE17_CLOSURE_2026-09-20.md`.
- All planned implementation batches are reconciled on `main`.
- There is no Batch 8 in the current Phase 17 decomposition.
- Current main at closure preparation: `5c3b244cab48bfae2674e0dd9f9844083f08d7bd`.
- Phase 18 is the next scope and must start with fresh repository inspection.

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