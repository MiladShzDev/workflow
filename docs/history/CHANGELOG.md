## 2026-10-24 — Fix macOS backend MethodChannel registration (RETEST REQUIRED)

- Removed the invalid `registrar(forPlugin:)` call from `AppDelegate`.
- Registered the backend channel with the binary messenger of the actual `FlutterViewController` created in `MainFlutterWindow`; retained the channel for the engine lifetime.
- The developer reported the initial macOS debug build failure. This source fix is committed to `main`, but local rebuild and runtime validation are pending.

---

## 2026-10-24 — Bound config reads and cover backend fail-closed behavior

- The macOS bundle reader now caps the read itself at 64 KiB + 1 byte.
- Added API regression tests for absent and invalid runtime acquisition configuration.
- Validation remains pending; no tests/build were run. The bundled empty-object configuration keeps catalog acquisition unavailable.

---

