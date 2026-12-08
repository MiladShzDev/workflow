## 2026-12-08 — Automatic local installed-application catalog (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

After each Desktop launch, once the authenticated local Backend is ready, Desktop schedules POST /api/v1/computer-use/diagnostics/installed-applications/refresh in the background. The Backend coalesces concurrent refreshes and enumerates bounded application bundles from standard macOS application roots. It reads only bundle Info.plist identity/display-name metadata and keeps the exact name/bundle-ID index in process memory.

This startup inventory is separate from the legacy Running Applications Diagnostic. It does not invoke Accessibility, inspect active windows/window titles, enumerate process contents, read documents, launch apps, write a catalog file, or send app inventory to a Provider. It requires no new TCC permission and does not display a diagnostic page or block the first frame of the Desktop UI. Exact installed names and bundle names resolve to bundle IDs; ambiguous names fail closed. Applications installed outside the scanned roots or beyond the strict scan bounds may not be discovered.

The Settings entry for Running Applications Diagnostic has been removed. The legacy read-only diagnostic route remains isolated and is not used to build the installed-app catalog.

**Validation:** Backend/Flutter tests, formatters, analyzers and a live macOS launch/Computer Use smoke have not yet been run on the developer's local machine. See docs/history/VALIDATION_LOG.md.

---

## 2026-11-14 — Native visual-capture cancellation reservation

The Runner maintains an Operation-scoped capture reservation until the native capture Task exits. A cancellation request signals the Task but does not remove the reservation immediately: ScreenCaptureKit may still be inside an awaited system capture call, and the Task checks cancellation after that await before returning any image. A second capture for the same Operation is rejected while the cancelled Task is still unwinding. The reservation is released only by the Task's completion defer. This prevents overlapping native captures and prevents an older Task from clearing a newer Task's reservation.

Regression coverage: `RunnerTests.testCancelledVisualCaptureRemainsReservedUntilTaskFinishes`.

**Validation:** source and regression test committed; local macOS Runner/XCTest validation pending. This code-level concurrency guard does not establish live Screen Recording TCC attribution or end-to-end acceptance.

---

> **Authority notice (2026-11-13):** This file is a macOS TCC/host acceptance procedure, not a Computer Use contract. Apply [ADR-080](../03_ARCHITECTURE_DECISIONS.md#adr-080--task-level-computer-use-session-and-unified-provider-tool-contract) and the [unified Session Contract](../protocols/COMPUTER_USE_SESSION_CONTRACT.md) for current behavior. Dated references below to legacy feature flags or process-wide default-off gates are historical and must not be reintroduced; per-Operation approval, explicit consent, TCC and Action catalogue controls remain mandatory.

# 2026-11-11 — Dual Observation Runtime TCC acceptance (ADR-076 Batch 2; SOURCE IMPLEMENTED; LOCAL ACCEPTANCE NOT RUN)

The native Visual Capture call now executes inside the macOS Flutter Runner through ScreenCaptureKit. The responsible Screen Recording TCC client is therefore the actual Runner process, not the Backend-launched Accessibility Swift helper. The native method performs a passive `CGPreflightScreenCaptureAccess()` check and fails closed when the Runner lacks Screen Recording permission. It does not prompt; the separate explicit Settings permission action remains the only request path.

The code-level capture scope is deliberately narrow: the Backend-issued consent must bind to one application target; that application must be frontmost; ScreenCaptureKit must find exactly one visible window belonging to it. Ambiguous/multiple windows, a non-frontmost target, TCC denial, unsupported capture or an oversized image fail closed. There is no whole-display fallback, disk write, audio, cursor, video stream or continuous capture.

## ADR-080 Task completion postcondition evidence capture

Task-level completion postconditions use the Backend-launched Swift Accessibility helper's dedicated task_postcondition scope. The helper checks AXIsProcessTrusted(), resolves exactly one running application by bundle identifier, verifies its AX application role, and records schema_version=1, PID plus launch-date-derived process-instance identity. For application_focused, a non-frontmost target is reported false; when the target is frontmost, its AX focused window must also be readable. It re-resolves the bundle identifier after observation and rejects process-instance drift. It never activates or focuses the target application and does not use osascript / System Events for Task postcondition evidence.

The helper is launched as /usr/bin/swift by the Backend ProcessManager. AXIsProcessTrusted() is a check in that helper's process context; it is not proof that macOS attributes the grant to MyAgent Runner. During Debug acceptance, record the actual responsible client shown by macOS and keep this attribution gate open until verified. This Task-completion path is distinct from the separate explicit System Events Automation probe and other Operation-level Apple Events usage.
## Required developer macOS acceptance

1. From the source checkout, run the Debug Runner and record its bundle identifier and process identity.
2. In MyAgent's permission settings, explicitly request Screen Recording permission for the Runner if it is not already granted. Confirm the macOS Privacy & Security → Screen Recording entry identifies the same Runner.
3. Verify AX Accessibility independently. With AX denied and Visual consent/TCC granted, Visual Capture may still produce one local frame; with Screen Recording denied and AX trusted, AX observation must still complete. Neither modality may auto-fallback to the other.
4. Create an Operation with exactly one application target and a Visual Capture request hint. Verify the approval card's Visual Capture checkbox starts unchecked. Approve without checking it and confirm no native capture call occurs. Approve a fresh Operation with the checkbox checked and verify the consent record is bound to the exact Operation and original proposal digest.
5. Verify the capture succeeds only when the approved application is frontmost, exactly one visible window is found, the Runner's Screen Recording TCC is granted, and the Operation deadline remains active; Desktop must not invoke native capture once the deadline has less than one second remaining.
6. Verify multiple visible windows, a different frontmost application, TCC denial/revocation, expired Operation, request cancellation and malformed/oversized PNG fail closed. Confirm request cancellation clears AX snapshots and visual evidence and the 30-second TTL expires retained bytes.
7. Confirm image bytes never enter Provider requests/context, conversation history, Action results, telemetry, ordinary logs or disk. Only the opaque evidence reference, digest, target and lifecycle metadata may be returned.

TCC grants remain platform permissions, not MyAgent consent. Visual Capture requires both Backend-verified per-Operation Desktop consent and Runner Screen Recording TCC. AX Accessibility remains independent. No TCC database editing, grant inference, permission bypass, whole-display scope expansion or Provider image disclosure is permitted.

**Validation status:** source and focused test files are committed; no tests, formatters, analyzers or native build have been run here. The developer must perform the commands and live Debug macOS acceptance recorded in `docs/history/VALIDATION_LOG.md`.
---

## ADR-078 Amendment A — Read-only inventory diagnostic (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The local Desktop diagnostic is available in source as Settings → **Running Applications Diagnostic**. It calls:

`POST /api/v1/computer-use/diagnostics/running-applications`

The route is mounted separately from Chat approvals and uses `require_local_desktop_client`. It accepts no request body or exactly `{}`, uses a Backend-owned 10-second timeout, a Backend-generated ProcessManager request identity, one active request and a two-second cooldown. The response is bounded text-only data with a diagnostic-only SHA-256 checksum and `Cache-Control: no-store`.

The UI labels the result as diagnostic-only and holds it in the current view's memory. It is not Product Evidence and is not sent to a Provider. The route/service do not call the Computer Use execution use case/engine, approval or Operation stores, or TrustedCapabilityRegistry.

**Validation status:** Backend and Flutter focused tests have been added but have not yet been run locally. Do not claim live inventory success until the local Backend tests, Flutter tests/analyzer, and actual Debug macOS invocation are performed. Helper-process TCC trust/attribution must be verified separately from the Runner UI status. Diagnostic acceptance does not constitute ADR-073 Chat Computer Use E2E acceptance. Keep the execution gate default-off.

Historical diagnostic constraints are retained in ADR-078 Amendment A in `docs/03_ARCHITECTURE_DECISIONS.md`.

---

## ADR-078 Amendment A — Read-only inventory diagnostic (implementation pending)

The approved design adds a separate local-Desktop-authenticated diagnostic route:

`POST /api/v1/computer-use/diagnostics/running-applications`

This route is not implemented yet. Do not call a guessed endpoint or invoke the Swift helper directly as a substitute for product-path acceptance.

When implemented, it must:
- be invoked only from an explicit local Desktop diagnostic control;
- call only the existing read-only running-application observer with a Backend-owned maximum 10-second timeout;
- use the local Desktop bearer authentication and a Backend-generated ProcessManager request identity;
- enforce one concurrent request and a short cooldown;
- return bounded text-only inventory and a diagnostic-only SHA-256 checksum;
- keep inventory out of Product Evidence, approvals, Operations, conversation history, Provider context, telemetry and ordinary logs;
- leave the process execution gate, Action allowlist, Durable Operation Action catalogue and TCC permissions unchanged.

The helper's actual TCC trust/attribution must be verified separately from the Runner UI status. Diagnostic acceptance does not constitute ADR-073 Chat Computer Use E2E acceptance. See `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_DIAGNOSTIC_CONTRACT.md`.

---

## 2026-11-10 — Developer-reported Debug Runner permission evidence

The developer reports the following local results for the source checkout launched with `flutter run -d macos`:

- `flutter test test/macos_accessibility_permission_service_test.dart`: 9/9 passed.
- `flutter analyze`: 17 info-level lints; no errors/warnings in the supplied output.
- Debug app built/launched and exposed the Dart VM Service. Flutter also printed `Failed to foreground app; open returned 1`; this remains an unresolved foregrounding warning.
- The in-app Computer Use Permissions screen reports Accessibility **Granted**, Screen Recording **Granted to MyAgent Runner**, and Automation confirmed because System Events responded.

This closes the developer-reported Runner UI permission-status check for this Debug session. It does not prove live global inventory execution, Backend helper responsible-process attribution, or ADR-073 E2E acceptance. Screen Recording is not required by the text-only observation/inventory design; its presence as Granted is not a dependency, does not authorize a screenshot operation, and does not permit screenshot/media disclosure or fallback. Keep the execution gate default-off.

---

> **2026-11-08 — Debug app identity and in-app Accessibility request (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING):** The Debug app bundle identifier is now `dev.miladshz.myagent` (RunnerTests: `dev.miladshz.myagent.RunnerTests`). The Runner signing identity is configurable through `MYAGENT_MACOS_SIGNING_IDENTITY`, defaulting to ad-hoc (`-`) so a Developer ID certificate is not required for local Debug use. Ad-hoc signing still has a CDHash-specific designated requirement and therefore does **not** guarantee TCC consent continuity across rebuilt binaries. A persistent locally trusted code-signing identity can be selected in the Xcode build setting for improved continuity; no certificate or Developer ID identity is created by this change. MyAgent Settings now exposes an explicit native Accessibility request using `AXIsProcessTrustedWithOptions` and a status refresh. The request only asks macOS; it does not grant consent. Flutter/macOS local tests, the actual Debug build, the TCC prompt, and responsible-process attribution remain developer validation steps. Keep execution disabled.
>
undefined> **2026-11-05 — Debug-only scope correction:** User clarified that the target is the source checkout running via `flutter run -d macos`; Release/package build and codesign acceptance are out of scope. Debug starts the Backend as a separate source process, so TCC responsible-process identity must be established from the actual privacy prompts and process chain. The Flutter manifest test was developer-reported **1/1 PASS**; this validates source declarations only, not TCC grants or real OS execution.
>
> **2026-11-05 — Apple Events entitlement alignment (SOURCE UPDATED; LOCAL VALIDATION PENDING):** Debug/Profile and Release now declare the sandboxed `com.apple.security.automation.apple-events=true` entitlement alongside the existing `NSAppleEventsUsageDescription`; the Debug-only temporary Apple Events exception has been removed. A Flutter manifest regression now checks both configurations. This is a declaration fix only: it does not grant TCC consent, prove the responsible process identity, or establish Accessibility permission. The current project config still uses the placeholder bundle identifier `com.example.desktop`; the Xcode project also contains ad-hoc signing configuration (`CODE_SIGN_IDENTITY = "-"`). A stable production bundle identifier and Developer ID signing identity must be supplied/confirmed before TCC identity acceptance. Do not enable execution.
>
> **2026-11-04 — Batch 5 source/validation update:** Screenshot/window capture routes and capture-service composition are retired; the text-only Accessibility observer remains. The legacy `READ_SCREEN` action is rejected. Focused Backend validation at `cad6f5d5d646b3a9f161a6ce6384a70196ad3775` is developer-reported as 100 passed / 2 skipped, with compileall and diff-check clean. This does not establish packaged-app TCC acceptance. Keep both Computer Use feature gates disabled.

> **2026-11-04 — Batch 4 source update / targeted observer validation:** The source now contains a real macOS Accessibility text-observation path via `OBSERVE_UI_TEXT`; the local developer reports the focused observer suite passed (5 passed, 1 opt-in skipped), and the separate opt-in TextEdit smoke run passed 6/6. This does not establish packaged-app TCC acceptance. Verify Accessibility permission with the actual signed Debug app/Backend and target process during the packaged macOS acceptance steps below. Screen Recording remains outside the text-only observation path. Full macOS build/TCC and end-to-end acceptance remain pending; feature gates stay disabled.

# Computer Use macOS text-only acceptance runbook

**Architecture:** ADR-073 — Text-Only Computer Use Interaction Boundary
**Status:** Batch 2H / ADR-073 live Debug TCC and E2E acceptance pending; ADR-078 global running-application inventory has developer-reported Backend local validation PASS, while live product-path inventory/evidence acceptance remains OPEN.
**Important:** this runbook replaces the prior screenshot/Screen Recording/Local Ollama vision acceptance sequence.

## Scope and security boundary

Computer Use controls applications and the operating system locally. The selected model exchanges only text and structured text with the Computer Use runtime. The model must never receive screenshots, image/audio/video bytes, Base64 media, binary attachments or multimodal payload references.

Local Accessibility/UI Automation/OCR may inspect the UI. The result returned to the model must be bounded, sanitized text/structured text. If a UI cannot be observed textually, the operation must return an explicit unsupported/unavailable result; it must not fall back to a screenshot.

## Permission principles

- **Current Debug identity:** the app uses `dev.miladshz.myagent` as its canonical bundle identifier. The default Debug signing identity remains ad-hoc (`-`); this avoids a Developer ID requirement but its designated requirement can be CDHash-specific. A persistent local signing identity is the route to better TCC continuity, not a prerequisite for testing the in-app Accessibility prompt. Do not claim stable TCC identity across ad-hoc rebuilds. Do not guess a production bundle identifier or signing team.
- **Automation entitlement:** both Debug/Profile and Release now declare `com.apple.security.automation.apple-events=true` with the existing `NSAppleEventsUsageDescription`. The previous Debug temporary exception was removed. This only declares the sandbox capability; the user must still grant Automation consent to the signed app in macOS Privacy & Security.
- **Accessibility runtime:** the Swift observer calls `AXIsProcessTrusted()` and returns an unavailable observation when trust is absent. MyAgent's native Flutter bridge now exposes a status check and an explicit user-triggered `AXIsProcessTrustedWithOptions` prompt from Settings. The prompt must be initiated by the user and does not grant permission automatically. The Batch 2H helper remains a separate diagnostic process; its trust result does not prove trust for MyAgent or the external Debug Backend. Confirm the exact responsible app shown by macOS.

- **Automation / Apple Events:** required only for the actual automation APIs used by the final adapter (for example System Events via Apple Events). Verify the responsible signed app and declared usage description.
- **Accessibility:** required only if the final implementation uses macOS Accessibility APIs and macOS requests/grants that permission. Verify the actual responsible app and target process behavior.
- **Screen Recording:** not part of the target Computer Use design after screenshot capture is removed. Do not request or require it for text-only Computer Use. If another independently scoped feature still needs it, document that separate feature and permission boundary explicitly.
- **File access:** do not add broad filesystem entitlements. Any explicitly supported text import must use a user-mediated file picker or a narrowly scoped authorized path.
- **Release distribution:** Debug/Profile entitlements do not prove Release acceptance. Review Developer ID/direct distribution versus Mac App Store requirements separately; do not broaden temporary Apple Events exceptions without an explicit distribution/security review.

## Preconditions before running this acceptance

The source migration must first be complete:
- Flutter screenshot/image-file ingress controls and capture-service methods removed; the bounded text-file upload service exists but is not yet wired to the main Chat picker.
- Screenshot/window capture routes and capture-service composition retired; text disclosure review APIs remain only for the retained text-ingress contract. Ollama image attachment delivery has already been removed.
- `READ_SCREEN` is not supported by the adapter/policy allowlist and is rejected fail-closed; its enum identifier remains for wire compatibility.
- Target-specific text observation is implemented through `OBSERVE_UI_TEXT`; it reads only the target application's unique `AXFocusedWindow`, even when MyAgent is frontmost during the explicit approval interaction. Global running-application inventory is a separate target-free `OBSERVE_RUNNING_APPLICATIONS` action using `NSWorkspace` + `AXUIElement`; it returns only bundle IDs, application names and bounded non-minimized window titles, with no process IDs. Observation does not activate or focus the target app. It rechecks the same application process and focused-window identity after traversal, and fails closed on missing/ambiguous identity or focus drift. A requested window must uniquely match that application-focused window. Input dispatch remains separately constrained by the existing frontmost-target and immediate target-revalidation checks. Unsupported observations must fail closed.
- Process actions remain disabled unless their executable/argument allowlist and resource boundaries have passed review.
- Backend execution remains disabled by default. The exact local operator opt-in may be used only for controlled developer validation on macOS; it is not product acceptance and cannot be supplied through Provider/API input. Keep the opt-in unset for ordinary use until this runbook and all other ADR-073 acceptance gates pass.

## Batch 2A — Screen Recording TCC status and explicit request

- **Short-window UI behavior:** Computer Use Permissions is vertically scrollable. Do not treat controls below the initial viewport as missing; scroll the page to reach Automation and the final status controls. A widget regression covers a 900×600 logical-pixel viewport and guards against RenderFlex overflow.

- The MyAgent Runner process exposes passive Screen Recording status through CoreGraphics `CGPreflightScreenCaptureAccess()`. This query runs inside the actual Runner process and does not display a permission prompt.
- The Computer Use Permissions screen exposes a separate user-triggered request using `CGRequestScreenCaptureAccess()`. It is never invoked during startup, screen load, refresh, Backend requests or Provider execution.
- The UI reports this grant separately from Accessibility and Automation. A Screen Recording grant is only an OS capability: it does not constitute consent to capture a particular app/window or authorize any ComputerUseOperation.
- This sub-batch does not implement capture, store image bytes, or send images to any Provider. The visual capture path remains unavailable until Batch 2B and exact Operation-consent integration are complete.
- Local verification is mandatory from the Debug source checkout:
  ```bash
  cd desktop
  flutter test test/macos_accessibility_permission_service_test.dart
  flutter analyze
  flutter run -d macos
  ```
  In the running MyAgent app, inspect the passive status, request permission only with the explicit button, complete the macOS system flow, then refresh. Confirm the responsible client is MyAgent Runner and that refreshing does not prompt. Preserve the complete output; no local validation is claimed by source changes alone.

## Local Debug validation sequence (authoritative target)

**Scope restriction:** Computer Use acceptance is performed only while running the source checkout with `cd desktop && flutter run -d macos`. Do not make Release builds, distribute an app bundle, or treat `flutter build macos` / codesign inspection as a prerequisite or acceptance target for this work. Flutter's Debug runner is launched by `flutter run`; the relevant identity is the actual running Debug process and its runtime bundle metadata. Preserve complete output.

### 1. Static and automated checks

From the repository's established working directories, run the focused tests for:
- Computer Use action protocol/schema and policy;
- approval store, digest, identity binding and one-time execution;
- execution coordinator, cancellation, timeout and terminal fencing;
- macOS adapter application discovery, keyboard/pointer operations and textual observation;
- MIME allowlist and rejection of image/audio/video/PDF/binary payloads;
- API and Flutter Chat proposal/approval/result flows;
- regression proving no model-facing request or result schema accepts media fields.

Then run the relevant full Backend and Flutter suites, formatters, analyzers, compile checks and `git diff --check`. Do not infer success from CI alone.

### 2. Build and inspect the actual Debug app bundle

Debug-only scope: Developer ID signing is not required for this local acceptance. The canonical Debug bundle identifier is `dev.miladshz.myagent`. The default signing identity is ad-hoc; for repeatable TCC identity across rebuilds, install and select a persistent local code-signing identity using the `MYAGENT_MACOS_SIGNING_IDENTITY` build setting. Do not treat ad-hoc CDHash identity as stable across changed binaries. This runbook does not require a Release build or distribution signing.

After build, capture these outputs from the exact .app that will be tested:

```bash
/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' \
  "build/macos/Build/Products/Debug/desktop.app/Contents/Info.plist"
codesign -dv --verbose=4 \
  "build/macos/Build/Products/Debug/desktop.app" 2>&1
codesign -dr - \
  "build/macos/Build/Products/Debug/desktop.app" 2>&1
codesign -d --entitlements :- \
  "build/macos/Build/Products/Debug/desktop.app" 2>&1
codesign --verify --deep --strict --verbose=2 \
  "build/macos/Build/Products/Debug/desktop.app"
```

Record the Debug `Identifier`, `TeamIdentifier`, designated requirement and effective entitlements. A source plist alone is not proof of the built bundle's effective entitlements. Release acceptance is outside this Debug-only batch.

Build the macOS Debug app using the project's current documented command. Inspect the built bundle's Info.plist and signed entitlements, not only source files. Confirm:
- App Sandbox remains enabled where required.
- Only the minimum Automation/Apple Events and/or Accessibility permission declarations required by the final implementation are present.
- No Screen Recording permission is requested for the text-only Computer Use path.
- No broad filesystem or arbitrary automation entitlement was introduced.

### 3. TCC and real application-control acceptance

Before the interactive checks, type-check and run the Swift helper, then run the Python wrapper from `backend/` in the same launch context used for the source Backend:

```bash
/usr/bin/swiftc -typecheck agent/computer_use/macos_tcc_preflight.swift
/usr/bin/swift agent/computer_use/macos_tcc_preflight.swift
```

```bash
python -m agent.computer_use.macos_tcc_preflight
```

It reports Accessibility trust for its Swift helper process and diagnostic parent-process metadata. A `true` result proves trust only for the helper's process context; parent metadata is not proof of macOS responsible-code attribution. If invoked through Python, the parent may be Python.app rather than MyAgent. It deliberately reports `automation_status: not_checked`: Apple Events permission is target-specific and must be verified against the actual System Events interaction and the responsible app shown by macOS. Do not treat helper trust as acceptance of the packaged Debug app. Only when intentionally requesting the macOS Accessibility prompt, run:

```bash
python -m agent.computer_use.macos_tcc_preflight --request-accessibility
```

This option is interactive and must be invoked only by a developer/user deliberately initiating permission setup. It is not called automatically by Chat, Provider output, Backend request handling or an Action.

1. Inspect the actual Debug app bundle identifier, TeamIdentifier, designated requirement and effective entitlements using the commands above. Then launch MyAgent from the source checkout with `cd desktop && flutter run -d macos`; start the source Backend using the established Debug procedure.
2. Start a Chat request with Computer Use enabled and exactly one selected Provider/model.
3. Request the global `observe_running_applications` inventory. Confirm the proposal is target-free after Backend canonicalization, the model-selected `application_id` is discarded, and the result contains only application bundle IDs, names and bounded non-minimized window titles. Confirm no application is activated and no screenshot/media is produced. If AX trust is unavailable, the action must fail closed.
4. Exercise a harmless, explicitly approved launch/focus operation against an explicitly selected test application; record the exact macOS TCC responsible app/prompt and whether Automation permission is requested.
5. Exercise Unicode text input against a disposable TextEdit document; verify the exact requested text appears in the document with a fresh `OBSERVE_UI_TEXT` result. A unique AXIdentifier is preferred; if TextEdit exposes no AXIdentifier, only a unique focused/editable AXTextField or AXTextArea may use the request-bound focused-window tree path for `TYPE_TEXT`. The same process instance, window, element path, role, label, focus and editability must be revalidated immediately before dispatch. This path fallback is not available to `CLICK`.
6. Exercise click and key input separately against explicitly approved disposable UI targets; verify the actual visible effect independently.
7. Exercise target-specific `OBSERVE_UI_TEXT` separately. Confirm the model-facing result contains only bounded textual/structured-text data and no screenshot, image bytes, Base64 media or binary reference.
8. If Accessibility/Automation permission is denied or revoked, confirm the operation fails closed with an actionable error and does not switch to screenshot capture or another Provider.
9. Approve and reject separate actions. Confirm each approval is bound to the exact canonical action digest and that rejection produces no OS side effect.
10. Exercise cancellation, timeout, duplicate request/idempotency and terminal cleanup. Confirm uncertain outcomes are reported as unknown rather than replayed.
11. Confirm no process action can execute an unlisted executable, shell command, out-of-scope working directory or unbounded process.

### 4. Evidence to return

Provide:
- macOS version, live Debug process PID/path and runtime bundle identifier;
- exact commands and complete output for focused tests, full relevant suites, formatter/analyzer/compile/diff checks and macOS build;
- inspected Info.plist and signed-entitlement summary;
- which Automation/Accessibility prompts appeared and the responsible app shown in System Settings;
- test application and harmless operations exercised;
- sample sanitized text-observation result (with sensitive content removed);
- confirmation that no media field/bytes crossed the model boundary;
- approval/rejection, cancellation, timeout and fail-closed results.

Do not include private screen content, credentials, tokens or sensitive application data.

## Explicit Automation permission probe (Debug, user initiated)

The Computer Use Permissions screen exposes a separate **Request Automation access** control. It is not a passive status query: selecting it sends exactly one fixed, read-only Apple Event from the MyAgent Runner process to the System Events application, requesting only its application name. The script is hard-coded in AppDelegate.swift; Flutter/provider input cannot supply AppleScript, an application identifier, or an event payload.

Expected result mapping:
- **authorized**: System Events returned the exact application name. This proves the tested Apple Event succeeded for the current MyAgent process identity.
- **denied**: macOS returned Apple Event not permitted (-1743); review the MyAgent entry under Privacy & Security → Automation.
- **unavailable**: System Events could not be resolved/launched (-600 or -10814); this is not a grant.
- **error**: any other script construction, execution, or response mismatch; this is not a grant.

The control is disabled while the request is in flight. No Apple Event is sent at app startup, on screen load, during refresh, or from Backend/provider/action execution. There is no arbitrary script bridge, shell/osascript subprocess, UI interaction, or mutation. The operation may cause macOS to display its native Automation prompt. The result is not persisted as a durable grant: re-run the explicit check after changing the TCC decision or rebuilding the app.

This probe establishes only the harmless System Events name-read operation. It does not prove authorization for other target applications, Accessibility trust, actual computer-control actions, or ADR-073 E2E acceptance. Ad-hoc Debug signing may change TCC identity across rebuilds.

## Acceptance status

The previous image capture/Ollama vision procedure is obsolete for Computer Use. Acceptance is Debug-only via `flutter run -d macos`; Release/package builds are explicitly out of scope. The Batch 2H preflight helper is diagnostic-only and does not complete acceptance. Do not infer a process-wide execution gate from this historical checklist. Current acceptance is per Request/Operation: exact approval, Backend Action admission, native TCC attribution, deadline/cancellation and independently verified application effects must all pass. The production durable Action catalogue remains the authority for which Actions are available.
