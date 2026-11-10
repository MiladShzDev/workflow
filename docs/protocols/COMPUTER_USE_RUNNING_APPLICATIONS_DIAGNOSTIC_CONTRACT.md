# Read-only Running-Application Diagnostic API Contract

**Contract ID:** `myagent.computer_use.running_application_diagnostic`  
**Version:** 1.3.0  
**Architecture decision:** ADR-078 Amendment C  
**Status:** USER-FACING / HELPER PROCESS SEPARATION IMPLEMENTED — LOCAL VALIDATION PENDING  
**Platform:** macOS only  
**Trust boundary:** local Desktop bearer authentication → dedicated diagnostic route/service → trusted macOS Accessibility observer → local response

## 1. Purpose and strict scope

This contract defines a narrowly scoped diagnostic operation to validate the actual macOS Accessibility inventory observer while the Computer Use process-level execution gate remains default-off.

It is **not** a Computer Use Action, proposal, approval, Operation, or alternate Action-execution route. It does not call `ComputerUseExecutionUseCase`, `ComputerUseEngine.execute`, the Chat approval store, the Operation Action admission/execution lifecycle, or the product TrustedCapabilityRegistry.

The diagnostic endpoint invokes only the existing trusted `MacOSAccessibilityObserver.discover_running_applications` implementation. It returns a local diagnostic result to the authenticated Desktop client. It never forwards the result to a Provider.

## 2. Endpoint and authentication

Proposed endpoint:

`POST /api/v1/computer-use/diagnostics/running-applications`

- The route MUST be mounted under a dedicated diagnostics router, not the Chat approvals router.
- It MUST use the existing `require_local_desktop_client` dependency and its per-launch Desktop bearer token.
- It MUST be unavailable on non-macOS hosts (HTTP 501 or a stable typed unsupported-platform response).
- The request body MUST be absent or an exact empty JSON object. No client-supplied operation, app, window, PID, executable, helper path, timeout, filter, or evidence field is accepted.
- The route MUST NOT be exposed to Provider tools, model function calling, conversation actions, remote clients, or general workspace APIs.
- Desktop UI MUST invoke it only from an explicit user-selected “Read-only Inventory Diagnostic” control. The local bearer token authenticates the Desktop process; it is not itself proof of a human gesture or an Action approval.

## 3. Fixed execution policy

The Backend owns every execution parameter:

- Fixed operation: `discover_running_applications`.
- Fixed scope: all eligible running applications; no caller-selected target.
- Fixed helper: the repository-owned `macos_accessibility_observer.swift` resolved by the existing observer; no caller-selected path or executable.
- Fixed timeout: 10 seconds maximum for this diagnostic route, passed to the observer. The observer's existing 1–30 second validation remains authoritative.
- At most one diagnostic request may run concurrently per Backend process.
- Apply a small server-side cooldown (recommended: 2 seconds) and reject excess requests with a typed rate-limit response.
- Use the existing `ProcessManager` bounded subprocess execution and request-scoped cancellation/cleanup. The diagnostic service MUST create a Backend-generated opaque diagnostic request ID and bind the managed helper process to it; it MUST NOT trust a client-supplied request ID.
- No retries after timeout, cancellation, malformed helper output, or unavailable Accessibility trust.

The 10-second cap, concurrency limit, and cooldown are diagnostic policy and MUST NOT mutate the Computer Use policy fingerprint, Chat action allowlist, durable Operation catalogue, or process-level execution gate.

## 4. Response schema

A successful response is bounded and text-only:

```json
{
  "schema_version": "myagent.running-application-diagnostic.v3",
  "diagnostic_id": "opaque-backend-generated-id",
  "observed_at": "RFC3339 timestamp",
  "status": "complete",
  "truncation_reasons": [],
  "applications": [
    {
      "bundle_id": "com.example.app",
      "name": "Example",
      "window_titles": ["Document"],
      "accessibility_status": "available"
    }
  ],
  "background_applications": [{"bundle_id":"com.example.MenuAgent","name":"Menu Agent"}],
  "helper_processes": [{"bundle_id":"com.apple.WebKit.GPU","name":"WebKit GPU"}],
  "counts": {
    "applications": 1,
    "background_applications": 1,
    "helper_processes": 1,
    "window_titles": 1
  },
  "diagnostic_digest": {
    "algorithm": "sha256",
    "value": "64 lowercase hexadecimal characters"
  }
}
```

The response reuses the observer's established bounds: at most 100 applications, 100 window titles total, 256 characters per returned identifier/name/title, and the helper's 60 KiB JSON ceiling. The route MUST enforce its own serialized response ceiling no greater than 64 KiB.

The helper returns a closed `truncation_reasons` array. Allowed values are `time_budget_exhausted`, `application_limit_reached`, `window_limit_reached`, `application_identity_unavailable`, `accessibility_windows_unavailable`, `response_size_limit`, and `process_category_limit_reached`. A `complete` result MUST have an empty reason array; a `truncated` result MUST have at least one reason. Reasons are coarse categories only and MUST NOT contain application names, bundle IDs, window titles, raw AX errors, or process identifiers. The Backend validates the reason vocabulary and includes it in the diagnostic SHA-256 checksum. Only `complete` and `truncated` may contain validated category entries. Unavailable, timeout, cancellation, malformed JSON, invalid schema, and process-capacity exhaustion return stable typed errors with no partial unvalidated inventory. No PID, executable path, AX element tree, screenshot, media, document content, or arbitrary metadata is returned.

The digest is calculated over canonical UTF-8 JSON of the validated diagnostic payload excluding the digest field itself. It is a local integrity checksum, **not** a capability attestation, product evidence envelope, authorization token, or proof of user approval.

## 5. Data handling and privacy

- The response is returned only to the authenticated local Desktop client and held in UI memory for the current diagnostic view.
- Do not persist the inventory, diagnostic digest, window titles, or raw helper output to the approval store, Operation store, capability registry, conversation history, Provider context, analytics, or ordinary application logs.
- Logs may contain only the diagnostic ID, coarse status, duration, and bounded error code; never application names, bundle IDs, window titles, helper stdout, or raw payload.
- The Desktop UI MUST label the result “Diagnostic only — not Product Computer Use evidence.”
- No network egress to a Provider or external service is permitted.
- Clear the in-memory result when the view closes or the user refreshes the diagnostic.

## 6. macOS behavior

The diagnostic invokes the existing observer and inherits its read-only AX semantics. Each AX query is assigned the remaining global time budget before invocation; the helper checks the deadline between AX reads. The helper records bounded truncation categories so a partial result distinguishes time exhaustion, count/byte ceilings, missing user-facing application identity, and AX window-list access failures. It classifies regular applications separately from accessory background applications and prohibited helper processes; known WebKit subprocess bundle IDs and Dart .snapshot workers are explicitly helper processes. Only regular applications are queried for AX window titles. AX failures in helper/background categories do not affect user-facing application completeness. Each application record carries a closed `accessibility_status`: `available`, `no_windows`, `hidden`, `windows_unavailable`, or `identity_unavailable`. Bundle IDs may be null only for `identity_unavailable`; process IDs and executable paths are never returned. `no_windows` means AX returned no value for `AXWindows`, while `windows_unavailable` means another AX error. Hidden applications are reported without querying their windows. A slow or inaccessible app is not silently treated as a successful complete scan. It MUST NOT activate, focus, launch, close, click, type, scroll, or otherwise mutate any application. It MUST NOT use AppleScript/System Events, CoreGraphics window enumeration, screenshots, OCR, or media fallback.

The helper's own TCC context and the actual process attribution MUST be recorded during local validation. Per-application status is diagnostic metadata only and MUST NOT be interpreted as permission to retry, activate, focus, or interact with the application. A Runner UI status of Granted does not by itself prove that the helper process used for AX reads is trusted. An unavailable trust result fails closed; do not request additional permissions automatically.

## 7. Security separation

The diagnostic route MUST NOT:

- inspect, set, or override `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED`;
- change the process execution gate or call any execution use case;
- create or mutate Chat proposals, approvals, durable Operations, or Action ledger entries;
- call `TrustedCapabilityRegistry.capture_evidence` or register diagnostic output as `ui.accessibility` product evidence;
- add `OBSERVE_RUNNING_APPLICATIONS` to the durable Operation Action catalogue;
- create a generic process-execution API or accept arbitrary helper commands;
- enable any other Computer Use Action.

Diagnostic output is not eligible for `OBSERVE_UI_TEXT`, CLICK, TYPE_TEXT, Operation terminal verification, or any future Product Evidence verifier. Product acceptance still requires the canonical Chat proposal → approval → execution → trusted evidence path under its independently authorized execution policy.

## 8. Required tests

### API and authentication
- Valid local Desktop bearer succeeds on macOS.
- Missing, malformed, and incorrect bearer are rejected.
- Provider/conversation/Action surfaces cannot invoke the route.
- Non-macOS host is rejected.
- Non-empty body, extra keys, target selectors, PID, timeout, executable, and helper path are rejected.

### Fixed scope and isolation
- The service calls only `discover_running_applications` with Backend-owned timeout.
- The service does not instantiate or call `ComputerUseExecutionUseCase`, `ComputerUseEngine.execute`, approval/Operation stores, or the product capability registry.
- The Computer Use execution gate value and policy fingerprint are unchanged before/after diagnostics.
- The durable Operation Action catalogue is unchanged.
- No Action ledger, approval, Operation, or conversation state is created or mutated.

### Process lifecycle and failure
- Backend-generated diagnostic ID is bound to ProcessManager request context.
- Concurrent request, cooldown, timeout, cancellation and process-capacity exhaustion fail closed.
- Invalid JSON, oversized output, malformed schema, invalid strings, duplicate/invalid fields and digest mismatch produce no inventory response.
- Helper unavailable or AX trust denied produces a typed unavailable response without fallback or automatic permission prompt.

### Data protection
- Response bounds and canonical digest are verified.
- No raw inventory or titles appear in logs, persistence, telemetry, or Provider payloads.
- Closing/refreshing the UI clears the displayed result.
- Diagnostic digest cannot be consumed as Product Evidence or an Operation attestation.

## 9. Implemented source surface

- Backend service: `backend/agent/computer_use/running_application_diagnostic_service.py`.
- Dedicated authenticated route: `backend/api/computer_use_diagnostics.py`, registered in `backend/main.py`.
- Desktop HTTP client: `desktop/lib/services/computer_use_running_application_diagnostic_service.dart`.
- Explicit local UI entry: Settings → Running Applications Diagnostic (`desktop/lib/screens/running_applications_diagnostic_screen.dart`).
- The previous diagnostic source was locally exercised by the developer: Backend focused tests 11/11 PASS, Backend compileall completed, Desktop service tests 2/2 PASS, Dart format 4 files/0 changes after formatting, and Flutter analyze reported 17 info-level lints with no errors or warnings.
- Developer-reported live diagnostic returned 43 applications and 4 window titles with `status=truncated`. Aggregate reasons exposed inaccessible AX windows and incomplete identity but did not identify affected applications. Amendment B added per-app Accessibility status; Amendment C separates user-facing applications, background applications and helper processes. Local validation remains pending.


## 2026-11-11 — User-facing application inventory / helper process separation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Internal observer and local diagnostic response now use schema v3 with separate user-facing, background and helper-process collections.
- Process classification uses NSRunningApplication activation policy plus explicit WebKit/Dart helper identities; entries are grouped by Bundle ID where available.
- Accessibility window reads are limited to user-facing applications. Helper/background AX failures no longer truncate the user-facing inventory.
- Product Computer Use Action projection remains schema v1 and only includes user-facing application records. Local validation and live macOS acceptance are pending.

## 10. Acceptance status

Diagnostic acceptance requires the complete API, security, lifecycle, privacy, and local macOS tests above, plus manual confirmation that the actual helper process can read AX without changing application state.

Passing this contract validates only the read-only diagnostic path. It does **not** close ADR-073 live Chat Computer Use E2E, does not prove product Action admission/approval/evidence binding, and does not authorize changing the execution gate.

**Current status:** The diagnostic endpoint and UI have produced live inventories. The latest developer-reported result was 43 applications / 4 window titles / truncated, with aggregate AX window-read and application-identity causes. Per-application Accessibility status is now implemented in source and the local diagnostic schema is v3; local validation and a fresh macOS run are pending. Product-path E2E remains open.


## Amendment C — Process category separation

- Internal helper and local API schema are v3. The response has three disjoint collections: user-facing regular applications, accessory background applications, and helper processes.
- Records are grouped by Bundle ID where available. A normalized name is used only as a fallback grouping key. PID, process-instance ID and executable paths are prohibited from the response.
- AX window enumeration is performed only for user-facing applications. AX failures from background/helper processes do not affect main application completeness. Known WebKit subprocess bundle IDs and Dart .snapshot workers are classified as helpers.
- Category counts and all three arrays are included in the diagnostic SHA-256 digest. The Product Computer Use Action remains on its public schema v1 and consumes only the user-facing applications collection.
- Local validation and a fresh live macOS run are pending; Execution Gate remains default-off.
