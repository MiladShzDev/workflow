# Project Lifecycle Persistence Contract

## Status

Phase 16 — Batch 5 design contract. This document defines the bounded persistence boundary for project lifecycle state and resumable checkpoints. It does not introduce a persistence implementation by itself.

## Purpose

Persist and restore validated `ProjectLifecycleState` and `ProjectLifecycleCheckpoint` records so a project can resume after process restart without reconstructing execution state from untrusted or incomplete data.

## Canonical records

The persistence boundary may store only the typed lifecycle identity, lifecycle stage, operation metadata, checkpoint progress fields and resume token already defined by `agent.domain.project_lifecycle`.

The persisted record must preserve:

- `project_id` and `workspace_id` identity;
- lifecycle stage;
- operation and operation ID where applicable;
- checkpoint step index and bounded total steps;
- opaque bounded resume token.

The persistence boundary must never store:

- credentials, cookies, access tokens or provider session secrets;
- raw LLM output;
- source-file contents or arbitrary filesystem data;
- process output beyond an explicitly bounded, separately governed metadata contract;
- executable commands supplied by an untrusted caller.

## Required invariants

1. **Typed validation:** every record is validated through the domain contracts before it is accepted or returned.
2. **Identity isolation:** reads and writes are scoped to the exact `(project_id, workspace_id)` pair.
3. **Fail-closed corruption handling:** malformed, incomplete, conflicting or identity-mismatched records are rejected; they must not be coerced into a valid state.
4. **Bounded storage:** record count, serialized size and field lengths remain bounded.
5. **Atomic replacement:** a checkpoint update is all-or-nothing from the caller's perspective.
6. **No execution authority:** persistence does not execute commands, resume processes, schedule work, select providers or mutate the Workspace.
7. **No lifecycle authority:** persistence stores validated state; lifecycle transition rules remain owned by `ProjectLifecycleState`.
8. **Explicit absence:** a missing record is distinguishable from a corrupt record.
9. **Deterministic serialization:** equivalent typed records produce equivalent serialized representations.
10. **No secret recovery:** restoring a checkpoint never restores credentials or provider authentication state.

## Intended API boundary

A future implementation should expose a small repository-style interface with operations equivalent to:

- save or atomically replace a project checkpoint;
- load a checkpoint by exact project/workspace identity;
- delete a checkpoint explicitly;
- report bounded existence/absence without exposing raw storage internals.

The implementation must remain replaceable and must not become a second lifecycle or execution engine.

## Out of scope for this batch contract

- automatic resume;
- background scheduling;
- retry or recovery loops;
- process reattachment;
- provider session restoration;
- artifact content persistence;
- Workspace mutation;
- database migration framework;
- distributed locking or multi-process coordination unless a later batch explicitly scopes it.

## Acceptance direction

The implementation batch must provide focused tests for round-trip fidelity, identity isolation, malformed-record rejection, bounded-field enforcement, atomic replacement semantics and secret/non-domain-field exclusion. Full backend regression remains required after implementation.
