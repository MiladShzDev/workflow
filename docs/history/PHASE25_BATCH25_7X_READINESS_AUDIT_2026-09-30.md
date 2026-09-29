# Phase 25.7.x — Capability Discovery Readiness Audit — 2026-09-30

**Branch:** `phase25-reconciliation-2026-09-29`
**Audit status:** BLOCKED — AC-3 not implemented/evidenced; local working tree not clean
**Parent:** Phase 25.7 — Real Desktop E2E & Product Acceptance

## 1. Audit purpose

این ممیزی بررسی می‌کند آیا Batch 25.7.x واقعاً برای ورود به Real Desktop E2E آماده است یا خیر. معیار ممیزی، Repository/Contract/Runtime composition و آخرین developer-machine validation evidence است.

## 2. Canonical chain verified

مسیر production فعلی به‌صورت زیر composition شده است:

`ProviderDefinition → CapabilityDiscovery → CapabilityEvidence → CapabilityProfileBuilder → persisted CapabilityProfile → TaskRouter → Existing ProjectExecutionLoop`

Capability Discovery از `ProviderBridge.execute` به‌عنوان probe boundary استفاده می‌کند و production routing در صورت وجود `CapabilityProfileStore` فقط profile پایدار را مصرف می‌کند؛ profile از `ProviderDefinition.capabilities` به‌صورت production fallback ساخته نمی‌شود.

## 3. Acceptance matrix

| Criterion | Evidence / finding | Status |
|---|---|---|
| AC-1 registration lifecycle | create/update/enable invoke bounded discovery; explicit discover endpoint exists | PASS by code inspection |
| AC-2 provider-native metadata | `ProviderDefinition.capabilities` normalized into METADATA evidence with provenance | PASS by code inspection |
| AC-3 trusted official metadata | No bounded official-source adapter is implemented; no identity/domain validation path exists | **BLOCKED** |
| AC-4 controlled probe | Existing ProviderBridge boundary, finite timeout, bounded response, action-bearing responses rejected | PASS by code inspection |
| AC-5 evidence provenance | provider/source/confidence/timestamp/evidence_id/provenance retained | PASS by code inspection |
| AC-6 deterministic conflict | canonical `CapabilityProfileBuilder` used; conflicting evidence retained | PASS by code inspection + focused test |
| AC-7 persistence/reload | `CapabilityProfileStore` persists evidence/profile and validates reconstructed profile | PASS by code inspection + focused test |
| AC-8 production routing | production `ProjectExecutionApplicationBoundary` loads durable profiles | PASS by code inspection + focused test |
| AC-9 no invented capability | empty/failed probe yields no invented evidence; production missing profile is skipped | PASS by code inspection |
| AC-10 fail closed | no durable profile means no production routing eligibility | PASS by code inspection |
| AC-11 mutation boundary | discovery only returns evidence/profile; probe goes through ProviderBridge; no Workspace mutation path added | PASS by code inspection |
| AC-12 regressions | 31 focused/relevant tests passed; compileall/diff checks passed | PASS — developer evidence |
| AC-13 connected openai requires evidence | current runtime definition has `capabilities: []`; production requires durable profile; authentication alone does not create profile | PASS by code inspection; real probe outcome not yet recorded |
| AC-14 no Desktop acceptance claim | Batch 25.7 remains open | PASS |

## 4. Local validation evidence

The latest developer-machine run reported:

- 31 tests: **PASS**
- `python -m compileall agent tests`: **PASS**
- `git diff --check`: **PASS**
- `git diff main...HEAD --check`: **PASS**
- working tree: **NOT CLEAN**

The dirty working tree included generated request-state artifacts, Desktop files outside this batch, and an untracked runtime `data/providers.json`. These must not be blindly reset or included in the Batch 25.7.x implementation commit.

## 5. Blocking finding

### AC-3 is not implemented

The current `CapabilityDiscovery` implementation has two active evidence paths:

1. ProviderDefinition metadata;
2. controlled runtime probe.

There is no actual trusted official-provider metadata adapter. The contract requires an adapter with:

- explicitly configured Provider identity/domain association;
- unexpected identity/domain rejection;
- credential-free operation;
- normalized evidence output;
- source provenance;
- no arbitrary crawling/scraping.

The absence of this adapter means Batch 25.7.x cannot be marked closed.

## 6. Real Desktop E2E readiness

The Real Desktop E2E must **not** be started as an acceptance run until the Batch 25.7.x closure gate is satisfied.

The next implementation slice is therefore:

**25.7.x-AC3 — Bounded Trusted Official Metadata Adapter**

It must be provider-definition-associated, credential-free, bounded, schema-validating, identity/domain-validating, provenance-preserving, and must not introduce vendor capability maps or arbitrary scraping.

After implementation, run the complete Batch 25.7.x validation set again. Only then should the real Desktop probe/routing readiness be exercised and recorded.

## 7. Decision

**Batch 25.7.x: OPEN / BLOCKED.**

**Batch 25.7 Real Desktop E2E: NOT STARTED as acceptance.**

**Phase 25: OPEN.**

**Phase 26: remains undefined.**
