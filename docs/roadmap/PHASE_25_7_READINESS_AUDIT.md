# Phase 25.7 — Readiness Audit

**Audit date:** 2026-10-24  
**Branch policy:** direct changes on `main`; no branch creation.  
**Decision:** **NOT READY — OPEN / NOT ACCEPTED**

This audit separates verified local test evidence from source-level or still-open release gates. A passing test suite does not authorize runtime acquisition, installation, activation, model loading, generation, or Provider routing.

## Evidence reviewed

- `docs/00_PROJECT_CONTEXT.md`
- `docs/02_SYSTEM_ARCHITECTURE.md`
- `docs/03_ARCHITECTURE_DECISIONS.md` (ADR-062)
- `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`
- `docs/protocols/RUNTIME_DEPENDENCY_LIFECYCLE.md`
- `docs/history/VALIDATION_LOG.md`
- `desktop/macos/Runner/runtime-acquisition-config.json`

## Gate assessment

| Gate | Current evidence | Status |
|---|---|---|
| Desktop regression suite | Developer-reported pass for both focused race tests and full `flutter test` suite; full run ended with `All tests passed!` and progress `+388`. Recorded in Validation Log. | PASS — test suite only |
| Backend baseline | Developer-reported local `python -m unittest discover -s tests -v`: 1,913 tests ran in 8.381s, OK (5 skipped; 1,908 executed passes, 0 failures/errors); `python -m compileall -q api agent/inference tests` and `git diff --check` completed cleanly. This is user-reported local evidence, not an independently run pristine-checkout test. | PASS — Backend suite only |
| Runtime acquisition configuration | Checked-in `desktop/macos/Runner/runtime-acquisition-config.json` is exactly `{}`; no reviewed production endpoint, allowed-host list, trust domain, or active public key is supplied. | BLOCKED |
| Replay-state lifecycle | Catalog check requires an existing canonical private checkpoint; ordinary startup must not provision it. Approved release/setup provisioning workflow and packaged evidence remain open. | BLOCKED |
| Manifest v2 integration | Source inspection of `backend/api/native_inference.py` shows `/runtime-catalog/check` branches on `schema_version == 2`, invokes `TrustedRuntimeManifestV2Loader`, applies target filtering, and returns v2 candidate identity/resource/dependency metadata. Candidates explicitly report `installable=false` with `runtime_v2_installer_not_wired`. This is source-level evidence only; focused v2/catalog tests still require local validation. | SOURCE INTEGRATED; VALIDATION PENDING; INSTALLER OPEN |
| Runtime dependency closure and installation | Current catalog correctly fails closed as non-installable until dependency closure, archive bounds/format, entrypoint and resource requirements are integrated and validated. Lifecycle helper is not wired to UI/API. | BLOCKED |
| Packaged macOS release path | Prior developer evidence covers a macOS build, XCTest and inspection of the empty config resource. The empty resource is intentionally rejected; production trust config and end-to-end catalog acquisition are not validated. | BLOCKED |
| Cross-platform parity | Current architecture note says no equivalent Windows BackendSupervisor has been established. | OPEN |
| Native model end-to-end | No accepted real packaged runtime acquisition, model load/generation smoke, or integration through the canonical Provider Router is evidenced. | OPEN |
| Security boundary | Any future inference output must remain untrusted and pass through Agent Core / ActionProtocol / ActionValidator / ActionExecutor; providers must not mutate Workspace. | MUST PRESERVE |

## Required next sequence

1. Obtain and review release/security-owned trust configuration values. Do not fabricate endpoint, host allowlist, trust domain, or keys. Keep the checked-in config as `{}` until that review is complete.
2. Define and review the explicit initial replay-checkpoint provisioning procedure. It must be separate from startup and catalog checks; `open_existing()` must not create state and `provision()` must not auto-run.
3. Validate the existing schema-v2 trusted-loader/catalog integration with focused v2 loader, runtime-catalog API and compatibility tests. Then implement a schema-v2 installer that enforces complete dependency closure, archive policy, resource preflight, candidate-bound consent, revalidation, health-check, atomic activation and rollback; keep all candidates non-installable until that path is validated.
4. Run the focused backend regression tests, full backend suite, compileall and diff check locally; record exact commands/results and commit attribution in the Validation Log.
5. Validate packaged macOS acquisition review only after steps 1–4, including resource inspection and existing replay-state behavior. Do not download/install/activate until a separately reviewed installer and rollback contract is implemented.
6. Keep Native Inference and Phase 25.7 **OPEN / NOT ACCEPTED** until real packaged E2E, trusted runtime lifecycle, model loading/generation smoke, and canonical Provider Router integration are demonstrated. Desktop unit-test success alone does not satisfy these gates.

## Safety invariants

- `desktop/macos/Runner/runtime-acquisition-config.json` remains exactly `{}` until reviewed release-owned values are available.
- No trust or replay-state auto-provisioning on startup.
- No automatic network fetch, download, installation, activation, model loading or generation.
- No provider-originated direct Workspace mutation.
- No claim of Phase 25.7 acceptance based solely on unit tests.

## 2026-10-24 — v2 catalog non-installability regression added

Added an API regression test asserting that schema-v2 catalog results preserve required dependency and rollback-resource metadata while remaining review-only and explicitly non-installable. The test mocks trusted-loader acceptance and does not prove signature verification or real acquisition. Test commit: `2c67072f74a4c2f9e38044bd624762bebac532a7`. Local validation is pending.

## Current conclusion

The recent Desktop regression suite is green, but it resolves only the test regressions. The release-trust, replay-state, manifest integration, installer lifecycle, packaged E2E and model/provider integration gates remain open. The next engineering work is trust/replay release-contract completion and the reviewed schema-v2 integration—not enabling runtime acquisition prematurely.
## 2026-10-24 — Focused Runtime v2/catalog validation (USER-REPORTED PASS)

Developer-reported local validation from `backend/` passed: `tests.test_runtime_catalog_check_api` (6 tests), `tests.test_runtime_manifest_v2_loader` (4 tests), `python -m compileall -q api agent/inference tests`, and `git diff --check`. The API regression preserves v2 dependency/resource metadata while forcing review-only/non-installable output; its trusted-loader acceptance is mocked. Loader tests cover signature, replay and host trust rejection. These are focused tests, not evidence of packaged runtime acquisition or install/activation/rollback. Release-owned trust config is still empty, and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## 2026-10-24 — Strict runtime manifest schema dispatch (SOURCE/TEST COMMITTED; VALIDATION PENDING)

The runtime catalog endpoint now rejects duplicate JSON object keys and non-finite numbers before schema dispatch, preventing ambiguous payloads from selecting a loader based on permissive JSON parsing. A regression test verifies duplicate `schema_version` keys fail closed before either legacy or v2 loader is called. Source commit: `351994afaf68fba8f4caca632121c4d79673e835`; test commit: `d92102c72bf7ad09ffc36c129963cf10f6ed4c94`. Local validation is pending. This is a parser-dispatch hardening only; it does not close the installer, release-trust, or packaged E2E gates.

## 2026-10-24 — Strict dispatch regression validation (USER-REPORTED PASS)

Developer-reported validation passed: runtime catalog API 7/7 tests, trusted manifest v2 loader 4/4 tests, backend `compileall`, and `git diff --check`. The duplicate-schema-key regression confirms both trust loaders remain uncalled for ambiguous JSON. This is focused unit validation only; production trust provisioning, installer lifecycle, atomic activation/rollback, packaged macOS E2E and real model inference remain open.


## 2026-10-25 — Strict runtime consent wire model added (VALIDATION PENDING)

Added a Pydantic v2 request-envelope model and focused tests for candidate-bound runtime consent. This reduces request-shape ambiguity but does not alter the readiness decision: the model is not wired to an HTTP installation endpoint; the release-owned config remains empty; production trust/replay setup, v2 installer closure, health-check/rollback integration, model/runtime integration, and packaged end-to-end proof remain blocked. The developer's 21/21 runtime-update test result predates this model and does not validate the new request-model tests. Decision remains **NOT READY — OPEN / NOT ACCEPTED**.
