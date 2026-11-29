# llama.cpp in-app install focused validation — 2026-11-29

Developer-reported local macOS validation after the consent-provider test-isolation changes:

## Backend

Command:
```bash
pytest -q \
  backend/tests/test_runtime_upstream_acquisition.py \
  backend/tests/test_runtime_upstream_candidate.py \
  backend/tests/test_runtime_consent_workflow.py \
  backend/tests/test_runtime_consent_provider.py \
  backend/tests/test_runtime_consent_api.py
```

Result: **90 passed, 1 warning, 5 subtests passed** in 0.83s.

## Desktop

Commands:
```bash
flutter test test/bundled_inference_engines_section_test.dart
flutter analyze lib/screens/bundled_inference_engines_section.dart \
  test/bundled_inference_engines_section_test.dart
```

Results:
- Flutter widget tests: **all tests passed** (15 test progress markers shown by Flutter).
- Targeted Flutter analyzer: **No issues found**.

The only reported warning is AnyIO's third-party `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias. Flutter also reported that 22 packages have newer versions outside the current dependency constraints; this is informational and did not fail dependency resolution or validation.

## Scope and remaining acceptance gates

This closes the focused upstream acquisition/candidate, consent workflow/provider/API pytest suite and the llama.cpp engine-card widget/analyzer checks on the developer's local macOS checkout. Evidence is the developer-provided terminal output; these commands were not executed by the assistant.

This does **not** establish a successful live GitHub release discovery in the running app, an actual release download, checksum verification against a live asset, managed installation, activation, readiness, GGUF model acquisition, or model-backed inference. Those remain separate operational checks.
