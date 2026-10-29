# llama.cpp macOS Apple Silicon release runbook

**Status: execution plan only; no production artifact, signing key, endpoint, or trust configuration has been provisioned.**

## Scope and release identity

This runbook covers one target only: macOS on Apple Silicon (darwin / arm64) with the upstream Metal backend. It is not approval for Intel macOS, Windows, or another backend.

The upstream project documents that Metal is enabled by default on macOS and provides CMake build instructions:
- https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md
- https://github.com/ggml-org/llama.cpp/releases

Do not build from a moving branch or use the current “latest” release as an implicit approval. The release owner must choose an immutable upstream commit/tag, review its license and changes, and record the exact commit SHA before building.

## Adapter contract audit — 2026-10-27

**Verdict: CLI invocation shape is compatible with upstream llama-cli documentation, but release-level compatibility is NOT yet proven.**

Repository evidence:
- `backend/agent/inference/gguf_inference.py` implements the existing `GGUFInferenceService`. It resolves an executable from `RuntimeRegistry` and invokes it without a shell using `--model`, `--prompt`, `--n-predict`, `--no-display-prompt`, and `--simple-io`. It expects generated text on stdout and a successful exit code. The generation path also uses --no-conversation and stdin=DEVNULL so a prompt-bearing child cannot fall into interactive terminal input. These flags must be verified against the exact immutable packaged CLI revision during the real inference smoke test.
- `backend/agent/inference/runtime.py` resolves only an executable path from the explicit configuration or the validated active-runtime pointer. The v2 active pointer is hard-bound to runtime ID `llama.cpp-cli` and resolves the declared entrypoint path.
- `backend/api/native_inference.py` only treats runtime ID `llama.cpp-cli` and entrypoint kind `native_executable` as eligible. Its install-time health check executes only `<entrypoint> --version`; it does not prove the inference argument contract or successful model loading.
- The host target detector used by status reporting, v2 catalog compatibility, and install preflight now accepts explicit Metal probe evidence. The macOS profiler checks the `Metal Support` field reported by `system_profiler SPDisplaysDataType`; only a positive report on `darwin/arm64` selects `backend=metal`, `abi=macos-arm64`. Missing, malformed, timed-out, or negative probe results remain `cpu/generic`. Accelerator identity alone does not enable Metal.
- The ABI label `macos-arm64` is MYAGENT's target-contract identifier for the reviewed Metal package, not a claim that all macOS arm64 binaries are interchangeable. This source change and its regression tests still require local execution and a real Metal inference smoke test.

Upstream documentation evidence:
- The official CLI README documents `--model`, `--prompt`, `--n-predict`, `--no-display-prompt`, and `--simple-io`: https://github.com/ggml-org/llama.cpp/blob/master/tools/cli/README.md
- This is documentation-level flag agreement only. The upstream branch is moving, so the exact reviewed immutable source revision must still be checked for these flags, executable layout, and stdout behavior.

**Current target policy:** use `darwin/arm64/metal/macos-arm64` only when the platform-owned Metal probe positively reports support; otherwise use `darwin/arm64/cpu/generic`. The new detector/test sources are not yet locally validated, so no Metal artifact is approved for publication until the focused tests and a real Metal inference smoke test pass. Even a positively detected target remains blocked until the packaged CLI passes the end-to-end adapter smoke test.

## Gate 0 — prove MYAGENT integration compatibility

Before creating a package that could be signed as installable, confirm in the current MYAGENT code that the selected llama.cpp entrypoint and launch contract are supported by a real MYAGENT inference adapter.

- Identify the actual executable and invocation contract (llama-cli versus a managed llama-server process).
- Document process lifecycle, health/readiness check, stop/cancel behavior, model path arguments, stdout/stderr handling, and any local HTTP binding/security policy.
- Add or identify integration tests that prove the adapter can launch the packaged executable and complete a minimal inference using a separately managed GGUF model.
- If no adapter supports this contract, stop here. A structurally valid signed manifest is not enough: the current catalog intentionally excludes packages without a supported adapter.

Do not label a generic upstream binary as MYAGENT-compatible without this evidence.

## Gate 1 — controlled source and build

Use a clean macOS Apple Silicon release machine with reviewed Xcode Command Line Tools, CMake, and Git versions. Record tool versions and the build host's macOS version.

Example build procedure; replace the commit placeholder only after source review:

~~~sh
git clone https://github.com/ggml-org/llama.cpp upstream-llama.cpp
cd upstream-llama.cpp
git checkout --detach <REVIEWED_IMMUTABLE_COMMIT>
test "$(git rev-parse HEAD)" = "<REVIEWED_IMMUTABLE_COMMIT>"
git status --porcelain
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release --parallel 4
~~~

The clean working tree check must be empty. Preserve the source commit, build logs, dependency/tool versions, build flags, and reviewer identity as release evidence. Do not add GGML_NATIVE=ON unless the artifact is deliberately restricted to the exact build CPU; the release target is Apple Silicon arm64 generally, not one specific developer machine.

## Gate 2 — inspect and exercise the output

Before packaging, confirm the exact executable path from the build output; do not assume it based solely on this runbook.

Required checks on the target architecture:
- file and lipo -info confirm the executable architecture is arm64 and not an unintended universal/x86_64-only binary.
- otool -L and code-signature inspection identify linked system/framework and non-system dependencies; bundle only reviewed, redistributable dependencies.
- Run the executable's version/help command and retain output. Record the upstream version and source commit in the release record.
- Confirm Metal support through a real minimal inference/benchmark with a known-good test GGUF model on Apple Silicon; retain logs and evidence that the intended backend was actually selected.
- Run a CPU-only smoke test separately if CPU fallback is intended.
- Review licenses and third-party notices emitted by the build. Preserve required notices in the package.
- Perform malware/security review and archive-path review. Do not permit symlinks in the package archive under the current Manifest v2 contract.

A build that compiles but has not passed target-host smoke tests is not release-ready.

## Gate 3 — deterministic package and measurements

Create a versioned archive containing only the files needed by the approved adapter, the executable, reviewed dynamic libraries/resources, and required license notices. Keep GGUF model files outside this runtime archive; MYAGENT's model lifecycle is separate.

Before manifest signing, record actual measurements rather than estimates:
- archive format (tar.gz or zip), byte size and SHA-256;
- unpacked byte size and archive entry count;
- exact relative entrypoint path and supported entrypoint kind;
- measured minimum RAM, download/unpacked size, and rollback reserve;
- required capabilities, dependencies, and minimum MYAGENT app version;
- upstream source URL, immutable source revision, license identifier, and a durable provenance/release-review URL.

For Apple Silicon, use os=darwin, architecture=arm64, backend=metal, abi=macos-arm64 only when the system profiler explicitly reports Metal support and the new detector tests pass. If the probe is negative or unavailable, use backend=cpu, abi=generic. A Metal target still requires the actual packaged binary to pass a Metal-backed inference smoke test. The package contract forbids archive symlinks. All size/hash fields must be measured from the final archive, after the final archive is produced.

## Gate 4 — construct the Runtime Manifest v2 payload

Create the manifest from the exact schema enforced by backend/agent/inference/runtime_manifest_contract.py. Include:
- schema_version: 2;
- a strictly increasing positive manifest_sequence;
- UTC issued_at and expires_at timestamps with a bounded validity window;
- one reviewed package entry for this target, including all required archive, resource, entrypoint, dependency, capability, source/license/revision, and provenance fields.

Use a versioned, immutable HTTPS artifact URL on a host that the release owner controls and approves. The URL's final path component must match the unique local artifact filename used by the signing tool. Do not use a placeholder URL in a production manifest.

Validate the manifest with the contract/parser and inspect the payload diff. Do not sign it if adapter support, capabilities, dependencies, license, source revision, provenance, target ABI, or resource measurements are unresolved.

## Gate 5 — sign and derive the public trust configuration

Use a dedicated production Ed25519 key generated and retained in an approved secrets manager or protected release environment. Never create a production key in a chat, commit it, store it in the application, or pass it as a command-line argument. The release tool reads the canonical unpadded base64url 32-byte seed only from MYAGENT_RUNTIME_MANIFEST_SIGNING_KEY.

From backend/, use the existing tool after release values are approved:

~~~sh
python -m scripts.runtime_release sign-manifest \
  --manifest <release-staging>/manifest-v2.json \
  --artifact-dir <release-staging>/artifacts \
  --allowed-host <approved-artifact-host> \
  --key-id <approved-key-id> \
  --output <release-staging>/manifest-envelope.json

python -m scripts.runtime_release render-config \
  --manifest-endpoint https://<approved-manifest-host>/<immutable-path>/manifest-envelope.json \
  --allowed-host <approved-manifest-host> \
  --allowed-host <approved-artifact-host> \
  --trust-domain <approved-stable-trust-domain> \
  --key-id <approved-key-id> \
  --output <release-staging>/runtime-acquisition-config.json
~~~

The tool verifies the local archive's measured size and SHA-256 before signing the exact manifest payload bytes. Review the generated envelope and public config independently; confirm the private seed is absent from both. Use the project's verifier to prove that the envelope validates under the public key in the rendered config. The endpoint must be HTTPS, allowlisted, immutable/versioned, and served without redirects.

## Gate 6 — publish and provision the app trust boundary

Publish the archive and signed envelope to the approved HTTPS host. Verify status code, JSON content type, byte limits, no redirects, exact hashes, cache behavior, expiry and sequence policy from a clean macOS test environment.

Locate the actual app-bundled runtime-acquisition-config.json source/resource path in the repository and confirm the macOS packaging/launcher passes that bounded release-owned resource to the backend. Replace the intentionally empty config only in the reviewed app release source. Never source production trust policy from arbitrary inherited environment variables or user-writable state.

Provision the initial anti-replay checkpoint through the reviewed release lifecycle for the exact stable trust domain and initial sequence policy. Do not let catalog checks silently initialize, reset, or overwrite replay state. Document key rotation/revocation, trust-domain migration, checkpoint backup/recovery, and rollback policy before production approval.

## Gate 7 — release validation and acceptance

Run locally on a clean Apple Silicon macOS machine; record the exact commands and actual results in docs/history/VALIDATION_LOG.md. At minimum include:
- focused release-tool and Runtime Manifest v2 contract/signature tests;
- fetcher, catalog, install coordinator, archive-safety, and app-resource handoff tests;
- compile/lint checks and git diff --check;
- packaged app inspection proving the expected non-empty public trust config is included;
- negative tests for missing/invalid config, unknown/revoked key, payload/artifact tampering, expiry/future issue time, replay/downgrade, wrong target/capability, hash/size mismatch, unsafe archive, cancellation, health-check failure and rollback;
- positive clean-machine test: catalog candidate appears only after signature/trust/replay/compatibility gates pass, user consents to that exact candidate, runtime installs and passes health check, a separately acquired test GGUF loads, and a minimal real inference completes through the MYAGENT adapter.

Do not mark the phase accepted based on unit tests alone. Record the actual packaged macOS version, machine architecture, manifest sequence/digest, artifact digest, app commit, and test evidence without recording secrets.

## Current blockers / release inputs required

No production signing key, approved HTTPS host/endpoint, reviewed immutable llama.cpp commit, final archive, measured manifest fields, or approved MYAGENT adapter evidence has been supplied in the repository context. Therefore this runbook does not create/sign/publish a production release and does not change the empty bundled trust configuration. Runtime acquisition must remain fail-closed and Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.
