## 2026-11-12 — ADR-076 Batch 7 Native Action Integration and macOS E2E (SCOPE ACCEPTED; SOURCE NOT STARTED)

- **Scope:** integrate CLICK, PRESS_KEY and TYPE_TEXT into the existing Operation lifecycle; complete native dispatch, independent action-specific verification, cancellation/unknown-outcome handling and live macOS/TCC E2E.
- **TYPE_TEXT boundary:** exact bounded non-sensitive text explicitly visible in and digest-bound to the immutable approved Operation only. Reject credentials/secrets/OTP/recovery/payment/security-sensitive values and secure or ambiguous fields. No clipboard/pasteboard or alternate injection path.
- **Required invariants:** one explicit approval per immutable Operation; Backend authority; per-Action canonical validation/admission/fencing; fresh Operation-bound targets; independent TCC; local-only visual evidence; independent verifier; no automatic replay of uncertain side effects.
- **Acceptance:** only fully implemented and independently verifiable Actions may enter the production catalogue. Real macOS responsible-process/TCC and live UI E2E evidence is mandatory. Exact scope and acceptance criteria: ADR-076 Amendment D.
- **Status:** scope accepted by Product Owner. Source implementation and local validation have not started. Preserve backend/data/.

---

## 2026-11-11 — ADR-076 Batch 6 Session Orchestrator (FOCUSED LOCAL VALIDATION PASS)

- **Scope delivered:** sequential multi-step execution remains within one immutable approved Operation. Desktop reuses the existing runner; Backend enforces trusted catalogue prerequisites atomically at durable Action admission.
- **Backend evidence:** on source HEAD `e636babb4d8192730db8a0b7403769b8ecd01abe`, the focused ten-module command passed **131 tests and 48 subtests**.
- **Desktop evidence:** on the same source HEAD, the focused runner/timeline/Operation-service command passed **32 tests**.
- **Key invariants:** Focus depends on verified Launch success only when Launch is included in the approved scope; Focus-only remains valid. Compound intent requires explicit launch and focus of the same application. No scope expansion, new Action, API/approval surface, retry/replan, native-input/TCC change or `backend/data/` modification.
- **Status:** Batch 6 implementation and focused local validation complete. Batch 7 is next and owns real macOS dispatch, TCC, cancellation/recovery and end-to-end acceptance. See ADR-076 and `docs/history/VALIDATION_LOG.md`.
