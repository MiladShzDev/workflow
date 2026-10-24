## 2026-10-24 — macOS backend channel registration compile fix (LOCAL RETEST REQUIRED)

The developer's `flutter run -d macos` failed because `registrar(forPlugin:)` was not in scope in `AppDelegate`. The channel now registers against the real `FlutterViewController.engine.binaryMessenger` provided by `MainFlutterWindow`. Source fix is committed directly to `main`; local rebuild and tests remain pending. Next: rerun `flutter run -d macos`, then focused backend API tests, macOS RunnerTests and packaged resource inspection. Runtime acquisition remains fail-closed; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-10-24 — Bounded read and backend fail-closed coverage (VALIDATION PENDING)

The macOS bundle reader now caps the actual resource read at 64 KiB + 1 byte, and backend API tests cover missing and invalid acquisition configuration. The test sources are committed but have not been run. The bundled config remains an intentionally rejected empty object; production trust values are not fabricated. macOS build/tests, backend tests, packaged bundle inspection, and reviewed trust/replay-state provisioning remain open. Runtime acquisition, installation, activation, model loading and generation remain disabled. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.

---

