# UMRMP Runtime Inventory & Product Integration Audit

**Audit baseline:** `main` at `981e097922b98c9fea3ac85910c7a434204ced1f`  
**UI handoff source commit:** `784647b2324ccc4cb100edc8685a6cb41d51385f`  
**Status:** Inventory and gap analysis recorded; end-to-end model/runtime integration remains OPEN.

This document records the runtime and engine paths that exist in source. A source catalog entry, bundled-engine manifest row, model inventory entry, or adapter identifier is not evidence that a runtime package is installed, trusted, healthy, or usable for every model.

## 1. Runtime / engine inventory

| Runtime or engine path | Stable identity / source | Current ownership and evidence | UMRMP lifecycle status |
|---|---|---|---|
| Managed llama.cpp CLI | `llama.cpp-cli` | The official runtime source catalog contains only this managed candidate. The signed v2 consent provider resolves host-targeted candidates; the v2 downloader/installer and activation controller exist. | The only current primary managed-runtime vertical. Acquisition still depends on externally provisioned signed release configuration and existing replay state. |
| Bundled llama.cpp | Bundled engine ID `llama.cpp`; managed adapter ID `llama.cpp-cli` | The app-bundle verifier and GGUF inference path use the bundled executable. This is a distinct trust/activation boundary from the managed active-runtime pointer. | Not automatically interchangeable with managed Runtime activation. Existing GGUF inference remains on the bundled-engine path. |
| Ollama | Local loopback Ollama daemon | MyAgent discovers models, pulls models through the already-running daemon, and sends inference requests to it. The daemon itself is not installed or updated by UMRMP. | External runtime/service integration only; no UMRMP download, registry, activation, health-probe or rollback lifecycle. |
| MLX-Gen | Adapter ID `mlxgen_mlx`; pinned `0.38.0` | Dedicated Apple-Silicon image-generation adapter resolves `<runtime_root>/mlx-gen/bin/mlxgen`, checks version/model capability and executes the public CLI. Image Provider registration is separately typed. | Not registered in the UMRMP trusted runtime catalog or Managed Runtime Registry; install/provisioning and activation remain a separate image-runtime path. |
| whisper.cpp | Bundled engine manifest ID `whisper.cpp` | Present in the bundled-engine manifest and macOS engine build candidate documentation. The current manifest records `not_packaged`, with signature/digest/smoke evidence false. | Not a packaged/verified runtime and not connected to UMRMP acquisition/activation. |
| ONNX Runtime | Bundled engine manifest ID `ONNX Runtime` | Manifest row exists, but records `not_packaged`; current build-candidate script does not build it. | Not packaged/verified and not connected to UMRMP. |
| MLC LLM | Bundled engine manifest ID `MLC LLM` | Manifest row exists, but records `not_packaged`; current build-candidate script does not build it. | Not packaged/verified and not connected to UMRMP. |
| Video generation | No accepted runtime identity found in current integration paths | Video task labels/catalog metadata exist, but the chat capability contract identifies video adapters as unsupported/not implemented. | No current runtime to install or activate. |

### Important identity distinction

`llama.cpp` bundled in the signed application, `llama.cpp-cli` in the managed Runtime Registry, the external Ollama daemon, and `mlxgen_mlx` are separate runtime ownership/inference paths. They must not be merged by renaming IDs or by pointing one lifecycle at another's executable. UMRMP should manage each compatible runtime through adapter-owned lifecycle hooks while preserving its trust boundary.

## 2. Model inspection and compatibility boundary

Current source facts:

- `ModelRuntimeInspector` uses the approved-root `ModelInspector` and bounded built-in GGUF metadata parser; it also accepts trusted application-owned format inspectors through explicit dependency injection.
- GGUF architecture is read from `general.architecture`; the task is an explicit caller input and is not inferred from filename/model name.
- No concrete Safetensors/ONNX/Diffusers or other non-GGUF inspector is registered by default. Without a registered adapter, those formats remain unsupported rather than receiving a compatibility claim.
- `RuntimeCompatibilityResolver` performs exact host target (OS/CPU/backend/ABI), format, architecture, task and capability comparisons against injected `RuntimeCapabilityProfile` values.
- Runtime profiles are declarative input from a trusted owner; the resolver itself does not source profiles from the signed Runtime Catalog, inspect installation state, select versions, or prove executable health.
- The model compatibility API is wired to model-scoped signed candidate resolution, but its inventory selection remains GGUF-oriented and automatic download-completion discovery/Downloaded Models readiness/Provider inference routing remain incomplete.

Consequently, the current product cannot truthfully claim automatic model-specific Runtime selection after arbitrary model download. GGUF has a bounded inspection primitive, but the complete model → profile → signed candidate chain is missing. MLX image packages use their own capability probe; this is not yet a general UMRMP model-inspection adapter.

## 3. Lifecycle gap matrix

| Lifecycle stage | Current source state | Remaining integration work |
|---|---|---|
| Runtime inventory | Several independent inventories exist: managed registry, bundled-engine manifest, Ollama daemon discovery, MLX image runtime/provider inventory. | Define one read-only aggregated view that preserves each ownership/trust domain and does not mark discovery as installed/ready. |
| Model detection | Built-in GGUF inspector plus an application-owned pluggable inspector boundary; no non-GGUF adapter is registered by default. MLX-Gen retains its separate capability probe. | Add concrete bounded format/package inspectors and connect trusted adapter registration to application composition. Require explicit task or trusted task metadata. |
| Compatibility resolution | Exact resolver exists but consumes injected profiles and is not wired to downloaded-model lifecycle. | Provide adapter-owned profiles from trusted catalog metadata and live host capability evidence; return structured compatible/unsupported states. |
| Trusted catalog | Signed v2 catalog/provider exists; official source discovery catalog contains only `llama.cpp-cli`. | Add signed package definitions for every runtime that is actually distributable and supported. Official release discovery alone must remain non-installable. |
| Consent | Authenticated review/decision API and candidate-bound Desktop consent UI exist. Approval revalidates candidate and enters the provider install path. | Bind the user-facing review to the model compatibility decision as well as exact signed runtime candidate; keep update approval separate. |
| Download/install | V2 downloader/installer implements bounded resumable download, digest checks, dependency closure and inactive registry publication. | Complete release-owned trust configuration, replay provisioning, real artifacts, dependency packages and per-runtime installer/entrypoint contracts. |
| Registry | Managed Runtime Registry supports immutable installed records and dependency closures. Other runtime families are outside it. | Add adapter-owned registration mappings without coercing bundled/Ollama/image runtimes into false managed records. |
| Activation/health/rollback | Managed activation controller, pointer, probes and rollback exist; current composition/debug primary is `llama.cpp-cli`. | Add reviewed probe policies and exact lifecycle adapters for every managed runtime. Preserve bundled-engine precedence and separate Ollama daemon semantics. |
| Inference wiring | GGUF bundled engine, Ollama and MLX-Gen use separate inference paths. | Resolve model assignment to the exact active adapter/runtime identity; never infer that one runtime can execute another model family. |
| UI flow | Local AI Setup now has a dedicated Runtime Management destination and post-download handoff guidance. | Replace guidance-only handoff with a model-specific compatibility result, install CTA for an exact trusted candidate, operation progress/cancel/retry, and return-to-model-ready state. |
| Operation lifecycle/recovery | Install operation status exists, but the current contract describes in-process operation state rather than durable cross-restart journal recovery. | Complete Batch 07 persistent journal, cancellation, duplicate prevention, restart recovery and owned staging cleanup. |
| End-to-end acceptance | Real standalone MLX-Gen generation and bundled GGUF inference have separate evidence; they do not prove UMRMP lifecycle integration. | Batch 08 text/image/video (only where supported), shared-runtime, update, recovery and real inference acceptance. |

## 4. Current release gates (must not be bypassed)

- The checked-in macOS `runtime-acquisition-config.json` is intentionally `{}`. It does not provide production trust roots, an approved manifest endpoint or an allowlisted artifact host.
- The consent provider requires the signed application version, a valid release-owned trust configuration and an already-existing canonical replay checkpoint. It must not provision replay state during ordinary startup or review.
- Candidate discovery and installation must fail closed when these inputs are unavailable.
- A source-discovery result or upstream release asset digest is not a signed MyAgent runtime package.
- Batch 06 remains OPEN pending real signed artifacts, probes, activation, exact rollback and fresh-process recovery.
- Batch 07 persistent operation recovery and Batch 08 model/inference integration remain OPEN.
- ADR-104 macOS hard per-process memory isolation remains a Production security/release blocker; ADR-105 Windows-native Job Object acceptance remains separate.

## 5. Desktop change in this commit series

Local AI Setup exposes **Runtime Management** as a first-class navigation destination. After a verified standalone GGUF artifact download, completed GGUF/MLX image package download, or local model import, Desktop opens that destination with family-specific guidance. The screen reuses the existing UMRMP consent, installed-runtime, activation and rollback controls.

This improves discoverability and handoff only. It does not claim that model-specific compatibility has been resolved, and it does not enable an unsafe or unsigned install. Candidate review is not proof that a candidate can execute the just-downloaded model.

## 6. Recommended implementation order

1. Complete release-owned trust/replay/artifact provisioning and real Batch 05/06 acceptance for the existing managed `llama.cpp-cli` vertical.
2. Add the model-inspection API and trusted adapter-profile provider; first close the existing GGUF → llama.cpp path without changing bundled-engine inference.
3. Add typed UMRMP lifecycle adapters for the existing Ollama and MLX-Gen paths while preserving their distinct external/bundled trust boundaries.
4. Expand signed catalog, dependency closure and health/capability policies for whisper.cpp, ONNX Runtime and MLC LLM only after their actual distributable artifacts and smoke tests exist.
5. Complete Batch 07 durable operations and Batch 08 Provider/inference/UI end-to-end acceptance.
6. Add Safetensors/ONNX/Diffusers inspectors and video runtime integration only when their format/task/runtime contracts and real artifacts are available.

No runtime is considered managed-ready solely because it appears in this inventory.

## 7. 2026-11-22 implementation correction — Batch 07/08 source integration

The integration gaps in sections 2–3 have now been addressed at source level for the **managed GGUF → signed Runtime candidate → consent/install operation** vertical:

- Model compatibility is exposed through POST /api/v1/native-inference/models/runtime-compatibility; it resolves only a model ID from the managed inventory and requires an explicit task. No client-supplied filesystem path is accepted.
- Runtime Manifest v2 has an optional signed model_compatibility declaration. The provider derives profiles only from the freshly verified catalog, and the profile is included in the candidate fingerprint. The manifest draft generator accepts explicit format/architecture/task declarations.
- Model-scoped candidate review filters by the exact runtime ID/version/target/fingerprint. Flutter requires an installable candidate from this filtered review before enabling Approve.
- Approval now starts a durable SQLite-backed RuntimeInstallOperationManager operation and returns 202. The operation reports installer progress and cancellation; Flutter polls, restores the latest operation and displays the status.
- A successful installed result is an inactive registry publication. Activation and generation readiness are still separate.

**Remaining facts, not implied by the source change:**

- The checked-in macOS acquisition configuration is still {} and there is no release-supplied signed manifest/profile/artifact in this source baseline. The consent provider additionally requires complete review metadata and a signed probe policy for every dependency package before it marks a candidate installable. Candidate discovery and acquisition therefore remain fail-closed in the current checkout; no actual download/install has been demonstrated.
- Current metadata inspection remains GGUF-only and the UI requires an explicit model task. Safetensors/ONNX, Ollama/MLX lifecycle unification, video runtime, and inference dispatch to an exact active managed runtime remain open.
- Backend restart recovery marks non-terminal operations interrupted; it does not resume them.
- Local Backend/Flutter validation and packaged model-to-generation acceptance are pending. This source correction is not Batch 07/08 acceptance.

## 8. 2026-11-23 source implementation — startup cleanup and managed GGUF dispatch (VALIDATION PENDING)

The following implementation slices are now committed on `main`; no local validation is claimed yet:

- The v2 installer exposes `recover_abandoned_installations()`. It uses the installer-lock → registry-transaction-lock order, reconciles abandoned publication markers against the managed registry, and removes only staging directories with the installer's exact ownership sidecars. Missing runtime storage is a no-op; storage is never provisioned by recovery.
- Backend lifespan invokes this recovery before serving requests. A symlinked Runtime Root is reported as a recovery failure. This cleanup does not require trust configuration and does not fetch a manifest.
- `RuntimeActivationController.active_runtime()` resolves the active root through the freshly trust-resolved installed dependency closure and returns its contained entrypoint under the activation/registry locks.
- `POST /api/v1/native-inference/gguf/generate-managed` adds a model-ID-only managed GGUF generation path. It requires successful startup activation recovery, a current active managed runtime, and an exact signed compatibility match on runtime ID/version/target/candidate fingerprint. It does not change the existing bundled llama.cpp route or silently fall back between the two trust domains.

**Regression source added:** installer ownership-marker recovery/no-op tests, active-runtime resolution test, managed inference compatibility/recovery tests, and lifespan isolation for startup cleanup. These tests have not yet been executed.

**Remaining Batch 08 scope:** MLX-Gen image generation still has its own dedicated activation/provider lifecycle and is not installed/updated through the signed UMRMP catalog. No distributable Video Runtime identity or artifact exists in the current source baseline; video lifecycle integration cannot be truthfully completed by inventing one. Safetensors/ONNX inspectors and additional managed runtime package definitions also remain open. No image/video end-to-end acceptance is claimed. The new managed generation route is source integration only and does not resolve ADR-104 Darwin process-memory isolation or ADR-105 Windows-native Job Object acceptance; it must not be treated as production security readiness.

## 9. 2026-11-23 — Open-world model discovery correction (SOURCE IMPLEMENTATION PARTIAL; VALIDATION PENDING)

The product requirement is not to preselect a fixed set of model specialties or inference engines. Users may download models across specialties; UMRMP must discover the requirements of each downloaded model and resolve those requirements against trusted Runtime declarations.

Source changes now:
- Use validated open identifiers for model task and format values; the former built-in task/format sets are no longer the signed model-compatibility allowlist.
- Provide a trusted, injected ModelFormatInspector extension point. The Runtime consent provider can register application-owned adapters; this is not an HTTP-controlled or model-metadata-controlled registration path.
- Remove the fixed task allowlist from the model compatibility API and Desktop service.
- Permit signed Runtime Manifest v2 compatibility declarations to advertise new format/task identifiers, while retaining identifier grammar, bounds and required-capability consistency checks.
- Add regression source for an injected non-GGUF format adapter and a new task/capability declaration.

Important boundaries:
- Extension identifiers and suffix recognition do not implement a parser. No Safetensors, ONNX, Diffusers, video or other concrete format adapter is registered by this source slice.
- The managed model inventory and compatibility endpoint still contain GGUF-oriented assumptions. The download-completion-to-readiness lifecycle and model-specific Runtime Management UI handoff are not yet end-to-end.
- No Runtime can be recommended as installable unless a matching package appears in the freshly verified signed catalog and satisfies existing provenance, dependency and signed probe-policy gates.
- Unknown or incomplete requirements remain unsupported/incomplete; no engine is inferred from model name, filename or specialty.
- Bundled, managed and external-daemon Runtime trust/lifecycle paths remain distinct.

**Status:** Architecture decision recorded in ADR-107 and normative protocol amendment. Source implementation is partial and validation is pending. Batch 08 remains OPEN; do not claim arbitrary-model support or model-to-inference acceptance.

## 10. 2026-11-23 — Generic model package and adapter-aware readiness implementation (SOURCE COMMITTED; VALIDATION PENDING)

Source changes now connect the Hugging Face download and Runtime discovery path:

- Discovery search uses an unfiltered model query; task labels are rendered from source-declared pipeline tags rather than a hard-coded specialty list or name/tag heuristics.
- Non-GGUF model repositories are downloaded as revision-pinned generic packages. All files must have a known size and a source digest; the server independently reviews each file and obtains pipeline tag/architecture metadata from the pinned revision.
- The durable task journal and atomic package completion marker persist bounded model metadata. The managed model inventory exposes generic package identities as `repo_id@revision`.
- GGUF uses its existing bounded parser. A new Safetensors inspector validates the bounded header and obtains architecture from adjacent `config.json`; no model code is imported or executed during discovery.
- Runtime consent review no longer has a fixed task allowlist. The application capability set is derived from trusted registered runtime inference adapters.
- Runtime compatibility now includes adapter availability and `model_ready`/readiness state. Candidate review excludes candidates without a registered inference adapter.
- Desktop routes completed generic downloads to Runtime Management, automatically checks compatibility when source task metadata exists, rechecks readiness after activation/rollback, and exposes an explicit inference action only after the exact active runtime and adapter are ready.
- A generic managed inference endpoint dispatches through the adapter registered for the exact active Runtime. The current concrete adapter is GGUF text generation through `llama.cpp-cli`.

**Remaining limitations / blockers:**
- Only GGUF and Safetensors inspectors are registered; Safetensors has no concrete inference adapter in the current application composition.
- Only the GGUF text-generation runtime adapter is registered. Additional model formats, tasks and engines require their own bounded inspector and trusted inference adapter; the central resolver does not guess.
- ONNX, PyTorch pickle/bin, Diffusers, video and other format-specific execution remain unsupported until corresponding signed Runtime packages and adapters exist.
- Signed release trust/replay inputs and distributable runtime packages remain external release-owned inputs. ADR-104 Darwin memory isolation and ADR-105 Windows Job Object acceptance remain blockers.
- The local validation suite has not been run for these latest source changes. Prior developer-reported focused validation applies only to the earlier commit range and does not validate this implementation batch.

**Status:** Source flow is connected for the currently registered adapter set; arbitrary-model support and production acceptance are not claimed. Batch 08 remains OPEN pending local validation and additional signed Runtime/adapter coverage.

## 2026-11-23 — Generic artifact selection and task provenance hardening (SOURCE COMMITTED; VALIDATION PENDING)

The managed model-package inventory and model-scoped APIs now enforce these additional boundaries:

- A generic package no longer chooses its largest file as the model artifact. Inventory selects only a verified-size .gguf or .safetensors candidate, and only when the package contains one unambiguous weight format. Within a single format, selection is deterministic by relative path. Configs, tokenizers, README files and other package contents cannot win merely because they are larger.
- A completed package with no supported/unambiguous primary weight artifact remains visible in inventory with discovery_status=unsupported_or_ambiguous_artifact, but has no runnable path. Compatibility returns a structured incomplete readiness state; review and inference reject unresolved artifacts.
- The pinned source pipeline_tag is authoritative when present. Desktop preserves the original hyphenated identifier (for example, text-to-image) rather than rewriting it to underscores. Compatibility, candidate review and managed inference reject a client task that conflicts with the pinned task metadata.
- Regression source covers a config larger than the Safetensors weight, unsupported metadata-only packages, incomplete compatibility, hyphenated task preservation and conflicting task overrides.

Current execution baseline remains unchanged: GGUF and Safetensors inspection are registered; only llama.cpp-cli GGUF text_generation has a managed inference adapter. Safetensors discovery is not inference support. Other model formats/tasks still require real inspectors, signed Runtime declarations and concrete inference adapters.

Validation: Tests were added/updated but have not been executed for these commits. No PASS is claimed. Production signed trust/replay/probe inputs and real managed Runtime artifacts remain external release gates. Batch 08 remains OPEN.


## 11. 2026-11-23 — Latest generic download-to-inference validation

**Validated source baseline:** `main` at `425ade9e4e5aedf37f23aaf51e3cdc5172294862`.

Developer-reported local focused validation:
- Backend: **227/227 unittest tests PASS** across the nine targeted modules; targeted compileall over 23 files completed without errors; Ruff on 15 files returned `All checks passed!`.
- Desktop: model presentation tests **15/15 PASS**; native inference service tests **95/95 PASS**; Dart formatter check reported **4 files, 0 changed** after applying formatting; Flutter analyze reported **69 info diagnostics, 0 warnings, 0 errors**.

This closes the focused local regression-validation gate for the current ADR-107 source slice. It does not close operational or release acceptance. In particular, the only registered managed inference adapter remains `llama.cpp-cli` for GGUF `text_generation`; Safetensors inspection is not Safetensors inference. Signed production trust/replay inputs, real signed Runtime artifacts/probes, actual installation/activation/rollback/recovery, Darwin memory isolation, Windows-native acceptance and packaged real-model inference remain open. Batch 08 remains OPEN.

## 11. 2026-11-23 — Universal Runtime Discovery source implementation (LOCAL VALIDATION PENDING)

A separate read-only Runtime Discovery API and Desktop search flow are now source-committed. The search field queries upstream sources rather than filtering only the signed compatibility candidates. The Backend revalidates the model ID against managed inventory and returns bounded model metadata; task unknown no longer blocks source discovery.

Current providers:
- GitHub public repository search plus an exact app-owned upstream repository identity list.
- Homebrew Formula API for the currently allowlisted llama.cpp, Ollama, whisper.cpp and OpenVINO formulae.

Hugging Face Hub and Ollama Library remain model catalogs, not general Runtime binary registries. Runtime discovery results are always non-installable and do not enter UMRMP consent/install flows. Unknown GitHub publishers remain visible as unverified. The current Homebrew formula list is bounded and GitHub search is rate-limited. Generic installation adapters, custom sources, release asset verification and universal Runtime installation remain follow-up work.

**Validation:** Backend and Desktop local test/analyzer commands are pending. No runtime install, activation, readiness or inference is claimed.
See docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md and ADR-109.

## 2026-11-24 — T6 managed Runtime → adapter → inference Desktop handoff (SOURCE WIRED; LOCAL VALIDATION PENDING)

Repository audit confirmed the Backend already contains the authoritative managed generation route `POST /api/v1/native-inference/models/generate-managed`, the app-composed `llama.cpp-cli` GGUF/text-generation adapter, and the activation controller's exact active-candidate/probe lifecycle. The Desktop service method existed but was not invoked by `NativeInferenceScreen`.

This source batch adds a prompt/result panel that is rendered only when the current model compatibility response reports `model_ready=true`, the model is GGUF `text_generation`, and the active managed Runtime identity is present. The UI calls the existing managed-generation service with the canonical model identity and task. Backend remains authoritative and revalidates startup recovery, the exact active signed candidate, model compatibility and registered adapter before dispatch. No fallback to the bundled engine or external Ollama daemon is introduced. Prompt/output state is reset on model compatibility re-check.

Files:
- `desktop/lib/screens/managed_runtime_inference_section.dart` (new)
- `desktop/test/managed_runtime_inference_section_test.dart` (new)
- `desktop/lib/screens/native_inference_screen.dart`

Source commits: panel `81f6e1226b13d0cd96a794e8f641381431250399`; widget tests `f58a353bb8888b1217cb00b19c5d7ccaa5edd832`; screen wiring `fc37edad56e3c62d3848f8a325c87988b1c61937`; stale-output reset `e6b419873da008457551258841871cb261d9724a`; prompt-button refresh `3934c899814d7e449f8de08a637816b101294d8b`.

**Validation:** developer-local Backend/Flutter validation is pending. This source change does not provide signed trust/replay inputs, a genuine managed Runtime candidate, a real installed/active Runtime or model-backed inference evidence. T6 remains OPEN until focused local suites and an opt-in real signed-candidate/model smoke test pass. Only the existing `llama.cpp-cli` + GGUF + `text_generation` vertical is in scope; Safetensors inspection, Ollama daemon execution, image/audio/video tasks and additional Runtime adapters are not promoted by this batch.

## 2026-11-24 — T6 Backend validation correction (REVALIDATION PENDING)

Developer-local focused Backend validation reported 130 passed, 2 failed and 42 passing subtests. Follow-up source commits defer the Wasmtime sandbox import until Extension host creation, stabilize the request-state sequence in the Ollama image-dispatch cancellation test, and sort the Runtime Activation startup test imports. The pinned wasmtime==51.0.0 dependency remains in backend/requirements.txt; environments that compose the Runtime Extension host must install backend requirements. These changes have not yet been revalidated locally. T6 remains OPEN; no operational inference acceptance is implied.

## 2026-11-24 — T6 focused Backend validation PASS

Developer-local focused Backend validation now passes: 132 tests, 42 subtests, Ruff, compileall and git diff --check. The Backend regression findings recorded above are closed for this focused suite. Desktop validation remains pending. T6 operational acceptance remains OPEN until the genuine signed candidate install/activation/probe/restart-recovery and real model inference evidence is recorded.


## 2026-11-24 — T6 focused validation status update

The T6 Desktop handoff from the Native Inference screen to the existing managed-inference API is now locally validated in the developer environment: **118/118 focused Flutter tests passed**, targeted analysis completed with 79 info-level findings and no warning/error diagnostics, and repository-root `git diff --check` completed without diagnostics. Dart formatting was not run and is not an acceptance gate. Together with the already-recorded Backend result (132 tests + 42 subtests, Ruff and compileall clean), the focused Backend/Desktop validation slices are PASS.

This changes validation status only; it does not change the integration audit's operational evidence boundary. The actual managed Runtime path is not accepted until a genuine signed Development Candidate and replay checkpoint are provisioned, UMRP installation and activation plus signed probes succeed, Backend restart recovery is demonstrated, and a real model artifact produces output through the active managed adapter. Mocked tests do not substitute for that evidence.
