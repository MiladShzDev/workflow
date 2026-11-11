## 2026-11-12 — ADR-076 Batch 7 Native Action Integration and macOS E2E (TYPE_TEXT VERIFIER IMPLEMENTED; CLICK/PRESS_KEY TARGET RECEIPT HANDOFF SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- **Scope:** integrate CLICK, PRESS_KEY and TYPE_TEXT into the existing immutable Operation lifecycle; complete native dispatch, independent action-specific verification, cancellation/unknown-outcome handling and live macOS/TCC E2E.
- **TYPE_TEXT implemented slice:** exact approved text is resolved from the trusted Operation payload binding, checked against Operation/request/conversation identity, digest, admitted Action ledger and executing Operation state. Desktop approval requires an authenticated exact-content preview; metadata-only content binding cannot be approved.
- **Independent verifier implemented for TYPE_TEXT:** trusted approved text is reduced to SHA-256 and UTF-8 byte length; a fresh request-owned pre-dispatch AX baseline and target identity are revalidated; sensitive/secure targets are rejected; a fresh AX read-back must match exact hash/length. Baseline-equal text is not credited as a new effect. Evidence contains hashes/lengths, not plaintext.
- **CLICK/PRESS_KEY increment:** semantic native-input dispatch receipts now carry an immutable, request-owned AX target locator (observation, app/window/element, process instance and AX identity) for downstream independent verification. Source commit: `0de90668e1ae2bfaaa50788dfc096c020a40fd37`. This is not a verifier or durable Operation integration.
- **Validation:** prior TYPE_TEXT focused evidence remains developer-reported 47/47, with exact checkout SHA unconfirmed. The new native-input receipt regression tests are authored but NOT RUN. No PASS is claimed for this increment.
- **Still incomplete:** CLICK/PRESS_KEY durable Operation execution and independent verifiers; actual Quartz/CGEvent UI side-effect acceptance; TCC responsible-process attribution; live cancellation/deadline and Desktop E2E. No new Action is enabled in the default durable catalogue.
- **Security invariants:** one explicit approval per immutable Operation; Backend authority; per-Action canonical validation/admission/fencing; exact target freshness; independent TCC; local-only visual evidence; no plaintext in evidence/logs; no automatic replay of uncertain side effects; no clipboard/pasteboard fallback.
- **Next boundary:** consume the receipt locator in a fresh, baseline-bound independent verifier for semantic CLICK/PRESS_KEY; keep catalogue entries disabled until complete Action-specific evidence and live acceptance. Preserve `backend/data/`.

---
## 2026-11-11 — ADR-076 Batch 6 Session Orchestrator (FOCUSED LOCAL VALIDATION PASS)

- **Scope delivered:** sequential multi-step execution remains within one immutable approved Operation. Desktop reuses the existing runner; Backend enforces trusted catalogue prerequisites atomically at durable Action admission.
- **Backend evidence:** on source HEAD `e636babb4d8192730db8a0b7403769b8ecd01abe`, the focused ten-module command passed **131 tests and 48 subtests**.
- **Desktop evidence:** on the same source HEAD, the focused runner/timeline/Operation-service command passed **32 tests**.
- **Key invariants:** Focus depends on verified Launch success only when Launch is included in the approved scope; Focus-only remains valid. Compound intent requires explicit launch and focus of the same application. No scope expansion, new Action, API/approval surface, retry/replan, native-input/TCC change or `backend/data/` modification.
- **Status:** Batch 6 implementation and focused local validation complete. Batch 7 is next and owns real macOS dispatch, TCC, cancellation/recovery and end-to-end acceptance. See ADR-076 and `docs/history/VALIDATION_LOG.md`.


## 2026-11-11 — Batch 7 Native Input receipt regression validation (FOCUSED PASS)

- Developer-confirmed checkout: `d59defd7b6acbd704cfd751e0676e1dcc3770c65`.
- Focused command from `backend/`: `pytest -q tests/test_computer_use_macos_native_input.py` — **23 passed, 7 subtests passed in 0.11s**.
- This validates the focused native adapter/receipt contract tests only. It does not close live Quartz/CGEvent dispatch, independent CLICK/PRESS_KEY outcome verification, TCC attribution, live cancellation/deadline or Desktop/macOS E2E gates.
- **Batch 7 remains incomplete.** CLICK, PRESS_KEY and TYPE_TEXT remain disabled in the default durable Action catalogue. Next bounded slice: connect semantic CLICK/PRESS_KEY receipt locators to fresh-baseline independent verifiers and the trusted Operation execution path, without enabling the Actions prematurely.
