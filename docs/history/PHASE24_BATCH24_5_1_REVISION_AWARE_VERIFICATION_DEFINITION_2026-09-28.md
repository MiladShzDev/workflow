# Batch 24.5.1 — Revision-aware Verification

## Status

**IMPLEMENTATION IN PROGRESS**

## Scope

Close the first bounded Batch 24.5 gap: verification evidence must carry an explicit project-version/revision binding and must not be treated as current evidence merely because the underlying task verification is VERIFIED.

### Included

- immutable revision verification record;
- exact project/revision identity binding;
- VERIFIED_NEW_REVISION classification for evidence produced for the committed revision;
- explicit PRESERVED_VALID classification for verified evidence intentionally carried forward by revision impact policy;
- explicit INVALIDATED and REVERIFY_REQUIRED classifications;
- fail-closed project identity validation;
- reuse of the existing VerificationEngine as the sole verification authority.

### Excluded

- new verification engine;
- verification execution;
- history persistence;
- arbitrary-point edit orchestration;
- provider/UI changes.

## Acceptance

Local validation will cover:

1. new-revision evidence is bound to exact project_version and revision_id;
2. old verified evidence requires an explicit preservation decision;
3. preserved evidence is never relabeled as evidence produced by the new revision;
4. invalidated evidence cannot remain current;
5. re-verification requirements are explicit;
6. identity mismatch fails closed;
7. existing verification regressions remain green.

## Architecture Boundary

Existing VerificationEngine → RevisionAwareVerificationBoundary → Project Revision Control Plane

The new boundary classifies/admites evidence; it does not execute verification, mutate workspace state, or replace the existing verifier.
