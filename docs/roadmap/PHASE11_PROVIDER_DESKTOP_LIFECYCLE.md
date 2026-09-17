# Phase 11 — Dynamic Provider Desktop Lifecycle

## Scope

This milestone moves the Desktop provider surface from hard-coded provider instances to persisted dynamic provider definitions.

## Implemented

- strict Desktop service for `/api/v1/provider-definitions`
- empty-by-default provider UI
- add/edit/enable/disable/remove provider definitions
- first-class Providers navigation
- dynamic WebView creation from configured Web provider endpoint
- local runtime states: idle/loading/ready/error/disconnected
- enabled Web providers are restored into a background runtime at Desktop startup
- an explicit `I am signed in` confirmation is persisted as non-secret provider configuration and reused on startup
- restored WebView controllers are reused when opening the Provider panel instead of creating a second runtime
- Provider panel exposes an explicit Back navigation control
- removal preserves immutable execution history
- hard-coded background provider WebViews removed
- API/Local/Custom definitions remain manageable but do not claim a runtime adapter in this slice

## Authentication Persistence Boundary

The Desktop persists only the boolean authentication confirmation state under provider configuration. Credentials, cookies, tokens, passwords, and other secrets are not read or stored by MYAGENT. The persisted state is used to restore the runtime to `ready` only for an enabled provider whose WebView session is expected to remain available in the native WebView data store.

## Validation

Required local validation on the branch:

- focused provider-definition service tests
- ProviderPanel dynamic/empty-state/back-navigation tests
- AIWebViewManager lifecycle tests
- startup provider runtime restoration validation
- full Desktop test suite
- `flutter analyze`
- `git diff --check`

CI status must be recorded only after executable workflow evidence is available.
