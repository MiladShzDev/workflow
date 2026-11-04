## 2026-11-04 — ADR-073 Batch 3 text-only payload boundary (NOT VALIDATED)

- Source changes: data envelope, payload store, disclosure store, macOS payload transfer/adapter, capture service, authenticated file-ingress API, and payload/capture/file-ingress/disclosure/macOS-transfer regression tests.
- Canonical MIME allowlist: `text/plain`, `text/markdown`, `application/json`, and `text/csv`. Staging and disclosure creation reject all other MIME types. Bytes must be valid UTF-8; NUL is rejected; JSON payloads must be valid strict JSON.
- Legacy screenshot capture is blocked before screen-observer invocation. File ingress is text-only and rejects image/media types before reading the request body. macOS import accepts only the four textual MIME types.
- **Commands NOT RUN:** `python -m unittest tests.test_computer_use_payload_store tests.test_computer_use_disclosure_store tests.test_computer_use_disclosure_api tests.test_computer_use_capture_service tests.test_computer_use_file_ingress_api tests.test_macos_payload_transfer tests.test_computer_use_payload_import_action_integration -v`; `python -m compileall agent api tests`; formatter; `git diff --check`.
- Validation must be run locally by the developer after pulling the direct-main commit. No PASS is claimed. Keep `enabled=False` and `execution_enabled=False`.

