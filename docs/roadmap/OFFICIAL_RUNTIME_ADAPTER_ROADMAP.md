# Official Runtime Adapter Roadmap

**Status:** Target scope approved; implementation and local validation pending. This roadmap does not authorize any upstream artifact for UMRMP installation.

## 1. Approved targets

The next four Runtime targets, in addition to the existing `llama.cpp-cli` baseline, are:

| Runtime ID | Exact official upstream | Intended task vertical | Distribution path to implement and assess |
|---|---|---|---|
| `ollama` | `ollama/ollama` | Text generation, vision and embeddings only where the actual adapter declares support | Official platform release packages; Homebrew is a system-managed fallback, not UMRMP registration |
| `whisper.cpp` | `ggml-org/whisper.cpp` | Automatic speech recognition | Exact upstream release artifacts or a reproducible app-owned build/package |
| `openvino` | `openvinotoolkit/openvino` | Task support must be supplied by the concrete OpenVINO model/plugin adapter; the runtime alone does not imply a task | Intel's official OpenVINO archive/repository distribution; platform and device support must be independently assessed |
| `mlx-lm` | `ml-explore/mlx-lm` | Text generation | Pinned Python distribution in an isolated managed environment; Apple Silicon/macOS compatibility must be enforced |

The official repository identities are already present in the read-only Runtime Discovery allowlist. This roadmap promotes them as implementation targets only; it does not promote their release assets, packages, checksums, or repository metadata to trusted install inputs.

## 2. Required implementation slices per Runtime

Each target must have its own source-specific adapter and tests for:

1. Exact official publisher/repository or package namespace identity.
2. Bounded HTTPS metadata retrieval, redirect policy, rate-limit handling and response-size limits.
3. Immutable version and artifact identity; no mutable `latest` reference in an install transaction.
4. Explicit OS, architecture, ABI, accelerator and minimum-OS compatibility assessment. Filenames alone are never sufficient.
5. Distribution-specific dependency closure and safe installation semantics. No arbitrary shell script, post-install command, or user-supplied URL.
6. Mapping to an app-owned signed Runtime Manifest v2 package, including SHA-256, provenance, license, target, entrypoint, resource limits and signed probe policy.
7. Fresh candidate review, explicit consent, durable operation, inactive Registry publication, activation, health/capability probes, rollback and recovery.
8. A real inference adapter with explicit model formats and task IDs. No capability is inferred from the Runtime name or upstream README.

## 3. Shared UMRMP lifecycle

The four source adapters must converge on the existing UMRMP path; they must not create a second installer or Registry:

`official source metadata -> exact release resolver -> signed Manifest v2 candidate -> consent -> verified dependency closure -> install -> inactive Registry -> activation -> signed probes -> Ready`

Installed, Active and Ready remain distinct states. A source install or successful process launch is not sufficient evidence of model-specific readiness.

## 4. Target-specific constraints

- **Ollama:** its upstream distribution contains a service/runtime layout and platform-specific native payloads. The adapter must model the complete payload and service lifecycle; installing only a CLI executable is insufficient.
- **whisper.cpp:** inference is speech recognition, not text generation. The managed adapter must define audio input constraints, model compatibility and an ASR-specific probe.
- **OpenVINO:** OpenVINO is a toolkit/runtime, not a universal model runner. A concrete device/plugin and model graph path must be registered before a model can be Ready. CPU/GPU/NPU claims require target-specific evidence.
- **MLX-LM:** the upstream project is a Python package built on MLX for Apple Silicon. The implementation must use an isolated Python environment and pinned, verified dependency closure; it must not mutate the application's Python environment. Non-Apple-Silicon hosts are unsupported unless a separately verified upstream backend is implemented.

## 5. Release trust prerequisites

Production installation remains blocked until release engineering supplies real:
- immutable signed Manifest v2 payloads and detached Ed25519 signatures;
- release-owned trusted public keys and trust-domain policy;
- fixed manifest endpoint and hostname allowlist;
- durable replay checkpoint provisioning;
- immutable package artifacts and complete dependency closures;
- signed health/capability probe policies.

Publisher-declared GitHub/PyPI/Homebrew digests are useful metadata but do not replace MYAGENT's signed manifest and local artifact verification. No placeholder keys, signatures, hashes, URLs or probes may be generated.

## 6. Acceptance gates

For each Runtime, record independently:
- source metadata tests and target-selection tests;
- adapter tests including malformed metadata, redirect, size, digest and dependency failures;
- Ruff, focused unittest and compileall results;
- developer-run host installation using an actual signed candidate;
- Registry, activation, probe, rollback and restart-recovery evidence;
- model-specific real inference test and task-level output validation.

No Runtime is declared complete until all gates relevant to its supported target pass. Tests are run by the developer locally; source commits and GitHub Actions are not substitutes for local validation.
