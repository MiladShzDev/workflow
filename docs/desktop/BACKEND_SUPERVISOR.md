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


## Debug authentication and process ownership

In macOS Debug, the Runner intentionally does not spawn the Backend. Start the source-checkout Backend separately and make the same MYAGENT_LOCAL_CLIENT_TOKEN available to both processes. The token must be exactly 64 lowercase hexadecimal characters. The Runner's getLocalClientToken MethodChannel handler reads this value from the Runner process environment and fails closed with local_client_auth_unavailable when it is missing or malformed; the Backend must receive the identical value for local Desktop authentication.

The source-checkout launcher `backend/scripts/run_local_backend.sh` derives the Offline Runtime XPC inputs from the exact `MYAGENT_APP_BUNDLE_PATH`: the signed `Contents/MacOS/OfflineRuntimeClient`, `MyAgentExpectedTeamIdentifier`, `MyAgentOfflineRuntimeAppGroupIdentifier`, and the corresponding user App Group container under `~/Library/Group Containers`. It exports these as `MYAGENT_OFFLINE_RUNTIME_CLIENT_PATH`, `MYAGENT_EXPECTED_TEAM_IDENTIFIER`, and `MYAGENT_OFFLINE_RUNTIME_APP_GROUP_PATH`. Backend validates the helper path but MUST NOT launch that inheriting helper directly. Capability probes use the app's Runner executable; transfer, discard, fixed Worker command and output-collection requests use Runner's bounded `--offline-runtime-helper` relay, which launches the helper from the sandboxed Runner process. The app must have been launched once so macOS has provisioned its App Group container. Missing, mismatched, symlinked or non-executable inputs stop Backend startup; do not manually point the Backend at a different helper or container.

For an Xcode-launched Runner, configure MYAGENT_LOCAL_CLIENT_TOKEN under Product → Scheme → Edit Scheme → Run → Arguments → Environment Variables. In the Backend terminal, export the same generated token before starting Uvicorn. Keep the token local; do not commit it, place it in source, or include it in logs or screenshots.

The AppDelegate does not need an applicationDidFinishLaunching override. The previous override called a superclass selector that was not implemented by the runtime superclass and caused an Objective-C unrecognized-selector exception during app launch; the redundant override was removed.