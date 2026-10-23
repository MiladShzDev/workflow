# Local AI setup screen contract

**Status:** UI source implemented; local Flutter validation pending. Runtime acquisition and inference remain disabled.

## Purpose

The Settings screen exposes the existing read-only GET /api/v1/native-inference/status contract so developers can see runtime resolution and system profile without inspecting terminal output. It does not add a second runtime lifecycle or bypass the backend's trust boundary.

## Behavior

- Fetches status only on screen entry or an explicit refresh.
- Displays OS, architecture, RAM, accelerator facts where the backend can report them, runtime resolution reason, and the generation/acquisition flags.
- Fails visibly and offers retry if the backend is unavailable or returns an invalid response.
- Does not scan arbitrary directories, download files, install executables, accept untrusted manifests, or infer that a GGUF is runnable merely from its filename.
- Includes a stable Settings action (native-inference-setup-button) and focused service tests.

## Current boundary

The backend reports generation_enabled=false and runtime_acquisition_enabled=false. Production runtime catalog, artifact provenance, trust-root provisioning/rotation, user consent bound to an exact candidate, model catalog/download, activation/rollback, and provider-router integration are not complete. The UI intentionally reports this state rather than offering a misleading Install button.

## Developer workflow

The Flutter app and FastAPI backend may continue to be launched separately as before. The screen is a read-only view and does not require a packaged .dmg or a bundled backend executable. No automatic download/install occurs at startup.

## Validation required

From desktop/, run flutter test test/native_inference_service_test.dart test/backend_supervisor_test.dart, then flutter analyze and the full Flutter test suite. Also manually confirm the screen displays the backend's actual status and a retryable connection error when FastAPI is stopped. These checks have not been run by the assistant.


## Explicit runtime catalog check (source implemented; validation pending)

The backend now exposes POST /api/v1/native-inference/runtime-catalog/check. It runs only when explicitly requested, requires release-owned MYAGENT_RUNTIME_ACQUISITION_CONFIG plus an already-existing MYAGENT_APP_STATE_ROOT and durable replay checkpoint, fetches the configured HTTPS manifest, verifies signature/freshness/anti-replay and package policy, then returns exact host-target candidates with a SHA-256 fingerprint bound to manifest sequence/digest and package identity. It never provisions replay state, downloads a package, or installs/activates a runtime. Missing configuration/state fails closed with stable error codes.

The Flutter service now has a matching explicit POST method. The UI action and local Flutter tests remain pending. Backend endpoint regression tests cover missing configuration, missing state root, and invalid state root without making network requests. These tests have not been run by the assistant.


The Local AI setup screen now includes an explicit Check runtime catalog action. It calls the POST endpoint only after a user click, reports verified manifest sequence and compatible-candidate count, and shows a stable backend error when release configuration/state is missing. The screen does not yet present per-candidate consent or an install action.
