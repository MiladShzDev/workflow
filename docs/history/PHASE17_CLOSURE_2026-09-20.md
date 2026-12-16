# Phase 17 — General Computer & IDE Agent — Closure / Acceptance — 2026-09-20

## Closure status

**PASS — Phase 17 implementation and closure gate are complete.**

Main at closure preparation:
`5c3b244cab48bfae2674e0dd9f9844083f08d7bd`

Phase 17 implementation is fully reconciled on `main`; there is no Batch 8 in the current decomposition.

## Implementation coverage

1. Application / Window Discovery Boundary — PR #115, merged.
2. General Screen Observation Boundary — PR #116, merged.
3. Guarded Pointer / Keyboard Interaction Boundary — PR #117, merged.
4. Terminal / Process Interaction Integration — PR #118, merged.
5. IDE-Agnostic Workflow Composition — PR #119, merged.
6. Cross-Platform Adapter Hardening — PR #121, merged.
7. Bounded Computer Use Execution Orchestration — PR #120, merged.

Final relevant merge commits:
- Batch 4: `91fa37a5ea4852da0792848a9b26e2cfe5164f64`
- Batch 5: `6be61d612c2cca86c7a0a0ab80eb20087f53a47c`
- Batch 7: `b047345813d8d7407dab280085d0f097f42bcb31`
- Batch 6: `24032fe992c2fc4a8f7e0ae6863c43d43c7bf3cc`

## Canonical execution authority

The Phase 17 implementation preserves:

`LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted platform adapter`

`RUN_PROCESS` remains:

`ComputerUseAction.RUN_PROCESS → TerminalProcessBoundary → ProcessManager`

No second execution authority, scheduler, retry/recovery loop, provider-selection authority, Workspace authority, or direct raw-command path was introduced.

## Capability acceptance matrix

| Capability | Repository status | Acceptance evidence |
|---|---|---|
| LAUNCH_APPLICATION | Implemented on macOS | Real macOS smoke evidence; Calculator lifecycle exercised |
| FOCUS_APPLICATION | Implemented on macOS | Real macOS smoke evidence |
| CLOSE_APPLICATION | Implemented on macOS | Real macOS smoke evidence |
| READ_SCREEN | Implemented on macOS | Real macOS smoke evidence; PNG signature verified |
| CLICK | Implemented on macOS | Local contract/adapter regression evidence; OS-level smoke not separately claimed |
| TYPE_TEXT | Implemented on macOS | Local contract/adapter regression evidence; OS-level smoke not separately claimed |
| PRESS_KEY | Implemented on macOS | Real macOS smoke evidence exercised Escape; local regression also present |
| RUN_PROCESS | Implemented through ProcessManager boundary | Local integration/regression evidence; no direct process authority introduced |
| FIND_WINDOW | Unsupported / fail-closed | Adapter capability matrix and engine support gate |
| DOUBLE_CLICK | Unsupported / fail-closed | Adapter capability matrix and engine support gate |
| HOTKEY | Unsupported / fail-closed | Adapter capability matrix and engine support gate |
| SCROLL | Unsupported / fail-closed | Adapter capability matrix and engine support gate |
| DRAG | Unsupported / fail-closed | Adapter capability matrix and engine support gate |
| WAIT_FOR | Unsupported / fail-closed | Adapter capability matrix and engine support gate |

The closure record does **not** claim OS-level acceptance for CLICK, TYPE_TEXT, or RUN_PROCESS beyond the evidence explicitly listed above. Unsupported capabilities remain intentionally unavailable until a future bounded implementation and acceptance evidence are added.

## Validation evidence

Batch-local authoritative validation already recorded:
- Batch 1: 8/8 discovery + 20/20 Computer Use regression; compileall and diff-check PASS.
- Batch 2: 6/6 observation + 21/21 Computer Use regression; compileall and diff-check PASS.
- Batch 3: 14/14 pointer/keyboard + 28/28 combined Computer Use regression; compileall and diff-check PASS.
- Batch 4: 42/42 terminal/process + Computer Use regression; compileall and diff-check PASS.
- Batch 5: 32/32 focused composition/regression; 739 PASS, 2 skipped full backend; compileall and diff-check PASS.
- Batch 6: 38/38 focused adapter/regression; 745 PASS, 2 skipped full backend; compileall and diff-check PASS.
- Batch 7: 37/37 focused orchestration/regression; 744 PASS, 2 skipped full backend; compileall and diff-check PASS.

Existing real macOS smoke evidence:
- `MYAGENT_REAL_COMPUTER_USE=1 python3 -m unittest tests/test_macos_computer_use_real_smoke.py -v`
- 1/1 test passed.
- Exercised Calculator launch, focus, screen capture, PNG signature validation, Escape key input and cleanup.
- Evidence record: `docs/history/PHASE11_MACOS_COMPUTER_USE_REAL_SMOKE_2026-09-18.md`.

## Security / boundary closure

- Provider output remains untrusted.
- Action allowlisting and timeout bounds remain enforced.
- Unsupported platform/capability use fails closed.
- macOS adapter uses bounded subprocess calls with `shell=False`.
- Process execution remains allowlisted and workspace-confined behind ProcessManager.
- Workspace path traversal and symlink protections remain outside and authoritative in the existing filesystem/process boundaries.
- No credential or secret extraction path was added.

## Known non-blocking observation

`Failed to foreground app; open returned 1` remains a separate macOS foregrounding observation recorded in project context. It did not block the existing successful real Computer Use smoke or real product E2E evidence.

## Phase 18 gate

Phase 17 is closed. Phase 18 may start from a fresh repository inspection.

Phase 18 must not assume unsupported Computer Use actions are implemented. Any expansion of the capability matrix requires a new bounded contract, implementation, local validation, and acceptance evidence.
