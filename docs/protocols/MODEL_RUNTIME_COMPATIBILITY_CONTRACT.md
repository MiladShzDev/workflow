
## 10. T5 — source-aware exact signed-candidate review (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The authenticated `POST /api/v1/native-inference/runtime-consent/review` now accepts either the backward-compatible legacy `model_id + task` selector or the canonical source selector: `model_id`, `source_kind`, optional immutable `revision`, optional package-relative `artifact_id`, and optional `task`.

For source-aware requests the consent API delegates to the existing T3 `inspect_managed_model_runtime_compatibility` boundary. That boundary re-resolves the exact selector against Unified Model Inventory, obtains only the server-owned managed artifact path, inspects it under the approved model root, reads profiles from the current trust-verified signed Manifest v2 and measures the host target. The review API does not duplicate source resolution and never accepts a path, artifact URL, digest, target or package metadata from Desktop.

The review API creates a consent session only for a candidate whose `installable=true` and `inference_adapter_available=true` facts are returned by the compatibility boundary, and whose exact `(manifest_sequence, manifest_sha256, runtime_id, version, target, candidate_fingerprint)` tuple matches a current `RuntimeConsentReview` from the freshly resolved signed catalog. The session response carries the manifest sequence/digest, candidate fingerprint, immutable package URL/size/SHA-256, license/provenance and required dependency identities. The selected source identity is echoed and Desktop verifies it before presenting the review. The server-owned session also retains the source selector and task; on Approve, Backend repeats the exact compatibility resolution and requires the same signed Manifest sequence/digest, candidate fingerprint/target to remain installable and adapter-backed. Source removal, task conflict, revision drift or loss of compatibility returns `review_required` without consuming consent.

Ollama daemon-owned models remain `unknown` for managed UMRP compatibility and produce no managed install candidate. Legacy Homebrew discovery remains a separate system-managed installation path, not an UMRP candidate. Runtime Extension descriptors can enter UMRP only through the existing `/runtime-consent/extension-review` bridge with exact-byte publisher signature verification and a separately trust-verified Manifest v2 closure; the current upstream connector supplies no descriptor signature envelope and Release descriptor trust is empty, so its discovery results remain non-installable.

The existing one-use, 15-minute consent session, fresh candidate/replay revalidation, durable decision, install-operation manager and `RuntimeManifestV2Installer` remain authoritative. The source-aware review adds model-source revalidation before the durable decision is consumed. Installation publishes the exact required closure inactive; activation and readiness are separate.

**Status:** source and focused regressions are committed to `main`; developer-local Backend/Desktop Ruff, unittest, compileall, Flutter test/analyzer and root diff-check are pending. No T5 validation PASS or real install is claimed.

# Model Inspection & Runtime Compatibility Contract

**Status:** Batch 02 engine-neutral resolver validated; T3 source-aware API/Desktop integration is implemented on `main` and awaits developer-local validation. Compatibility remains separate from trust, installability, installation, activation and readiness.

## 1. Purpose

Inspect a model artifact without loading it, derive explicit task/format/architecture requirements, and compare those requirements with declarative runtime capability profiles on an exact host target.

This layer does not select an installed runtime, choose a package, establish trust, download/install/activate a runtime, load model weights, or prove successful inference.

## 2. Ownership and boundaries

- `ModelRuntimeInspector` composes the existing approved-root `ModelInspector` with a bounded format parser.
- `ModelCapabilityRequirements` is the immutable result of metadata inspection plus an explicitly supplied task.
- `RuntimeCapabilityProfile` is declarative input supplied by the current freshly verified signed Runtime Manifest v2 catalog. It is not evidence that the runtime is installed or healthy.
- `RuntimeCompatibilityResolver` performs deterministic, side-effect-free comparisons only.
- `RuntimeConsentCandidateProvider` is the trusted profile producer: it reads profiles only from the current signature-verified catalog and resolves them against the measured `PlatformTarget`. Adapter availability and lifecycle state are evaluated separately by the API.

## 3. Inspection rules

1. Model paths must pass the existing approved-root and symlink checks before a parser receives the resolved path.
2. GGUF metadata and Safetensors header/config architecture are inspected through bounded parsers; neither parser loads weights or imports a runtime. The managed inventory applies the bounded GGUF parser to both root-level managed `.gguf` files and GGUF artifacts inside verified packages; an uninspectable file remains visible without an invented architecture.
3. GGUF architecture is taken only from `general.architecture`. Missing architecture yields `ARCHITECTURE_UNDECLARED`.
4. Task is an explicit caller-supplied `ModelTask`; it is never guessed from filename, model name, or architecture. A missing task produces `REQUIREMENTS_INCOMPLETE`, not an unsupported-model verdict.
5. Safetensors header/config metadata is inspected by the registered bounded format inspector, but its task must still be explicit. ONNX is recognized as a known inventory format but has no registered graph inspector and remains unsupported.
6. Malformed or truncated GGUF metadata returns `INVALID_METADATA`. Rejected paths preserve the existing inspector reason code.
7. Inspection does not deserialize tensor weights, invoke a runtime, modify artifacts, or access network resources.

## 4. Capability requirements

The current immutable requirement model contains:
- exact `ModelFormat`;
- model architecture identifier;
- explicit `ModelTask`;
- stable capability IDs for the model format and task (for example, `model.format.gguf` and `model.task.text_generation`).

Supported task identifiers are `text_generation`, `image_generation`, `speech_to_text`, `embeddings`, and `vision`. Their presence in the type system does not imply that a model of that task can currently be inspected or executed.

No capability is inferred from a filename, extension alone, accelerator name, or untrusted model-provided free-form description.

## 5. Runtime profile and matching

Each profile declares:
- stable `runtime_id`;
- exact `PlatformTarget` (OS, CPU architecture, backend and ABI);
- supported model formats;
- supported architecture identifiers;
- supported tasks;
- supported capability IDs.

A profile matches only when all of the following are true:
1. Its complete `PlatformTarget` equals the measured/supplied host target. OS, architecture, backend and ABI are all exact dimensions.
2. The model format is supported.
3. The model architecture is supported.
4. The explicit model task is supported.
5. Every model capability requirement is present in the profile.

No wildcard, implicit ABI fallback, CPU/GPU inference, or architecture alias is introduced. Host backend/ABI must come from the existing platform capability boundary and explicit probes; OS/CPU detection alone must not assert accelerator support.

The resolver returns every matching profile and structured rejection reason codes. It does not pick a winner or prioritize versions.

## 6. Result states

- `COMPATIBLE`: one or more declarative profiles satisfy every requirement. This is candidate compatibility only, not installation/readiness proof.
- `UNSUPPORTED_MODEL`: path inspection, format, metadata or architecture is unsupported.
- `REQUIREMENTS_INCOMPLETE`: required inputs such as the explicit model task are missing.
- `NO_COMPATIBLE_RUNTIME`: no supplied profile matches. Rejections distinguish platform/architecture/ABI, format, model architecture, task and missing capability.

An empty profile list returns `NO_RUNTIME_CANDIDATES`. Unknown metadata remains unknown; it is never treated as a wildcard.

## 7. Explicitly out of scope

- Safetensors shard/index/package-layout inspection and ONNX graph inspection beyond the currently registered bounded metadata adapters.
- Model task auto-classification.
- Ranking one compatible runtime as objectively best without signed/measured ranking evidence.
- Dependency closure, package selection/version policy, consent, download/install, activation, health checks, rollback and recovery.
- Actual model loading or generation acceptance.

## 8. Focused validation

From `backend/`:

```bash
.venv/bin/python -m unittest tests.test_model_runtime_compatibility -v
.venv/bin/python -m compileall -q agent/inference/model_runtime_compatibility.py tests/test_model_runtime_compatibility.py
.venv/bin/ruff check agent/inference/model_runtime_compatibility.py tests/test_model_runtime_compatibility.py agent/inference/__init__.py
```

Also run the adjacent regression suites:

```bash
.venv/bin/python -m unittest tests.test_gguf_metadata_parser tests.test_gguf_planning_pipeline tests.test_runtime_packages tests.test_runtime_registry -v
```

Record developer-local output before marking this batch validated.

## 2026-11-22 — Signed catalog profile and Desktop handoff integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Batch 02 resolver now has a trusted profile producer for the managed Runtime v2 path:

- RuntimeContractPackage.model_compatibility is an optional strict manifest field containing non-empty formats, architectures, tasks, and capabilities lists. The contract parser rejects unknown fields, duplicates, unsupported format/task IDs, invalid architecture/capability IDs, and profiles missing the corresponding model.format.* or model.task.* capability.
- Because the profile is inside the signed manifest payload and _package_identity, changing any supported format, architecture, task, or capability changes the candidate fingerprint. Older manifests without the field retain their prior fingerprint canonicalization.
- RuntimeConsentCandidateProvider.inspect_model_compatibility() inspects only a server-resolved path under managed model storage, requires an explicit ModelTask, builds RuntimeCapabilityProfile values only from the current trust-verified manifest, and performs exact host/format/architecture/task/capability matching.
- POST /api/v1/native-inference/models/runtime-compatibility accepts a managed model ID and explicit task, not a client path. The candidate review endpoint can be scoped by the same model ID/task pair and returns only exact compatible signed candidates with complete review metadata.
- The Flutter Runtime Management view selects a managed GGUF model and explicit task. It checks compatibility before enabling candidate review/approval. Download/import handoff selects the model when it can be identified; task selection remains explicit. A candidate without a signed matching profile, complete review provenance, and signed probe policy for every dependency package is not installable from that model view.

The initial inspector remains GGUF-only. Safetensors, ONNX, image/video adapter discovery and inference dispatch are not silently treated as supported by this change. Compatibility is a candidate-selection result, not proof of installed health or generation readiness.

The new signed profile schema and integration tests are SOURCE COMMITTED; local pytest, compileall, Ruff, Dart format/test/analyze and git diff --check remain pending.


## 2026-11-23 — Generic inventory and candidate lifecycle integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The managed model inventory response now carries schema version 2 and normalizes each entry with model identity, `discovery_status`, an `inspection` object and explicit non-ready defaults. Top-level Safetensors artifacts are inspected with the bounded Safetensors header validator and adjacent `config.json` architecture reader. A discovered architecture does not infer task or execution support. ONNX is retained as a known inventory format with `FORMAT_INSPECTOR_NOT_REGISTERED`; it is not selected as a runnable primary artifact. Verified package manifests with mixed or unsupported artifacts remain ambiguous/unsupported.

The signed-catalog compatibility provider now returns every model/host-compatible profile, even when it cannot be installed. Candidate-level `installable` and `installability_reason_codes` report missing signed review metadata, dependency closure, or signed probe policy. Desktop additionally requires the candidate's registered inference adapter before enabling Install. The API reports Installed, Active and Ready separately using exact runtime identity from the activation controller.

The adapter registry now exposes immutable descriptors for explicitly declared supported formats, tasks and capabilities. The only registered managed inference adapter remains `llama.cpp-cli` for GGUF `text_generation`. Safetensors inspection does not imply inference support.

The current acquisition configuration remains empty (`{}`) and upstream llama.cpp release discovery is not a signed install authorization. Therefore no managed runtime installation is claimed. Batch 13's source-level acceptance matrix is added at [UMRMP Batches 09–13 Acceptance Matrix](../roadmap/UMRMP_BATCH_09_13_ACCEPTANCE_MATRIX.md); real managed install/activation/inference acceptance remains pending a real signed immutable artifact and developer-local host evidence.


## 9. T3 — source-aware compatibility-backed recommendation

The authenticated `POST /api/v1/native-inference/models/runtime-compatibility` accepts the canonical source selector: `source_kind`, source `model_id`, immutable/provider `revision` where applicable, package-relative `artifact_id` where applicable, and an optional explicit task. The Backend re-resolves this selector against the unified model inventory; it never accepts a client filesystem path or client-supplied architecture/format metadata. Stale selectors return 404, ambiguous selectors return 409, and task conflicts return 409.

For managed Hugging Face and local-file artifacts, the server-owned path is passed through the approved-root ModelInspector and bounded format inspector. The provider compares the resulting explicit requirements with profiles from the freshly verified signed Runtime Manifest v2 catalog and the measured host target (OS, CPU architecture, backend and ABI). A profile match is only a compatibility candidate. The API additionally checks the registered inference adapter before exposing `installable=true`; signed review metadata, complete dependency closure and signed probe policies remain independent gates.

The public recommendation outcomes are:
- `compatible`: at least one signed profile exactly matches inspected model requirements and measured host target; each candidate still carries its own adapter/installability facts.
\- `incompatible`: inspection requirements are complete, at least one signed Runtime compatibility profile is declared, and none matches the measured host/model requirements.
- `unknown`: compatibility evidence is unavailable, no signed compatibility profiles are declared (`NO_RUNTIME_CANDIDATES`), or the source is outside this managed Runtime compatibility boundary (including Ollama daemon-owned payloads).
- `requirements_incomplete`: the task, artifact path, format inspection or required model metadata is insufficient; no task or architecture is inferred.

Ollama models remain owned by the external daemon and are returned as `unknown` for UMRP managed-runtime recommendations. This does not claim Ollama is unusable; it prevents treating a daemon model as a managed artifact or signed UMRP candidate. Compatibility never implies installation, activation, health or readiness.

Desktop sends the exact source identity, renders the four explicit outcomes, and permits candidate review only when a matching installable signed candidate is returned. Missing task metadata can be checked and returns `requirements_incomplete`; it is never guessed.

**T3 source implementation:** `backend/api/native_inference.py`, `desktop/lib/services/native_inference_service.dart`, `desktop/lib/screens/native_inference_screen.dart`, `desktop/lib/screens/discovery_runtime_section.dart`. Regression tests: `backend/tests/test_native_inference_api.py`, `desktop/test/native_inference_service_test.dart`, `desktop/test/discovery_runtime_section_test.dart`. Developer-local validation is pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-12-11 — Online engine-resolution fallback (advisory)

`POST /api/v1/native-inference/models/engine-resolution/online` accepts only `{"model_id": str}` (extra fields rejected). The Backend finds the entry in its own managed inventory (404 `MODEL_NOT_FOUND`, 409 `MODEL_REFERENCE_AMBIGUOUS`, 422 `MODEL_ID_INVALID`) and never accepts a repository or revision from the caller.

Behavior: the local decision runs first. Only if it is unresolved and the entry has a pinned `hugging_face` source, the Backend reads the fixed Hub metadata API at that immutable revision (and, if still unresolved, the head metadata of up to two declared `base_model` repositories, borrowing only `pipeline_tag`/`architectures`). Online data is sanitized, size-bounded and untrusted: it fills gaps in local evidence, never overrides it, and is passed through the same deterministic resolver. Nothing is downloaded, installed or activated.

Response: `{model_id, required_engine_id, engine_resolution}` where `engine_resolution.online_lookup` is `not_needed`, `skipped` (`NO_ONLINE_SOURCE`), `ok`, `partial` or `failed` (`HUGGING_FACE_ACCESS_DENIED`, `HUGGING_FACE_AUTHENTICATION_REQUIRED`, `HUGGING_FACE_METADATA_UNAVAILABLE`). A failure keeps the local, explained result. Successful lookups are cached for 10 minutes; failures and partial lookups are not. Evidence records `online_source` (`online_pinned_revision` or `online_base_model:<repo>`). Commit: `f260a081a9525d324871f42333d9f94fcacc0533`.
