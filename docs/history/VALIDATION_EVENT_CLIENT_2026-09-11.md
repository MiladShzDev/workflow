# EventClient Contract Hardening Validation — 2026-09-11

## Implementation

Desktop `EventClient` was hardened to fail closed when publishing execution events:

- request timeout is bounded to 5 seconds;
- non-200 HTTP responses are rejected;
- the decoded response must be a JSON object;
- the application-level `success` field must be exactly `true`;
- the HTTP client is injectable for deterministic tests.

Implementation commit: `26ee051fb89d39625cc6abe585e0e252b0286a2d`.

Dart compatibility/test fixes:
- `Uri.parse(...)` endpoint declaration changed from `const` to `static final`;
- event test request inspection was corrected to use `http.Request` because `BaseRequest` has no `body` getter.

Fix commits:
- `4143b9048e0689a24fef50f02ee7b5923b7c6afe`
- `bf8d7f17bcd30232c5445c4c12c888c1337714e0`

## Validation Evidence

Local Desktop validation:

- `flutter test test/services/event_client_test.dart` — **4/4 passed**
- `flutter test` — **75/75 passed**
- `flutter analyze` — **passed** (`No issues found!`)
- `git diff --check` — **passed** (no output)

The full Desktop suite therefore passed after the EventClient contract hardening and compatibility fixes.

## Contract Impact

No backend API, provider protocol, request lifecycle state, execution protocol, or Workspace contract was changed. The change is limited to Desktop-side response validation at the existing event-publish boundary.
