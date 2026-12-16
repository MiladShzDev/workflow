# ADR-112 — Publisher-bound Runtime Descriptor signatures

**Date:** 2026-11-24  
**Status:** Source implemented; developer-local validation pending  
**Related:** ADR-111, `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`

## Context

Descriptor v1 has a strict structural parser, and the first official GitHub Releases connector emits read-only discovery records. Neither a publisher name nor a digest reported by the upstream GitHub API proves who authored the descriptor. The existing Extension Host already has release-owned Ed25519 roots and key-to-publisher binding, but Descriptor v1 needs its own admission result and descriptor-ID revocation policy.

## Decision

1. Verify the exact original Descriptor v1 UTF-8 bytes with detached Ed25519; never parse and reserialize before signature verification.
2. Reuse the release-owned Runtime Extension trust store, but keep descriptor publisher bindings and descriptor revocations separate from Extension package publisher bindings and Extension-ID revocations.
3. Extend the existing release trust config with optional `descriptor_publisher_by_key_id` and `revoked_descriptor_ids`. Descriptor admission is unavailable unless at least one explicit descriptor publisher binding is provisioned.
4. Return a typed verified descriptor only after strict structural parsing, descriptor revocation check, exact key-to-publisher match and successful signature verification.
5. Keep all current GitHub discovery results unverified until a source supplies an authentic signed descriptor envelope. An upstream-reported artifact SHA-256 is not a descriptor signature and is not local artifact verification.
6. Do not add public keys, publisher mappings or signing secrets without reviewed Release/Security inputs. The checked-in Release trust resource remains empty.

## Consequences

The Backend now has a reusable cryptographic admission primitive and the release composition exposes it only when descriptor-specific publisher bindings are provisioned. Existing trust config documents remain backward-compatible. Live llama.cpp discovery remains unverified and non-installable until the source supplies signed descriptor bytes/envelopes or an app-owned publisher-signed catalog maps the source metadata into a signed descriptor. Manifest v2 conversion and UMRMP installation remain separate gates.

## Validation

Developer-local Ruff, focused unit tests and compileall are pending. Exact commands are recorded in `docs/history/VALIDATION_LOG.md`.
