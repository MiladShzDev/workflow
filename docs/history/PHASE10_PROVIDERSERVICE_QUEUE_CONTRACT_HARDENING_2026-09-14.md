# Phase 10 — ProviderService Queue Contract Hardening — 2026-09-14

## Status
Complete and locally validated.

## Concrete repository gap
`ProviderService.sendPrompt()` previously validated that the decoded response was object-shaped but did not enforce the queue-level application contract. An HTTP 200 response containing `success: false` could therefore be returned to the caller as though a request had been queued. Missing or malformed `request_id` values were also not rejected at the queue boundary.

## Implemented
- `ProviderService.sendPrompt()` now requires `success === true`.
- Application-level rejection is surfaced as an exception and does not become a successful queue result.
- `request_id` is required to be a non-empty `String`.
- `sendPromptAndWait()` reuses the validated queue contract and does not begin polling after rejection.
- Regression coverage was added for application-level rejection, missing `request_id`, and malformed `request_id` types.
- `docs/protocols/PROVIDER_CONTRACT.md` records the fail-closed queue contract.
- No backend API endpoint, request lifecycle state, execution protocol, or Workspace boundary was changed.

## Commits
- Implementation: `476365e60f4f38312fdcb21ebcf730731431f47a`
- Regression tests: `0b6d3a018ceb5ec42c7ae7990b0c0b12f19aed4b`
- Contract documentation: `1fe6e5f245fc329955764cdbf25392b628822d45`

## Local validation evidence
Executed by developer on 2026-09-14:

```text
flutter test test/services/provider_service_test.dart
00:01 +18: All tests passed!

flutter analyze
Analyzing desktop...
No issues found! (ran in 1.1s)

git diff --check
(no output)
```

Result: focused ProviderService **18/18 passed**; `flutter analyze` passed; `git diff --check` passed.

## Phase impact
This is evidence-backed Phase 10 Desktop service-boundary hardening. It does not introduce a new Slice or backend protocol. The canonical Task API / RequestWorker / ExecutionEngine lifecycle remains unchanged.
