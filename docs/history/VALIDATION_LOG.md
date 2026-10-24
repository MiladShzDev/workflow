## 2026-10-24 — macOS backend channel registration compile fix (LOCAL RETEST REQUIRED)

- The developer's local `flutter run -d macos` failed to compile because `registrar(forPlugin:)` is not in scope in `AppDelegate`; the closure type-inference errors followed from that unresolved expression.
- Updated the implementation to register the backend `FlutterMethodChannel` against the actual `FlutterViewController.engine.binaryMessenger` from `MainFlutterWindow`, and retained the channel in `AppDelegate`.
- Source change is committed directly to `main`; no local build, XCTest, Flutter test, or backend test has been run by the assistant. The fix is NOT validated until the developer reruns `flutter run -d macos`.
- If compilation succeeds, continue with backend API tests, macOS RunnerTests, and packaged-resource inspection. Runtime acquisition remains fail-closed; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Bounded-read hardening and backend catalog fail-closed tests (VALIDATION PENDING)

- Changed the macOS resource reader to read at most 64 KiB + 1 byte rather than loading the whole resource before checking its length.
- Added backend API tests asserting that missing acquisition configuration and the empty-object configuration return HTTP 503 with fail-closed error codes.
- These test sources have been committed but **have not been executed** in this environment. No macOS build or packaged-app inspection has been performed.
- Runtime acquisition remains disabled; the bundled configuration remains an intentionally invalid empty object. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

