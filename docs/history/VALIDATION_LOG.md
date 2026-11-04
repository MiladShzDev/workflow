## 2026-11-04 — ADR-073 Batch 3 text-only payload boundary (INITIAL LOCAL RUN: FAIL; ASSERTION FIX COMMITTED; RERUN PENDING)

- Developer-reported local command: `python -m unittest tests.test_computer_use_payload_store tests.test_computer_use_disclosure_store tests.test_computer_use_disclosure_api tests.test_computer_use_capture_service tests.test_computer_use_file_ingress_api tests.test_macos_payload_transfer tests.test_computer_use_payload_import_action_integration -v`.
- Reported result before fix: 68 tests ran; 67 passed and 1 failed: `test_provider_read_is_bound_to_exact_request_provider_and_model`. The test staged `b"approved textual metadata"` but asserted `b"approved image metadata"`, inconsistent with ADR-073's text-only payload contract.
- Source correction committed on `main`: commit `48f0f67097d213a9159d043f0e2c895a58f7ed67`; changed only the expected bytes in that test to `b"approved textual metadata"`. Provider/model/request binding and security checks were not weakened.
- Developer-reported `python -m compileall agent api tests` completed without reported errors and `git diff --check` produced no reported errors on the pre-fix working tree. These checks have not yet been rerun against the fix commit.
- **Status: NOT YET VALIDATED AFTER FIX.** Rerun the focused test and the full command above locally. Formatter, broader Backend suite, Flutter validation, macOS permission checks and end-to-end acceptance remain outstanding. Keep `enabled=False` and `execution_enabled=False`.

