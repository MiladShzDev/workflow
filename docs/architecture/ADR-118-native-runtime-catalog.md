# ADR-118 — Native-only federated Runtime discovery catalog

**Status:** Superseded for acquisition/install authorization by ADR-120 (2026-11-25). The app-owned official source catalog and exact repository allowlist remain in force.

## Decision

MYAGENT Runtime discovery uses an application-owned, versioned catalog of exact official upstream project identities, supplemented by bounded public GitHub repository search. The catalog describes Runtime projects and their model formats/tasks; release metadata is resolved separately from the exact allowlisted upstream repository.

The catalog and acquisition path are **native-only**. MYAGENT must not require Docker, a container engine, Homebrew, or another package manager as an installation mechanism. Container images and package-manager formulae are not native install candidates.

At the time of this ADR, discovery was read-only and download/install was blocked unless the existing UMRP v2 signed Manifest path passed. ADR-120 replaces that exclusive gate with direct official-upstream acquisition and explicit source/asset verification; the signed path remains supported during migration.

## Context

The previous implementation kept nine curated upstream identities in Python source while a separate release catalog contained one llama.cpp-specific source. Runtime Discovery also queried Homebrew formulae and exposed a Homebrew installation route. That did not match the product requirement to discover native Runtime distributions without an external package-manager dependency.

## Rationale

A bounded JSON catalog makes official source onboarding data-driven and reviewable without dynamically trusting arbitrary publishers. Public GitHub search broadens discovery but remains explicitly unverified. Separating project discovery, release metadata, target compatibility, trust and installation prevents upstream metadata from becoming an execution decision.

## Consequences

- `backend/agent/inference/runtime_discovery_catalog.json` is the versioned application-owned list of official Runtime projects.
- Backend validates the catalog schema and exact repository identity before using it.
- The existing authenticated model-scoped Runtime Discovery API remains the Desktop integration boundary.
- The exact allowlisted GitHub Release metadata endpoint remains read-only; asset target assessment is not inferred from filenames.
- Homebrew formula discovery and its Runtime Discovery install endpoint are removed from the active discovery API.
- The existing signed UMRP v2 review/consent/installer remains supported, while ADR-120 introduces the direct official-upstream candidate route through the same managed lifecycle.
- Adding a catalog entry does not automatically make its assets compatible, trusted, installable, active or ready.
- Local Backend and Desktop validation is required before acceptance.

See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`.

## 2026-11-25 catalog expansion

The app-owned catalog has been expanded from nine to 30 curated official upstream project identities spanning language, vision, diffusion, speech, edge, serving and distributed execution. The existing API and Desktop caller now request and permit all 30 entries. This is a discovery-only expansion: the exact repository allowlist does not verify release artifacts or authorize installation. Only the already registered llama.cpp direct-acquisition adapter remains available; all other projects remain non-installable until their distribution-specific adapter and existing managed lifecycle integration are implemented and validated.
