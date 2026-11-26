# Bundled Native Inference Adapters — Implementation Roadmap

**Target:** Windows + macOS; native local inference execution.
**Architecture:** ADR-120 and `docs/protocols/NATIVE_INFERENCE_ENGINE_CONTRACT.md`.
**Current status:** Architecture accepted; implementation Batch 1 not yet started. No additional adapter is registered or validated.

## Baseline

- Desktop catalog: 30 upstream project identities.
- Existing managed inference adapter: `llama.cpp-cli` only.
- Remaining catalog entries without a registered adapter: 29.
- The catalog includes frameworks, serving/workflow/distributed systems and training tasks as well as inference runtimes. Those identities require an explicit local inference contract; training-only capability is not inference.
- Windows and macOS support must be established separately for each runtime and host target. Unsupported combinations remain unavailable.

## Batches

1. **Adapter contract and registry foundation:** evolve the existing `ManagedRuntimeInferenceAdapterRegistry` contract compatibly; add typed target/capability descriptors, stable failure codes, health/readiness and cancellation contracts; retain llama.cpp behavior.
2. **Cross-platform CPU runtimes:** implement source-verified local CPU paths and host-specific tests.
3. **Speech and media:** add ASR/TTS/image/video paths with task-specific bounded payload contracts.
4. **Accelerator runtimes:** add Metal/CUDA/TensorRT and other acceleration only with real host probes and official distribution evidence.
5. **Frameworks and local serving:** implement concrete locally owned inference execution where appropriate; do not claim training or distributed orchestration as inference support.
6. **Desktop integration and acceptance:** show truthful adapter/compatibility/install/active/ready states and connect the existing model compatibility, consent, install and activation lifecycle.

## Acceptance gates per adapter

- Exact upstream project and runtime identity; verified distribution and licensing.
- Declared Windows/macOS target support (OS, architecture, ABI, backend) backed by official source evidence.
- Model format and inference task compatibility enforced in code, not copied from catalog metadata.
- App-owned executable/library resolution; no arbitrary shell, command, URL or model metadata execution.
- Bounded input/output, deadline, concurrency, resource policy, cancellation and process cleanup.
- Health/readiness and structured error/reason codes.
- Unit/regression tests plus developer-local real runtime smoke on each claimed platform.
- Existing signed package, consent, install, activation, rollback and generation verification boundaries preserved.

## Current gate

Batch 1 is queued. Local tests cannot be run from the GitHub source-editing session; the developer must run the commands provided with each batch on the relevant local OS. GitHub Actions is not acceptance evidence.

**No completion claim:** this roadmap does not mark any of the 29 currently unregistered projects as implemented, installed, active or ready.