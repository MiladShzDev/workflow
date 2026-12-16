# Phase 17 — Batch 1: Application / Window Discovery Boundary — Local Validation — 2026-09-19

Implementation:
- Branch: `phase17-general-computer-ide`.
- Validated head: `94f5794cdbe6261f234a8282573e53917398c50d`.
- PR: #115.
- Scope: typed application/window discovery contracts, bounded macOS discovery adapter, deterministic/secure discovery regression coverage.

Local validation performed by the developer on 2026-09-19:
- `python -m unittest tests.test_computer_use_discovery -v` — **8/8 tests passed**
- `python -m unittest tests.test_computer_use_contract tests.test_computer_use_action_integration tests.test_computer_use_semantic_contract tests.test_macos_computer_use_adapter -v` — **20/20 tests passed**
- `python -m compileall -q agent api core main.py` — **PASS**
- `git diff --check` — **PASS**

Validated boundary properties:
- Discovery contracts are typed, immutable and bounded.
- macOS discovery uses fixed AppleScript plus argv selectors; no arbitrary script interpolation or shell passthrough.
- Discovery is read-only and does not launch/focus applications or mutate Workspace.
- Window/application result ordering is deterministic and bounded after sorting.
- Selector values remain outside the AppleScript source and are passed as arguments.
- Timeout, unsupported-platform and unsupported focused-window behavior fail closed.

Relevant Computer Use regression suite passed locally. No GitHub Actions result is used as acceptance evidence.

Status: **PASS — Batch 1 local validation complete.**
