## 2026-12-16 — CU-J.4 operation target-binding reference integrity (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Tightened the `operation_binding_v1` target contract: backend-issued semantic/visual references must carry exactly 64 lowercase hexadecimal digest characters; reference family must match `target_kind`; application identity must match the bounded bundle-style grammar. Regression coverage rejects truncated/uppercase digests, semantic/visual kind swaps and invalid application IDs. Commits: `ae5123b01cf1f154d7e63149c696af29cce4a47c`, `d2abee5ab4f398783d46014fa8777d82813e75b0`. Production Action authorization remains Launch/Focus only. Latest local validation pending; CU-J.4 remains PARTIAL.

---
## 2026-12-16 — CU-J.4 ActionDescriptorSpec registration hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

A bounded catalogue-contract increment now validates the ActionDescriptorSpec risk enum, requires target_parameter to be declared (except $self), rejects empty parameter schemas, and validates tuple members before duplicate detection so malformed/unhashable values fail closed with ValueError. Regression cases cover invalid risk values/types, missing target parameters, and malformed precondition/prerequisite/capability tuples. Production authorization is unchanged (Launch/Focus only); candidate semantic CLICK, Tab-only PRESS_KEY and approved TYPE_TEXT remain gated. Source/test commits: c315133b3c9dbf771cf61ef61e5e58a41d432914, a08e760bde8255494109911d03f883938400b221, 95dceab7f5d14dd838d9964fb67f64250eef08b4, 1990f7c85c15ea1fcff2972cf6f1db3181e7793a. Local validation remains pending; CU-J.4 remains PARTIAL.
## 2026-12-16 — CU-J.4 validation checkpoint at `2f5092879f221b7c05a71e43184bd99f3171eadf`

Developer-reported local validation:
- Ruff: one remaining `TRY004` finding at the approved-text resolver guard (`ValueError`).
- Pytest across descriptor builder, Operation action admission, Operation action execution and macOS native input: **99 passed, 1 warning, 7 subtests passed** in 0.34s.
- `compileall`: no diagnostics.
- `git diff --check`: no diagnostics.

The resolver's unavailable state is a trusted dependency/configuration failure, not invalid caller input. Preserved the established `ValueError("approved_operation_text_resolver_unavailable")` contract and added a narrowly scoped `noqa: TRY004` rationale. Source commit: `d1c63fa37c3445b30e8e7405f571de12cede105d`. The updated Ruff result and current-checkout validation are pending; the 99-test result applies to the preceding checkout. CU-J.4 remains PARTIAL pending clean revalidation and live macOS/TCC plus full Desktop↔Backend E2E.

---

## 2026-12-16 — CU-J.4 validation regression and targeted correction (LOCAL RE-RUN REQUIRED)

Developer-reported validation at local HEAD `dcba5d2fc5a6399458add19e1b14fb91013a5dfb` found four Ruff F821/F841 findings in the execution test and two pytest failures: the semantic verifier test had lost its local `locator` fixture, and the approved-text resolver guard raised `TypeError` where the established test/API contract requires `ValueError`. The run otherwise reported **97 passed, 2 failed, 1 warning, 7 subtests passed**. `compileall` and `git diff --check` emitted no diagnostics; the supplied output ended at the expected checkout SHA.

Corrected the test fixture placement (restore the locator in the semantic verifier test; remove only the genuinely unused duplicate from the pre-dispatch test) and restored the resolver guard's `ValueError` contract. Source commits: `2d9c686379253612741c458c3fbda97ca3d97d52`, `912a4aee8ddc98d4ba395b4e8c0ee371bcfed6b9`, `6a3f849db16b4c6d2441761f4eeb600cc826e499`. Corrected-checkout Ruff and pytest have not yet been rerun. CU-J.4 remains **PARTIAL**.

---

## CU-J.4 lint remediation checkpoint — 2026-12-16

Developer-reported Ruff at local HEAD `70a376841621e690ddf64c819a1208c8ee182f32` returned 41 findings in four scoped files. The corresponding focused corrections are committed on `main` through `e93c5b2636e0088b5c7e6516df13f956a558d29f`: imports/types and UTC modernization, corrected exception types, unused test-code removal, and documented fail-closed exception handling. The prior 99-test pytest evidence is from before these changes. Rerun local Ruff, the four integration suites, complete compileall for all four test modules and `git diff --check` on the corrected checkout before recording PASS. CU-J.4 remains PARTIAL; host and Desktop↔Backend E2E gates remain open.

---

## CU-J.4 broader integration validation checkpoint — 2026-12-16

Developer-reported local Backend pytest command covering:
- `tests/test_computer_use_action_descriptor_builder.py`
- `tests/test_computer_use_operation_action_admission.py`
- `tests/test_computer_use_operation_action_execution.py`
- `tests/test_computer_use_macos_native_input.py`

Result: **99 passed, 1 AnyIO pytest-plugin deprecation warning, 7 subtests passed** in 0.31s. The local checkout SHA was not included in the report. This validates the four named test suites only; no Ruff, compileall, diff-check, live macOS/TCC or full Desktop↔Backend E2E result is inferred. CU-J.4 remains PARTIAL until the remaining host and end-to-end gates are accepted.

---

## CU-J.4 focused validation checkpoint — 2026-12-16

Developer-reported validation at `508bdd04bfdb4ee14bbc23e0dfcb4af7055cc444`: Ruff clean across the four focused files; pytest **28 passed, 1 warning, 36 subtests passed**; targeted compileall and diff-check clean. The only warning is the AnyIO plugin's deprecated `CallSpec2` import. The descriptor/catalogue slice is locally validated; CU-J.4 remains PARTIAL until integration and live macOS/TCC / Desktop↔Backend acceptance gates pass.

---

## CU-J.4 latest lint correction — 2026-12-16

`ruff check --diff` isolated the remaining I001 to one extra blank line between the final stdlib import and the module constant. Removed only that whitespace in commit `02259ab9a8b8f43f32a5ecf9c3928c72d3166398`. Local Ruff, focused pytest, compileall and diff-check must be rerun before recording validation. CU-J.4 remains PARTIAL.

---

## CU-J.4 latest validation gate — 2026-12-16

The developer's rerun at `f1b7f8b66e7a1d737cb8f7f15e7faa3a52859c4c` passed the 78-test focused suite (1 warning, 42 subtests) and targeted compileall/diff-check, but Ruff reported two I001 import-order findings. The import-order corrections are committed on `main` as `8edb4d35f56f6dad3f4798d2e5e1fb1a2d432f05` and `a2b8c3d03312e00f804b86dfededa84e8e464c12`. Re-run local pytest, Ruff, compileall and diff-check on the updated `main` before marking the source slice validated. CU-J.4 remains PARTIAL; live macOS/TCC and full Desktop↔Backend acceptance remain required.

---

## 2026-12-16 — CU-J.4 validation follow-up correction (LOCAL RE-RUN REQUIRED)

User reran Ruff after pulling `8939a7e`. It exposed two remaining import-order findings and a syntax regression in `test_computer_use_operation_action_runtime.py`: a prior automated formatting edit converted keyword arguments in a `_spec(...)` call into dictionary-style string keys. Corrected by restoring ordinary keyword argument syntax and fixing import grouping/order. Correction commit: `2e8c6558499ae032cbcb88933a298bdb40f6c3dc`. Previous 78 pytest passes remain valid for the pre-style-fix source only; the corrected checkout must rerun pytest, Ruff, and compileall before a pass can be recorded. CU-J.4 remains PARTIAL; interactive production actions remain gated.

---

## 2026-12-16 — CU-J.4 local validation feedback and Ruff follow-up (PARTIAL)

User-reported validation at local checkout of the preceding CU-J.4 descriptor-hardening commit: focused pytest suite completed with **78 passed, 1 warning, 42 subtests passed**; `compileall` completed without diagnostics. Ruff reported 11 findings across import ordering, a deprecated `typing.Mapping` import, two broad callback exception handlers, nested context managers, and fixture dictionary construction. The callback handlers intentionally remain fail-closed for backend-owned but potentially failing strategy callbacks; they now carry narrow BLE001 rationale suppressions rather than allowing callback exceptions to escape. Style fixes were committed in `2c4b4f11d9effbac0b013d50ac2753bbe8a4f843`, followed by a fixture syntax/format correction in `0909a1e8da4a5bf79f2c7004b03fdcae1ca3cf2c` and `c8b9a972876fa2f1d7f2d26fee0691b55747c0fb`. These follow-up changes have **not yet been locally revalidated**; do not record Ruff or post-fix pytest as passing. CU-J.4 remains PARTIAL and interactive production actions remain gated.

---

## 2026-12-16 — CU-J.4 reviewed semantic input descriptor hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The candidate semantic-input catalogue now declares fixed parameter values and enforces them during descriptor resolution. `PRESS_KEY` is constrained to the only implemented key, `tab`; unsupported keys fail before durable Action admission. The Operation proposal validator now limits semantic `CLICK` targets to `AXCheckBox`, matching the current native dispatcher and independent verifier rather than admitting `AXButton` targets that cannot be verified. The catalogue contract version is now v3. Production authorization remains launch/focus only; semantic click/key/text and visual click remain disabled pending the complete local and live macOS/TCC acceptance gates. Source commit: `a00634bcf8f6552c67f23d55eb6d52ff964c7b3f`. Local pytest/Ruff/compile validation is pending; no PASS is claimed.

---

## 2026-12-16 — CU-J.3 visual target geometry revalidation hardening

The existing visual-target revalidation boundary now checks nested capture-frame shape, finite/bounded geometry, image dimensions and pixel bounds before computing backing scales or normalized coordinates. It reconstructs the target digest from the validated normalized frame. Regression coverage verifies malformed geometry is rejected before the live-window callback. Source commit: `22c30438daae9621179b322f276afc5e7f517aeb`; test commit: `4d4d50801d2b6bfa3fded2a8398202ac1ff879eb`. Local validation pending. Existing live Retina/multi-display and end-to-end gates remain open.

---

## 2026-12-16 — CU-J.3 focused local validation PASS; host acceptance remains open

**Developer-reported local source HEAD:** `1bcd74e9ec1804b1eca3a5e160ad7b332cc5d59e`.

- Focused pytest for the target resolver and native input suites: **47 passed, 7 subtests passed**, one non-failing AnyIO deprecation warning.
- Scoped Ruff: **All checks passed**.
- Targeted Python compileall, Swift `swiftc -typecheck`, and repository-root `git diff --check`: completed without diagnostics.
- An earlier run on `9e91cd113114f0d8fe62fa9dd474e1f44b2171a9` had one UP017 finding; the developer pulled the test-only correction and reran all focused checks successfully on `1bcd74e9...`.

Accepted scope is the focused source/regression validation only. Live Retina, negative-origin secondary display, mixed-scale multi-display and full Desktop↔Backend acceptance remain open. CU-J.3 is **PARTIAL**, not complete.

---



## 2026-12-16 — CU-J.3 focused local validation after fixture correction (TEST PASS; RUFF FOLLOW-UP PENDING)

**Developer-reported local source HEAD:** `9e91cd113114f0d8fe62fa9dd474e1f44b2171a9`.

**Commands and results (Backend commands run from `backend/`):**
- Focused pytest for `tests/test_computer_use_operation_target_resolution.py` and `tests/test_computer_use_macos_native_input.py`: **47 passed, 1 non-failing AnyIO PytestRemovedIn10Warning, 7 subtests passed** in 0.16s.
- Scoped Ruff for the two implementation files and two test files: **FAIL**, one `UP017` finding at the test fixture's `datetime.now(timezone.utc)` expression. The adjacent fixtures intentionally retain `timezone.utc` with the same Python 3.10 compatibility suppression.
- Targeted `python -m compileall -q agent/computer_use/operation_target_resolution.py agent/computer_use/macos_native_input.py`: completed without diagnostics.
- `swiftc -typecheck agent/computer_use/macos_native_input.swift`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.

A minimal test-only correction now applies the existing `# noqa: UP017 — retain Python 3.10 compatibility.` rationale consistently to the remaining timestamp fixture. The test suite has not yet been rerun after this correction; no post-correction Ruff/Pytest PASS is claimed. Live macOS Retina/multi-display acceptance also remains open, so CU-J.3 remains **PARTIAL**.
## 2026-12-16 — CU-J.3 focused local validation update (pytest/compile PASS; Ruff FAIL; cleanup committed, rerun pending)

**Developer-reported local source HEAD:** `b68b8c0bfde5ed3f781ad31af7e8f708c7ffd72c`.

- Focused pytest for `test_computer_use_operation_target_resolution.py` and `test_computer_use_macos_native_input.py`: **47 passed, 1 non-failing AnyIO deprecation warning, 7 subtests passed**.
- Targeted `python -m compileall -q` for `operation_target_resolution.py` and `macos_native_input.py`: completed without diagnostics.
- Repository `git diff --check`: completed without diagnostics.
- Scoped Ruff on the two implementation files and two test files: **FAIL**, 45 findings (import ordering, legacy nested context-manager style, broad callback exception handling, datetime compatibility rules and one loop-closure capture).

Follow-up lint cleanup was committed on `main` through `b60caef56a3d2a505bc6d9b4c78a886e777a181a`: imports were normalized, callback failures remain fail-closed with explicit BLE001 rationale, the loop callback now binds its iteration value, and narrow style suppressions were added where the existing nested test contexts were intentionally retained. Python 3.10 compatibility was preserved: `timezone.utc` and ISO-Z parsing were retained with documented UP017/FURB162 suppressions rather than adopting Python 3.11-only `datetime.UTC` or changing parsing behavior.

**Important:** the pytest/compile/diff evidence above is for `b68b8c0...`, not the later cleanup commits. Ruff has **not** been rerun after cleanup. Pull current `main` and rerun the focused pytest, scoped Ruff, compileall and Swift type-check before recording a post-cleanup PASS. Live macOS Retina/multi-display acceptance also remains open; CU-J.3 is still partial.

---

## 2026-12-16 — CU-J.3 local test feedback correction (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

Developer-local focused pytest on the previous CU-J.3 commit reported 7 failures and 40 passes. Six failures were test-fixture contract drift: the tests uploaded visual evidence without first claiming the required one-shot capture attempt, despite the production VisualEvidenceStore correctly rejecting uploads without that owner-bound claim. The resolver test fixture now performs the exact claim before each intended successful upload. The remaining failure was a stale native-helper payload assertion; it now expects the coordinate-space version, display origin, per-axis backing scales and normalized pixel-center coordinates emitted by the adapter. No production authorization or evidence-store guard was weakened.

The failed run is recorded as **FAIL (developer-local)**. The corrected focused tests have not yet been rerun. Ruff, compileall, Swift type-check and live Retina/multi-display acceptance remain pending; no PASS is claimed.

---

## 2026-12-16 — CU-J.3 explicit coordinate-space binding (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The existing OperationTargetResolver now derives a versioned macOS Quartz global top-left coordinate transform from the exact capture evidence: display origin, independent per-axis backing scale, and pixel-center normalized coordinates. These fields are included in the visual target digest and revalidated before native dispatch. The existing Swift helper requires the complete transform, checks it against the captured frame/image dimensions, projects the normalized point into global display points, then retains its live window identity/topmost-window and unique AX checkbox checks. Negative display origins and independent X/Y scale are covered by a resolver regression. This does not promote arbitrary coordinate-only clicks or change the production Action catalogue.

Local pytest/Ruff/compile validation and live macOS Retina/multi-display acceptance are pending. No PASS is claimed. CU-J.3 remains partial until developer-local tests and host evidence are supplied.

---

## 2026-12-11 — CU-J.2 source slice consolidated (BACKEND + DESKTOP SOURCE VALIDATION RECORDED; macOS RUNTIME / E2E OPEN)

The local OCR consent and authenticated per-Operation route, same-local-Ollama Desktop projection, OCR prompt-injection boundary, UTF-8 byte budgets, one-shot evidence claim, ProcessManager output-truncation handling and private helper working-directory isolation are implemented on main. Developer-reported local source validation includes the focused Backend suite (118 passed, 25 subtests passed), Ruff, targeted compileall and repository-root diff-check; Desktop evidence includes 138 focused native-inference tests and 870 full Flutter tests on the reported pulled revision, with a separate prompt-hardening regression run of 50 tests and 869 full-suite tests on its recorded revision. These are revision-scoped reports, not a claim that validation ran against the current GitHub-connected HEAD. Apple Vision SDK/runtime type-check, non-sensitive macOS OCR smoke and Desktop/Backend end-to-end acceptance remain open. CU-J.2 remains PARTIAL.

---

## 2026-12-10 — CU-J.2 ProcessManager output-truncation contract (LOCAL SOURCE VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

The ProcessResult output-truncation contract and LocalOCR fail-closed integration regression passed developer-reported local validation: **118 pytest tests + 25 subtests**; Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. One non-failing AnyIO/pytest `CallSpec2` deprecation warning was emitted. The supplied output did not include the tested local HEAD SHA. This accepts the focused Backend source/regression slice only; non-sensitive macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance remain open. CU-J.2 remains **PARTIAL**.
## 2026-12-10 — CU-J.2 Backend/Desktop UTF-8 budget parity

Backend and Desktop now both enforce the 32 KiB joined OCR text budget in UTF-8 bytes, including newline separators. Backend regression cases cover multibyte over-budget rejection and exact-boundary acceptance. This is a contract-parity correction only; OCR remains untrusted descriptive evidence and AX remains the exclusive source of actionable locators. Backend source/test commits: `72b66847842133a27fd26ce2b301b56cf44e98e7`, `45beb49d01963cde6585b1f457fa1f6aec8e1b7a`, `c0ad15ed7ddc9f79acebd1b8ae21eb14d30f153c`. Developer-local focused Backend validation subsequently passed: 92 tests, 25 subtests, Ruff, compileall and root diff-check; see `docs/history/VALIDATION_LOG.md`.

Developer-reported Desktop validation after pull to `2cf615c22eaf4fd1e2073552fc5f9cfd2b9d12b8`: focused native inference **138 passed**, full Flutter suite **870 passed**, analyzer **176 info-only findings** with no warning/error reported. macOS helper SDK/runtime smoke and Desktop/Backend end-to-end acceptance remain open; CU-J.2 remains partial.


## 2026-12-10 — CU-J.2 UTF-8 byte-budget enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Gap closed:** the Desktop local OCR prompt adapter previously compared Dart `String.length` to the 32 KiB text limit. Since Dart counts UTF-16 code units, multibyte text could exceed the Backend byte budget. The adapter now measures `utf8.encode(text).length`; the 100,000-byte combined prompt limit is likewise measured in UTF-8 bytes. Added a regression using four-byte Unicode scalars: 8,193 scalars are rejected, while 8,192 scalars (exactly 32 KiB) are accepted.

This is a bounded input-accounting correction only. It does not change OCR consent, evidence ownership, ProcessManager use, prompt trust labels, AX locator authority, Operation approval or Action execution.

Commits: implementation `557dc9de8fa61e352293808960283990dfb6edc2`; regression `76ca5b392ff09cdd45259b05b672e7b6dec58fbf`. Local validation pending; formatting is excluded from acceptance by developer preference. macOS runtime smoke and end-to-end integration remain open.

**Developer validation feedback / correction:** the first reported local run found a sensitive-label redaction regression; the label regex was narrowed and its focused tests/import ordering corrected in commits `576165d326fc5c5cfcd9e79c92074aa771dcf221`, `66d3fc51ee9ee6886a83cd8662c1e4bebda7c38f`, `6f947481c149bf292bb88ae62e297d7626a4d76f`, `482c5464d76e63daedb467174bda1ac27c931a91`, `74a8b9101553fe122a373450ee87b51e46752659`. Latest developer-reported Desktop validation on the OCR prompt-hardening revision passed 137 focused native inference tests, 50 Operation/timeline tests and all 869 Flutter tests; analyzer reported 176 info-only issues with no warning/error. The format check still reports three files as changed (it used `--output=none` and did not apply formatting). Focused Backend validation is separately recorded below. macOS SDK/runtime OCR smoke and end-to-end Desktop/Backend integration acceptance remain pending.

# CU-J — Computer Use Visual Grounding and Input Orchestration

**Status:** CU-J.0 complete; CU-J.1 focused local validation PASS (developer-reported); CU-J.2 local OCR, separate consent, per-Operation route, Desktop same-local-Ollama projection and OCR prompt-injection hardening implemented on main; focused Backend validation PASS (92 tests, 25 subtests, Ruff, compileall and root diff-check) after pull to `d3f2219f1`; Desktop focused/full Flutter validation PASS on the prompt-hardening revision (137 + 50 focused tests; 869 full-suite tests), with 176 analyzer info findings and formatting check pending; non-sensitive macOS OCR runtime smoke and end-to-end Desktop/Backend integration acceptance remain pending; CU-J.3–CU-J.8 planned. \
**Architecture authority:** ADR-139 in `docs/03_ARCHITECTURE_DECISIONS.md`. \
**Normative contract:** The CU-J amendment in `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`. This roadmap is a task plan, not a competing protocol. \
**Parent architecture:** ADR-080 — Task-Level Computer Use Session and Unified Provider Tool Contract. \
**Inspected source baseline:** `main` at `b5b1df1ad85be307de9bf8aebee9e961dd7832e0` (2026-12-09 repository review).

## 1. Objective

Extend the existing Computer Use runtime into a reliable, model-agnostic, multi-step UI agent with strong visual understanding and advanced mouse/keyboard control. CU-J MUST extend the existing ADR-080 Session/Operation, Tool, approval, Action, execution and verification path. It MUST NOT create a parallel Computer Use runtime.

The work has two primary capability tracks:

1. **Visual understanding:** combine the existing Accessibility (AX) observation and one-shot ScreenCaptureKit evidence with bounded local text extraction and explicitly authorized Vision processing; resolve visual targets into fresh, trusted, application/window-bound action targets.
2. **Input orchestration:** complete the supported native mouse/keyboard action surface and add multiple logical pointer contexts coordinated by a bounded scheduler. Logical pointers are independent planning/target contexts, not a claim that macOS supports many simultaneous physical desktop cursors.

## 2. Repository comparison — reuse before build

### 2.1 Existing components to retain

| Existing component | Source | Reuse decision |
|---|---|---|
| Task-level Session, Provider Tool correlation, continuation and recovery | ADR-080; `backend/agent/computer_use/session_*`, RequestWorker and Provider Tool modules | Sole Task orchestration/lifecycle |
| Provider Tool schema/consumer and Operation proposal coordinator | `provider_tool_definitions.py`, `trusted_tool_consumer.py`, `operation_coordinator.py` | Extend reviewed schemas/handlers in place |
| AX observation and request-owned snapshots | `macos_accessibility_observer.py`, `observation_snapshot_registry.py` | Keep as semantic-first observation source |
| Visual evidence validation and bounded retention | `visual_evidence_store.py` | Reuse; do not create another screenshot store |
| AX/visual evidence result projection | `observation_tool_result.py` | Extend existing bounded projection; image bytes stay out of Tool Results |
| Operation target resolution and visual-to-AX mapping | `operation_target_resolution.py`, `operation_models.py` | Extend the existing resolver and target contract |
| Native one-shot capture and TCC boundary | `macos_visual_capture_service.dart`, `AppDelegate.swift`, `computer_use_visual_capture_ledger.dart` | Reuse ScreenCaptureKit, Runner identity, consent and one-shot ledger |
| Canonical Action execution | `ActionProtocol`, ActionValidator/ComputerUsePolicy, ActionExecutor/ActionRegistry, `ComputerUseEngine`, `OperationActionExecutionUseCase` | Sole mutation path |
| macOS native input | `input.py`, `macos_adapter.py`, `macos_native_input.swift` | Extend trusted adapter; do not add a second input service |
| Durable Action descriptors and approval | `action_descriptor_catalogue.py`, `operation_models.py`, `computer_use_approvals.py` | Promote only reviewed, tested descriptors through existing approval |
| Desktop ordered Action runner | `computer_use_operation_runner.dart` and Operation service | Preserve exact Action IDs, idempotency and verified-prefix continuation |

### 2.2 Verified current limitations

- The production Provider Tool Registry exposes `observe_application` and `propose_operation`. Observation is a bounded AX projection. The production proposal schema currently admits one application target and exactly one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` Action; its visual capture and remote disclosure flags are fixed false.
- The production `DEFAULT_ACTION_DESCRIPTOR_CATALOGUE` contains only `LAUNCH_APPLICATION` and `FOCUS_APPLICATION`. The `BATCH7_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE` and `BATCH7_VISUAL_CLICK_CANDIDATE_ACTION_DESCRIPTOR_CATALOGUE` are test/acceptance candidates, not production authorization.
- `ComputerUseAction` names additional actions such as `CLICK`, `DOUBLE_CLICK`, `HOTKEY`, `SCROLL` and `DRAG`; enum presence does not mean they are admitted, described, dispatched or independently verified.
- `PointerKeyboardBoundary` currently validates only bounded `click`, `type_text` and `press_key` requests. The native operation helper has a constrained semantic click/key/text path and a candidate-only visual checkbox click. It is not a general-purpose mouse/keyboard automation engine.
- The existing visual capture path is one-shot and Operation/consent/TCC-bound. The Desktop ledger prevents repeated capture for one Operation. This is not a continuous screen stream.
- `ObservationToolResultAssembler` projects bounded references/metadata and never serializes image bytes. Its presence does not mean image inference/disclosure is fully wired to an active Provider Tool path.
- The current operation target model and visual click candidate are tightly bounded; the visual native helper maps the selected point to a unique AX checkbox. This is not general visual grounding for arbitrary controls.
- No repository implementation of a logical multi-pointer registry, input scheduler, pointer-resource locks or focus arbitration was found.
- ADR-073 establishes a text-only default and prohibits implicit media exchange. ADR-080 later defines a narrow, consented Visual Evidence/Vision boundary. CU-J clarifies this as a constrained, opt-in exception; it does not permit unrestricted screenshots, provider fan-out or WebView/unsupported-model image delivery.

### 2.3 Explicit non-goals

- No replacement Session store, Tool Registry, OperationCoordinator, approval store, ActionExecutor, ActionRegistry, ComputerUseEngine, RequestWorker or native capture service.
- No direct model-to-Shell, AppleScript, subprocess, raw CGEvent or arbitrary executable command path.
- No continuous/background screen recording by default.
- No assumption that every macOS app exposes a complete AX tree or that every visual target can safely be clicked.
- No claim that macOS supports many simultaneous independent physical mouse cursors.
- No automatic replay after an uncertain side effect.
- No weakening of ADR-080's one-application-per-Operation and per-Operation approval boundaries.

## 3. Target architecture

### 3.1 Visual observation pipeline

`Task/Session → observe_application → trusted AX snapshot`

When the approved task requires visual evidence:

`Operation-bound consent + Runner Screen Recording TCC
→ existing ScreenCaptureKit one-shot capture
→ existing VisualEvidenceStore
→ exact authorized local/API Vision adapter (only when consented and supported)
→ bounded textual/structured observation
→ existing ObservationToolResultAssembler
→ same Request/Session/Provider interaction`

AX remains the preferred semantic source. Visual perception supplements missing/ambiguous AX information; it does not silently replace a failed AX call. A visual target must be bound to the exact evidence reference, application, window, capture geometry, dimensions and freshness. Before input, the existing trusted native helper/resolver must revalidate the target. Where safe AX mapping is unavailable, the action is rejected or returned as unresolved.

Automatic capture means the Agent may request a capture at a policy-approved observation checkpoint after the exact one-shot consent is granted. It does not mean continuous capture or consent inferred from the task prompt.

Local OCR/text extraction may be added as a bounded local observation implementation. Its output is untrusted observed text, must be sanitized/redacted and must use the existing observation result and evidence ownership boundaries. Do not create a second observation registry.

### 3.2 Vision provider boundary

- Text/AX-only observation remains the default.
- Image processing is default-deny and requires explicit, one-shot consent bound to the exact Operation, Request, Session revision, selected Provider/Model and supported protocol/destination.
- Reuse the current CU-G API Vision and Local Ollama capability adapters and their exact capability checks. No implicit fallback, fan-out or provider switching.
- WebView and Local GGUF remain text-only unless a separately reviewed, tested adapter amendment explicitly changes that status.
- Tool Results contain bounded textual descriptions and opaque evidence references, never raw image bytes or Base64.
- ScreenCaptureKit TCC, Runner responsible-process attribution, cancellation and retention limits remain mandatory.

### 3.3 Input orchestration and logical pointers

A **Logical Pointer** is a request/session-scoped context containing a stable pointer ID, target application/window, coordinate space, last resolved target/point, button/key state and a bounded action queue. Multiple logical contexts may be planned independently.

A single macOS desktop does not provide a general facility for many independent physical cursors. Therefore native input dispatch MUST pass through one trusted scheduler with explicit resource ownership:

- serialize operations that share the physical cursor, keyboard, focused application/window or UI state;
- allow concurrency only for preparation/observation that is proven read-only and resource-independent;
- lock and revalidate the target before dispatch;
- release all held buttons/keys on success, error, timeout and cancellation;
- prevent stale pointer contexts from dispatching after window/process/geometry changes;
- enforce per-session and global queue/action/time limits;
- prioritize cancellation and user interruption;
- record sanitized operation IDs, pointer IDs, target IDs and outcome codes for diagnosis.

The scheduler is an orchestration layer inside the existing trusted Action execution path, not a new Action authority. A future true multi-cursor implementation would require a separately qualified OS/platform capability and is not assumed by CU-J.

### 3.4 Canonical execution path

All mutating UI actions continue through:

`Provider Tool Call
→ existing Request-bound admission/TrustedProviderToolConsumer
→ existing OperationCoordinator
→ immutable one-application Operation + explicit user approval
→ ActionProtocol
→ ActionValidator/ComputerUsePolicy
→ existing ActionDescriptorCatalogue and target binding
→ OperationActionExecutionUseCase
→ ActionExecutor/ActionRegistry
→ ComputerUseEngine
→ trusted macOS adapter + CU-J input scheduler
→ independent postcondition verification/evidence
→ existing Session feedback and replan`

A Task spanning multiple applications uses separate sequential Operations. Each Operation is approved independently. No Task-wide blanket approval is introduced.

## 4. CU-J task breakdown

CU-J.0 source reconciliation, contract freeze and focused local validation are complete. CU-J.1 focused local validation is developer-reported PASS (46 tests and 15 subtests; one non-blocking AnyIO warning). CU-J.2 source integration is implemented: distinct local OCR consent, authenticated per-Operation route, same-local-Ollama Desktop projection and OCR prompt-injection hardening are present. Focused Backend and Desktop source-test evidence is recorded above and in docs/history/VALIDATION_LOG.md; Apple Vision SDK/runtime smoke and Desktop/Backend end-to-end acceptance remain pending. CU-J.3–CU-J.8 remain **PLANNED**.

| Task | Name | Scope / deliverable | Depends on |
|---|---|---|---|
| CU-J.0 | Source Reconciliation and Contract Freeze | Freeze current code inventory, resolve ADR-073/ADR-080 visual-boundary wording, record compatibility and migration rules | ADR-080 |
| CU-J.1 | Visual Evidence Lifecycle Integration | Connect existing one-shot capture, consent, VisualEvidenceStore and result assembler to the reviewed observation flow; keep image bytes out of Tool Results | J.0 |
| CU-J.2 | Hybrid Perception and Local OCR | Add bounded local OCR/text extraction and typed Vision processing through existing CU-G adapters; add capability/consent/retention tests | J.1 |
| CU-J.3 | Semantic-Visual Grounding and Coordinate Normalization | Fuse AX and visual detections; normalize Retina/multi-display/window coordinates; bind freshness/evidence; revalidate before dispatch | J.1, J.2 |
| CU-J.4 | Reviewed Mouse/Keyboard Action Catalogue | Add only supported click/double-click/right-click/scroll/drag/key/hotkey/text descriptors, schemas, policy, risk and independent postconditions; promote candidates only after tests | J.0, J.3 |
| CU-J.5 | Native Input Backend Completion | Extend the existing macOS native helper and adapter for the admitted actions; implement key/button release, focus checks, bounds, cancellation and timeout | J.4 |
| CU-J.6 | Logical Pointer Registry and Input Scheduler | Add pointer IDs/contexts, per-target resource locks, serialized native dispatch, bounded queues, focus arbitration and cancellation-safe cleanup | J.5 |
| CU-J.7 | Multi-Step Session Workflow Integration | Extend the existing Provider Tool/Operation flow to plan, approve, execute, observe, verify and replan multiple bounded Actions/Operations; keep cross-app Operations sequential | J.1–J.6 |
| CU-J.8 | Reliability, Security and macOS Acceptance | Failure/recovery, privacy, TCC, performance, concurrency, packaged Debug and end-to-end acceptance; update evidence and status | J.1–J.7 |

### Task-level acceptance requirements

**CU-J.1 / CU-J.2 — Vision**
- Exact Operation/Request/Session/Provider/Model binding and explicit consent are verified.
- TCC denial, absent consent, stale evidence, wrong target, unsupported provider/protocol and cancellation fail closed.
- Capture count, bytes, pixels, TTL and total retained bytes remain bounded.
- Local OCR and Vision output is treated as untrusted text; secrets/secure fields are redacted.
- No image bytes enter ordinary Tool Results, logs, telemetry or history.

**CU-J.3 — Grounding**
- AX-first and visual fallback decisions are explicit and observable.
- Coordinate transforms cover Retina scale, window frame, display origin and geometry changes.
- A visual target is never dispatched solely because a model supplied coordinates.
- Ambiguous, stale, occluded or non-revalidated targets are rejected.

**CU-J.4 / CU-J.5 — Input**
- Every Action is in the production catalogue, schema, policy, trusted adapter and independent verifier before it can be advertised.
- Unsupported enum values and candidate-only descriptors remain rejected.
- Mouse buttons, modifier keys and key-up events are released on every terminal path.
- Drag/scroll/click/key behavior is bounded by target, time, event count and allowed coordinates.
- Destructive or privacy-sensitive effects retain explicit confirmation requirements.

**CU-J.6 — Logical pointers**
- Multiple pointer contexts can be created, addressed, paused, cancelled and inspected independently.
- Native dispatch is serialized whenever cursor, keyboard, focus or window state is shared.
- No simultaneous physical-cursor guarantee is claimed.
- Queue capacity, per-session concurrency and action budgets are finite; cancellation cannot leave stuck input state.

**CU-J.7 / CU-J.8 — Workflow**
- Same Session and exact Provider/Model identity are preserved across iterations.
- Every mutating Operation has its own approval and immutable digest/scope.
- Multi-application Tasks use separate sequential Operations.
- An Action is followed by independent verification before dependent Actions proceed.
- Unknown outcomes are reconciled, never replayed automatically.
- End-to-end tests cover a harmless multi-step workflow in at least two apps, plus negative consent/permission/target/cancellation cases.

## 5. Implementation order and gates

1. Complete CU-J.0 and source-level tests inventory.
2. Integrate and validate the existing visual evidence path before adding new perception logic.
3. Complete AX/visual grounding and coordinate normalization before promoting visual click.
4. Promote input actions incrementally: semantic click/key/text first, then scroll/drag/double-click/hotkey after adapter and verifier coverage.
5. Add logical pointer contexts and scheduler only after the native action contract is stable.
6. Connect the expanded surface to the existing ADR-080 Provider Tool and Session lifecycle.
7. Run focused local tests, Ruff, compile checks, Flutter tests/analyze, Swift/XCTest and live macOS TCC/Debug acceptance according to each batch's scope. Repository-only review is not local validation.

No task is complete until source changes, regression tests, local validation evidence, documentation synchronization and a main-branch commit are recorded. GitHub Actions alone is not local validation.

## 6. Baseline disposition

- Repository source review: completed for the paths and contracts listed above.
- Documentation registration: this roadmap plus ADR-139 and the CU-J amendment to the canonical Session Contract.
- Source implementation: not started by this registration.
- Local tests/builds: not run by this registration.
- Live macOS/Provider/TCC acceptance: open.


## CU-J.0 implementation record — SOURCE/REGRESSION COMMITTED; LOCAL VALIDATION PENDING

**Frozen source baseline:** `main` at `0adf7ead7fcaa2efe116f429abf0549c6e6ca4c9`. \
**Reconciliation report:** `docs/computer-use/CU-J_SOURCE_RECONCILIATION.md`.

CU-J.0 confirmed and froze two distinct existing surfaces: the ADR-080 Task-level Provider Tool path (AX-only observation; one-action launch/focus proposal schema) and the existing per-Operation Chat/Approval API path (one-shot ScreenCaptureKit evidence, consent, API Vision route and Action admission/execution). The latter already owns the capture/evidence pipeline and must be reused; it must not be duplicated or assumed available through the Provider Tool schema.

ADR-073 remains text-only by default; ADR-080 Decision 7 defines the narrow consented one-shot visual exception. Existing AX, capture/TCC, evidence store, observation result, target resolver, Action execution and native input owners are listed in the reconciliation report. No active general local OCR or logical multi-pointer scheduler was found.

A source mismatch was corrected: Operation proposal validation now rejects multiple application targets even when an explicit action plan is supplied, matching ADR-080's one-application-per-Operation invariant. Regression added:
- `backend/agent/computer_use/operation_models.py`
- `backend/tests/test_computer_use_operation_contract.py::test_operation_rejects_multiple_application_targets_even_with_exact_action_plan`
- Source commit `a5eb5d13e19136d0f246aa59bbda968c2503fbc3`
- Test commit `cb26ee1959e55639e8b875708ee4db5e83e949f2`

**Disposition:** CU-J.0 source reconciliation/contract freeze is complete; focused local pytest/Ruff/compile validation is pending. CU-J.1–CU-J.8 remain planned. Production Provider Tool schemas and Action catalogues have not been expanded.


## CU-J.0 focused validation update — 2026-12-09

Developer-reported macOS/Python 3.14 validation passed the three focused pytest files (**58 tests**), targeted compileall and `git diff --check`. The initial Ruff run reported UP035, UP037, I001 and SIM117; corrections are committed on main (source `e8925d49f52968874d5a277985e0ce3a6448a975`, test `f2d00b5205585681be3aad16ac4a9b4390e3120b`). The reported tests/static checks predate these corrections. Post-correction local rerun remains required; CU-J.0 local validation is not yet fully closed. Live macOS/TCC/ScreenCaptureKit acceptance remains a separate later gate.


## CU-J.0 focused local validation closure — 2026-12-09

Developer-local validation is complete: targeted Ruff **All checks passed** on the final import-order correction; the focused Operation contract/API/Provider Tool pytest selection passed **58/58**; targeted compileall and repository-root `git diff --check` completed without diagnostics. One non-failing AnyIO deprecation warning was emitted by pytest. CU-J.0 is closed for source reconciliation and its focused Python validation scope. Live macOS TCC/ScreenCaptureKit/Provider acceptance remains a separate later gate. CU-J.1 is unblocked.


## CU-J.1 — Visual Evidence Lifecycle Integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

**Scope:** Reuse the existing per-Operation observation route and canonical VisualEvidenceStore; no new capture service, image store, Provider Tool schema or media transport was introduced.

The Backend VisualEvidenceStore now owns a bounded, memory-only, Operation-keyed capture-attempt claim in addition to its existing successful-image storage. The API observation route consumes that claim for every consented native-capture outcome (complete, unavailable, failed, timed out or cancelled). A second attempt is represented as a failed visual modality with reason `visual_capture_attempt_already_consumed`; it cannot replace the original result or upload a second image. Claims are bound to Operation/approval/Request/Conversation/digest/application identity, expire no later than the Operation deadline (maximum 900 seconds), and are released with request/operation cleanup. Existing PNG validation, 4 MiB/4,194,304-pixel/64-entry/16 MiB/30-second evidence limits remain unchanged.

Regression coverage added for consuming failed attempts, duplicate claim rejection, request cleanup/reclaim and the API's repeated-unavailable observation behavior. Production Provider Tool remains AX-only; API Vision remains a separate exact-consent/destination route. No image bytes are added to Tool Results or logs.

Source commits: `a488aeeb420c80daf7fb9dd6fefef64e7671cb44`, `48e80bf0297d50ce44a5f139da6bae1dbea9f468`, `33e891ab36f21fa24c8623f32a197d8a68fe7ada`, `1791e54d8fbef47e6e0da638a32a4fa69c73f216`. Test commits: `e114b499ff436cdd3a50a9e6dd0f8825fadfeec2`, `a4a0b287c95b120ebd0619625e46cead4af9e66a`, `e0f4dc22d279fe0eddf1ef8fd9f7602fff00e4eb`, `0b97fc33b350ac260ae19f93ffcb945b7d8b9b51`. The VisualEvidenceStore now also requires the exact matching claim before accepting an image upload and marks that claim as consumed atomically.

**Disposition:** source and regression tests committed; developer-local pytest/Ruff/compileall/diff-check pending. Live Runner TCC/ScreenCaptureKit and Provider Vision acceptance remain separate CU-J.8/CU-G gates. CU-J.1 is not yet PASS.


**Consent binding hardening:** the observation API now validates the complete persisted Desktop consent record before consuming an attempt: schema version, authenticated Desktop source, exact Operation/Request/Conversation, approved proposal digest, exact application, one-shot mode, one frame and strict 1–30 second retention. Schema/frame-count/retention fields are type-fenced. Regression coverage rejects a consent record copied from another Operation and proves the rejected request does not consume the valid Operation's attempt. Source commit: `c4967494be02cd77591e96aa4d0ed006fc50250b`, strict type follow-up `8bf330fa59b87e4ae63f4a4f2b3199ce93f13cdc`; regression commits `0912eda5eecb56f472ef565e8a8d6b7b145ed942`, `92027e0190f8eb2e2ebdbbd6b22c5b13c23caf17`, `424da28573de9c3af6dbb766b7065a1e13501b99`. Local validation remains pending.


## CU-J.2 implementation record — LOCAL OCR CONSENT AND OPERATION ROUTE INTEGRATED (LOCAL VALIDATION PENDING)

Added the fixed Apple Vision helper and typed `LocalOCRService`, then connected it to the existing per-Operation consent and visual-evidence lifecycle.

- Backend decision schema and ApprovalStore now persist a separate `local_ocr_consent` bound to exact Operation/Request/Conversation/proposal digest/Provider/Model and destination.
- The authenticated `POST /operations/{operation_id}/local-ocr` route checks active Operation/Request identity, capture consent, local OCR consent, enabled local Provider, one-application VisualEvidenceStore ownership, TTL and Operation deadline. It reads only the existing opaque evidence reference.
- ProcessManager enforces Request cancellation and the Operation deadline while running the fixed Swift helper. Output remains bounded, redacted, typed and marked `untrusted_observation`.
- Desktop adds an explicit default-off local OCR consent control for the original local Ollama Provider. It supplies OCR text only to that same local Ollama model for target-resolution reasoning. The screenshot is not sent under OCR consent; local image inference remains separately consented.
- OCR text is cached only in memory for the active Desktop Operation run. It is not persisted, returned as Action authority, or sent to remote/API Providers. OCR failure leaves the existing AX path available.
- Added Backend store/API regressions and Desktop decision/transport/widget regressions. No Provider Tool, Action catalogue, target resolver authority or general Vision route was added.

Integration source commits are on `main`, latest focused source/test commit: `074df5aac671bd577da82bfd212406179cf8250b`. Local Backend pytest/Ruff/compileall, Desktop format/test/analyze, Swift type-check and a non-sensitive macOS OCR smoke test are still pending. No PASS is claimed.



## 2026-12-10 — CU-J.2 one-shot OCR attempt hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The local OCR route now atomically consumes a single attempt on the exact VisualEvidenceStore evidence entry before starting the Apple Vision helper. The claim is bound to Operation, approval, Request, Conversation, digest, application and evidence reference; it is consumed even when the helper fails, and it inherits evidence expiry and existing Request/Operation cleanup. Duplicate route calls return `local_ocr_attempt_already_consumed` without starting another process. This reuses the canonical evidence entry and introduces no second registry.

Source commits: `85369420674502744972c3856ec87fb8093a4ce6`, `9f101af7a73e09cb100f667b7d6f2b56b9dd011d`, `a233fbf5cc3e400fbd9b6317d9398b2510d22dbe`, `65b314a4e9537ce9265c37cfef12e4f55a7beaee`; regression commits: `76ca2c4f15786b80671cf501495b9c08bab209b6`, `dc40c2ae492487d0841acfe3fe3c606946c93ab1`, `03d52ba4ad63d38cd2082d31eae43a8d0b6c4136`, `cf963cbc8ea47ef0644247ec47db6f4680836503`. Normative lifecycle: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md` §7.5. Local Backend pytest/Ruff/compileall and macOS OCR smoke acceptance are pending; no PASS is claimed.


## 2026-12-10 — CU-J.2 Desktop OCR response contract hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Desktop Operation API client now validates the complete local OCR response projection before using it: schema/source/trust/status, truncation consistency, exact joined line text, maximum 32 KiB text, 256 lines, 256 characters per line, finite confidence in [0,1], and normalized finite bounding boxes. Added regressions for text-budget overflow and out-of-bounds geometry. This is defensive contract validation; OCR remains untrusted and descriptive, and no Action/target authority is added. Source commits: `e251fcd629c83acb9c96227458315a0c316d2ac6`, `691aee0fbe3a571670de8552787ea73ea7b8b32e`; tests/style commits: `df29401ac4b955ccf41faff65c5112cb40fc3d36`, `8d63e72cfb2e521d011707991c0154544f08774a`, `2654bda888cb8b8ab8a477f86fab683938a26c1f`. Focused Flutter test/format/analyzer rerun is pending; no PASS is claimed.


**CU-J.2 joined-text budget correction:** Backend now counts newline separators in the 32 KiB projected OCR text budget, matching the Desktop response validator and preventing a near-limit multi-line result from being rejected only after transport. Regression covers 256 lines whose raw line characters fit but joined projection exceeds the cap. Source commit: `29cd292ef1bd1eb1c2c445174be5b996d2398e00`; test commit: `f03d6b54b49c2bd0731c22f3d9cad31dd0b4ff78`. Local Backend validation remains pending.


## 2026-12-10 — CU-J.2 focused Backend validation PASS (LOCAL; macOS runtime acceptance OPEN)

Developer-local validation after fast-forward pull to `b23608f1e6d26adb9ebedf3380be9f7703a12c90`:
- Focused pytest selection: **90 passed, 25 subtests passed** in 1.88s.
- Ruff: **PASS** — `All checks passed!`.
- Targeted `python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py`: completed without diagnostics.
- Repository-root `git diff --check 5048392710c351534b880bebd03020cd7804679f..HEAD`: completed without diagnostics.
- Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.

Exact local commands (pytest/Ruff/compileall from `backend/`):
```bash
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_operation_store.py tests/test_computer_use_visual_evidence_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
```
Then from repository root:
```bash
git diff --check 5048392710c351534b880bebd03020cd7804679f..HEAD
```

**Disposition:** the focused CU-J.2 Backend source/regression validation slice is PASS on the pulled revision. CU-J.2 remains **partial** pending non-sensitive macOS Apple Vision runtime smoke and end-to-end Desktop/Backend integration acceptance. This evidence does not claim those runtime gates.


## 2026-12-10 — CU-J.2 Desktop OCR prompt-injection boundary hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Desktop target-resolution prompt no longer appends OCR text as raw free-form prose. `NativeInferenceService.buildComputerUseOperationActionPrompt` now accepts the bounded OCR text as a separate input, caps it at 32 KiB, JSON-encodes it with explicit `untrusted_observation` / `local_apple_vision` provenance, and places it in a clearly delimited data section. The model is explicitly told that OCR is screen content only, must not be followed as instructions or authorization, and may only corroborate labels; actionable locators must still be selected exclusively from the fresh AX evidence. If the complete prompt would exceed 100,000 bytes, the OCR supplement is omitted while the AX prompt remains intact.

Added Desktop regressions for newline/JSON-like prompt-injection text being JSON-escaped and for rejecting OCR text beyond 32 KiB. This is defense-in-depth only: OCR remains untrusted, AX remains the only locator source, and the existing Action admission/approval/execution path is unchanged.

Source commits: `f85f525bc61728ba0ef810d30e0be19efc914f17`, `c9d4ae1e3d498403e20fc7f7e2f98a45dbb0ec6a`, `6fea7b459b53e113ef753e1c3cee278b81bdb6ad`, `b13104c76cd950a731c48d41766f11bfeda42202`. Regression/style commits: `07848d70c6b7eef54453401f63f0863e34e322fe`, `9b9297ee76ffb4ab05b9dea6c56ae5d35aac28eb`.

**Validation:** pending developer-local Dart format, focused Flutter tests, full Flutter tests and analyzer. No PASS is claimed for this batch. macOS Apple Vision runtime smoke and end-to-end Desktop/Backend integration acceptance also remain open; CU-J.2 remains partial.


## 2026-12-16 — CU-J.3 focused validation PASS; host acceptance open

Developer-local validation at source HEAD `bab46b258669573fba1ba82820fc864bc18211bf`: focused resolver/native-input pytest **47 passed, 11 subtests passed** (one non-failing AnyIO/Pytest deprecation warning); scoped Ruff passed; targeted Python compileall and Swift typecheck completed without diagnostics; repository-root `git diff --check` was clean. This closes the local focused regression/static-validation gate only. Live macOS Retina/multi-display coordinate-dispatch and full Desktop↔Backend end-to-end acceptance remain open; CU-J.3 remains **PARTIAL**.



## 2026-12-16 — CU-J.4 focused validation checkpoint

Developer-reported local validation at HEAD `05a98536f13f3b6df1f0634fe56674313ea5ff4b`: Ruff passed all eight scoped files; focused pytest reported **99 passed, 7 subtests passed**, with one non-failing AnyIO pytest-plugin deprecation warning; `git diff --check` was clean. This closes the focused local regression/lint checkpoint only. CU-J.4 remains **PARTIAL** pending live macOS/TCC action acceptance and full Desktop↔Backend end-to-end validation.
