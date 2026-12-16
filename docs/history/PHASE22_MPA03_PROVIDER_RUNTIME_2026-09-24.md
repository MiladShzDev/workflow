# Phase 22 — MPA-03 Provider Runtime Acceptance — 2026-09-24

## Scope

Manual Product Acceptance Gate MPA-03 initially exposed a real Desktop ↔ Backend request-identity contract defect.

Initial real evidence:
- Provider UI showed openai as Ready.
- A real prompt reached the OpenAI WebView.
- Request lifecycle terminated with Provider request identity mismatch.
- Trace identified the contract mismatch: Backend returned request.request_id; Desktop read request.id.

## Fix

PR #225 — Fix Provider request identity contract
- Squash merge: 4b51f05511d6aff2ae623ab4d31a73a1faede7a7
- Desktop ProviderService.getRequestStatus() now consumes canonical request.request_id.
- Provider service regression tests were aligned to the real Backend response shape.
- Regression coverage rejects the legacy request.id shape.
- docs/protocols/PROVIDER_CONTRACT.md now defines the canonical wire shape.

## Local validation evidence

Developer-machine validation:
- flutter test test/services/provider_service_test.dart → 25/25 PASS
- flutter analyze → PASS; No issues found
- git diff --check → PASS
- flutter run -d macos → PASS; Desktop built and launched
- Real OpenAI request ID: af257027-47d8-49dd-86da-0cf04ffb53a2
- Provider response extraction reached 3/3 stable samples
- Real response length: 532 characters
- PROVIDER RESPONSE received successfully
- EXECUTION COMPLETED EVENT SENT
- /send returned HTTP 200

## Acceptance result

MPA-03 — PASS.

The failure was a real production integration defect and was corrected through a bounded contract fix. No GitHub Actions result is used as acceptance evidence.

Next gate: MPA-04 — Provider Bridge.
