# Phase 18 Batch 9 — Artifact Evidence Composition

## Scope

Batch 9 composes successful Verification evidence into the existing bounded ArtifactManager contract.

Canonical boundary:

SoftwareFactoryVerificationResult → ArtifactManager → ProjectArtifact → ARTIFACT

This batch does not introduce artifact discovery, filesystem ownership, persistence, publication, completion, retry, replan or recovery execution.

## Admission contract

SoftwareFactoryArtifactBoundary.register_artifact(...) requires:

- a SoftwareFactoryVerificationResult;
- the same Task identity carried by that verification result;
- the latest factory stage to be successful VERIFICATION;
- VerificationStatus.VERIFIED;
- a non-terminal factory run;
- lifecycle project identity matching the Task and factory Project;
- lifecycle workspace identity matching the factory Project;
- an ArtifactManager whose ProjectLifecycleIdentity exactly matches the lifecycle operation identity.

The artifact operation ID is derived from the existing lifecycle operation. The caller does not supply a second operation identity.

## Artifact authority

ArtifactManager remains the sole artifact registration authority.

It delegates filesystem metadata access to the existing FileSystemManager, which provides workspace-relative path resolution, parent traversal rejection, symlink rejection, regular-file enforcement, byte size and SHA-256 digest.

The composition boundary does not read artifact content into the SoftwareFactoryRun.

## Evidence model

A successful registration:

1. registers one explicitly named artifact through ArtifactManager;
2. preserves ProjectArtifact metadata and identity;
3. adds the immutable artifact to SoftwareFactoryRun.artifacts;
4. appends a successful ARTIFACT stage.

The batch is intentionally one-artifact-per-composition call. Additional artifacts can be admitted through subsequent bounded calls without creating a new discovery or persistence authority.

A registration failure is represented by a terminal failed ARTIFACT stage. The failed result carries no artifact evidence.

## Failure-path separation

Recoverable verification failures do not enter this boundary.

The canonical failed path remains:

VERIFICATION → DIAGNOSIS → RECOVERY

Only verified success may cross into artifact evidence.

## Security and architectural constraints

- No absolute or parent-traversal paths.
- No symlink traversal.
- No directory artifacts.
- No artifact content in factory state.
- No provider response persistence.
- No credential/token/cookie metadata.
- No direct Workspace filesystem access outside FileSystemManager.
- No new execution authority.
- No scheduler.
- No retry/failover loop.
- No replan mutation.
- No recovery execution.
- No completion transition.

## Completion boundary

COMPLETION remains outside Batch 9.

The next batch must be selected only after fresh repository, contract and validation inspection following Batch 9 integration.
