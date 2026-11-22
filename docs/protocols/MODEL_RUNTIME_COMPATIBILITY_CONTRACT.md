# Model Inspection & Runtime Compatibility Contract

**Status:** Batch 02 source committed and focused developer-local automated validation PASS (20 focused tests, 46 adjacent regression tests, compileall and Ruff). This contract is engine-neutral and does not enable runtime acquisition or execution.

## 1. Purpose

Inspect a model artifact without loading it, derive explicit task/format/architecture requirements, and compare those requirements with declarative runtime capability profiles on an exact host target.

This layer does not select an installed runtime, choose a package, establish trust, download/install/activate a runtime, load model weights, or prove successful inference.

## 2. Ownership and boundaries

- `ModelRuntimeInspector` composes the existing approved-root `ModelInspector` with a bounded format parser.
- `ModelCapabilityRequirements` is the immutable result of metadata inspection plus an explicitly supplied task.
- `RuntimeCapabilityProfile` is declarative input supplied by a future trusted catalog/adapter owner. It is not evidence that the runtime is installed or healthy.
- `RuntimeCompatibilityResolver` performs deterministic, side-effect-free comparisons only.
- The existing `RuntimeRegistry`, `ManagedRuntimeRegistry`, manifest trust loader, consent flow, and inference adapters remain separate and unchanged.

## 3. Inspection rules

1. Model paths must pass the existing approved-root and symlink checks before a parser receives the resolved path.
2. The initial metadata parser is GGUF only. It reads bounded metadata and never reads tensor payloads or imports a runtime.
3. GGUF architecture is taken only from `general.architecture`. Missing architecture yields `ARCHITECTURE_UNDECLARED`.
4. Task is an explicit caller-supplied `ModelTask`; it is never guessed from filename, model name, or architecture. A missing task produces `REQUIREMENTS_INCOMPLETE`, not an unsupported-model verdict.
5. Safetensors and ONNX may be recognized by the existing suffix inspection, but this batch does not parse their metadata. They return `UNSUPPORTED_FORMAT`, not a compatibility claim.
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

- Safetensors config/shard inspection and ONNX graph inspection.
- Model task auto-classification.
- Runtime catalog/profile production and trust provenance.
- Dependency closure, package selection/version policy, consent, download/install, activation, health checks, rollback and recovery.
- API, Desktop, startup, Provider Router or inference dispatch integration.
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
