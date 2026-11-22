## Batch 06 — atomic activation-closure synchronization (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The registry exposes `synchronize_active(active_records, *, active=True, clear_all=False)` for activation lifecycle owners. It validates that each selected immutable installation record exactly matches an installed record, scopes changes to the selected `(runtime_id, target)` pairs, and publishes all active-flag changes in one atomic registry replacement. `clear_all=True` with an empty selection deactivates the complete inventory in one publication. Ambiguous combinations, duplicate identities, missing records and metadata drift fail closed. This avoids a partially synchronized dependency closure caused by multiple per-record writes during activation/recovery.

# Runtime Registry & Data Model Contract

**Batch:** UMRMP Batch 01  
**Status:** Source committed; local validation pending  
**Implementation:** `backend/agent/inference/runtime_registry.py`

## 1. Responsibility

The Managed Runtime Registry is the durable Backend inventory of exact runtime installations known to the application. It is distinct from the existing inference-time `RuntimeRegistry` class, which resolves an already-configured executable.

The registry is metadata-only. It MUST NOT:
- discover executables or inspect package contents;
- download, extract, install, activate, execute or health-check a runtime;
- create the application state root or registry file during construction/read;
- trigger network activity during Backend startup;
- own, select, move or delete model artifacts;
- accept or persist absolute executable/install paths, download URLs or secrets.

## 2. Canonical identity

A runtime installation identity is the tuple:

- `runtime_id`
- `version`
- `target.os_name`
- `target.architecture`
- `target.backend`
- `target.abi`

The target uses the existing `PlatformTarget` contract. Backend and ABI are identity dimensions; OS and architecture alone are insufficient to distinguish packages.

## 3. Runtime record schema

Registry schema version is integer `1`. Each record contains exactly:

| Field | Contract |
|---|---|
| `runtime_id` | Lowercase stable identifier, 1–128 characters |
| `version` | Non-empty bounded version label |
| `target` | Exact `os_name`, `architecture`, `backend`, `abi` |
| `package_sha256` | 64 lowercase hexadecimal characters |
| `manifest_sequence` | Positive integer; boolean is invalid |
| `manifest_sha256` | 64 lowercase hexadecimal characters |
| `candidate_fingerprint` | 64 lowercase hexadecimal characters |
| `package_directory` | Safe relative POSIX path under managed runtime root |
| `entrypoint` | Safe relative POSIX path under the package directory |
| `installed_at` | ISO-8601 timestamp with explicit timezone |
| `active` | Strict boolean metadata |

No model ID, model revision, model path, absolute executable path, URL, or credential belongs in this record.

## 4. Persistence and integrity

- Canonical file: `managed-runtimes.json` directly under an existing application state root.
- Registry schema: `{"schema_version": 1, "runtimes": [...]}`.
- The root must be absolute, existing, a directory, and not itself a symlink.
- Missing registry means an empty inventory; reading or constructing the registry does not create it.
- Writes use a same-directory temporary file, flush + fsync, and atomic replace. POSIX registry permissions are `0600`.
- Registry file symlinks, oversized files, malformed JSON, duplicate JSON keys, unknown/missing record fields, duplicate runtime identities and invalid records fail closed.
- Relative paths reject absolute paths, traversal segments, empty segments, dot segments, backslashes and NUL.
- The registry has a bounded record count and file size.

## 5. State invariants

- A runtime record is written only after a later lifecycle owner has verified package integrity and completed its required installation/health-check gate. Batch 01 does not call that owner.
- Multiple installed versions may coexist for the same runtime and target.
- At most one record may be marked active for a given `(runtime_id, target)`.
- Activation lifecycle owners synchronize all selected closure records and superseded versions in one atomic inventory publication; they do not publish active flags through a sequence of per-record writes.
- `set_active` changes registry metadata only. It does not update `active-runtime.json`, launch a process, validate an executable, or establish inference readiness.
- Registering the same identity and identical record is idempotent. Re-registering the same identity with changed metadata is rejected as a conflict; replacement/update policy belongs to a later lifecycle batch.
- Deactivation retains the installed record. Uninstall/removal semantics are not part of Batch 01.

## 6. API surface

The initial internal Python surface is:

- `RuntimeRecord`: immutable validated data model with strict dictionary serialization.
- `ManagedRuntimeRegistry.list()`
- `ManagedRuntimeRegistry.get(runtime_id, version, target)`
- `ManagedRuntimeRegistry.register(record)`
- `ManagedRuntimeRegistry.set_active(runtime_id, version, target, active)`
- `ManagedRuntimeRegistry.synchronize_active(active_records, *, active=True, clear_all=False)` — atomically reconcile active flags for a complete activation closure or clear the inventory's active flags.
- `ManagedRuntimeRegistry.active(runtime_id, target)`

This is not an HTTP API and is not wired into startup or inference dispatch in Batch 01.

## 7. Required tests

Focused tests cover read-only construction, persistence/round-trip, idempotent registration, identity conflict, multi-version inventory, one-active-per-target invariant, activation/deactivation metadata, missing-record behavior, strict field/path/digest/sequence validation, symlink rejection, malformed schema, duplicate JSON keys, duplicate identities and symlinked application roots.

## 8. Deferred work

Compatibility resolution, dependency closure, trusted catalog candidate selection, consent, downloader/installer, activation pointer coordination, executable health checks, rollback, durable operation recovery, API/UI wiring and model integration are separate sequential UMRMP batches.
