# Terminal / Process Interaction Contract

## Purpose

Phase 17 Batch 4 integrates terminal/process interaction into the general Computer Use boundary without creating a second process-execution authority.

## Canonical path

`LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → ComputerUseEngine → trusted adapter → TerminalProcessBoundary → ProcessManager`

`ProcessManager` remains the only local process execution authority. The Computer Use boundary validates intent and delegates to it; it does not invoke `subprocess` directly.

## Contract

- Computer Use action: `run_process`.
- Trusted platform adapters may expose the capability only when a `TerminalProcessBoundary` is configured.
- Executables are limited to the existing allowlist: `flutter`, `dart`.
- Arguments are an argv list of strings; no shell string is accepted.
- Working directory is resolved and confined to Workspace.
- Symlink components are rejected.
- Timeout is bounded to the existing `ProcessManager.MAX_TIMEOUT_SECONDS` limit (600 seconds).
- Process concurrency, cancellation, timeout cleanup and output bounds remain owned by `ProcessManager`.
- Missing boundary, invalid executable, malformed argv, invalid cwd or invalid timeout fail closed.
- Provider output cannot select a platform adapter or bypass the Action pipeline.

## Non-goals

- arbitrary shell access;
- new executable authority;
- IDE-vendor-specific terminal automation;
- direct filesystem mutation outside existing Workspace/Action boundaries;
- interactive credential or secret extraction.
