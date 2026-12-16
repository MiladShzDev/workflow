# ADR-115 — Unified Desktop Runtime Discovery composition

**Status:** Accepted direction; source implemented; local validation pending.

## Decision

Converge Legacy Runtime Discovery and Runtime Extension Discovery at the Desktop service/presentation boundary. Keep their Backend contracts and security authorities independent. Normalize Extension descriptor records for the shared list only while retaining provenance and trust/compatibility fields. Force Extension discovery records to remain unverified and non-installable until the separate descriptor-signature and exact UMRMP candidate admission path succeeds.

## Context

The model-scoped Legacy endpoint owns exact model inventory resolution and legacy runtime source results. The Extension endpoint owns measured-host descriptor discovery and requirement/dependency planning. Treating either as a replacement for the other would lose source identity or host-plan visibility; treating their fields as interchangeable would incorrectly promote trust or installability.

## Rationale

A single Desktop-consumable flow improves discovery coherence without collapsing trust, compatibility, installability or lifecycle boundaries. Independent source status lets one discovery family remain useful when the other is unavailable.

## Consequences

- Desktop owns the composition and shared list.
- Extension records expose explicit discovery origin, publisher/source identity, trust state and host compatibility.
- Extension discovery failures do not discard successful Legacy results.
- Existing signed candidate review/consent and UMRMP lifecycle remain the only managed installation path.
- Local Desktop validation is required before T4 acceptance.

See `docs/protocols/RUNTIME_DISCOVERY_CONTRACT.md` and `docs/desktop/LOCAL_AI_SETUP_SCREEN.md`.
