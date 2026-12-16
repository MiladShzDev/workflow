## 2026-11-21 — Current UMRMP replay-state integration status (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

This section supersedes the older 2026-10-23 statements below that say the packaged launcher, app-state handoff, or consent workflow do not exist. Current source now has a macOS BackendSupervisor/AppDelegate handoff; AppDelegate passes the app-state root, managed runtime root, signed-bundle `MYAGENT_APP_VERSION`, and only a validated app-bundled `MYAGENT_RUNTIME_ACQUISITION_CONFIG`. The checked-in acquisition resource remains `{}`, so no production trust configuration is supplied.

The UMRMP v2 `RuntimeConsentCandidateProvider` opens the canonical `runtime-security/runtime-manifest-replay.json` checkpoint only after explicit review/decision requests. It reuses one replay coordinator per Backend process, never provisions replay state, and fails closed if the checkpoint or release configuration is unavailable. The authenticated candidate-bound review/consent API and Desktop UI are implemented; no decision triggers download/install/activation. Windows lifecycle support, local macOS/Flutter validation, production trust values and replay-state provisioning remain open. Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

---

## 2026-10-23 — Source-audit correction: macOS supervisor/root handoff exists

**Current status: source implemented for macOS; validation and cross-platform integration pending.** This correction supersedes older statements later in this file that claim no repository-owned backend process launcher or application-support handoff exists.

Current source evidence:
- desktop/lib/services/backend_supervisor.dart performs a bounded health check, calls the native startBackend method when no healthy MyAgent backend is detected, and polls for readiness.
- desktop/lib/main.dart calls BackendSupervisor.ensureStarted() before launching the BridgeServer and Flutter UI.
- desktop/macos/Runner/AppDelegate.swift launches the packaged backend/myagent-backend, resolves the per-user macOS Application Support path, rejects a symlinked final root, applies private permissions, and passes MYAGENT_APP_STATE_ROOT and MYAGENT_MANAGED_RUNTIME_ROOT to the child process.

Remaining gaps: this source slice is macOS-specific; no Windows equivalent was established. Local Flutter tests/analyzer and packaged-app validation are still pending. main() currently continues to start the UI regardless of a non-ready supervisor result. Process early-exit, occupied-port, readiness-timeout and root-permission failure paths need direct local validation. The root handoff does not provision the replay checkpoint; RuntimeManifestReplayStateOwner.open_existing() must still fail closed when that checkpoint is absent. Production trust configuration, consent-bound acquisition, and rollback remain separate release gates. Do not enable startup downloads or silently provision replay state.

---

# Runtime replay-state ownership and Desktop handoff

## Development launcher confirmed; packaged launcher remains open (2026-10-23)

The developer reports the local development command from `backend/` with `.venv` active:

```bash
python3 -m uvicorn main:app --host 127.0.0.1 --port 8765
```

This confirms the development invocation and matches the Desktop health-check URL. It does not identify how the packaged Desktop application launches the backend, nor which component owns environment injection in production. Keep the proposed `MYAGENT_APP_STATE_ROOT` contract unwired until the packaged launcher or deployment configuration is verified. The known development command may be used to validate an explicitly supplied environment contract later, but must not justify a guessed default path. No code changed and no tests were run for this documentation update.

## Status

**Integration blocked; contract proposal only.** This document records the boundary required before durable manifest replay state can be connected to the running application. It does not authorize runtime acquisition or startup provisioning.

## Repository evidence

- `backend/agent/inference/runtime_manifest_trust.py` contains `RuntimeManifestReplayStateOwner`. It requires the caller to supply an existing application state root; `provision()` is explicit and `open_existing()` does not initialize missing state.
- `backend/agent/inference/runtime_bootstrap.py` currently configures the already-installed runtime registry from `MYAGENT_LLAMA_CPP_EXECUTABLE` and `MYAGENT_MANAGED_RUNTIME_ROOT`. It does not compose a replay-state owner.
- `backend/main.py` creates that registry during module initialization. Its comments prohibit network activity and runtime acquisition at startup.
- `desktop/lib/main.dart` starts `BridgeServer` and the Flutter UI. No backend process-launch or environment-injection boundary was found in that file.
- `desktop/pubspec.yaml` does not currently declare a platform application-support-directory provider.

## Expanded repository launch-owner audit (2026-10-23)

The repository tree was rechecked on `main`. The root contains only `.gitignore`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, and `MYAGENT_PROJECT_RULES.md`; no repository-owned launch/deploy/packaging script or directory was found. The only GitHub Actions workflows are `.github/workflows/backend-ci.yml` (compile + Python unit tests) and `.github/workflows/desktop-ci.yml` (Flutter analyze + tests); neither launches or packages the app/backend. `desktop/lib/main.dart` starts the Flutter `BridgeServer` and UI, and `desktop/macos/Runner/AppDelegate.swift` contains no backend process management. `backend/main.py` defines the FastAPI app and runtime registry but does not invoke Uvicorn or supervise a process. The repository therefore does not identify the actual development or packaged-production backend launcher. No platform application-support API or path-transfer contract can safely be wired until that external/omitted launch owner is identified.

**Decision for this slice:** stop before code wiring. Do not infer a Flutter child-process lifecycle, accept a path through a public API, add a guessed fallback, or provision replay state at startup. The next required input is the actual development/production launch command or its owning deployment repository/configuration. Once verified, select the platform support-directory API in that owner and test the real process boundary.

No code, dependencies, environment contracts, or tests were changed/run. Runtime acquisition remains disabled; Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.

---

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
