# Phase 11 — Real macOS Computer Use Smoke Validation

## Validation target

ثبت اجرای واقعی مرز Computer Use روی macOS، شامل lifecycle یک application، screen capture واقعی و keyboard input، بدون mock کردن OS boundary.

## Environment

- Validation worktree: `/Users/milad/Documents/Develop/myagent-e2e-validation`
- Branch under test: `main`
- Platform: macOS
- Python environment: project `.venv`

## Exact validation command

```bash
MYAGENT_REAL_COMPUTER_USE=1 \
python3 -m unittest tests/test_macos_computer_use_real_smoke.py -v
```

## Result

```text
test_real_screen_and_application_lifecycle (tests.test_macos_computer_use_real_smoke.MacOSComputerUseRealSmokeTests.test_real_screen_and_application_lifecycle) ... ok

----------------------------------------------------------------------
Ran 1 test in 1.575s

OK
```

## Validated real behavior

The opt-in smoke test completed successfully through the real macOS boundary:

- `LAUNCH_APPLICATION` launched Calculator.
- `FOCUS_APPLICATION` focused Calculator.
- `READ_SCREEN` captured a real macOS screenshot.
- The returned Base64 payload decoded successfully and matched the PNG file signature.
- `PRESS_KEY` executed the Escape key action.
- `CLOSE_APPLICATION` completed during cleanup.

The test implementation is intentionally opt-in through `MYAGENT_REAL_COMPUTER_USE=1` and skips when that variable is absent.

## Relevant merged changes

- PR #63 — added the opt-in real macOS Computer Use smoke test; merged as `8f4e7c7e7b0cfb14e938cb29d4eadd47a75e60`.
- PR #64 — corrected the smoke test PNG signature assertion to compare against the actual PNG signature bytes; merged as `9c28ea359415da01a71b037cb94502d5439bdfab`.

## Status

**PASS — real macOS Computer Use smoke validation completed successfully.**

This evidence validates the implemented macOS Computer Use OS boundary. It does not by itself prove a full end-to-end user task invoking Computer Use through the complete RequestWorker/ExecutionEngine product path.
