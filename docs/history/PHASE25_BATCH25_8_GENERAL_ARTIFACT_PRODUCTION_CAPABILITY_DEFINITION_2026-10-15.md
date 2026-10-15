

## 10.6 Verified registration checks the real Workspace artifact — implementation pending validation

The canonical `SoftwareFactoryArtifactBoundary` now validates registered text formats using the actual Workspace file before invoking the existing `ArtifactManager`. It compares content validation, byte size, SHA-256, and registered artifact metadata. A malformed registered JSON artifact must end with a failed ARTIFACT stage and leave the registry unchanged. Binary artifact registration remains fail-closed because the current canonical filesystem read-back is text-only. Regression tests were added but have not been executed. Batch 25.8 is not accepted.


## 10.5 Shared filesystem boundary and path inference correction — validation pending

Production filesystem Actions, artifact read-back, and side-effect reconciliation now reuse one `FileSystemManager` instance. Extension inference normalizes Windows separators and has a focused regression assertion. Local tests/static checks have not been run; the environment could not clone the repository because `github.com` was not resolvable. Batch 25.8 remains unaccepted; real Workspace and Desktop E2E evidence are still required.


## 10.4 Production application wiring — implemented, validation pending

The actual production application's existing `_ProductionTaskExecutor` now uses the shared `ArtifactCapabilityRegistry` and its existing `TaskOutputContractBinding`. Explicit format IDs take precedence; known destination extensions are inferred from the registry. Registered text formats are validated before Action binding. After canonical Action success, the same `FileSystemManager` instance is used for secure read-back and checks exact text equality, byte size, SHA-256, and format validity. A regression test rejects malformed JSON before workspace mutation. No parallel mutation or artifact-management authority is introduced. Local tests/static checks have not run; real Workspace/Desktop E2E remains pending. Binary production remains unsupported. Batch 25.8 is not accepted.
# Phase 25 — Batch 25.8: General Artifact Production Capability — Definition

**Status:** IMPLEMENTATION STARTED — local validation and end-to-end integration pending  
**Date:** 2026-10-15  
**Parent:** Phase 25 — Generic Autonomous Project Orchestration  
**Precondition:** Batch 25.7 / Phase 25 acceptance remains OPEN / NOT ACCEPTED. This batch does not waive or imply that acceptance.

## 1. Problem statement

Phase 25 is intended to admit and execute generic Projects without hard-coded framework/vendor/domain recognizers. Its existing orchestration can plan Tasks and route provider capacity, but artifact generation is not yet a demonstrated general capability. Recent provider-backed execution evidence includes failures where a Markdown request did not produce a Markdown document and no canonical `create_file` Action was emitted. A successful provider response, semantic admission, or non-empty text is not proof of an artifact.

The gap is architectural: artifact content generation, format-specific construction, dependency/tool availability, and artifact verification need an extensible contract instead of scattered extension-specific extraction logic.

## 2. Goal

Introduce a general, extensible artifact-production capability that lets a Project Task request artifacts by declared format and requirements, selects a compatible producer/adapter/toolchain, creates files only through the existing canonical Action boundary, and verifies artifacts using format-aware evidence.

The design must support adding new formats and domain-specific producers without rewriting Agent Core or adding a second execution authority.

“Any format” is an extensibility goal, not a claim that every conceivable format is natively supported on day one. A format is supported only when its producer and validation path are registered, dependencies and permissions are available, and the relevant acceptance tests pass. Unsupported or unavailable formats must produce an explicit bounded failure, not a fake success or a mislabeled file.

## 3. Repository evidence and architectural constraints

- Product Vision sets generic coding/research/analysis execution, separation of reasoning from execution, auditable deterministic Workspace Actions, resilience, and extension without core redesign as goals.
- Phase 25 places Generic Intent Resolution and provider-backed planning above the existing ProjectExecutionLoop.
- `docs/backend/GENERIC_PROJECT_ORCHESTRATION_ARCHITECTURE.md` explicitly makes ProjectExecutionLoop the sole Project-level execution authority and ActionExecutor the sole Workspace mutation boundary.
- `docs/protocols/ACTION_PROTOCOL.md` requires untrusted provider output to be normalized, validated, and executed through ActionProtocol → ActionValidator → ActionExecutor.
- `docs/protocols/PROVIDER_CONTRACT.md` already requires format-appropriate artifact content and rejects malformed Markdown/text before canonical file creation.
- The current branch context records Phase 25.7 as OPEN / NOT ACCEPTED, Phase 26 blocked, and local Flutter/E2E validation pending. This batch cannot claim to close those gates.

## 3.1 Confirmed implementation audit (source inspection; not runtime validation)

The following current-branch source files were inspected:

- `backend/agent/actions/registry.py`: the existing `ActionRegistry` registers executable Actions by name. It is an Action registry, not an artifact-format producer/validator registry; it should not be overloaded with format-specific behavior.
- `backend/agent/actions/create_file.py` and `write_file.py`: current file actions pass content to `FileSystemManager.write_text`; `CreateFileAction` explicitly requires a Python string. This is a text-write boundary, not a binary/container-format production API.
- `backend/agent/filesystem.py`: existing Workspace-relative path and symlink protections must be reused; any binary-safe write/read extension must preserve those protections and race-resistant filesystem handling.
- `backend/agent/domain/task_output_contract.py`: `TaskOutputContract` binds Task identity, relative path and mutation mode, with bounded text output. It is a useful existing target-binding contract, but currently does not express format/media type, byte output, producer dependencies, or format-specific acceptance predicates.
- `backend/agent/project/task_output_contract_executor.py`: `ProjectTaskContentProvider.produce(...) -> str` returns text and the executor delegates mutation to the existing `ActionExecutor`. This is the strongest existing integration seam; do not create a parallel Task executor.
- `backend/agent/execution/coding_task_decomposer.py`: artifact decomposition uses a hard-coded filename-extension regex and extension-specific prompt branches. This is a concrete genericity gap; replace or progressively delegate extension selection to artifact capabilities rather than growing the regex indefinitely.
- `backend/agent/domain/verification.py` and `backend/agent/project/project_verification_integrator.py`: verification is evidence-driven and separate from mutation; the integrator explicitly consumes evidence and does not itself inspect files. Artifact evidence should be collected by an authorized verifier and passed through this existing contract.
- `backend/requirements.txt`: current declared runtime dependencies are primarily the API/runtime stack; no dedicated PDF, DOCX, XLSX, image, audio, or video production/validation library is declared there. Binary-format adapters must therefore declare/check dependencies and cannot assume those toolchains are installed.

This is source inspection only. No local tests, analyzer, build, or Desktop E2E was run by this repository inspection.

## 4. Target flow

```
Project Task / artifact requirements
  → Artifact Requirement Normalization (format, path, constraints, acceptance checks)
  → Artifact Capability Registry (producer + validator + dependency metadata)
  → Capability/Modality/Dependency Eligibility
  → Producer Adapter (provider, deterministic library, or approved domain tool)
  → Untrusted candidate output / staged content
  → Format-specific structural and semantic checks
  → Canonical ActionProtocol
  → ActionValidator
  → ActionExecutor
  → Workspace artifact
  → Read-back + format-aware verification evidence
  → Existing Verification / ProjectExecutionLoop terminal decision
```

The registry chooses capabilities; it is not an executor. Producer adapters do not mutate Workspace. Existing ProjectExecutionLoop remains the sole Project orchestration authority. Existing ActionProtocol → ActionValidator → ActionExecutor remains the sole Workspace mutation boundary. Existing Verification/recovery authorities retain their responsibilities.

## 5. Required contracts

### 5.1 Artifact requirement

A normalized requirement must carry, at minimum:
- stable task/request identity and artifact identity;
- workspace-relative destination path and expected format/media type;
- required content/structure/semantic constraints;
- producer capability requirements and modality;
- dependency/tool requirements when applicable;
- explicit verification strategy and acceptance predicates;
- ownership/conflict policy, including no silent overwrite of user-owned artifacts.

Unknown fields, path escapes, contradictory constraints, missing required identity, and ambiguous output requirements must fail closed.

### 5.2 Producer / adapter registry

Each registered producer declares:
- supported format(s) and content kind (text, structured text, binary, directory/project bundle, or other explicitly modeled kind);
- accepted input contract and output contract;
- required capabilities/modality;
- dependencies, version constraints, and availability probe;
- deterministic validation hooks and bounded resource limits;
- whether it invokes a library or an approved external tool;
- supported verification evidence and known limitations.

Registration must be explicit and inspectable. File extension alone is not authorization or proof of format. Unknown extensions must not silently fall back to writing arbitrary text with a different format label.

### 5.3 Dependency and tool availability

Resolve/check dependencies before side effects. Do not silently install packages, run arbitrary shell commands, or fetch untrusted binaries. Use existing approved dependency/process boundaries and workspace/security policy. Missing, incompatible, or unavailable dependencies produce a typed, actionable failure; any optional installation workflow requires explicit policy and must remain bounded.

### 5.4 Format-aware verification

Verification must distinguish:
1. file existence/read-back;
2. byte/content integrity;
3. format structural validity (for example, parse/open with the registered parser);
4. requirement-specific semantic checks;
5. downstream usability where required (for example, project build/tests or a domain tool's validation).

Not every artifact needs every level, but the selected levels must be explicit in its requirement. File existence alone is insufficient for formats that have structural validators. A provider's self-report is not authoritative verification evidence.

### 5.5 Task graph and execution reliability

Artifact-producing steps remain ordinary Tasks in the existing TaskGraph and ProjectExecutionLoop. Declare dependencies between generated artifacts, tools, builds, and verification tasks. Preserve bounded retries/replanning, cancellation/timeouts, durable operation identity, UNKNOWN/fail-closed recovery, and duplicate-execution safeguards. Do not add a parallel scheduler, executor, retry authority, or recovery engine.

## 6. Initial bounded implementation scope

This batch should establish the generic contracts and extension point first, then demonstrate the end-to-end lifecycle using a deliberately small representative set:
- plain text and Markdown;
- structured text (JSON and CSV);
- at least one binary/container format selected after inspecting the repository's installed dependencies and existing tool policy.

The representative set is a vertical slice to prove the architecture, not a hard-coded ceiling. PDF/DOCX/XLSX/images/audio/video and specialist formats should be added as registered adapters in follow-on bounded slices when their libraries/toolchains and verification methods are available.

Implementation should reuse existing Action/Workspace, TaskGraph, ProjectExecutionLoop, Verification, dependency and process boundaries wherever they already satisfy the contract. Before adding abstractions, inspect the actual code and tests and avoid duplicating existing authorities.

## 7. Non-goals

- Claiming literal support for every format without a producer and verifier.
- Allowing providers to write files, run commands, install packages, or mutate Workspace directly.
- Replacing ActionProtocol, ActionValidator, ActionExecutor, ProjectExecutionLoop, TaskGraph, Verification, recovery, or revision authorities.
- Treating extension/MIME labels as content validation.
- Unbounded dependency installation, arbitrary network downloads, arbitrary shell execution, or unconstrained provider fan-out.
- Silently overwriting existing user artifacts.
- Marking Phase 25.7 accepted or unblocking Phase 26.

## 8. Acceptance criteria

1. An explicit registry/contract can represent multiple producer adapters and validators without Agent Core changes for each new format.
2. Unsupported format, missing dependency, malformed content, invalid destination, and verification failure return typed failures and cannot become task success.
3. Provider-generated content remains untrusted and reaches Workspace only through canonical ActionProtocol → ActionValidator → ActionExecutor.
4. Representative text/Markdown/JSON/CSV and selected binary-format tests cover valid output, malformed output, dependency absence, content/structure checks, and read-back.
5. End-to-end tests assert exact content/bytes or parser-confirmed structure and explicit verification evidence; provider text or HTTP 200 alone cannot pass.
6. Task dependencies and artifact identities remain in the existing TaskGraph/ProjectExecutionLoop; duplicate execution and user-owned artifact conflicts remain guarded.
7. Security tests cover path traversal, unsupported extension/content mismatch, symlink/workspace escape where applicable, resource limits, and unsafe tool/dependency behavior.
8. Local targeted tests, relevant regression suites, static checks, and documentation consistency are run and recorded. No PASS is claimed without actual local evidence.
9. Real Desktop E2E remains a separate acceptance gate. Phase 25.7 stays OPEN / NOT ACCEPTED and Phase 26 stays blocked until its existing criteria pass.

## 9. Required implementation sequence

1. Audit the actual ActionRegistry, ActionProtocol, ActionValidator, ActionExecutor, FileSystemManager, artifact extraction, Verification, dependency/process management, TaskGraph and tests on the active branch.
2. Map existing capabilities to this contract; document reuse versus true gaps before coding.
3. Add/adjust the smallest canonical artifact requirement and producer/validator registration contracts.
4. Integrate format-aware production without bypassing the existing action boundary.
5. Add dependency eligibility and bounded failure semantics using existing policy boundaries.
6. Add format-aware read-back verification and Task success integration through existing authorities.
7. Add focused and regression tests, run local validation, update contract/architecture/context/roadmap/validation log, then commit the implementation slice.

**Definition outcome:** Batch 25.8 is ready to begin implementation after the repository code audit in step 1. This document is a design definition, not evidence of implemented functionality or passing validation.


## 10.1 Implementation progress — 2026-10-15

The first bounded slice adds `agent.domain.artifact_capability`: immutable requirement/capability/result contracts, an explicit registry, dependency-module checks, optional availability probes, size limits, and validators for text, Markdown, JSON, CSV, and ZIP containers. `TaskOutputContract` has an optional `format_id` and `TaskOutputContractExecutor` validates explicitly declared text formats before canonical Action binding. Existing contracts without a format ID retain their previous path.

Tests were added in `backend/tests/test_artifact_capability_registry.py` and `backend/tests/test_task_output_contract.py`, but no local test command or static check has been run for these commits. This slice does not yet implement binary-safe Workspace writes, binary provider output, Workspace read-back verification, or Task acceptance evidence integration. ZIP support is structural validation only, not a claim of ZIP production. Do not mark this batch accepted until those gaps and local validation are complete.


## 10.2 Registry inference and reuse refinement — 2026-10-15

The registry now exposes extension-to-format inference and the existing TaskOutputContractExecutor uses that lookup to validate known formats before canonical Action binding. This deliberately avoids a second extension map in the decomposer/action layer. Existing Phase 16 ArtifactManager / ProjectArtifact and Phase 18 SoftwareFactoryArtifactBoundary remain the metadata and lifecycle-evidence authorities; this batch does not replace them. Unknown legacy source-code extensions retain their existing text path. A known binary ZIP destination fails closed because the current provider content contract and canonical file actions are text-only. Focused tests were added but have not been run locally. Workspace read-back verification and artifact evidence integration remain pending.


## 10.3 Workspace read-back verification — implementation started, validation pending

- The existing `FileSystemManager.read_file()` and `file_metadata()` are now reused after a successful canonical Action for registered text artifact formats. Completion requires exact UTF-8 text equality, byte-size equality, SHA-256 equality, and a second format validation against read-back content.
- Contract-backed execution receives the same existing `FileSystemManager` via `GenericProjectExecutionComposition.execute(filesystem_manager=...)`; no alternate filesystem writer or artifact manager is introduced.
- The composition caller must supply this manager for registered formats. Executor construction fails before provider invocation if a registered format has no read-back boundary. Unknown source-code extensions keep legacy behavior.
- Focused constructor tests were added but have not been run. The real application composition must be wired with its canonical FileSystemManager, then local tests/static checks and Workspace integration tests must run. Binary output remains unsupported. Batch 25.8 is not accepted.
