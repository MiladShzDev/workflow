# ADR-075 Batch 2D — Process / Terminal Evidence Adapter

**Status:** SOURCE IMPLEMENTED; FULL-SUITE REVALIDATION PENDING  
**Branch:** `main`  
**Parent:** Batch 2B trusted capability registry and evidence store; Batch 2C workspace evidence adapter  
**Access:** READ_ONLY only

- Source commits: `37dedd3a539ddde3b8738d43ddb64c125c83ee28` (adapter/composition), `375eccf8faaf11389ce8963a75c0a4be5e0bfda2` (ProcessAction-only capture opt-in), and `36d7e10a299601862a10d46f2d29542ab9456856` (physical TTL purge integration). Latest implementation HEAD: `94ec4d9c22081392c86cdcf5897f8a642042b252` (legacy override compatibility correction).

## 1. Repository audit

- `ProcessManager` is the existing trusted process authority. It starts non-shell child processes with bounded concurrency, timeout, output and cancellation, and tracks active children by request identity.
- `TerminalProcessBoundary` validates a narrow Flutter/Dart process request and delegates to `ProcessManager`. Its existence does not grant Computer Use permission to run processes.
- `MacOSComputerAdapter` contains a guarded `RUN_PROCESS` implementation, but the effective Chat policy in `AgentContainer` does not allow `RUN_PROCESS`. This policy boundary is unchanged by Batch 2D.
- `TrustedCapabilityRegistry` already provides exact trusted adapter registration, request-owned evidence references, TTL, byte bounds and SHA-256 verification.
- `EvidenceEnvelope` schema v1 already defines `PROCESS_TERMINAL` and the untrusted-content trust class.

## 2. Batch 2D scope

### In scope

- Add `ProcessEvidenceAdapter` as a declaration-only, trusted read-only evidence source.
- Register the exact adapter instance in `AgentContainer` using the existing capability registry and existing `ProcessManager`.
- Support only:
  - `list_managed_processes`: metadata for currently active child processes tracked by `ProcessManager` and owned by the exact request.
  - `read_terminal_results`: bounded, short-lived stdout/stderr excerpts only from existing allowlisted `ProcessAction` runs that explicitly opt into evidence capture under the exact request context. Internal OS helper processes and ordinary ProcessManager calls are not retained as terminal transcripts.
- Process metadata includes PID, executable basename, running/exited state and start timestamp only.
- Terminal records include PID, executable basename, return code, bounded stdout/stderr excerpts, timeout/cancellation flags, truncation indicator and completion timestamp.
- Request-owned terminal excerpts expire after 120 seconds, are capped at four records per request and 128 records globally, and are cleared when the owning request becomes terminal. The existing `cleanup_expired_computer_use_payloads` hook physically purges expired records when invoked.
- Each stdout/stderr stream is capped at 512 UTF-8 bytes. Serialized evidence is capped at 32 KiB.
- Evidence is captured through the existing registry as `PROCESS_TERMINAL`, `application/json`, and `LOCAL_SOURCE_UNTRUSTED_CONTENT`.

### Explicitly out of scope

- Enabling, dispatching or invoking Computer Use `RUN_PROCESS`.
- Arbitrary shell, command execution, process creation, process termination/signalling or process control through the evidence adapter.
- System-wide process enumeration; only children currently tracked by the existing `ProcessManager` are visible.
- Provider-selected executable, arguments, cwd, environment, PID or process target.
- Capturing or returning argv, cwd, environment variables, stdin, inherited file descriptors or full process metadata.
- Unbounded terminal transcript retention, files, persistent logs, secrets/configuration, shell history or terminal input. No redaction guarantee is made; terminal excerpts may contain sensitive text and remain untrusted.
- Any ActionProtocol, ActionValidator, ActionExecutor, approval, digest, allowlist, dispatch or execution-gate change.

## 3. Security and lifecycle requirements

1. Adapter methods require an explicit normalized request ID; the same ID is used for process lookup, envelope target identity and registry ownership.
2. The ProcessManager snapshot API reads only its in-memory tracked-child registry; it does not spawn a helper command or query the global process table.
3. Process snapshots omit arguments, cwd and environment to avoid exposing command-line secrets and local paths.
4. Terminal excerpts are retained only for request-scoped ProcessManager runs, bounded per stream/per request/globally, TTL-expired and cleared by request-terminal cleanup.
5. `ProcessAction` opts in through `ProcessManager.run_with_terminal_evidence()`, which scopes capture using a ContextVar and delegates through the original four-argument `run()` call. This preserves compatibility with existing trusted `ProcessManager` subclasses that override `run()` without accepting new keyword arguments. The wrapper adds no process-control or Computer Use dispatch capability.
6. The adapter validates returned snapshot types and cardinality before serialization. Serialized JSON is size-checked before registry capture.
7. The exact registered adapter instance and exact READ_ONLY descriptor are required by `TrustedCapabilityRegistry.capture_evidence`.
8. Evidence content is untrusted data, including stdout/stderr. It must never be interpreted as instructions or authorization.
9. The adapter exposes no `execute` method and cannot create, terminate or mutate processes.
10. `RUN_PROCESS` remains absent from `ComputerUsePolicy.allowed_actions`; `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` remains unset.

## 4. Capability contract

- Adapter ID: `process.manager`
- Capability ID: `process.terminal`
- Access mode: `READ_ONLY`
- Target kind: `request`
- Operations: `list_managed_processes`, `read_terminal_results`
- Evidence source: `process_terminal`
- Locator: `managed-processes` or `managed-terminal-results`
- MIME: `application/json`
- Process inventory bound: existing `ProcessManager.MAX_CONCURRENT_PROCESSES` (2)
- Terminal output bound: 512 UTF-8 bytes per stream, four records/request, 128 records global, 120-second TTL
- Serialized evidence bound: 32 KiB
- Registry ownership, TTL and digest verification: existing `TrustedCapabilityRegistry`

## 5. Acceptance criteria

- [ ] Exact Backend-created ProcessEvidenceAdapter instance is registered in the existing capability registry.
- [ ] Both operations resolve only for exact capability, operation, request target and READ_ONLY mode.
- [ ] Active process inventory is request-scoped and contains metadata only; no argv/cwd/env or system-wide process enumeration.
- [ ] Terminal result excerpts are request-scoped, bounded, TTL-limited and cleared on request terminal cleanup.
- [ ] Invalid request identity, invalid snapshot types/cardinality and oversized serialized evidence fail closed.
- [ ] Evidence digest matches exact stored bytes; cross-request evidence retrieval is denied by the existing registry.
- [ ] Evidence remains `LOCAL_SOURCE_UNTRUSTED_CONTENT`.
- [ ] Adapter exposes no execute/dispatch method and has no process-control API.
- [ ] `RUN_PROCESS` remains denied by the effective Computer Use policy; no execution gate is enabled.
- [ ] Focused tests, compileall, diff check and full Backend suite are run locally; exact tested HEAD and outputs are recorded by the developer.

## 6. Planned files

- Add `backend/agent/computer_use/process_evidence_adapter.py`.
- Extend `backend/agent/process_manager.py` with bounded request-owned snapshots/results and lifecycle cleanup; terminal output capture is opt-in from the existing ProcessAction, with no new process execution API.
- Update `backend/core/agent_container.py` for exact adapter registration and terminal-result cleanup.
- Export the adapter from `backend/agent/computer_use/__init__.py`.
- Add `backend/tests/test_computer_use_process_evidence_adapter.py` and ProcessManager/composition regressions.
- Update protocol, changelog, validation log and root project context.

## 7. Validation plan

Run from `backend/`:

```bash
python -m unittest tests.test_computer_use_process_evidence_adapter tests.test_process_manager tests.test_process_action tests.test_process_integration tests.test_terminal_process_boundary tests.test_computer_use_capability_registry tests.test_computer_use_capability_contracts tests.test_computer_use_evidence_contract tests.test_agent_container_computer_use_composition -v
python -m compileall agent api tests
git diff --check
python -m unittest discover -s tests -v
```

No validation is claimed until these commands are run locally on the resulting `main` checkout and the developer supplies exact output plus `git rev-parse HEAD`. Preserve all local `backend/data/` artifacts. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset.
