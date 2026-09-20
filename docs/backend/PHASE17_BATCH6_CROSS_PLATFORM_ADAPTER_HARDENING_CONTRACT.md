# Phase 17 Batch 6 — Cross-Platform Computer Use Adapter Hardening Contract

## Status

Implementation contract for Phase 17 Batch 6.

Repository inspection on 2026-09-19 confirms:

- Phase 17 Batches 1–5 are implemented and locally validated.
- PR #119 (Batch 5) is already merged to `main` at `6be61d612c2cca86c7a0a0ab80eb20087f53a47c`.
- The current handoff/context wording still contains stale “ready for closure/merge” text and must be synchronized after Batch 6 validation.
- `ComputerUseAction` contains application, discovery, observation, input, waiting and process capabilities.
- The trusted macOS adapter currently supports only the capabilities it can execute safely: application launch/focus/close, screen observation, click, text input, key press and bounded process execution.
- `FIND_WINDOW`, `DOUBLE_CLICK`, `HOTKEY`, `SCROLL`, `DRAG` and `WAIT_FOR` remain unsupported by the macOS adapter and must continue to fail closed until a bounded trusted implementation exists.
- No Windows Computer Use adapter is currently present in the repository.

This batch therefore hardens the adapter contract and acceptance evidence first; it does not invent a Windows implementation or emulate unsupported macOS capabilities with an unsafe fallback.

## Scope

1. Establish an explicit adapter capability/behavior contract for every current `ComputerUseAction`.
2. Harden the macOS adapter boundary so supported actions remain bounded, non-shell and fail closed on malformed or unsupported input.
3. Add deterministic contract/regression tests for:
   - supported capability reporting;
   - unsupported capability rejection;
   - non-macOS fail-closed behavior;
   - policy → engine → adapter routing;
   - no direct subprocess authority outside trusted adapter paths;
   - bounded timeout propagation;
   - process routing through `TerminalProcessBoundary → ProcessManager`;
   - screen observation routing through `ScreenObservationAdapter`;
   - pointer/keyboard routing through `PointerKeyboardBoundary`.
4. Add a platform-neutral acceptance matrix that can be executed locally on the developer's actual host.
5. Record real local acceptance evidence; mocked tests are contract evidence, not proof of OS-level accessibility/screen-recording/input permissions.
6. Synchronize Phase 17 documentation only after local validation.

## Capability Matrix

| Capability | macOS status in Batch 6 | Required behavior |
|---|---|---|
| LAUNCH_APPLICATION | Supported | bounded argv `open -a`, `shell=False` |
| FOCUS_APPLICATION | Supported | bounded `osascript -e`, escaped application identifier |
| FIND_WINDOW | Unsupported | fail closed; no implicit launch/focus |
| CLICK | Supported | PointerKeyboardBoundary |
| DOUBLE_CLICK | Unsupported | fail closed until trusted bounded implementation |
| TYPE_TEXT | Supported | PointerKeyboardBoundary, bounded text |
| PRESS_KEY | Supported | PointerKeyboardBoundary, allowlisted key set |
| HOTKEY | Unsupported | fail closed until trusted bounded implementation |
| SCROLL | Unsupported | fail closed until trusted bounded implementation |
| DRAG | Unsupported | fail closed until trusted bounded implementation |
| READ_SCREEN | Supported | ScreenObservationAdapter / bounded PNG |
| WAIT_FOR | Unsupported | fail closed; no polling loop introduced here |
| CLOSE_APPLICATION | Supported | bounded `osascript -e` |
| RUN_PROCESS | Supported | TerminalProcessBoundary → ProcessManager |

A capability is not “supported” merely because it exists in the enum or workflow model. `supports()` must return true only when `execute()` can perform the action through the trusted boundary on the current platform.

## Architectural invariants

The canonical path remains:

`LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted platform adapter`

The batch must not introduce:

- a second execution authority;
- arbitrary shell execution;
- provider-controlled adapter selection;
- direct filesystem mutation;
- direct ProcessManager replacement;
- direct platform calls from workflow composition;
- IDE-vendor-specific automation;
- retry/replanning/polling loops;
- permission escalation;
- secret extraction.

`RUN_PROCESS` remains behind:

`ComputerUseAction.RUN_PROCESS → TerminalProcessBoundary → ProcessManager`

## Cross-platform contract

The adapter interface remains platform-neutral. A platform adapter:

- exposes a stable `platform` identifier;
- reports support per action deterministically;
- rejects execution when the host/platform is incompatible;
- never silently falls back to another platform adapter;
- never exposes arbitrary command or automation strings;
- returns bounded `ComputerUseResult` values;
- preserves timeout and cancellation semantics of the existing engine;
- may leave a capability unsupported until a trusted implementation and acceptance evidence exist.

A future Windows adapter must implement the same contract behind the existing `ComputerUseEngine`; it must not require Agent Core or workflow-composer changes.

## Real acceptance evidence

The acceptance suite must distinguish:

### Contract evidence
Mocked/unit tests proving routing, bounds, fail-closed behavior and authority boundaries.

### Host evidence
Local execution on the developer's actual macOS/Windows host proving, where permissions permit:

- application launch/focus/close;
- screen capture;
- pointer/keyboard input;
- terminal/process execution through the existing process boundary.

Host evidence must never bypass OS permissions. A permission denial is recorded as a controlled environmental limitation, not converted into a successful result.

Unsupported capabilities remain negative acceptance cases until implemented.

## Required validation

Focused:

`python -m unittest tests.test_macos_computer_use_adapter tests.test_computer_use_contract tests.test_computer_use_action_integration tests.test_computer_use_semantic_contract`

Full backend:

`python -m unittest discover -s tests -p 'test_*.py'`

Static:

`python -m compileall -q agent api core main.py`

`git diff --check`

Real host acceptance must be executed locally by the developer on the supported host and recorded separately from mocked contract tests.

## Documentation synchronization

After successful local validation:

- update `docs/history/VALIDATION_LOG.md`;
- update `docs/history/CHANGELOG.md`;
- update `docs/00_PROJECT_CONTEXT.md`;
- update `MYAGENT_PROJECT_CONTEXT_UPDATED.md`;
- update `docs/roadmap/PHASE17_IMPLEMENTATION_HANDOFF.md` so Batch 5 is recorded as merged and Batch 6 status/evidence is accurate.

No documentation is considered authoritative until it matches the repository and validation evidence.
