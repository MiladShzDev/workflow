# Phase 25.7 Prerequisite Remediation — Definition-driven Provider Runtime

**Issue:** #279  
**Branch:** `phase25-batch25-9-provider-runtime-generalization`  
**Status:** IMPLEMENTATION IN PROGRESS — local validation pending

## Why this remediation exists

The real Desktop acceptance exposed a production architecture mismatch: `AgentContainer` still seeded five vendor-specific Web Providers even though the canonical Dynamic Provider architecture requires a fresh installation to have no implicit Providers and all runtime Provider instances to originate from user-managed `ProviderDefinition` records.

Phase 25.7 is therefore paused until this prerequisite is corrected.

## Canonical runtime boundary

```text
ProviderDefinition
  → ProviderRegistry
  → ProviderRuntimeAdapterFactory
  → ProviderManager
  → ProviderBridge
  → Provider Runtime
```

## Required behavior

1. Fresh installation has zero runtime Providers.
2. `AgentContainer` does not seed vendor-specific Provider instances.
3. Provider ID is user-defined runtime identity.
4. Web definitions create the existing generic `DynamicWebProvider`.
5. API and Local definitions create the generic declarative HTTP runtime when their configuration is valid.
6. Custom definitions require an explicitly supported trusted adapter manifest; unsupported custom runtimes fail closed.
7. Provider CRUD immediately synchronizes runtime adapters.
8. Update replaces the adapter for the same Provider ID deterministically.
9. Disable/delete removes the runtime adapter.
10. Routing and ProviderBridge use the same dynamic Provider ID.
11. No arbitrary executable code is generated or executed by adding a Provider.
12. Existing ActionProtocol/ActionValidator/ActionExecutor and Project execution authorities are unchanged.

## Acceptance

- Empty ProviderManager contains no implicit Providers.
- Arbitrary Web Provider creates a generic runtime adapter.
- API/Local definitions create generic HTTP adapters.
- Unsupported Custom definition fails closed.
- User-defined capabilities remain routable without vendor-specific code.
- Provider Bridge resolves all supported dynamic adapter types.
- Existing dynamic Web authentication lifecycle remains intact.
- Existing routing/execution behavior remains unchanged outside Provider runtime registration.
- Developer-machine local validation is supplied before this remediation is closed.

## Non-goals

- No ProjectExecutionLoop changes.
- No new scheduler/executor/verifier/recovery engine.
- No Workspace mutation changes.
- No vendor-specific runtime adapter additions.
- No arbitrary plugin execution.

## Return to Phase 25.7

After local validation and merge of this remediation, resume the existing Phase 25.7 Desktop E2E acceptance contract. The Phase 25.7 acceptance request must still be an unprefixed natural-language PROJECT request and must traverse the canonical provider-backed planning and Project execution path.
