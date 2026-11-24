# ADR-118 — Native-only federated Runtime discovery catalog

**Status:** Accepted direction; catalog-backed discovery source implemented; developer-local validation pending.

## Decision

MYAGENT Runtime discovery uses an application-owned, versioned catalog of exact official upstream project identities, supplemented by bounded public GitHub repository search. The catalog describes Runtime projects and their model formats/tasks; release metadata is resolved separately from the exact allowlisted upstream repository.

The catalog and acquisition path are **native-only**. MYAGENT must not require Docker, a container engine, Homebrew, or another package manager as an installation mechanism. Container images and package-manager formulae are not native install candidates.

Discovery remains read-only. A repository, release tag, downloadable asset, or publisher-reported digest is not install authorization. Download/install remains blocked unless the existing UMRP v2 signed Manifest, publisher trust, immutable artifact digest, host target, dependency closure, signed probe policy, replay checks and explicit consent all pass.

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
- The existing signed UMRP v2 review/consent/installer remains the only managed installation route.
- Adding a catalog entry does not automatically make its assets compatible, trusted, installable, active or ready.
- Local Backend and Desktop validation is required before acceptance.

See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`.