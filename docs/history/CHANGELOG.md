## 2026-11-04 — ADR-073 Batch 3 provider payload test assertion corrected

- Fixed `test_provider_read_is_bound_to_exact_request_provider_and_model`: expected bytes now match the textual payload staged by the test, consistent with ADR-073.
- Commit: `48f0f67097d213a9159d043f0e2c895a58f7ed67`.
- Full local rerun after this fix is pending; see `docs/history/VALIDATION_LOG.md`. This is not a Batch 3 acceptance claim.

## 2026-11-04 — ADR-073 Batch 3 text-only payload boundary (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Added one canonical Computer Use MIME allowlist: `text/plain`, `text/markdown`, `application/json`, and `text/csv`.
- Enforced it in immutable data envelopes, payload staging, durable disclosure creation, macOS import strategy and proposal validation. Payload bytes must be UTF-8; NUL is rejected; `application/json` must parse as strict JSON.
- Disabled legacy screenshot capture before invoking the screen observer. Reworked authenticated file ingress to stage bounded UTF-8 text files only; image/media uploads are rejected before body streaming.
- Added/updated regressions for allowed text types, media/binary rejection, invalid UTF-8/JSON, screenshot fail-closed behavior, text file ingress and text-only macOS transfer.
- **NOT VALIDATED LOCALLY:** focused Backend tests, compileall, formatter and `git diff --check` have not yet been run. No PASS is claimed. Keep Computer Use feature gates disabled.

