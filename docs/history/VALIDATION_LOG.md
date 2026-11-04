## 2026-11-04 — ADR-073 Batch 3 text-only payload boundary (INITIAL LOCAL RUN: FAIL; ASSERTION FIX COMMITTED; RERUN PENDING)

- Developer-reported local command: `python -m unittest tests.test_computer_use_payload_store tests.test_computer_use_disclosure_store tests.test_computer_use_disclosure_api tests.test_computer_use_capture_service tests.test_computer_use_file_ingress_api tests.test_macos_payload_transfer tests.test_computer_use_payload_import_action_integration -v`.
- Reported result before fix: 68 tests ran; 67 passed and 1 failed: `test_provider_read_is_bound_to_exact_request_provider_and_model`. The test staged `b"approved textual metadata"` but asserted `b"approved image metadata"`, inconsistent with ADR-073's text-only payload contract.
- Source correction committed on `main`: commit `48f0f67097d213a9159d043f0e2c895a58f7ed67`; changed only the expected bytes in that test to `b"approved textual metadata"`. Provider/model/request binding and security checks were not weakened.
- Developer-reported `python -m compileall agent api tests` completed without reported errors and `git diff --check` produced no reported errors on the pre-fix working tree. These checks have not yet been rerun against the fix commit.
- **Status: NOT YET VALIDATED AFTER FIX.** Rerun the focused test and the full command above locally. Formatter, broader Backend suite, Flutter validation, macOS permission checks and end-to-end acceptance remain outstanding. Keep `enabled=False` and `execution_enabled=False`.



## 2026-11-04 — ADR-073 Batch 4 Accessibility text observation (TARGETED LOCAL BACKEND VALIDATION PASS)

- Source implementation commits on `main`: `076379f880e279e7b29b369e16a84f8ae39e2b99` (macOS Accessibility observer and `OBSERVE_UI_TEXT` adapter action), `1cdfa89` (policy/workflow composition; abbreviated SHA retained from the implementation record), `769313df0192b9326503f84cf0419c827a135471` (execution-boundary parameter validation), `299848baa3c7488309723a1e4c52894110520d2f` (opt-in real macOS smoke coverage), and `8412ed6123179f089fc40056df8748861482e6e2` (fail-closed legacy `READ_SCREEN` rejection and test alignment).
- Developer-reported local macOS results against `main` at `8412ed6123179f089fc40056df8748861482e6e2`:
  - `python -m unittest discover -s tests -p 'test_computer_use_text_contract.py'` — **20/20 PASS**.
  - `python -m unittest discover -s tests -p 'test_macos_accessibility_observer.py'` — **5 PASS, 1 SKIP**. The skipped case is the opt-in real macOS smoke test; a separate earlier run with `MYAGENT_REAL_ACCESSIBILITY_OBSERVATION=1` was developer-reported as **6/6 PASS**.
  - `python -m unittest discover -s tests -p 'test_macos_computer_use_adapter.py'` — **41/41 PASS**.
  - `python -m unittest discover -s tests -p 'test_agent_container_computer_use_composition.py'` — **9/9 PASS**.
  - `python -m unittest discover -s tests -p 'test_ide_workflow_composition.py'` — **12/12 PASS**.
  - `python -m compileall agent tests` completed successfully; `git diff --check` returned no reported errors.
- The first Batch 4 adapter run exposed three test/contract expectation mismatches. They were corrected without weakening the text-only validator: media-shaped request fields and invalid Unicode are rejected at request construction; legacy image-valued `READ_SCREEN` now fails closed without invoking screen capture. The corrected adapter suite passed 41/41.
- Scope: this is targeted Backend validation for Batch 4, not full Backend/Flutter/product acceptance. The one skipped test in the normal observer run is opt-in; the separately reported real macOS smoke run is evidence only for the TextEdit Accessibility observation path.
- Remaining gates: full Backend suite, Flutter tests/analyzer/format, packaged macOS build and TCC review, end-to-end Chat proposal/approval/execution/verification, and broader ADR-073 migration/retirement of legacy capture/disclosure API and Flutter image-ingress surfaces. Keep `enabled=False` and `execution_enabled=False`.
