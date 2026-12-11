## 2026-12-11 — CU-J.2 source slice consolidated (BACKEND + DESKTOP SOURCE VALIDATION RECORDED; macOS RUNTIME / E2E OPEN)

The local OCR consent and authenticated per-Operation route, same-local-Ollama Desktop projection, OCR prompt-injection boundary, UTF-8 byte budgets, one-shot evidence claim, ProcessManager output-truncation handling and private helper working-directory isolation are implemented on main. Developer-reported local source validation includes the focused Backend suite (118 passed, 25 subtests passed), Ruff, targeted compileall and repository-root diff-check; Desktop evidence includes 138 focused native-inference tests and 870 full Flutter tests on the reported pulled revision, with a separate prompt-hardening regression run of 50 tests and 869 full-suite tests on its recorded revision. These are revision-scoped reports, not a claim that validation ran against the current GitHub-connected HEAD. Apple Vision SDK/runtime type-check, non-sensitive macOS OCR smoke and Desktop/Backend end-to-end acceptance remain open. CU-J.2 remains PARTIAL.

---

## 2026-12-10 — CU-J.2 private OCR helper working-directory isolation: LOCAL SOURCE VALIDATION PASS (RUNTIME ACCEPTANCE OPEN)

Developer-reported local validation after `git pull --ff-only origin main` fast-forwarded the checkout from `5710d427e` to `e0d65cacb`:
- Focused pytest command covering ProcessManager, LocalOCR, Operation API/store and VisualEvidenceStore: **118 passed, 25 subtests passed** in **3.72s**.
- Ruff command covering the corresponding implementation and regression files: **PASS** — `All checks passed!`.
- Targeted `python -m compileall -q` for ProcessManager, LocalOCR, VisualEvidenceStore and approvals API: completed without diagnostics.
- Repository-root `git diff --check e36f4c5d9853086e0e761cec3e023ba01c61b7c5..HEAD`: completed without diagnostics.
- One non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias was emitted.
- The supplied output identifies the pulled revision by abbreviated SHA `e0d65cacb`; it does not include the complete local HEAD SHA. No exact full tested SHA is asserted.

This accepts the focused Backend source/regression slice, including the absolute helper path and private temporary working-directory regression. It does not establish Apple Vision SDK/runtime behavior or Desktop/Backend end-to-end acceptance. Both remain open; CU-J.2 remains **PARTIAL**.

Exact commands (run from `backend/`):
```bash
python -m pytest -q \
  tests/test_process_manager.py \
  tests/test_computer_use_local_ocr.py \
  tests/test_computer_use_operation_api.py \
  tests/test_computer_use_operation_store.py \
  tests/test_computer_use_visual_evidence_store.py

ruff check \
  agent/process_manager.py \
  agent/computer_use/local_ocr.py \
  agent/computer_use/visual_evidence_store.py \
  api/computer_use_approvals.py \
  tests/test_process_manager.py \
  tests/test_computer_use_local_ocr.py \
  tests/test_computer_use_operation_api.py \
  tests/test_computer_use_visual_evidence_store.py

python -m compileall -q \
  agent/process_manager.py \
  agent/computer_use/local_ocr.py \
  agent/computer_use/visual_evidence_store.py \
  api/computer_use_approvals.py
```
Repository-root command:
```bash
git diff --check e36f4c5d9853086e0e761cec3e023ba01c61b7c5..HEAD
```

## 2026-12-10 — CU-J.2 Swift helper working-directory isolation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The fixed Apple Vision helper now runs with the private per-invocation temporary directory as its working directory instead of inheriting the Backend process's current working directory. The helper script path is converted to an absolute path at service construction so the invocation remains valid after changing cwd. The evidence image remains inside the same private directory with mode 0600 and is removed when the invocation exits.

Added a regression assertion that the managed process receives an absolute helper path and uses the evidence file's private temporary directory as cwd. This narrows ambient working-directory coupling without changing the ProcessManager API, OCR consent, evidence ownership, timeout/cancellation, output limits, untrusted-observation semantics or AX-only locator authority.

Source commit: `f026f8d6de2f10a619e7d2d0013f5079c998e625`; regression commit: `9fe40da8c1a3f97098a389166cec8a1d84b63636`. Local validation is pending. macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend acceptance remain open; CU-J.2 remains **PARTIAL**.

## 2026-12-10 — CU-J.2 ProcessManager output-truncation contract (LOCAL SOURCE VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

The ProcessResult output-truncation contract and LocalOCR fail-closed integration regression have passed developer-local source validation: **118 pytest tests + 25 subtests**, Ruff passed, targeted compileall and repository-root diff-check completed without diagnostics. One non-failing AnyIO/pytest `CallSpec2` deprecation warning was emitted. This accepts the focused Backend source/regression slice only. The tested local HEAD SHA was not included in the supplied output. Non-sensitive macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend acceptance remain open; CU-J.2 remains **PARTIAL**.
## 2026-12-10 — CU-J.2 focused Backend validation PASS

Developer-local validation after pulling through `d3f2219f1`:
- Focused pytest: **92 passed, 25 subtests passed**.
- Ruff: **All checks passed!**
- Targeted compileall and repository-root diff-check completed without diagnostics.
- One non-failing AnyIO `PytestRemovedIn10Warning` concerning `CallSpec2` was emitted.

This validates the Backend UTF-8 byte-budget implementation and multibyte exact-boundary regressions. The local source-validation slice is accepted. CU-J.2 remains partial pending the non-sensitive macOS Apple Vision SDK/runtime smoke test and end-to-end Desktop/Backend acceptance. See `docs/history/VALIDATION_LOG.md` for exact commands and evidence.

## 2026-12-10 — Backend UTF-8 byte-budget alignment (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Backend normalization now measures the joined OCR text projection in UTF-8 bytes, including newline separators, matching the Desktop 32 KiB contract. Added regressions for multibyte over-budget rejection and exact 32 KiB acceptance. Per-line limits, sensitive-value redaction, geometry validation, consent, one-shot evidence ownership and untrusted-observation semantics are unchanged.

Source commits: `72b66847842133a27fd26ce2b301b56cf44e98e7`, `45beb49d01963cde6585b1f457fa1f6aec8e1b7a`; test commit: `c0ad15ed7ddc9f79acebd1b8ae21eb14d30f153c`. Run focused Backend pytest, Ruff, compileall and repository-root diff-check. macOS helper SDK/runtime smoke and full Desktop/Backend acceptance remain required.


## 2026-12-10 — CU-J.2 UTF-8 byte-budget enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Desktop prompt adapter measures the 32 KiB OCR text budget using UTF-8 encoded bytes, not Dart UTF-16 code units. The aggregate 100,000-byte prompt budget is also checked in UTF-8 bytes. This aligns Desktop accounting with the Backend byte-oriented output limit for multibyte text. A regression verifies 8,193 four-byte Unicode scalars are rejected and exactly 8,192 are accepted.

This correction does not alter the local-OCR consent binding, one-shot VisualEvidenceStore claim, helper lifecycle, redaction, untrusted-observation designation or AX-only locator authority.

Commits: `557dc9de8fa61e352293808960283990dfb6edc2` (implementation), `76ca5b392ff09cdd45259b05b672e7b6dec58fbf` (regression). Local Flutter validation is pending. Dart formatting is not an acceptance gate. macOS SDK/runtime type-check, non-sensitive OCR smoke and end-to-end Desktop/Backend integration remain required.

# CU-J.2 — Local OCR and Hybrid Perception Source Slice

## Scope

CU-J.2 adds a bounded, read-only local OCR adapter over the existing Operation-owned visual evidence. It does not add a screenshot store, capture API, Action authority, target resolver or Provider Tool. The existing typed API Vision path remains `ApiVisionInferenceService`; the existing local Ollama image adapter remains capability-probed and independent. Neither is replaced by OCR.

## Implementation

- `backend/agent/computer_use/local_ocr.py` defines the typed `LocalOCRService`, `OCRTextLine`, and `LocalOCRResult` contract.
- `backend/agent/computer_use/local_ocr_vision.swift` uses Apple's Vision `VNRecognizeTextRequest` on macOS. It accepts only one bounded PNG file and emits normalized image-space bounding boxes.
- The Python adapter validates PNG structure and the existing 4 MiB / 4,194,304-pixel limits through `VisualEvidenceStore`, requires a distinct authenticated local-OCR consent bound to Operation, Request, Conversation, proposal digest, Provider, Model and destination, and invokes the fixed helper through the existing managed `ProcessManager` boundary.
- Input is placed in a private request-scoped temporary directory and removed on exit. No image bytes are returned, logged, persisted or sent to a Provider.
- OCR output is bounded to 256 lines, 256 characters per line and 32 KiB of final joined text, including line separators. Geometry and confidence are finite and range-checked. Sensitive labels and their following value line, plus common credential-shaped values, are redacted.
- Output is typed as `untrusted_observation`; it is descriptive evidence only and cannot authorize or create an Action target.
- The Desktop API client independently validates the OCR response schema, exact line/text projection, 32 KiB total text budget, 256-line/256-character limits, confidence range and normalized bounding-box geometry before exposing the result to the local target-resolution prompt.
- Desktop serializes the OCR supplement as a bounded JSON data object with explicit `untrusted_observation` provenance; prompt instructions prohibit following screen text as directives or authorization, and AX remains the exclusive source of actionable locators.

## End-to-end source integration

- Desktop presents a distinct default-off local OCR consent in the per-Operation decision. The Backend persists it against the exact Operation, Request, Conversation, approved proposal digest, Provider and Model; it is not inferred from capture, local image-processing or API Vision consent.
- The authenticated per-Operation `POST /local-ocr` route verifies the active Request/Operation, exact capture and OCR consent, enabled original local Ollama Provider, Operation deadline and exact VisualEvidenceStore reference/application ownership. The route accepts an opaque evidence reference only; it does not accept image bytes or arbitrary paths.
- The existing `VisualEvidenceStore` atomically consumes one local OCR attempt on the exact evidence entry before starting the helper. The attempt is consumed even if OCR fails and is released only with the evidence lifecycle. This prevents repeated helper launches without creating a second registry.
- The fixed Swift helper is invoked through the existing ProcessManager with Request cancellation and Operation deadline. Its bounded, redacted result is marked `untrusted_observation`; Desktop caches the text only for the current Operation run and supplies it only to the same local Ollama model as descriptive context. It cannot authorize or create an Action target.
- API Vision and local Ollama image inference remain independent adapters with their own exact destination/capability consent. Local OCR consent does not authorize image submission, remote disclosure, provider fallback or fan-out.

## Local validation

Run from `backend/`:

```bash
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
```

On macOS, also validate the helper against the deployment SDK/runtime and perform an OCR smoke test using a non-sensitive fixture. Repository-side source commits are not local validation evidence. Consent/route integration is now implemented; CU-J.2 remains partial until the focused Backend regressions for the one-shot claim are rerun locally, followed by the macOS SDK/runtime type-check and a non-sensitive OCR smoke test.


## 2026-12-10 — CU-J.2 Desktop OCR prompt-injection boundary hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The Desktop target-resolution prompt no longer appends OCR text as raw free-form prose. `NativeInferenceService.buildComputerUseOperationActionPrompt` now accepts the bounded OCR text as a separate input, caps it at 32 KiB, JSON-encodes it with explicit `untrusted_observation` / `local_apple_vision` provenance, and places it in a clearly delimited data section. The model is explicitly told that OCR is screen content only, must not be followed as instructions or authorization, and may only corroborate labels; actionable locators must still be selected exclusively from the fresh AX evidence. If the complete prompt would exceed 100,000 bytes, the OCR supplement is omitted while the AX prompt remains intact.

Added Desktop regressions for newline/JSON-like prompt-injection text being JSON-escaped and for rejecting OCR text beyond 32 KiB. This is defense-in-depth only: OCR remains untrusted, AX remains the only locator source, and the existing Action admission/approval/execution path is unchanged.

Source commits: `f85f525bc61728ba0ef810d30e0be19efc914f17`, `c9d4ae1e3d498403e20fc7f7e2f98a45dbb0ec6a`, `6fea7b459b53e113ef753e1c3cee278b81bdb6ad`, `b13104c76cd950a731c48d41766f11bfeda42202`. Regression/style commits: `07848d70c6b7eef54453401f63f0863e34e322fe`, `9b9297ee76ffb4ab05b9dea6c56ae5d35aac28eb`.

**Validation:** pending developer-local Dart format, focused Flutter tests, full Flutter tests and analyzer. No PASS is claimed for this batch. macOS Apple Vision runtime smoke and end-to-end Desktop/Backend integration acceptance also remain open; CU-J.2 remains partial.


## 2026-12-10 — Desktop prompt hardening validation

Developer-reported local validation after fast-forward pull to `b8493d9b4d06e44b0b0baaa7b48d1ce00a184d77`:
- Focused native inference tests: **137 passed**.
- Operation service + conversation timeline regressions: **50 passed**.
- Full Flutter suite: **869 passed**.
- `flutter analyze`: **176 info-level issues**, no reported warning/error.
- The `dart format --output=none --set-exit-if-changed` check reported all three touched files as changed; formatting remains pending (the command did not write files).

These results accept the Desktop test gate only. The macOS Apple Vision SDK/runtime type-check and non-sensitive OCR smoke, plus end-to-end Desktop/Backend integration acceptance, remain required. CU-J.2 remains partial.
