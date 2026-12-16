# Phase 25.7 — Real Desktop E2E Validation Runbook — 2026-10-05

## Status

**OPEN — POST-FIX LOCAL VALIDATION + REAL DEVELOPER-MACHINE DESKTOP E2E PENDING**

- PR #295: open/draft; current branch head `d1a786556d71a96b71fd6ac8b38cdf3615bd5d15`; last implementation fix `6ad5e0d374fdadaf67145d565e0ec18e8ef5a093`.
- Pre-fix focused composition run: **4 failed / 2 passed**, caused by missing `_ProjectTaskDispatcher._logger`.
- The canonical branch now contains the minimal logger fix; the post-fix focused suite has not yet been run locally.
- No real Desktop E2E evidence has been recorded.
- This document remains a runbook/evidence record and does not claim acceptance or Phase 25 closure.
- GitHub Actions is informational only; developer-machine evidence is authoritative.

## Scope

Validate the existing Phase 25.7 production composition:

`Desktop UI → Backend → Generic Intent Resolution → Provider-backed Planning → Project Materialization → Capability/Modality-aware Routing → Existing ProjectExecutionLoop → ActionProtocol → ActionValidator → ActionExecutor → Workspace → Verification`

No new scheduler, executor, verifier, recovery engine, Workspace mutation authority, or domain-specific recognizer is introduced by this acceptance run.

## Required request

Submit from the real Desktop UI an **unprefixed natural-language PROJECT request**. Do not use `project:` or `mission:`.

Suggested bounded acceptance request:

> Create a small project named Batch25Acceptance that contains a README.md with the sentence "Batch 25.7 acceptance artifact." and a second text file named acceptance.txt containing "PROJECT_E2E_OK". Keep the project small and verify the created files.

If the provider/planner rejects this as insufficiently project-shaped, use another concrete small-project request while preserving the unprefixed requirement.

## Local evidence collection

Run from the developer checkout:

```bash
git rev-parse HEAD
git status --short
```

Start the backend/Desktop through the repository's normal developer workflow, then submit the request through the real Desktop UI.

Immediately record:

- exact request text;
- request/task ID shown by Desktop/backend;
- provider definition/runtime identity used;
- intent classification;
- provider planning result;
- Project/Mission/Plan/TaskGraph identities;
- routing/provider assignment;
- execution state transitions;
- Workspace artifact paths and content;
- verification result;
- terminal Project/execution state.

For the submitted request, poll the canonical task endpoint until terminal:

```bash
curl -sS http://127.0.0.1:8765/api/v1/task/<REQUEST_ID> | python -m json.tool
```

Also inspect the generated workspace and its `.myagent` control-plane artifacts using the normal local workspace location.

## Acceptance checklist

- [ ] AC-1 Desktop submission
- [ ] AC-2 Generic PROJECT intent
- [ ] AC-3 Provider-backed validated planning
- [ ] AC-4 Durable Project/Mission/TaskGraph/Phase/Batch materialization
- [ ] AC-5 Capability/modality-aware routing evidence
- [ ] AC-6 Existing ProjectExecutionLoop
- [ ] AC-7 ActionProtocol → ActionValidator → ActionExecutor mutation
- [ ] AC-8 Real Workspace artifact
- [ ] AC-9 Durable terminal state with identity
- [ ] AC-10 Verification evidence
- [ ] AC-11 No duplicate terminal execution / resume safety where applicable
- [ ] AC-12 No direct provider Workspace mutation
- [ ] AC-13 Domain-independent admission

## Important non-claims

GitHub Actions status is not acceptance evidence.

A passing unit/integration suite is not a substitute for the real Desktop E2E.

Phase 25 must remain OPEN until the real evidence is recorded and the final Phase 25 acceptance audit can truthfully conclude C12.

## Evidence record

Populate only after the real developer-machine run:

- Request:
- Request ID:
- Project ID:
- Mission ID:
- Plan ID:
- TaskGraph ID:
- Provider:
- Intent evidence:
- Planning evidence:
- Routing evidence:
- Execution evidence:
- Workspace artifact:
- Verification:
- Terminal state:
- Duplicate-execution check:
- Provider-isolation check:
- Commands/logs/screenshots:
