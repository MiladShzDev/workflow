## 2026-11-11 — ADR-076 Batch 7 semantic checkbox CLICK / Tab verification (FOCUSED LOCAL VALIDATION PASS; DEVELOPER-REPORTED)

- **Scope delivered in this increment:** semantic CLICK is narrowed to an exact AX checkbox and verifies an actual boolean state change from fresh AX evidence. PRESS_KEY is narrowed to Tab against a freshly revalidated focused semantic control and verifies focus movement to a different enabled control. Other click/key variants remain unavailable.
- **Backend verifier behavior:** fresh pre-dispatch baseline and post-dispatch AX observations are bound to the same application/window/process instance. Checkbox verification requires stable exact target identity, enabled state and changed canonical boolean value. Tab verification requires exactly one fresh focused enabled control with a different stable AX identifier. Ambiguous or missing evidence remains UNKNOWN/UNVERIFIED; a verified unchanged checkbox is FAILED.
- **Native dispatch boundary:** the adapter accepts only AXCheckBox semantic CLICK and Tab. The Swift helper checks checkbox baseline state immediately before dispatch. Durable Operation execution forwards the immutable target locator from the dispatch receipt into the independent verifier.
- **Developer-reported focused validation:** from `backend/`, the two commands recorded in `docs/history/VALIDATION_LOG.md` passed **104 tests, 1 skipped, 7 subtests passed** across six modules. Exact tested checkout SHA was not supplied and is not inferred.
- **Still incomplete:** real Quartz/CGEvent UI effect acceptance; TCC responsible-process attribution; live cancellation/deadline behavior; Desktop/macOS E2E; complete Batch 7 acceptance. No new Action is enabled in the default durable catalogue.
- **Security invariants:** one approval per immutable Operation; Backend authority; per-Action validation/admission/fencing; fresh target identity; independent TCC; local-only visual evidence; no automatic replay of uncertain side effects; no process-wide gate. Preserve `backend/data/`.

---

