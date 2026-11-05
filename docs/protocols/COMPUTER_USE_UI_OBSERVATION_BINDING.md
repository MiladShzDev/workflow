# Computer Use UI Observation Binding Contract

**Status:** BATCH 1C CLOSED; IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS; LIVE ACCESSIBILITY OBSERVATION SMOKE PASS; ADR-073 ACCEPTANCE OPEN  
**Scope:** ADR-075 Batch 1C — request-scoped UI target binding and dispatch-time freshness  
**Canonical path:** `ActionProtocol → ActionValidator → ActionExecutor`  
**Runtime gates:** Remain disabled; no macOS/TCC acceptance is implied.

## 1. Purpose

A UI element observed earlier is not automatically a valid target at dispatch time. Batch 1C binds a proposed `CLICK` or `TYPE_TEXT` action to one request-owned Accessibility observation, one exact application/window, one process instance and one uniquely addressable AX element. The Backend re-observes the live UI before dispatch and rejects stale or ambiguous targets.

This contract does not implement a new execution route, adapter router, Browser/Web capability, or approval store. It reuses `ObservationSnapshotRegistry`, the existing `ComputerUseApprovalStore.digest_payload`, and the canonical Action execution path.

## 2. Observation provenance

A successful macOS Accessibility observation now carries:

- `application_id`: exact bundle identifier;
- `window_id`: unique focused-window identity;
- `process_id`: positive OS PID;
- `process_instance_id`: PID plus the process launch timestamp in milliseconds;
- `observed_at`: timezone-aware observation timestamp;
- element `ax_identifier` and `identity_stable` metadata.

The process-instance discriminator prevents a restarted application that reuses a PID from inheriting an earlier binding. If the OS does not provide a launch date, the observation can still be displayed, but it cannot produce an actionable target binding.

## 3. Element identity policy

- Only a non-empty, unique Accessibility `AXIdentifier` is actionable.
- Elements without an `AXIdentifier` retain a path-derived display ID, but `identity_stable=false`; they cannot be bound to a mutating action.
- Duplicate `AXIdentifier` values are ambiguous. The observer gives each duplicate a path-derived display ID and marks each non-actionable; it does not discard the entire textual observation.
- The registry rejects duplicate element IDs and `bind_target` independently requires one matching element and one unique AX identifier.
- A changed/missing identifier, changed role, duplicate match, different process instance, different focused window or expired snapshot fails closed.

AX identifiers are application-provided locators, not globally durable OS object identities. Re-observation and exact uniqueness checks are mandatory; an AX identifier alone is never treated as proof of freshness.

## 4. Immutable target binding

`ObservationTargetBinding` is a frozen Backend value containing:

- `request_id`;
- `observation_ref`;
- `application_id` and `window_id`;
- `element_id`, `ax_identifier`, exact observed role and label;
- `process_id` and `process_instance_id`;
- source observation time and element role;
- observed enabled/focused/editable state and immutable geometry metadata.

`ObservationSnapshotRegistry.bind_target(...)` resolves only a non-expired snapshot owned by the exact request and matching the exact app/window scope. It refuses snapshots without complete process identity and refuses path-only or ambiguous elements.

## 5. Proposal and approval binding

For `CLICK` and `TYPE_TEXT`, the proposal parameters must include the observation reference, exact application/window/element identity and process identity in addition to the action input.

Admission checks:
- `CLICK`: the element was enabled and the approved integer coordinate is the rounded center derived from its observed bounds.
- `TYPE_TEXT`: the element was focused, editable and has an editable AXTextField or AXTextArea.
- both actions: the registry resolves the binding under the current request ID and the submitted PID/instance identity matches the registry.

The API persists the canonical normalized parameter object, including every binding field, through the existing `ComputerUseApprovalStore`. The existing digest therefore covers the exact observation reference and target identity. No second digest or approval store is introduced.

## 6. Dispatch-time freshness

After the durable approval claim and final request/conversation/gate checks, `ComputerUseExecutionUseCase` invokes the trusted target-revalidator before constructing and dispatching the canonical `ActionRequest`. A missing callback, exception, stale snapshot or failed revalidation finishes the claim as a pre-dispatch failure and does not call `ActionExecutor`.

The macOS adapter also enforces the same target binding at its trusted input boundary, preventing direct adapter use without a current request-owned binding. The original snapshot must be complete (not truncated) to prove AXIdentifier uniqueness. It re-observes the exact focused window and requires:
- same app bundle, PID and process-instance discriminator;
- same focused window;
- exactly one current element with the same AX identifier, element ID and role;
- for `CLICK`, the element is still enabled and the approved rounded center coordinate is still exactly derived from its current bounds;
- for `TYPE_TEXT`, the same element is still focused and editable with AXTextField or AXTextArea; the Unicode helper independently verifies the approved PID, process-instance discriminator and exact focused AXIdentifier before posting events.

Only a complete current observation can satisfy revalidation. A truncated, unavailable or unsupported re-observation is not sufficient.

## 7. Security and limitations

- All UI text and labels remain untrusted content; this contract only establishes target provenance and freshness.
- No model-supplied field can grant permission, change the owning request or upgrade an adapter.
- No fallback to coordinates without a binding, path-derived IDs, a different window, another process instance or another element is allowed for `CLICK`/`TYPE_TEXT`.
- The check narrows the time-of-check/time-of-use interval but cannot make Accessibility observation and OS input atomic. The adapter performs a second check immediately before invoking the OS helper. The click AppleScript checks the approved PID before clicking; the Unicode helper checks PID, launch-time process-instance discriminator and exact focused AXIdentifier before posting text. A residual OS scheduling race remains for coordinate-based clicks.
- `TYPE_TEXT` still has an unverified postcondition unless a separate approved observation reads back the resulting content.
- No Browser/DOM source, action router, new adapter selection mechanism or gate activation is included.

## 8. Validation — PASS

Focused local validation was reported from the developer's macOS checkout:

- From `backend/`, the six focused unittest modules listed above ran **150 tests, OK, 0 failures/errors, 1 opt-in real Accessibility smoke skipped**.
- `python -m compileall agent api tests` completed successfully.
- Scoped and working-tree `git diff --check` completed without reported errors.
- `swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift` completed successfully.
- The separately enabled live smoke command `MYAGENT_REAL_ACCESSIBILITY_OBSERVATION=1 python -m unittest tests.test_macos_accessibility_observer -v` then ran **14 tests, OK, 0 failures/errors**, including `MacOSAccessibilityRealSmokeTests.test_textedit_accessibility_observation_returns_text_only_metadata`. The live TextEdit observation returned text-only element metadata and no image/screenshot payload.

The evidence is developer-reported terminal output recorded in `docs/history/VALIDATION_LOG.md`; it was not re-executed by this documentation update. The live smoke proves read-only Accessibility observation in TextEdit with the granted permission. It does **not** prove click/type dispatch, verified action postconditions, packaged-app TCC identity, or ADR-073 end-to-end acceptance.

App Build and release work are out of scope. Computer Use execution gates remain disabled. The residual OS-level TOCTOU interval and unverified TYPE_TEXT postcondition described above remain explicit limitations.
