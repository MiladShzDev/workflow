# Desktop Backend Supervisor Contract

**Status:** source implemented as a first macOS integration slice; local validation and packaged executable are pending.

## Ownership

The Flutter entrypoint calls `BackendSupervisor.ensureStarted()` before starting the local WebView bridge. The Dart service first checks `GET http://127.0.0.1:8765/health` and accepts only the expected `myagent-agent` service identity. This preserves the documented development workflow when a backend is already running and avoids treating an unrelated HTTP 200 as a healthy backend.

If no healthy backend exists, the service asks the macOS MethodChannel supervisor to start the bundled executable at `Contents/Resources/backend/myagent-backend`. The supervisor refuses a missing, non-executable or symlinked executable, resolves the user Application Support directory through Foundation, creates a private `MyAgent` state root, and passes `MYAGENT_APP_STATE_ROOT` plus `MYAGENT_MANAGED_RUNTIME_ROOT` only to the child process. It does not fetch manifests, download artifacts, provision replay state or install a runtime.

The backend process is terminated when the app exits. stdout/stderr are currently redirected to the null device; bounded diagnostics and graceful-shutdown behavior require follow-up review before release.

## Current limitations / blockers

- The repository does not yet build or package `myagent-backend` into the expected bundle path. The app must therefore continue to support the existing manually launched development backend until packaging is implemented.
- This slice has not been validated by running Flutter tests, macOS compilation, or a packaged-app smoke test. The added Dart tests are source-only until run locally.
- The current code is macOS-specific. Windows needs a separate verified process supervisor and application-support implementation before its Native Inference acceptance target can be met.
- This supervisor does not enable runtime acquisition and does not close the release trust, manifest endpoint, consent UI, model catalog, rollback, or inference-provider integration gates.

## Required validation

From `desktop/`, run `flutter test test/backend_supervisor_test.dart`, then `flutter analyze` and the full Flutter test suite. On macOS, compile the Runner and test both cases: an already healthy development backend is reused, and a packaged backend executable starts, becomes healthy, and exits with the app. Until the packaged executable exists, do not claim packaged backend launch acceptance.
