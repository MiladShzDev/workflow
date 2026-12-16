# Runtime Provider Credential Resolution

## Purpose

Provider definitions contain only non-secret metadata plus opaque `secret_refs`. Runtime credential resolution is the only boundary that turns those references into ephemeral credential values for an active provider operation.

## Contract

1. Resolution requires an enabled `ProviderDefinition`.
2. Only references explicitly present in `provider.secret_refs` are requested from `SecretStore`.
3. Missing credentials fail closed.
4. Secret-store implementation failures are translated to a stable, non-secret `ProviderCredentialResolutionError`.
5. Resolved values are held only in an ephemeral `ResolvedProviderCredentials` value and must not be persisted, serialized, logged, or added to task history/action results.
6. Multiple provider instances remain isolated because references are stored per provider definition.
7. Provider removal may delete credentials only when ownership is known to be exclusive; shared-reference cleanup requires coordination by the caller.
8. There is no plaintext, environment-variable, or shell fallback.

## Runtime integration

`ProviderCredentialResolver` is provider-agnostic. Provider adapters receive resolved credentials only at operation time. The resolver does not choose an adapter, execute a provider, or mutate provider metadata.

Production construction should inject the platform SecretStore created by `create_platform_secret_store()`. Tests should inject `InMemorySecretStore` or another deterministic fake.

## Security boundary

Secret values must never appear in provider JSON, API metadata responses, logs, exception messages, execution evidence, or audit/history records. Any provider adapter that cannot preserve this boundary must fail closed rather than exposing credentials.
