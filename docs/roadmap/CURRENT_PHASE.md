## 2026-11-11 — ADR-076 Batch 6 Session Orchestrator (SCOPE ACCEPTED; IMPLEMENTATION IN PROGRESS)

- **Scope:** complete sequential multi-step execution inside one approved Operation without changing its immutable approval envelope. Reuse the existing Desktop runner; enforce trusted Action prerequisites atomically in Backend admission; allow compound launch-and-focus only when both are explicit in the latest User turn.
- **Required invariants:** one Operation/approval/digest/request identity; only in-scope Actions/effects/targets; prerequisite success must be independently verified and durably evidenced; one admitted Action at a time; no continuation after failure/unknown/cancellation/deadline; no replay of ambiguous dispatch; final Operation verification only after all planned Actions succeed.
- **No expansion:** no new Action types, API route, approval surface, native-input/TCC capability, parallel dispatch, retry/replan or backend/data/ changes.
- **Status:** scope accepted; source/test implementation and local validation pending. See ADR-076 Batch 6.
