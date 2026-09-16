# Phase 11 — Dynamic Provider Desktop Lifecycle

This slice moves Desktop provider runtime creation to persisted dynamic provider definitions.

Implemented: strict provider-definition service, empty-by-default UI, provider add/edit/enable/disable/remove, first-class Providers navigation, dynamic WebView creation, lifecycle states, and removal without deleting execution history.

Only Web providers are opened in this slice. API, Local Model and Custom definitions remain manageable until dedicated runtime adapters exist.

Validation required: focused provider-definition tests, ProviderPanel tests, AIWebViewManager tests, full Desktop suite, `flutter analyze`, and `git diff --check`.
