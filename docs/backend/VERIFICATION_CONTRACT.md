# Phase 15 — Verification Contract

## Scope

This document defines the first bounded Phase 15 verification boundary.

The boundary is intentionally limited to deterministic verification of a typed execution/evidence record against the authoritative acceptance criteria carried by a Task.

It does not select providers, retry execution, mutate a TaskGraph, persist state, or mutate the Workspace/filesystem.

## Contract

Task → VerificationInput → VerificationEngine → VerificationResult

### Identity

Every verification input and result carries mission_id, project_id, and task_id. The engine requires these identities to match the Task being verified. Mismatches fail closed and cannot produce VERIFIED.

### Acceptance criteria

Task.acceptance_criteria is the authoritative verification requirement. VerificationInput.from_task(task, evidence) copies the criteria from the immutable Task. Callers cannot silently substitute a different criteria set.

Each criterion must be represented by exactly one evidence item for a terminal verification decision.

### Evidence

Evidence is immutable and ordered. Each item contains the exact acceptance criterion, a boolean satisfaction result, a bounded source label, and bounded detail.

The engine enforces a finite evidence count, bounded text lengths, no duplicate criteria, no unknown criteria, and deterministic ordering according to Task.acceptance_criteria.

Evidence is structured data. Raw provider/LLM text is not a verification input.

### Result

The terminal result has one explicit status:

- VERIFIED — every acceptance criterion has exactly one valid, satisfied evidence item.
- FAILED — evidence is structurally complete, but at least one criterion is explicitly unsatisfied.
- BLOCKED — verification cannot safely decide because input/evidence is malformed, incomplete, over budget, or otherwise invalid.

BLOCKED and malformed input can never become VERIFIED.

### Determinism

Given the same Task and valid evidence, the engine produces the same status, criterion ordering, and terminal reason.

### Explicit non-responsibilities

VerificationEngine must not select or replace providers, execute provider requests, retry or recover, mutate a TaskGraph, persist results, mutate Workspace/filesystem state, or bypass the ActionProtocol/ActionValidator/ActionExecutor pipeline.

Recovery and retry are later bounded Phase 15 batches.
