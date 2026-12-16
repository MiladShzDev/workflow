# Software Factory Completion Composition — Phase 18 Batch 10

## Status

This document defines the contract-first scope for the next bounded Phase 18 batch. It is **not** an implementation specification for a new completion engine.

## Repository inspection result

The canonical `SoftwareFactoryStage` enum already contains `COMPLETION`, and `SoftwareFactoryRun.terminal_status` derives `COMPLETED` when a `COMPLETION` stage is present. The current run model therefore provides the terminal evidence representation.

The repository inspection did not identify an independent, existing `CompletionEngine`, `CompletionManager`, or equivalent completion authority that can safely be delegated to. Consequently, Batch 10 must not introduce a second lifecycle, execution, persistence, scheduler, or verification authority merely to produce a completion marker.

## Intended bounded boundary

The proposed boundary is:

```text
SoftwareFactoryArtifactResult
        → completion admission checks
        → successful COMPLETION stage
        → terminal SoftwareFactoryRun
```

The implementation may proceed only after the admission contract below is confirmed against the current code and tests.

## Admission preconditions

A completion boundary must require all of the following:

1. The input is the canonical artifact-composition result.
2. The run is not already terminal.
3. The input task identity matches the run task identity.
4. The latest run stage is a successful `ARTIFACT` stage.
5. The artifact-composition result contains a non-null artifact.
6. The artifact identity matches the run project identity.
7. No failed terminal stage exists earlier in the run.
8. Completion must not be admitted from verification-only, recovery-only, failed-artifact, blocked, cancelled, or missing-artifact evidence.

## Output contract

A successful admission would append exactly one `COMPLETION` stage with:

- `success=True`
- no `terminal_status`
- `recoverable=False`
- a bounded reason identifying the completion admission

The existing `SoftwareFactoryRun.terminal_status` property would then expose `COMPLETED` from the presence of the completion stage.

## Authority and non-goals

Batch 10 must not:

- create a new scheduler or autonomous loop;
- execute or re-execute actions, processes, providers, or recovery operations;
- perform new verification or reinterpret verification results;
- mutate the Workspace;
- persist run state or artifacts;
- discover artifacts independently of `ArtifactManager`;
- replace `ArtifactManager`, `VerificationEngine`, `RecoveryManager`, or lifecycle authorities;
- infer completion from a missing or failed artifact result.

## Required validation before implementation

The implementation batch must add focused tests covering:

- successful artifact evidence admits completion;
- missing artifact is rejected;
- failed artifact evidence is rejected;
- verification-only evidence is rejected;
- already-terminal runs are rejected;
- identity mismatches are rejected;
- the result is immutable;
- no additional execution or persistence authority is introduced.

Local validation must include focused tests, the Phase 18 composition regression suite, the full backend suite, `compileall`, and `git diff --check`.

## Decision gate

This document establishes the proposed bounded scope only. Production implementation should begin after a fresh local inspection confirms that the existing run/stage invariants and artifact result contract still match these assumptions.
