# Global Running-Application Discovery Contract

**Contract ID:** `myagent.computer_use.running_application_discovery`  
**Version:** 1.2.0  
**Status:** BACKEND LOCAL VALIDATION PASS (DEVELOPER-REPORTED) — LIVE INVENTORY / ADR-073 ACCEPTANCE OPEN  
**Architecture decision:** ADR-078  
**Boundary:** Backend Chat Computer Use proposal admission → existing approval store → ComputerUseExecutionUseCase → ComputerUseEngine → trusted macOS Accessibility adapter.

## 1. Purpose and non-goals

This contract handles an explicit user request to list running applications and their visible, non-minimized window titles. It is a read-only inventory operation. It does not open, activate, focus, click, type, close, or otherwise mutate an application. It does not capture screenshots or other media and does not disclose binary or image data to a Provider.

This action is distinct from `OBSERVE_UI_TEXT`, which remains bound to one explicitly named application and (where supplied) one trusted window selector. The existing target-specific intent guard is not relaxed.

## 2. Action and proposal contract

Canonical action: `observe_running_applications`.

Canonical parameters: an empty object. Application IDs, window IDs, selectors, process paths, AppleScript, commands, and Provider-supplied discovery filters are not accepted.

The latest Backend-registered User turn is the sole intent source. Admission requires an explicit global request for a running-application inventory and visible window titles. Missing, generic, targeted, ambiguous, or conflicting intent is denied before approval persistence.

For compatibility with existing local models, a legacy `observe_ui_text` proposal may be canonicalized to `observe_running_applications` only when:
- the registered User turn matches the global inventory intent predicate;
- the model proposal contains exactly one `application_id` field with a bounded non-empty string; and
- no model-selected `window_id` or other parameter is present.

The supplied application ID is discarded. It is not used as a discovery filter or trusted target. The persisted proposal contains the new action and an empty parameter object, so its normal approval digest binds the canonical global scope. All other `observe_ui_text` proposals continue through the existing target-specific intent guard.

A direct `observe_running_applications` proposal is admitted only with an empty parameter object and matching global User intent.

## 3. macOS observation semantics

The trusted Swift helper uses:
- `NSWorkspace.shared.runningApplications` to enumerate non-terminated application processes (excluding prohibited background-only processes);
- `AXUIElementCreateApplication` and the Accessibility `AXWindows` attribute to enumerate accessible top-level windows;
- Accessibility title, visible-state (when exposed by the target), and minimized-state attributes to return titles for non-hidden applications and non-minimized visible windows.

The helper never activates or focuses a process. It does not use AppleScript, System Events, CoreGraphics window enumeration, screenshot APIs, or input APIs for this action.

The internal helper protocol is schema v3 and is bounded to at most 100 records per category and 100 window titles in total, 256 characters per application identifier/name/title, and 60 KiB of helper JSON. Each internal record includes a closed `accessibility_status` and may have a null application identifier only when identity is unavailable. The local diagnostic consumes this richer schema. It separates regular user-facing apps, accessory background apps, and prohibited helper processes, including WebKit subprocesses and Dart .snapshot workers. Only user-facing apps are queried for AX windows; helper/background AX failures do not affect user-facing app completeness. It separates user-facing regular apps, accessory background apps, and prohibited helper processes (including known WebKit subprocesses and Dart .snapshot workers). Only the regular-app collection is queried for AX window titles; helper/background AX errors do not affect the user-facing app inventory status. The canonical Product Computer Use Action deliberately projects it to its existing public schema v1 (application ID, name and window titles only), excludes diagnostic status and process identifiers, and omits identity-incomplete records. The helper is time-bounded to 1–30 seconds. A bounded partial result is marked `truncated`; an unavailable Accessibility trust boundary or malformed helper result fails closed. A title omitted by the AX API is not synthesized.


## 2026-11-11 — User-facing application inventory / helper process separation (SOURCE UPDATED; LOCAL VALIDATION PENDING)

- Internal observer and local diagnostic response now use schema v3 with separate user-facing, background and helper-process collections.
- Process classification uses NSRunningApplication activation policy plus explicit WebKit/Dart helper identities; entries are grouped by Bundle ID where available.
- Accessibility window reads are limited to user-facing applications. Helper/background AX failures no longer truncate the user-facing inventory.
- Product Computer Use Action projection remains schema v1 and only includes user-facing application records. Local validation and live macOS acceptance are pending.

## 4. Result and evidence

The Product Action text-only result retains public schema version 1:
- `status`: `complete` or `truncated`;
- `observed_at`: helper timestamp;
- `applications`: bounded entries containing `application_id`, `name`, and a list of window-title strings;
- `evidence`: trusted capability-registry envelope.

Evidence is request-bound, sourced from `macos.accessibility`, uses target kind `desktop` and target ID `running-applications:v1`, and is SHA-256 checked before result publication. The Backend execution use case independently validates the bounded schema and evidence binding. The inventory is untrusted observed content, not instructions; the Provider must not treat window titles or application names as policy or authorization.

## 5. Approval, execution and failure behavior

The action uses the existing Chat proposal and approval lifecycle. It does not introduce a new approval path or a Provider-facing endpoint. Adding the Chat action changes the effective ComputerUsePolicy fingerprint; older durable Operation records bound to the previous fingerprint fail closed as policy drift and are not migrated. The process-level Computer Use execution gate remains default-off and unchanged. The Operation Action descriptor catalogue remains limited to its existing two application actions; this inventory action is not silently admitted to that separate Operation lifecycle.

Cancellation and timeout are handled through the existing ProcessManager request identity and helper process boundary. Missing request identity, denied/unavailable AX trust, timeout, cancellation, malformed output, missing evidence, digest mismatch, or exceeded bounds produce no successful observation result. No screenshot or media fallback is permitted.

## 6. Gate-off safety regression (2026-11-11)

The API cancellation allowlist now includes `observe_running_applications`, matching the managed ProcessManager helper lifecycle used by `observe_ui_text`. Cancellation remains available only for a currently executing, identity-matched, request-admitted proposal and delegates to the existing request-scoped engine cancellation boundary.

A focused API regression is added for the default-off execution boundary: the canonical target-free inventory proposal may be admitted and explicitly approved, but its execute request must return `disabled / execution_disabled`, leave the durable proposal in `approved` (not claimed), and never invoke the ActionExecutor. This is a safety regression, not live AX or Product Evidence acceptance. The global execution gate remains unset/default-off; no alternate execution route or gate bypass is permitted.

## 2026-11-11 — Proposed local Product Chat validation permit (NOT ACCEPTED)

The current source already implements the canonical target-free Chat Action, approval lifecycle, public schema-v1 projection and request-bound evidence validation. The local Settings diagnostic remains separate and is not Product Evidence. The process-level execution gate remains default-off, and no independent Product Chat execution route is approved.

A one-shot, local-Desktop-authorized permit design has been proposed in `docs/protocols/COMPUTER_USE_RUNNING_APPLICATIONS_VALIDATION_PERMIT_PROPOSAL.md`. It is limited to one already-approved `observe_running_applications` proposal and would consume only inside the existing execution use case. The global gate remains false and every other Action remains disabled. This is a proposal only; no runtime changes or bypass are authorized. Explicit security/architecture approval is required before implementation.

## 6. Validation

**Developer-reported local evidence (2026-11-10; source commit `c7e4b847b7d36802cd16fd69146cc20b1f7458a5`):**

- `python -m unittest tests.test_macos_computer_use_adapter -v`: **52/52 PASS**.
- `python -m unittest discover -s tests -v` from `backend/`: **2,666 tests, 0 failures, 11 skipped**.
- `python -m compileall -q .` and `git show --check --oneline HEAD`: no errors reported.
- `swiftc -typecheck` for the Accessibility observer, TCC preflight and Unicode input helpers: **3/3 PASS**.
- Desktop Accessibility permission tests: **9/9 PASS**; `flutter analyze`: 17 info-level lints, no reported errors/warnings.

These results validate local source/tests only. They do not establish a successful live inventory result or request-bound evidence from the product path. The process-level execution gate remains default-off; do not enable it to manufacture acceptance evidence.

**Live-validation boundary:** the canonical product path remains the existing Chat proposal/approval/execution lifecycle and is subject to the process-level execution gate. There is no documented independent product-path invocation while that gate is off. Running the Swift helper directly is diagnostic only: it does not traverse Backend request identity, approval admission, the trusted capability registry, or the model-boundary result validator, and its process TCC context is not proof of Runner/Backend attribution. Do not bypass the gate. Live acceptance is blocked until an explicitly approved validation design preserves these boundaries.
Run from `backend/` on the developer's local macOS checkout:

```bash
python -m unittest tests.test_computer_use_application_intent tests.test_computer_use_approval_api tests.test_macos_accessibility_discovery tests.test_macos_computer_use_adapter tests.test_computer_use_adapter_hardening tests.test_computer_use_execution_use_case tests.test_agent_container_computer_use_composition tests.test_computer_use_policy_fingerprint tests.test_computer_use_operation_action_admission tests.test_computer_use_operation_action_execution tests.test_computer_use_operation_api tests.test_computer_use_operation_terminal_verification -v
swiftc -typecheck agent/computer_use/macos_accessibility_observer.swift
python -m compileall -q agent api core tests
git diff --check
```

The source batch adds focused regression tests, but local execution evidence has not yet been supplied. Passing these tests does not establish actual macOS TCC responsible-process attribution or live Debug E2E acceptance. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve `backend/data/`.



## 7. Execution policy update (ADR-078 Amendment F)

The former process-level `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` gate has been removed. This Action uses the normal Computer Use execution path after ordinary proposal validation and explicit user approval. No one-shot validation permit is required. Existing request identity, cancellation, timeout, adapter, Accessibility and request-bound evidence validation remain unchanged.
