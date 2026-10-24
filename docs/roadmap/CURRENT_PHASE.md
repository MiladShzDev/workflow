## 2026-10-24 — macOS backend channel registration compile fix (LOCAL RETEST REQUIRED)

The developer's usual `flutter run -d macos` workflow exposed a Swift compile error: `registrar(forPlugin:)` was not in scope in `AppDelegate`. The channel now registers against the actual Flutter engine binary messenger supplied by `MainFlutterWindow`. This is a source-level correction only; the developer must rerun the local macOS debug build before the fix can be considered validated. Backend API tests, RunnerTests, and packaged-resource inspection remain open. Runtime acquisition remains fail-closed; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-24 — Bounded read and backend fail-closed coverage (VALIDATION PENDING)

The macOS resource reader now bounds actual reads at 64 KiB + 1 byte; backend API regression tests cover absent and invalid acquisition configuration. These test sources are committed but unrun. The bundled config remains `{}` and is rejected, preserving fail-closed behavior without fabricated production trust values. Run backend unit tests and macOS XCTest/build, inspect the packaged app resource, then review release trust artifact and replay-state provisioning. Runtime acquisition and generation remain disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

