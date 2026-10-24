## 2026-10-24 — macOS backend channel registration compile fix (LOCAL RETEST REQUIRED)

The developer's `flutter run -d macos` failed because `registrar(forPlugin:)` was not in scope in `AppDelegate`. The channel registration now uses the `FlutterViewController` engine messenger provided by `MainFlutterWindow`. This is not yet locally validated; rebuild with `flutter run -d macos`, then run focused backend tests and macOS RunnerTests. Runtime acquisition remains fail-closed and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — Runtime acquisition handoff follow-up (VALIDATION PENDING)

The macOS bundle reader now bounds the actual read to 64 KiB + 1 byte, and backend API regression tests cover missing and invalid acquisition configuration. Test sources are committed but unexecuted. The bundled configuration remains an intentionally rejected empty object; no production trust values are fabricated. macOS test/build, backend tests, packaged app inspection, and release trust/replay-state review remain open. Runtime acquisition and generation remain disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

