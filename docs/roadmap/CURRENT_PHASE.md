## 2026-11-11 — ADR-076 Batch 6 Session Orchestrator (FOCUSED LOCAL VALIDATION PASS)

- **Scope delivered:** sequential multi-step execution remains within one immutable approved Operation. Desktop reuses the existing runner; Backend enforces trusted catalogue prerequisites atomically at durable Action admission.
- **Backend evidence:** on source HEAD `e636babb4d8192730db8a0b7403769b8ecd01abe`, the focused ten-module command passed **131 tests and 48 subtests**.
- **Desktop evidence:** on the same source HEAD, the focused runner/timeline/Operation-service command passed **32 tests**.
- **Key invariants:** Focus depends on verified Launch success only when Launch is included in the approved scope; Focus-only remains valid. Compound intent requires explicit launch and focus of the same application. No scope expansion, new Action, API/approval surface, retry/replan, native-input/TCC change or `backend/data/` modification.
- **Status:** Batch 6 implementation and focused local validation complete. Batch 7 is next and owns real macOS dispatch, TCC, cancellation/recovery and end-to-end acceptance. See ADR-076 and `docs/history/VALIDATION_LOG.md`.
