# Provider Management — Bundled Web Catalog Recovery — Validation Evidence — 2026-10-03

## Scope

PR #292, head `9c60a456d013868fde5a439488aad4e87d87fa86`, recovers the bundled static Web provider catalog and adds catalog-backed Web provider creation/metadata validation. This is a provider-management slice based on Phase 25 provider work; the canonical roadmap still states that Phase 26 is undefined until Phase 25 closes.

## Local validation

### Backend

Command:

```bash
pytest -q \
  tests/test_provider_adapter_foundation.py \
  tests/test_chatgpt_adapter.py \
  tests/test_chatgpt_adapter_registry.py
```

Result: **PASS — 12 tests passed in 0.04s**.

### Desktop

Command:

```bash
flutter test \
  test/screens/provider_panel_dynamic_test.dart \
  test/services/web_provider_catalog_test.dart \
  test/services/provider_definition_service_test.dart
```

Result: **PASS — 15 tests passed; `00:01 +16: All tests passed!`**.

The Flutter output also reported available dependency upgrades that are incompatible with the current constraints; these were informational and did not fail the test run.

### Repository hygiene

- `git diff --check`: **PASS — no output/errors**.
- The manual WebSocket client was renamed from `backend/test_ws.py` to `backend/scripts/ws_client.py` so pytest no longer collects it as a test module.
- Rename commit: `9c60a456d013868fde5a439488aad4e87d87fa86`.
- The working tree still contains unrelated local modifications:
  - `data/requests/request-state-persistence-failure-cancel.json`
  - `data/requests/request-state-persistence-failure-response.json`
  - `data/requests/request-transition-test.json`
  - `desktop/analysis_options.yaml`
  - `desktop/pubspec.lock`
  These were intentionally left outside the provider-management commit.

## Full backend suite observation

A full `pytest` run produced **1474 passed, 4 skipped, 5 failed**. The five failures are in execution-engine/task-runner/request-worker tests and concern files that are not part of the Phase 26/provider-catalog branch diff. Current evidence therefore does not attribute those failures to this provider-management change; they are recorded as a repository-wide validation observation, not as a passing full-suite result.

## Acceptance boundary

This evidence establishes focused provider-adapter and catalog/provider-panel regression coverage. It does **not** establish provider operational/readiness status, real WebView provider-response acceptance, Phase 25 closure, or Phase 26 definition/closure.

GitHub Actions is not used as acceptance evidence.

## Follow-up validation after auth-gate correction

The implementation head advanced to `bcd409229f11a35bbacedf263a7a5169e1614f96` after removing stale Web-provider authentication parameters from the Desktop WebView/runtime call sites.

### Desktop full suite

Command:

```bash
cd desktop
flutter test
```

Result: **PASS — 187 tests passed; `00:06 +187: All tests passed!`**.

### Repository hygiene

Command:

```bash
git diff --check
```

Result: **PASS — no output/errors**.

This follow-up validates the current PR head's Desktop test suite and repository diff hygiene. It does not establish provider operational/readiness status, real external-provider response acceptance, Phase 25 closure, or Phase 26 definition/closure.

## Capability evidence recording — focused backend validation

The implementation advanced to head `83b141dcdd110e2c5cb07c7363670a428c27329b`, including task-outcome capability evidence recording in `ProviderBridge` and runtime capability-profile state protection.

Developer-machine command from `backend`:

```bash
pytest -q \
  tests/test_provider_bridge.py \
  tests/test_capability_profile_registry.py \
  tests/test_provider_adapter_foundation.py \
  tests/test_chatgpt_adapter.py \
  tests/test_chatgpt_adapter_registry.py
```

Result: **PASS — 35 tests passed in 0.13s**.

Repository hygiene:

```bash
git diff --check
```

Result: **PASS — no output/errors**.

Acceptance boundary: this evidence validates the focused ProviderBridge task-outcome evidence path together with capability-profile persistence/registry and existing provider-adapter/ChatGPT regressions. It does not establish broad provider operational/readiness status, full-repository pytest success, Phase 25 closure, or Phase 26 definition/closure. GitHub Actions is not used as acceptance evidence.
