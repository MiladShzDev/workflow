# Dynamic Provider Runtime Integration

## Boundary

`ProviderRegistry` is the source of truth for user-configured provider definitions. `ProviderManager` remains the runtime adapter registry. `AgentContainer` synchronizes enabled Web definitions into runtime adapters at startup and after provider-definition CRUD mutations.

```text
ProviderDefinition
      ↓
ProviderRegistry
      ↓ sync
ProviderManager
      ↓
DynamicWebProvider
      ↓
ProviderBridge
      ↓
Desktop WebView Bridge
```

## Runtime rules

- Provider IDs are the runtime identity; no hard-coded provider ID is required for dynamic Web instances.
- Multiple enabled Web definitions may coexist, including multiple instances of the same provider type.
- Disabled definitions are removed from the runtime adapter registry and fail closed at execution.
- API, Local, and Custom definitions are persisted but do not receive a runtime adapter until a dedicated adapter contract is implemented.
- A dynamic definition cannot shadow an existing static provider ID. Such a definition remains configured but unavailable for dynamic execution.
- Static built-in providers remain compatible while the runtime boundary is migrated incrementally.

## Credential boundary

`ProviderCredentialResolver` remains the only runtime credential lookup boundary. `DynamicWebProvider` resolves declared credentials immediately before provider use when references exist. Resolved values are ephemeral and are never inserted into provider metadata, execution results, events, or history.

On platforms without a supported native secret store, credential resolution fails closed; no plaintext or environment fallback is used.

## Lifecycle

Provider-definition create/update/enable/disable/delete operations persist metadata first and then synchronize the runtime adapter set. Deleting a provider definition does not delete execution history; task execution evidence remains owned by the existing task/history subsystem.

## Compatibility

The existing static Web providers and `ProviderManager` API remain available. `ProviderBridge` now prefers the configured dynamic runtime boundary when a matching persisted definition exists, and otherwise preserves the existing static-provider path.
