# MYAGENT — Project Context

> **Canonical entrypoint for project documentation. وضعیت واقعی Repository بر هر مستند یا فرض قبلی اولویت دارد.**

## Current Implementation State

Phase 18 is the active implementation phase. Batches 1–12 are implemented, locally validated, and merged to `main`.

### Phase 18 — Batch 12

PR #137 (`feat(phase18): add bounded one-task E2E composition`) merged with:

`e7c258be3f663cda8c06131a085165ef64bd59ce`

Local evidence:
- focused E2E: **2/2 PASS**
- E2E + contract: **4/4 PASS**
- full backend: **849 PASS, 2 skipped**
- compileall: **PASS**
- git diff --check: **PASS**

Canonical slice:
`Mission → Project → TaskGraph → Routing → Provider Execution → Action Execution → Project Lifecycle → Verification → Artifact → Completion`.

Recoverable path:
`VERIFICATION(recoverable) → Diagnosis → Recovery → STOP`.

The Batch 12 composition adapter does not own scheduling, autonomous looping, retry/restart, provider selection, persistence, Workspace mutation, or any duplicate downstream execution/verification/recovery/artifact/completion authority.

## Source of Truth

`Repository → Context → Architecture/ADR → Contracts → Current Phase → Validation → Changelog`

When documentation conflicts with repository state, repository code and validation evidence take precedence. Architecture and status changes must be synchronized back into the canonical documentation.

## Next Scope

Perform fresh repository/code/contract inspection before defining Batch 13. Do not assume a scheduler, executor, autonomous loop, or another stage boundary is required merely because the one-task composition slice now exists.
