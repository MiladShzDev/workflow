# Dynamic Provider Desktop UI

## Scope

The Desktop provider surface consumes persisted dynamic provider definitions instead of maintaining a hard-coded provider list.

A fresh installation may therefore contain zero provider WebViews.

## Lifecycle

Provider definitions are loaded from:

`GET /api/v1/provider-definitions`

For Web providers, the Desktop creates a WebView only after the user selects the configured provider. Runtime state is represented locally as:

- `idle` — configured but not opened
- `loading` — WebView/controller initialization in progress
- `ready` — controller and provider bridge registration succeeded; Web interaction calibration is shown separately until a valid behavioral profile exists
- `error` — controller or provider registration failed
- `disconnected` — runtime was explicitly disconnected

The WebView is the Provider interaction surface. MYAGENT does not impose a login requirement; if the remote Provider itself requires login, the user may complete it inside the WebView. MYAGENT does not store credentials in provider metadata.

## Management

The Desktop UI supports:

- list configured providers
- add provider definition
- edit display name and endpoint
- enable/disable
- remove provider definition
- open a Web provider in an embedded WebView
- calibrate Web Provider interaction by sending one real message inside the embedded WebView
- execute a prompt through the existing Provider API/request lifecycle

Removing a provider definition does not delete immutable execution history.

## Runtime boundary

Only Web provider definitions are opened by the current Desktop slice. API, Local Model and Custom definitions can be persisted and managed but require their dedicated runtime adapters before execution.

Provider definitions remain data; they do not introduce executable plugin code.

## Security

- Provider metadata contains no secret values.
- Credential references remain under the existing SecretStore boundary.
- Provider output continues through the canonical ProviderBridge/ResponsePipeline/Action validation path.
- A system-generated behavioral interaction profile is persisted with the Provider definition after calibration and passed to `AIWebViewManager`/`WebViewBridgeService`.
- Newly created Web Providers cannot execute automatic requests until calibration succeeds; the runtime fails closed before a valid profile exists.
- Provider ID and endpoint domain are never used to select a Web interaction adapter.
- WebView registration remains owned by `AIWebViewManager`.
- Hard-coded built-in provider runtime creation is removed.
