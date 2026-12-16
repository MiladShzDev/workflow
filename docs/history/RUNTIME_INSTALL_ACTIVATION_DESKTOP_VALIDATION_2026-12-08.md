# 2026-12-08 — Managed Runtime activation Desktop focused validation

**Source revision:** developer-reported checkout updated to `main` after Backend validation commit `2cb9f9b06`. The exact Desktop HEAD SHA was not included in the supplied terminal output.

**Environment:** developer-local macOS host, Flutter project under `desktop/`.

**Exact command and result:**
```bash
flutter test test/bundled_inference_engines_section_test.dart
```
**PASS:** `00:02 +23: All tests passed!` — all 23 focused tests passed.

```bash
flutter analyze \
  lib/screens/native_inference_screen.dart \
  lib/screens/bundled_inference_engines_section.dart \
  test/bundled_inference_engines_section_test.dart
```
**Result:** no analyzer errors or warnings. Nine info-level `curly_braces_in_flow_control_structures` findings remain in `native_inference_screen.dart` at the reported lines 957, 1376, 1405, 1673, 1869, 1979, 2328, 2370 and 2382. These are informational lint findings, not a clean analyzer result.

**Not run / still pending:** `dart format --output=none --set-exit-if-changed` was not included in the supplied run, so formatting is unverified. macOS Debug launch, actual stable-diffusion.cpp install, Wan model-load/video-generation smoke and publisher-authentication verification remain separate acceptance gates. The 23 focused tests do not establish end-to-end runtime installation or inference.
