# Phase 24.5.2 — Persistent Append-only Revision History / Audit Trail

## Purpose

Promote `RevisionHistoryEntry` from an immutable in-memory candidate into a durable audit record.

## Contract

- Persistence is append-only; no update, delete, or overwrite API exists.
- `revision_id` is immutable.
- Reusing a revision identity with identical data is a duplicate error; different data is a conflict error.
- Missing revision lookup returns `None`.
- Records preserve request, actor, canonical target, base/resulting versions, conflict outcome, and timestamp.
- Project and workspace identity are persisted through the canonical target.
- The history forms a deterministic version chain: each record after the first must use the previous resulting version as its base.
- A fresh store instance must reload the exact immutable records.
- Malformed JSON, invalid records, duplicate persisted identities, mixed project/workspace identity, or broken version chains fail closed.
- The history remains bounded by `MAX_REVISION_HISTORY_ENTRIES`.

## Storage

The persistence adapter uses newline-delimited JSON (JSONL), one immutable record per line. Appends flush and fsync before returning. Revision-control policy remains separate from persistence.

## Acceptance

1. Append/reload preserves exact records.
2. Duplicate and conflicting revision identities are deterministic.
3. Missing revision is explicit.
4. Corrupted history fails closed.
5. Identity and version-chain invariants are enforced.
6. No update/delete path is exposed.
7. Unrelated working-tree changes are untouched.
