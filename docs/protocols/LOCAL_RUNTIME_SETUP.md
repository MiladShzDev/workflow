# Runtime catalog download and local installation

**Product behavior:** MYAGENT may download a selected inference runtime from its trusted runtime catalog, then store and install it on the user's own device. No separate MYAGENT hosting server is required for the installation destination. Catalog metadata and runtime artifact delivery still need a reachable, approved source.

## Intended flow

1. MYAGENT reads the runtime catalog and shows compatible runtimes for the detected OS, CPU architecture, ABI, and verified backend capabilities.
2. The user selects a runtime and explicitly approves installation.
3. MYAGENT retrieves the signed manifest and runtime artifact only from configured trusted HTTPS endpoints.
4. The app verifies the manifest signature, freshness/replay state, target compatibility, artifact size, and SHA-256 before extracting or activating the runtime.
5. The verified runtime is stored in MYAGENT's managed local runtime directory on the user's device. Runtime binaries must not be installed on a remote server on behalf of the user.
6. The application validates the installed entrypoint and runs a real generation smoke test with a compatible local GGUF model before reporting inference as operational.

## Hosting vs installation location

These are separate concepts:
- **Installation location:** the user's computer, managed by MYAGENT.
- **Catalog/artifact source:** a reachable trusted HTTPS endpoint that serves the catalog manifest and runtime archive. It may be a release/static file host; it does not need to be the user's computer.
- **Application state:** trust roots, anti-replay state, runtime metadata, and managed runtime files remain local to the user's device according to the app storage policy.

## Fail-closed requirements

- Do not install a runtime when trusted catalog configuration, a valid signature, a current manifest, replay state, target compatibility, archive integrity, or safe extraction checks are missing or invalid.
- Do not accept arbitrary local binaries merely because a filename or user-provided hash looks plausible.
- Do not report generation enabled until the installed runtime has passed the actual adapter/model smoke test.
- Keep runtime installation consent explicit and bound to the selected candidate.
- If the catalog endpoint/trust configuration is not yet provisioned, report the catalog as unavailable; do not silently switch to an untrusted source.

## Current implementation status

The repository contains catalog-check/install endpoints, manifest verification, trust/replay controls, managed local storage, and a local runtime build/release toolchain. The runtime status API currently reports `runtime_acquisition_enabled: false`, and the catalog/install flow fails closed when the trusted acquisition configuration is absent or invalid. Therefore the architecture supports local installation as the intended destination, but end-to-end catalog acquisition is not yet accepted as operational until trusted endpoint/configuration and real target-machine generation evidence are available.
