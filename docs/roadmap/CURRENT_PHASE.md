# Current Phase

## Phase 12 — Autonomous Mission Foundation + Dynamic Provider Intelligence

**Status:** Phase 11 foundation is retained in main. Phase 12 is now the next implementation phase.

### Objective

Build the first autonomous orchestration layer above the existing deterministic Request/ExecutionEngine boundary.

### Initial Scope

- Mission / Project / Task / TaskGraph domain contracts.
- Mission intake and classification.
- Project bootstrap boundaries.
- Dynamic Provider CapabilityProfile and CapabilityEvidence.
- Provider health, quota and rate-limit lifecycle.
- Task-level dynamic routing contract.
- Initial Mission / Task / Provider memory boundaries.
- Bounded lifecycle, observability and fail-closed behavior.

### Architecture Boundary

```text
Mission
 → Planner
 → TaskGraph
 → Scheduler
 → TaskRouter
 → Provider Session / Intelligence
 → Existing ExecutionEngine
 → Verification / Evidence
```

The existing path remains authoritative:

```text
Provider Output
 → Semantic Layer
 → ActionProtocol
 → ActionValidator
 → ActionExecutor
 → Workspace / Process / Computer Use
```

### Guardrails

- Provider specialization is evidence-based; no vendor receives a permanent architectural role.
- RATE_LIMITED and COOLDOWN providers are excluded from normal routing.
- Compatible failover is bounded and observable.
- Cooldown recovery requires re-probe before re-entry.
- Mission orchestration cannot mutate Workspace directly.
- ExecutionEngine remains a deterministic execution boundary, not a Mission God Object.
- Secrets never enter capability, health, quota or memory records.
- No unbounded retry, fan-out or TaskGraph growth.

### Phase 12 Work Packages

1. Mission / Project / Task / TaskGraph models and invariants.
2. ProviderCapabilityProfile / CapabilityEvidence.
3. ProviderHealth / QuotaState lifecycle.
4. TaskRouter candidate contract.
5. Bounded memory interfaces.
6. Focused contract and regression tests.
7. Documentation sync only after executable evidence.

### Dependencies

- Phase 11 Product E2E and Computer Use foundations are available in main.
- ADR-017 through ADR-021 define the architecture baseline.
- Issue #72 tracks Phase 12 implementation.
- Issue #71 is the later Flutter/Android Studio acceptance scenario, not the definition of Phase 12.

### Completed Implementation Slices

- **Slice 12.1 — Mission / Project / Task / TaskGraph contracts:** complete and locally validated.
- **Slice 12.2 — Dynamic Provider Intelligence + Health/Quota lifecycle:** complete and locally validated with 471/471 backend tests passing and 2 skipped.
- **Slice 12.3 — Task-level Dynamic Routing Contract:** implementation merged to main in PR #79; final post-hardening local validation is pending.

### Current Validation Gate

Slice 12.3 is present on main at merge commit 60903ef0f57f8b30cc1a4068ca3c9ff766b8ef7d. The final acceptance gate is a fresh local validation from main, including the focused routing suite and full backend regression after the required-capability hardening.

### Next Implementation Slice

After Slice 12.3 receives final local validation evidence, proceed to the next bounded Phase 12 work package: **bounded Mission / Task / Provider memory interfaces**, without introducing autonomous retry loops or bypassing the deterministic ExecutionEngine boundary.
