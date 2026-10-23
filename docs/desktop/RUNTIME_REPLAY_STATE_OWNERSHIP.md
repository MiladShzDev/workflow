# Runtime replay-state ownership and Desktop handoff

## Status

**Integration blocked; contract proposal only.** This document records the boundary required before durable manifest replay state can be connected to the running application. It does not authorize runtime acquisition or startup provisioning.

## Repository evidence

- `backend/agent/inference/runtime_manifest_trust.py` contains `RuntimeManifestReplayStateOwner`. It requires the caller to supply an existing application state root; `provision()` is explicit and `open_existing()` does not initialize missing state.
- `backend/agent/inference/runtime_bootstrap.py` currently configures the already-installed runtime registry from `MYAGENT_LLAMA_CPP_EXECUTABLE` and `MYAGENT_MANAGED_RUNTIME_ROOT`. It does not compose a replay-state owner.
- `backend/main.py` creates that registry during module initialization. Its comments prohibit network activity and runtime acquisition at startup.
- `desktop/lib/main.dart` starts `BridgeServer` and the Flutter UI. No backend process-launch or environment-injection boundary was found in that file.
- `desktop/pubspec.yaml` does not currently declare a platform application-support-directory provider.

## Required handoff contract

1. The component that actually launches/manages the backend must own the platform-specific choice of the per-user application-support directory. Do not derive the root from the current working directory, a temporary directory, a guessed home-directory path, or an arbitrary caller-controlled request.
2. That launcher must pass the resolved root to the backend through a dedicated, documented process configuration contract (proposed name: `MYAGENT_APP_STATE_ROOT`). The environment variable is only a transport mechanism; its value must be set by the trusted launcher, not accepted from Provider output or an API request.
3. Backend configuration must reject a missing, empty, relative, symlinked, or non-directory root. It must not silently fall back to another location.
4. The replay-state owner must remain explicit: provisioning is allowed only after the release trust configuration has been approved and the application has entered its approved runtime-manifest workflow. Opening an existing checkpoint must fail closed if it is missing, corrupt, symlinked, or not private.
5. Trust-domain identity must be stable and release-controlled. It must not be derived from the downloaded manifest, candidate package, or user-provided text.
6. No startup code may fetch a manifest, download a package, provision replay state implicitly, or activate native inference as a side effect of this handoff.
7. Tests must cover missing/relative roots, root symlinks, missing checkpoint, existing checkpoint preservation, private permissions, and the guarantee that ordinary backend startup does not provision state.

## Blocking question to resolve in code

The current repository evidence does not identify a backend process supervisor/launcher that can safely supply the root. Do not wire `MYAGENT_APP_STATE_ROOT` into backend startup until that owner exists and is verified. Implementing a fallback in `backend/main.py` would guess at application ownership and is intentionally not part of this slice.

## Acceptance criteria for the next implementation slice

- Identify the actual backend launch owner and its lifecycle.
- Resolve the platform support directory in that owner using a platform-supported API.
- Pass the root only to the backend process it launches.
- Add deterministic configuration tests and focused Desktop tests.
- Keep runtime acquisition disconnected from startup until release trust/endpoint approval and candidate-bound explicit consent are implemented.
- Record local test commands/results; do not use CI as a substitute for local validation.

Native Inference and Phase 25.7 remain **OPEN / NOT ACCEPTED**.
