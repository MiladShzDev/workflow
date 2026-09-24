# Current Phase — Phase 22

**Active post-closure implementation batch:** Batch #228 — Natural-Language Understanding / Intent Resolution architectural correction.

Status: **IN PROGRESS**. This is a bounded batch inside the Manual Product Acceptance Gate, not a new Phase.

Current acceptance blocker: MPA-05 Workspace/Action simple coding request. The canonical user request must resolve semantically before execution; arbitrary human-language requests and equivalent phrasings must resolve through one language-independent canonical intent boundary.

Contract: `docs/backend/NATURAL_LANGUAGE_INTENT_RESOLUTION_CONTRACT.md`
ADR: `ADR-029 — Existing Provider-backed Natural-Language Understanding`
Issue: #228
Branch: `batch/nlu-intent-resolution-multilingual`

Batch completion requires local developer-machine validation, documentation evidence and an unchanged rerun of MPA-05. Until that evidence exists, MPA-05 remains FAIL and the Manual Product Acceptance Gate remains IN PROGRESS.

---

**Status:** Phase 22 — Full Product Acceptance — CLOSED.

## Final implementation state

Backend production acceptance is closed after the positive and negative real developer-machine evidence:

- Batch 22.1 — Runtime Probe & Acceptance Boundary Audit: COMPLETED — PR #219, merge b9d17a83781d8e02ffebf28cf65ff632db51b6f8
- Batch 22.2 — Production Composition Gap Closure: COMPLETED — PR #220, merge 29913eab669af99e5b4f3c70784fa292557e802f
- Batch 22.3 — Real Product Construction / Execution Acceptance: PASS — PR #221, merge f39a9a015e09b06660995e09cfd6f275dcda78ae
- Batch 22.4 — Real Verification + Failure / Recovery Acceptance: PASS — PR #222, merge cbea06d109f5f7633d2da91eda6b2d882af660ec

## Post-closure product gate

The implementation phase is closed, and the **Manual Product Acceptance Gate** is now in progress on the real developer machine.

Completed gate items:
- MPA-01 — Startup: PASS
- MPA-02 — Agent Shell: PASS
- MPA-03 — Provider Runtime: PASS after fixing and locally validating the real Desktop ↔ Backend request identity contract.

Remaining gate items continue through Provider Bridge, Workspace, task lifecycle, Action execution, cancellation, failure/recovery, history/persistence, security boundary and the critical complex-project scenario.

Plan and evidence template:
docs/history/PHASE22_MANUAL_PRODUCT_ACCEPTANCE_GATE_2026-09-24.md

The gate must cover Desktop startup, Provider WebView/Bridge, Workspace, real task lifecycle, Action execution, cancellation, failure/recovery, history/persistence, security boundary, and especially autonomous complex-project construction.

**Do not mark the Manual Product Acceptance Gate PASS until all 22 gate items have real local evidence.**

## Acceptance authority

Local developer-machine execution is authoritative. GitHub Actions is not acceptance evidence.

## Next planning gate

Phase 23 must not be selected from assumption or from backend-only acceptance. First complete the Manual Product Acceptance Gate, record the actual evidence in docs/history/VALIDATION_LOG.md, classify any failure, and then perform fresh repository/architecture/contract/implementation inspection before selecting the next phase.
