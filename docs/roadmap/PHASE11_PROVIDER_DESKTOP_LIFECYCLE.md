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
- removal preserves immutable execution history
- hard-coded background provider WebViews removed
- API/Local/Custom definitions remain manageable but do not claim a runtime adapter in this slice

## Validation

Required local validation on the branch:

- focused provider-definition service tests
- ProviderPanel dynamic/empty-state tests
- AIWebViewManager lifecycle tests
- full Desktop test suite
- `flutter analyze`
- `git diff --check`

CI status must be recorded only after executable workflow evidence is available.
