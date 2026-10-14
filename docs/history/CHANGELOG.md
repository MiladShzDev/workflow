## 2026-10-14 — Add task-terminal payload-shape diagnostics (NOT VALIDATED)

- `TaskService.terminalDiagnosticSummary` now reports whether task diagnostics came from `execution.tasks` or `context.tasks`, counts both collections independently, and records up to five task key sets plus status/identifier/error-field presence. This helps diagnose placeholder summaries such as `-:failed:-` without adding arbitrary task payload values to the new shape field.
- Added regression tests for execution-task selection and context-task fallback.
- Validation: source review only. `dart format`, focused Flutter tests, and `flutter analyze` were NOT RUN because this editing environment has no local Flutter/Dart runtime. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-14 — Fix narrow Workspace Explorer header overflow (validation pending)

- The latest successful E2E log localized the 28-pixel horizontal overflow to the narrow header Row. The title now uses `Expanded` in the narrow layout, leaving room for the back button and actions while ellipsizing long paths.
- Added a widget regression at a narrow viewport. Commits: `04d2040eae7a49743749243c6cae92c4a253119f` and `83618348c3e6b2209b2986b884af2e64c1afac63`.
- New fix/test validation is pending; no test PASS is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-14 — Ignore stale Workspace visibility work after terminal transition (validation pending)

- Workspace Explorer now checks request activity after asynchronous challenge, scan, frame, and evidence-report steps. An in-flight scan response cannot replace the listing after the request ID is no longer active.
- Added a widget regression test for a pending challenge response arriving after terminal transition.
- Implementation commit: `4cc2e1f35883a42d874f428d06b5f5b8bcf9f5c7`; test commit: `72aa7f0c720f4d7fadb5c0e9b173d946a1e78159`.
- Validation NOT RUN; no test PASS is claimed.

## 2026-10-14 — Stop accepted SSE clone reads and refresh My Workspaces (validation pending)

- After a ChatGPT semantic network candidate passes the existing admission checks, request cancellation of the cloned SSE reader; do not mark the capture complete merely because it was explicitly cancelled.
- Refresh the sidebar's root workspace projection after task completion so newly created root-level folders appear in My Workspaces.
- Validation NOT RUN: formatter, focused Flutter tests, analyzer, backend tests, and macOS E2E remain pending.

## 2026-10-14 — Add request-correlated polling timestamps (validation pending)

- Added ISO-8601 timestamps and request IDs to Desktop task polling diagnostics, including terminal and timeout records.
- Added request-correlated start/end/error timestamps and response-state logging to Workspace visibility challenge calls.
- Purpose: distinguish residual task polling from visibility polling in a fresh user log. This is instrumentation only; no runtime cause or fix is claimed.
- Validation NOT RUN: Flutter tests, formatter, analyzer, backend tests, and macOS E2E remain pending.

## 2026-10-14 — Add request-correlated Workspace visibility verification (validation pending)

- Added a bounded Backend visibility challenge/report contract and wired ExecutionEngine to await complete Desktop evidence rather than marking every UI visibility request failed immediately.
- Workspace Explorer now discovers the expected nested directories, scrolls each expected row into the viewport, waits for a rendered Flutter frame, and reports only paths whose row intersects the viewport. File-content verification remains independent and fail-closed.
- Backend and Desktop regression tests were added but NOT RUN. Follow-up hardening preserves content-verification reasons, rejects evidence after completion, retries partial UI evidence, and normalizes path separators. Post-terminal logging is not yet resolved. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Propose request-scoped Desktop visibility verification (DESIGN ONLY)

## 2026-10-14 — Propose request-scoped Desktop visibility verification (DESIGN ONLY)

- Added ADR-045 for a request-correlated Desktop render acknowledgement. It rejects the unsafe shortcut of treating filesystem existence/read-back as proof of UI visibility and outlines a bounded verification-pending lifecycle plus post-terminal log correlation.
- No runtime code changed and no tests were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Fix terminal diagnostics for nested UI verification failure (NOT VALIDATED)

## 2026-10-14 — Fix terminal diagnostics for nested UI verification failure (NOT VALIDATED)

- Updated desktop terminal diagnostics to read the actual nested execution response, including `execution.reason`, `verification.workspace_ui_visibility.status`, and failed task/action summaries.
- Updated the unit test to model the real response shape. The observed task failure itself is not fixed: execution intentionally fails closed while Desktop UI visibility has no independent evidence. The next runtime batch must provide real UI evidence rather than treating filesystem existence as UI visibility.
- Commits: `07d4840a19cc5ab8a9bf51757ef8071bb2d5260d` and `e7d75d5af744eaffe9893bca0ce95dceae932a50`. Tests, formatter, analyzer, backend checks, and macOS E2E have NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Add regression for completed stream missing assistant semantic graph (NOT VALIDATED)

## 2026-10-14 — Add regression for completed stream missing assistant semantic graph (NOT VALIDATED)

- Added a privacy-safe synthetic SSE regression for the latest failure shape: a semantic-looking string in unrelated context is not trusted, and a completed assistant message lacking the required `operations` field does not produce a semantic candidate.
- The latest user-run evidence points to an absent/incomplete assistant-owned semantic payload, not a demonstrated parser failure on a valid graph. This change is test coverage only; it does not repair the upstream provider response.
- Test commits: `68a536d003b81e990b0a3736bba3c9409287d78c` and `f3f2995552919be9196ae6c181e2b02bb97add7e` (SSE fixture separator correction). Test, formatter, analyzer, backend validation, and macOS E2E have NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Add terminal task failure diagnostics (NOT VALIDATED)

- Desktop task polling now emits a bounded summary of terminal message/reason, execution and verification states, and failed execution subtasks so a subsequent E2E log can identify why a task ended as `failed` after creating workspace artifacts.
- Added a unit test for the diagnostic summary. This does not change task lifecycle semantics or fix the observed partial-side-effect inconsistency. Tests, formatter, analyzer, backend checks, and macOS E2E were NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Propagate active cancellation to delayed WebView submit (NOT VALIDATED)

- Active request IDs now retain their WebViewController so `cancel(requestId)` can best-effort signal the page as well as set the canonical Dart cancellation flag.
- The page-side cancellation signal uses a JSON-encoded request ID and a bounded 256-entry marker array. The delayed `submit` retry checks and consumes its marker before clicking Send or dispatching Enter. This narrows the cancellation-before-submit race; it cannot undo a submit already dispatched, and the page-side signal can fail or arrive late.
- Added a focused test for JSON-safe request ID encoding and the bounded page marker registry. The test was added but NOT run. No local checkout or Dart/Flutter executables are available in this editing environment, so formatter, focused Flutter tests, analyzer, backend tests, and macOS E2E remain NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Delayed WebView submission remains cancellable only cooperatively (NOT VALIDATED)

- Source audit identified a remaining timing window: injected JavaScript schedules the actual prompt submit 300 ms later while returning success immediately. A cancellation after the Dart-side post-await check can be acknowledged without preventing that timer callback. This is an inspection finding only, not a validated fix or runtime reproduction.
- Follow-up: add request-scoped cancellation propagation into the page-side closure or an awaited submit handshake, plus deterministic regression coverage. No tests, formatting, analyzer, backend checks, or E2E were run here. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Preserve cancellation requested before WebView activation

- Added a bounded pending-cancellation registry in the Desktop bridge. A cancellation received before send is consumed by the next matching send.
- Added regression coverage for pre-activation cancellation and one-shot consumption; updated the bridge failure reason for cancellation registration failure.
- Validation NOT RUN. In-flight JavaScript evaluation remains non-preemptible.

---

## 2026-10-14 — Inspect provider/WebView cancellation propagation

- Traced the existing cancellation path from TaskRunner through RequestWorker and ExecutionEngine to the Desktop bridge, and confirmed the WebView observer uses cooperative cancellation checks.
- Recorded two unresolved timing limits: in-flight JavaScript evaluation is not preempted, and cancellation before WebView activation can be lost because inactive IDs are rejected and start clears cancellation markers.
- No code fix or runtime validation is claimed in this entry. Focused tests and local backend/Desktop validation remain required.

---

## 2026-10-14 — Cancel deferred semantic admission with request lifecycle

- TaskRunner now tracks deferred semantic-admission coroutines by request ID and cancels the matching coroutine after RequestWorker successfully transitions the request to cancelled.
- Completion cleanup removes task handles and logs unexpected task exceptions without logging exception text.
- Added regression coverage for cancellation while admission is blocked and documented the lifecycle contract.
- Validation remains pending locally. Coroutine cancellation alone does not prove that a provider/WebView operation has stopped; adapter-level cancellation remains a separate verification requirement.

---

## 2026-10-14 — Guard against late semantic admission after terminal state

- TaskRunner now rejects missing/terminal request state after asynchronous semantic admission returns, before project initialization or downstream execution.
- Added a backend regression test for a terminal transition occurring during admission and documented the rule in the Request Lifecycle Contract and proposed ADR-044.
- Validation remains pending; this does not claim cancellation of an in-flight provider/WebView interaction and does not resolve the original failed-task/side-effect inconsistency.

---

## 2026-10-14 — Add Workspace directory navigation

- Workspace scan accepts a workspace-relative `path` query parameter and delegates boundary/symlink validation to the existing filesystem manager.
- Workspace Explorer can navigate into directories and back to their parent, making nested workspace files reachable from the UI.
- Added regression tests for path-scoped scans and folder navigation; validation remains pending.
- No task lifecycle behavior changed. The mismatch between failed task status and reported filesystem side effects remains open.

---

## 2026-10-14 — Record repeated task-status/side-effect inconsistency

- Recorded the latest E2E run where semantic admission was accepted with 9 operations and the observer completed, yet task polling reported `failed`; user reports the expected files exist in Finder and creation actions appear in Actions.
- Updated Workspace evidence: the scan returned one parsed entry (HTTP 200), not zero. Source inspection confirms the Workspace pane renders a flat scan result list without directory navigation, which may explain why nested files are not visible; returned entry path/type is not logged, so this remains a candidate cause.
- No runtime change in this diagnostic update. The backend failure response and request-correlated action/event ordering are missing, so changing terminal-state behavior now could hide a real execution failure or allow unsafe late side effects.
- Validation NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Record WebKit termination during semantic-admission capture (diagnostic follow-up)

- Recorded the latest E2E evidence: incomplete ChatGPT SSE capture followed by WebKit main-frame process termination, JavaScript evaluation failure, and provider rejection as `chatgpt_webview_javascript_unavailable`.
- Recorded Workspace scan diagnostics showing HTTP 200 with zero API/parsed entries. This run does not show accepted semantic operations, so no file-write success is inferred.
- No runtime behavior changed in this follow-up because the evidence does not establish the cause of process termination or prove polling continued after the UI failure. Existing process-recovery/controller-generation logic remains subject to a fresh macOS E2E check.
- Validation NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Align terminal task polling and instrument workspace refresh (validation pending)

- Code inspection found a client/backend lifecycle contract mismatch: backend terminal states also include `intelligence_proposed`, `clarify`, and `rejected`, but Desktop status parsing/polling did not accept these states. The client now recognizes them as terminal and has a regression test that verifies polling stops.
- Added privacy-conscious poll diagnostics (poll count, normalized status, terminal decision, and timeout count) and workspace scan/explorer diagnostics (HTTP outcome, parsed entry count, refresh token/generation). No task content, file contents, or absolute workspace path is logged.
- The supplied E2E log does not expose status response bodies or workspace scan payloads, so the specific reason for the reported 20-second tail and empty pane remains unconfirmed. These diagnostics are intended to distinguish a client lifecycle mismatch from an empty/mismatched workspace scan on the next run.
- Formatting, focused Flutter tests, analyzer, and fresh macOS E2E have NOT RUN here. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-14 — Refresh Workspace UI after terminal task result (validation pending)

- The latest macOS E2E report confirms that the requested directory and both files exist on disk, while the Workspace pane remains empty until it is refreshed. The explorer previously scanned only during initialization or explicit user refresh.
- Added a parent-provided refresh token so the Workspace pane re-runs the canonical workspace scan after task completion, without restarting the app. Added a widget regression test for the token-triggered refresh.
- This addresses stale Workspace presentation only. The cause of continued task-status GET polling after the UI shows `failed` remains unconfirmed and is not changed in this batch.
- Desktop formatter/tests/analyzer and a fresh macOS E2E have NOT RUN here. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-13 — Permit workspace-root listing in existing-workspace admission (validation pending)

- The developer reran the focused backend suite after the first routing fix and reproduced the same single failing assertion (1 failed, 30 passed).
- Follow-up inspection found the existing-workspace admission predicate rejected the valid `list_files` path `.`, so the new route still did not admit the test's root-listing graph.
- The predicate now permits exactly `path="."` for `list_files`; dot segments and parent traversal remain rejected for other operations.
- Implementation commit: `ea151169548b6d4483ec92bb9a2f1d03d7de41f8`. The focused suite has NOT been rerun after this change. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-13 — Prioritize explicit existing-workspace artifact requests (validation pending)

- Local backend validation reported 1 failure and 30 passes: a PROJECT-classified request with `workspace_name`, root-level artifact paths, and a `computer_use` step was routed into Project planning and returned `handled=True`.
- The admission boundary now gives precedence to a validated existing-workspace artifact graph when `workspace_name` is explicit and no explicit project identity (`project_name`, `project`, or `name`) is supplied. Explicit Project identity continues to use provider-backed Project planning.
- The graph still routes through the existing local execution intent and ActionProtocol/ActionValidator boundary; this does not itself claim that UI visibility was verified.
- Implementation commit: `96b6c708015a766f75f85e890526c3f54edca97e`. Validation after this fix is pending. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-13 — Route verified PROJECT artifact graphs through existing workspace execution (validation pending)

- The latest macOS E2E accepted a PROJECT semantic graph with verification/UI-visibility steps, but no workspace files appeared. The existing-workspace route rejected these operation kinds before local ActionProtocol execution.
- Expanded the bounded PROJECT artifact allowlist to include project-folder declaration and explicit read-back/content/UI-verification/report steps. Relative paths remain validated; report_operation_results must require verified results. Execution still goes through the existing local ActionProtocol/ActionValidator boundary.
- Added regression tests for the Batch25Acceptance-style graph and traversal-path rejection. UI visibility remains a separate evidence requirement and is not inferred from filesystem read-back.
- Validation is pending; no test or E2E pass is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-13 — Add privacy-safe deferred Task failure diagnostics (validation pending)

- Deferred task execution now logs request ID, returned status, response-key metadata, exception type, traceback locations, and whether failure state was recorded. Exception text and task/provider payloads are not emitted to logs.
- The task response retains the existing failure detail for the UI/API. Added focused backend regression tests for returned failures, raised exceptions, and log payload privacy.
- Validation has NOT RUN in this environment. This is observability work only; it does not claim to fix the underlying failed Task or Workspace visibility discrepancy. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-13 — Add privacy-safe locations for semantic-looking SSE strings

- Added bounded structural locations for decoded SSE strings containing either semantic schema marker. Diagnostics report event index, root type, nesting depth, a fixed scope category, length, marker booleans, and assistant-text-active state without emitting property names or payload values.
- Added regression coverage for location reporting and payload privacy. Validation has not run; extraction/admission gates are unchanged and the E2E failure is not claimed fixed.

---

## 2026-10-13 — Use semantic-admission-specific prompt markers

- Corrected SSE diagnostics that incorrectly evaluated an NLU prompt using planning-only markers. Semantic-admission diagnostics now recognize the NLU-layer identity, `USER REQUEST:`, `intent_class`, and `operations` without logging prompt contents.
- Added regression tests for marker recognition and privacy. Local validation has not run; this improves diagnostics and does not claim the semantic response failure is fixed.

---

## 2026-10-13 — Fail fast on completed semantic stream without admissible payload

- Traced the home-screen prompt through task submission, generic intent admission, internal JSON-only NLU prompt construction, Provider send, and Desktop SSE/DOM extraction.
- Added a bounded terminal failure classification after three completed-stream fallback misses: `semantic_payload_missing` or `semantic_fallback_rejected`, rather than waiting for a generic response timeout. Semantic schema, freshness, and template checks are unchanged.
- Added regression tests for the threshold and fail-closed cases. Validation is pending; this does not claim the provider's missing semantic response is fixed.

---

## 2026-10-13 — Count assistant messages across inspected same-origin frames

- Fixed a DOM freshness blind spot: assistant-role elements are now counted across the top document and inspected same-origin iframes, not just the top-level shell. The DOM walker keeps counting frames even when semantic candidate collection has reached its cap.
- Added regression coverage ensuring an explicit zero assistant count is not replaced by a semantic-candidate count. Validation pending; no test pass is claimed.

---

## 2026-10-13 — Count assistant messages independently from semantic DOM candidates

- Corrected the semantic fallback freshness signal: assistant message count is now measured independently from the number of semantic JSON candidates extracted from the DOM. This avoids treating “no semantic candidate found” as “no new assistant message.”
- Added regression coverage for the count precedence and legacy snapshot compatibility. Validation remains pending.

---

## 2026-10-13 — Reconstruct semantic JSON split across assistant-owned channels (validation pending)

- Added a last-resort semantic extractor path that joins assistant-visible text with assistant-owned model_dil_v2 constants only after independent extraction fails.
- Admission still requires a complete parseable JSON object with `intent_class` and `operations`, and rejects the known semantic template; user/system/context content is never combined.
- Added regression tests for split reconstruction and invalid-join rejection.
- Based on the latest log's content-free diagnostics (complete SSE, partial markers in both assistant channels); raw provider content was not logged, so the precise original split is not verified.
- Validation remains NOT RUN locally: Dart format, focused Flutter tests, analyzer, and real macOS Desktop E2E. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-13 — Recover provider WebView after WebKit process termination (validation pending)

- Added a generation- and controller-identity-guarded recovery path for `webContentProcessTerminated`; hidden ProviderRuntime rebuilds only when recovery is explicitly pending.
- Moved initial response snapshot acquisition inside the bridge request `try/finally` and prevent prompt submission if the controller was unregistered during snapshot acquisition.
- Added regression tests for recovery state and stale-generation callback rejection. Interrupted prompts are not automatically replayed.
- Remote code/test commits: `b4e95413db4d49f02ee345d13a5eda46d687ea77`, `40e2ec25528f4a0d14984c883ac0f6ef584e73f7`, `f949c281bd94be1a142e890fdd95e831cbcada8a`, `ea288f80cefe1d7a5d12de799a0655f479d84cab`, `173d9d4488a4b49a0ceb29b2dc68d14772717859`, `a4d7e12d83b0c8773f559d63af813e14304401dd`, `40547e5828f9d7919460394ec0e704330bb60e55`, `eb06dadbf65d36eafad2ac6a339736cca743d18a`.
- Validation pending: local formatter, focused Flutter tests, analyzer, and real macOS Desktop E2E have not run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-13 — Fix empty-baseline semantic fallback and add bounded diagnostics

- A fresh semantic DOM/body-delta fallback no longer requires an initial assistant response signature; it still requires a higher assistant-message count and valid semantic graph, while rejecting known replays and prompt echoes.
- Added privacy-preserving fallback diagnostics for snapshot availability and lengths. Validation pending; Phase 25.7 remains unaccepted.

## 2026-10-13 — Prevent stale DOM from masking semantic body-delta fallback

- Semantic fallback now validates DOM response and body delta independently and uses a fresh valid candidate when available. Stale/invalid candidates remain rejected.
- Added focused regression tests. Validation pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-13 — Normalize semantic fallback baseline and tighten regression coverage

- Baseline signature comparison uses the observer's normalization. Prompt-echo and invalid-schema rejection tests now cover cases with otherwise-valid freshness evidence.
- Validation pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-13 — Require a baseline signature for semantic DOM fallback

- Tightened semantic fallback freshness: the baseline response must be known, the message count must increase, and the candidate must differ from the baseline and prompt. Missing baseline evidence is rejected.
- Regression coverage updated. Validation pending; Phase 25.7 remains unaccepted.

## 2026-10-13 — Fail-closed fresh DOM fallback for semantic admission

- Removed the early observer rejection that skipped DOM/body-delta inspection after a completed SSE stream with no extractable semantic response.
- Added a freshness- and schema-gated semantic fallback plus regression tests for stale, prompt-echo, malformed, and unverifiable candidates.
- Validation pending; this change does not establish Phase 25.7 acceptance.

## 2026-10-13 — Separate assistant-owned semantic evidence from context markers

- Added content-free SSE diagnostics for semantic markers found in assistant-owned text and allowlisted metadata, separate from whole-stream scans that can include system/user context.
- Added regression coverage for schema-key words present in system context but absent from assistant output.
- Validation pending; this is a diagnostic correction, not a semantic-extraction fix or Phase 25.7 acceptance.

## 2026-10-13 — Deep-escape semantic JSON normalization

- Improved bounded semantic JSON candidate normalization for repeated serialization escapes; added a six-layer nested encoding regression test.
- Validation pending; real Desktop E2E is not yet confirmed fixed.

## 2026-10-13 — Safe nested semantic decode diagnostics

- Added bounded metadata-only diagnostics for nested decode depth, decoded JSON root types, semantic map/template discovery, extraction success, and coarse decode failure reasons.
- Added regression coverage for multiply encoded constants and malformed semantic-looking strings. Payload contents remain redacted.
- Validation pending; this does not claim the real Desktop semantic-admission failure is fixed.

## 2026-10-13 — Latest Desktop semantic-admission failure and source-revision caveat

- The latest `log.txt` reports request `c3373d4d-fd9f-4f04-9def-b26b1f48583d` failing with `semantic_resolution_failed`, despite a complete 15,847-character capture and 17 valid JSON data lines. The batched constants patch carries a Map value; extraction produced no semantic response.
- The run did not record the Git SHA, so it is not possible to tell whether it exercised commit `88e967ebef76bed37a9018d0dc615965eccbab19`, which moves allowlisted constants-path handling ahead of recursive Map descent.
- Required: validate the current branch locally and rerun the actual Desktop E2E. This entry records failure evidence only; it does not claim the fix is validated or Phase 25.7 accepted.

## 2026-10-13 — Preserve structured semantic objects in constants patch

- Semantic extraction now checks assistant-owned `model_dil_v2/constants` map values for an explicit nested semantic object before flattening strings. Added a regression test. Formatting, focused tests, analyzer, and real macOS E2E remain pending.

---

## 2026-10-13 — Reconstruct assistant-owned model_dil_v2 semantic constants

- Added a narrowly scoped semantic extraction source for `/message/metadata/model_dil_v2/constants`, gated by active assistant text-message ownership. User/system/context messages clear the candidate buffers; `fallbackMarkdown` is not accepted as semantic data.
- Added regression tests for the observed metadata patch path and rejection when constants appear only after a context-only message.
- Validation pending: formatting, focused Flutter tests, analyzer, and real macOS Desktop E2E have not been run in this editing environment.

---

## 2026-10-13 — ChatGPT semantic string decoding

- Extended ChatGPT semantic extraction to try bounded nested JSON decoding and escaping variants, including Unicode-escaped quotes/braces. Candidate acceptance remains guarded by JSON parsing, required semantic keys, and canonical-template rejection.
- Added a regression test for Unicode-escaped semantic JSON embedded in a provider string. Validation pending; no test pass is claimed for this latest edit.

---

## 2026-10-13 — Semantic SSE shape diagnostics (validation pending)

- Latest macOS trace shows the capture is complete (7,882 chars; three valid JSON data events; terminal marker detected), but semantic extraction still returns null. This disproves a transport timeout as the current failure and localizes the remaining issue to the captured event shape or semantic-candidate filtering.
- Added content-free diagnostics for parsed JSON root types, count of objects containing both semantic keys, count of template-shaped candidates rejected by the extractor, encoded strings containing both key names, and observed ChatGPT message patch operation/path pairs. No response text is emitted.
- Added a regression test for patch-fragment structure diagnostics. It has not been run in this environment. Re-run focused Flutter tests and the same Desktop E2E; use the new metadata to implement the exact parser correction.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked; PR #302 remains Draft/unmerged.

---

## 2026-10-13 — Completed ChatGPT semantic capture failure handling (validation pending)

- Completed semantic-admission captures that cannot be parsed now fail promptly rather than timing out after 60 seconds.
- Semantic diagnostics now use the semantic JSON extractor and report bounded metadata only. Added regression coverage for the diagnostic selection and response-content redaction.
- The actual parser mismatch remains unresolved pending local test execution and a new Desktop log. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-13 — Completed ChatGPT semantic capture now fails fast (validation pending)

- Latest `log.txt` proves the fetch reader completed: HTTP 200, 7,880 captured bytes, 3 SSE data lines, terminal marker seen, and capture state published. Dart extraction still returned null despite the body containing the `intent_class` and `operations` key strings.
- Fixed the observer lifecycle gap: a completed semantic-admission stream with no extracted response is now surfaced as a terminal semantic extraction failure instead of being hidden until the 60-second `response_timeout`.
- Semantic-admission capture diagnostics now measure the semantic JSON extractor (not the planning-response extractor) and report only bounded metadata, including key presence and extracted character count. No response body is logged.
- Added a regression fixture for semantic diagnostic selection and content redaction. This is a fail-fast/diagnostic correction; it does **not** yet establish why the real 7,880-byte response fails extraction.
- Validation: no formatter, Flutter test, analyzer, or macOS Desktop E2E was run in this editing environment. Re-run focused tests and the same Desktop acceptance flow to obtain the new `semantic_resolution_failed` reason and semantic extraction metrics. PR #302 remains Draft/unmerged; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-13 — ChatGPT SSE capture/readback diagnostics (validation pending)

- Added bounded, metadata-only capture stage records for reader acquisition and each pending stream read. Completed/error metadata now includes byte/chunk counters, stop reason, terminal/completion flags, and published-state lengths; no SSE response body is logged.
- Added Bridge-side state and extraction summaries (probe present, capture lengths, completion flags, final record kind, and extraction result) to distinguish reader progress from Dart read-back/extraction failure.
- Added regression coverage for safe visibility of reader counters and stop reason, including query/body redaction. This is instrumentation only; the root cause of the empty Bridge response is not yet established.
- Local formatting, Flutter tests, analyzer, and real macOS Desktop E2E have not been run after these edits. PR #302 remains Draft/unmerged. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-13 — ChatGPT SSE reader failure diagnostics (validation pending)

- Added metadata-only `fetch-capture-error` records when the cloned conversation SSE reader throws. The record includes captured byte count, configured cap, terminal/completion flags, event time, and bounded error name; it never records the response body.
- Probe diagnostic output now removes URL query strings/fragments and exposes the capture-error metadata needed to distinguish reader failure from an empty capture. This does not explain or fix a WebKit content-process termination if the process dies before the record can be read.
- Added a focused regression test for metadata visibility and query/body redaction. No local formatter, Flutter test, analyzer, or macOS Desktop E2E was run in this editing environment.
- PR #302 remains Draft/unmerged. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-12 — WebKit semantic bridge failure diagnostics (validation pending)

- Latest developer-provided `log.txt`: focused backend unittest passed 3/3, but the macOS Desktop E2E failed after `WebResourceErrorType.webContentProcessTerminated`. The semantic observer then failed with `chatgpt_webview_javascript_unavailable`; the backend saw an unsuccessful Provider envelope and logged only `provider_response_unsuccessful`.
- Backend semantic-admission diagnostics now preserve the bounded Provider `reason` and provider name for unsuccessful envelopes, without logging response bodies.
- The WebKit semantic-response catch now logs bounded native `PlatformException` metadata (code/message/details) or a bounded error string, without logging prompt or response content. This is diagnostic hardening, not a claimed fix for the WebKit process termination.
- Added a regression test for preserving the Provider failure reason. Commits: `51c3926e47f6e8d40bae05efdd65663ffc33eeb5`, `2188e5dcd3709ad495388c982f20231554ba739e`, `d101b1a340df133743e55efb656f75d6c8155567`.
- Validation: not run in this editing environment. Run the focused backend unittest, `flutter test test/services/webview_bridge_service_test.dart`, `flutter test test/webviews/webview_bridge_service_semantic_extraction_test.dart`, and `flutter analyze` locally; then reproduce the real macOS Desktop E2E and inspect the new native error detail.
- Phase 25.7 remains OPEN / NOT ACCEPTED until both exact-content files are created, read back through the application's normal actions, and visible in the Desktop UI without restart. Phase 26 remains blocked.

---

## 2026-10-12 — Correct dependency normalization regression assertion

- Developer-run focused unittest result: 2 tests passed and the numeric dependency normalization test failed only on an assertion against the diagnostic helper. The resolver had already successfully normalized `[0]` to `["0"]`; the diagnostic helper is intended to explain rejection paths and returns a generic fallback for otherwise valid payloads when invoked directly.
- Removed the invalid assertion about the diagnostic helper's generic fallback; retained the behavioral assertion on the canonical resolved operation. The corrected focused test has not yet been rerun. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-12 — Canonical semantic dependency normalization

- The latest Desktop E2E graph used integer dependency indexes, while the canonicalizer accepted only non-blank strings and rejected the entire graph.
- Kept the canonical representation as strings but added a narrow compatibility normalization for non-negative integer indexes; booleans, negative integers, blank strings, and other types remain rejected. Updated the NLU prompt to prefer string indexes and documented the accepted compatibility form.
- Added regression coverage for numeric-index normalization and rejection of boolean/negative indexes. Source edits are not locally executed here; run the focused unittest and repeat the real Desktop E2E. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---

## 2026-10-12 — Canonical semantic rejection diagnostics

- Added field-level diagnostic reasons for canonical semantic graph failures, including invalid evidence entries, dependency values, file operation parameters, and empty graphs. Validation remains strict; no execution behavior changed.

---

## 2026-10-12 — Semantic admission accepts verification graph operations (validation pending)

- The supplied Desktop log shows a valid nine-step TASK graph rejected at indexes 3–8 because `read_file`, `verify_file_content`, `verify_workspace_ui_visibility`, and `report_operation_results` were absent from the semantic resolver's allowed operation kinds.
- Updated the semantic admission allowlist and provider prompt to recognize those explicit read-back, verification, visibility, and reporting steps. They remain declarative semantic steps; this change does not itself execute them or authorize reporting unverified success.
- Added a regression test for the exact nine-operation shape from the acceptance scenario.
- Validation: not run in this editing environment. Run the focused backend unittest and the real Desktop E2E. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked until real UI creation and exact-content read-back succeed.

## 2026-10-12 — Record unresolved macOS WebView process termination

- Recorded the latest developer-local Desktop run: focused Flutter tests passed (7 + 35), analyzer completed with info/warning diagnostics, but real macOS E2E failed after the WebKit main-frame content process terminated and the bridge response was empty.
- The local fast-forward pull was blocked by an uncommitted edit to `desktop/lib/services/webview_bridge_service.dart`; the exact tested revision is unresolved. No production fix is claimed.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-12 — Desktop WebView probe scope reduction (local validation pending)

- The supplied macOS log shows the network probe consuming and recording responses unrelated to the assistant conversation, including a 94,250-byte ChatGPT sentinel response, before the WebKit content process terminates. This is a concrete source of unnecessary WebView work; the log alone does not prove it is the sole crash cause.
- Narrowed response-body cloning/stream inspection to `/backend-api/f/conversation`; other ChatGPT fetch responses now retain only bounded request/result metadata and are not cloned or read by the probe.
- Source commit: `dd8ad441152056231105ff8d005c96861f667c28`. Local Flutter test/analyzer and macOS Desktop E2E are still required; no fix validation or acceptance is claimed.

## 2026-10-12 — Provider action validation test fixture contract

- The latest focused run reached the provider bridge but the test double did not implement the bridge's `send(..., interaction_kind=...)` contract; its missing `capabilities()` method also caused local semantic-resolution noise.
- Updated the mock provider to expose capabilities and accept the keyword-only interaction kind, so the regression exercises path-traversal rejection at the real ActionProtocol/ActionExecutor boundary rather than failing due to a malformed test double.
- Test execution is still pending after this change; no passing result is claimed.

## 2026-10-12 — Explicit provider fallback — generic semantic errors

- Extended the explicit-provider fallback to ordinary exceptions from local semantic resolution, not just `ProviderRequiredError`. Without an explicitly named provider, the existing fail-closed `semantic_resolution_failed` behavior is preserved.
- Provider responses still pass through strict `ActionProtocol.normalize_many_strict` and the existing action execution boundary.
- Source commit: `6d7934b9f87c8eb0b9b59ad26c3fd3f580b59ba9`. Local validation pending; no test pass is claimed.

## 2026-10-12 — Execution routing — explicit provider fallback and coding completion guard

- When local semantic resolution fails, an explicitly named provider can now continue through the existing provider execution path; provider output remains subject to strict ActionProtocol normalization and the normal action execution/validation boundary.
- Coding tasks can no longer be marked complete solely because a semantic response says `requires_execution: false` when no executable action exists.
- Updated routing tests to mock the current `ExecutionEngine._select_provider()` seam rather than the obsolete `engine.router.select_provider` seam.
- Source commits: `8f803911c0aa5d3ded3e67d71dd3d2d553c3b6af`, `6bca5ddd543cb6fa41721be4bf74c319865f274d`, `3d9d47cc0ebbc7875d90d400d89859855faa0fab`. Local validation is pending; no test pass is claimed.

## 2026-10-11 — Phase 25.7 — add installer-size failure diagnostic (validation pending)

- Added the generated installer character count to the bounded WebView evaluation-error log to help investigate `FWFEvaluateJavaScriptError` occurring before the installer-entry marker.
- Source commit: `d07cc35f634ea20793915da9000ac94e65c7a1ab`. This is diagnostic instrumentation only; local formatting, focused tests, analyzer, and macOS E2E remain pending. Phase 25.7 remains open and unaccepted.


- Repository inspection found the current bridge source directly evaluates `installerScript`, while the preceding context/validation entry describes a guarded parse/evaluation wrapper that is not present in the inspected file.
- Recorded the mismatch and validation gate. No production code fix, local validation, or E2E acceptance is claimed.

## 2026-10-10 — Phase 25.7 — Bound probe-install retries and expose error detail (validation pending)

- The latest macOS run shows probe installation fails with PlatformException while the basic JS smoke check passes. The focused semantic extraction test suite passed all 35 tests before this latest diagnostic-only edit; real E2E remains failing.
- Added a per-controller attempted guard to prevent repeating the same failing probe installation on every response poll, and log up to 240 characters of the native/JS error string without logging page or response content.
- Source commits: 14797a9d055fd7a10002881d1b1acdc948625336 and 5f9bde6a9f6c5c825179740e1499c047846c34e0. Current edit requires local formatting, focused tests, and a new macOS run.

## 2026-10-10 — Phase 25.7 — Isolate network probe installation (validation pending)

- Moved the existing bounded ChatGPT Fetch/XHR network-probe installer to its own WebView JavaScript evaluation before the DOM snapshot evaluation.
- Added an install-stage marker so local logs can distinguish probe installation failure from snapshot evaluation failure. Existing SSE capture behavior and bounded payload handling are retained.
- Source commit: 46873fdb28efe58bc806d5da31e2d75acf324dde. Local formatting, focused Flutter tests, and real macOS Desktop E2E remain pending; Phase 25.7 is not accepted.

## 2026-10-10 — Phase 25.7 — Isolate network probe installation (validation pending)

- Moved the existing bounded ChatGPT Fetch/XHR network-probe installer to its own WebView JavaScript evaluation before the DOM snapshot evaluation.
- Added an install-stage marker so local logs can distinguish probe installation failure from snapshot evaluation failure. Existing SSE capture behavior and bounded payload handling are retained.
- Source commit: `46873fdb28efe58bc806d5da31e2d75acf324dde`. Local formatting, focused Flutter tests, and real macOS Desktop E2E remain pending; Phase 25.7 is not accepted.
## 2026-10-10 — Phase 25.7 — Bound ChatGPT WebView snapshot traversal (validation pending)

- Replaced repeated full-document DOM walks in the response snapshot with a bounded selector-first scan of assistant-message, conversation-turn, and main nodes.
- Limits each selector to 12 nodes, same-origin iframe traversal to depth 1 / 3 frames, and preserves existing payload bounds and SSE capture architecture.
- Trigger: local macOS log showed repeated `FWFEvaluateJavaScriptError` and zero network-probe records before response extraction. The change targets excess DOM traversal but is not yet verified in the actual WebKit process.
- Local formatting, focused Flutter tests, and real macOS Desktop E2E remain pending. Phase 25.7 is not accepted.

## 2026-10-10 — Phase 25.7 — Compact ChatGPT SSE reconstruction

- Filter the live WebView SSE stream to replayable assistant content and terminal patch events before crossing the bounded WebKit bridge.
- Stop reading the cloned stream on a recognized terminal patch; keep the hard raw-stream safety ceiling and existing SSE architecture.
- Validation pending: local Dart formatting, focused Flutter regression tests, and real macOS Desktop E2E have not been run here.

## 2026-10-10 — Phase 25.7 — Replay nested SSE patch batches (validation pending)

- ChatGPT SSE extraction now replays list-valued nested patch records in order regardless of the outer envelope operation name, for both planning/execution response text and semantic JSON.
- Added a focused regression case for planning and semantic SSE events wrapped in an outer replace operation.
- Local Dart formatting, focused Flutter tests, and real macOS Desktop E2E remain pending. Phase 25.7 is not accepted.

## 2026-10-10 — Phase 25.7 — Fail fast after WebKit bridge evaluation failure (validation pending)

- ChatGPT network observation now propagates a bounded bridge-unavailable failure reason to the response observer, preventing repeated DOM JavaScript probes and a full observer timeout after a JavaScript evaluation error.
- Root cause remains unconfirmed. Local formatting, Flutter regression tests, and real macOS Desktop E2E are pending; no Phase 25.7 acceptance is claimed.

## 2026-10-10 — Phase 25.7 — Metadata-only SSE capture tracing (validation pending)

- Added a bounded trace for ChatGPT planning and semantic-admission SSE snapshots. It records framing/parse counts, capture length and cap-boundary status, terminal/completion signals, and extracted response length without logging provider response content.
- Added a focused regression test for the diagnostic summary and content redaction. This is instrumentation only; extraction behavior and the existing SSE approach are unchanged.
- Local formatting, Flutter tests, and real macOS Desktop E2E remain pending; Phase 25.7 is not accepted.

## 2026-10-10 — Phase 25.7 — Bounded macOS WebKit bridge payloads (validation pending)

- Capped ChatGPT semantic/latest SSE bridge fields at 64 KiB and DOM body text at 24 KiB to avoid oversized WebKit evaluation results.
- Added a focused Flutter test for the declared payload limits and documented the bridge boundary.
- Root-cause status remains provisional until local Flutter tests and a real macOS Desktop E2E confirm the fix.

## 2026-10-08 — Phase 25.7 — Current-state reconciliation

- Synchronized the canonical project context and validation records with the actual Phase 25.7 state.
- Recorded that PR #295 remains open/draft and Phase 25.7 is not accepted.
- Recorded the real pre-fix focused composition result (**4 failed / 2 passed**) and the minimal remote `_logger` fix at `6ad5e0d374fdadaf67145d565e0ec18e8ef5a093`.
- Explicitly kept post-fix local validation and real Desktop E2E evidence pending.
- Phase 26 remains undefined until Phase 25 closure.

## 2026-10-08 — Phase 25.7 — Durable Documentation Intent round-trip (partial)
## 2026-10-08 — Phase 25.7 — Canonical Task output executor adapter (partial)

- Added a negative composition test for a conflicting prebound Action path. It asserts fail-closed Task status, zero provider calls, no output files written, and no verification call. Not locally executed; no test pass is claimed.

- Added `TaskOutputContractExecutor`, a `ProjectTaskExecutor` adapter that obtains content from a selected `ProjectTaskContentProvider`, binds it to the persisted per-Task output contract, and delegates mutations to the injected `ActionExecutor`.
- The adapter fails closed for unsupported partial-file modes, missing contracts, operation identity mismatches, conflicting prebound action paths, provider exceptions, and rejected actions.
- Wired the adapter as an opt-in executor in `GenericProjectExecutionComposition`, preserving the existing `ProjectExecutionLoop`; contracts come from the durable validated plan and missing contracts fail closed.
- Added a composition integration test using the real `ActionExecutor`/`CreateFileAction` boundary to assert output lands at the admitted README path; tightened the adapter's Task/operation/routing/project identity checks and explicit protocol conformance; conflicting prebound action names/paths now fail closed before provider content generation. Test has not been run locally; checkpoint/resume and real Desktop E2E remain open, so Phase 25.7 remains unaccepted.


- Extended the existing `ProjectControlPlaneMaterializer` payload to persist and restore structured Documentation Intent via `ProjectManager`; no parallel persistence authority was introduced.
- Restore revalidates Phase/Batch/Task ownership and requires the declared path and complete-file mode to agree with the canonical Task output contract.
- Durable serialization/restoration also preserves structured architecture-plan selections and architecture rules.
- Added round-trip assertions in the generic Project composition tests. They remain unrun locally; end-to-end output binding, checkpoint/resume acceptance, and real Desktop E2E remain open.

## 2026-10-08 — Phase 25.7 — Structured Architecture Plan Provider Binding (partial)

- Extended the provider planning response schema with an optional structured `architecture_plan`.
- Normalizes technology selections, structure constraints, architecture rules, required phases/capabilities, and verification expectations through the existing canonical `ProjectArchitecturePlan` domain types.
- Attaches the validated architecture plan to the existing `ProjectPlan`; project/workspace identity mismatches and conflicts with caller-supplied architecture constraints fail closed.
- Added focused tests for structured materialization, malformed architecture input, preservation of a supplied architecture plan, and prompt schema visibility.
- Validation is pending on the developer machine. No test pass or real Desktop E2E acceptance is claimed.
- Structured Documentation Intent and its durable binding remain unimplemented; Phase 25.7 remains open.

## 2026-10-04 — Provider Management — Grok deterministic text-generation probe validated

- PR #292 completed the bounded Grok catalog-recovery acceptance step.
- After relaunch, the existing Grok Capability Profile exposed the text-generation probe.
- Developer-machine deterministic probe: **PASS** with exact `CAPABILITY_PROBE_OK`; execution completed and backend `/send` returned HTTP 200.
- Only Grok `text-generation` is runtime-verified; other catalog capabilities remain declaration-only until independently probed.
- No provider operational/readiness, Phase 25 closure, or Phase 26 definition/closure is claimed.

## 2026-10-03 — Provider Management — Capability Evidence Runtime Validation

- Added persisted capability-profile state and runtime task-outcome evidence recording to the provider-management slice.
- Focused backend validation: **35/35 PASS in 0.13s** at implementation/test head `83b141dcdd110e2c5cb07c7363670a428c27329b`.
- `git diff --check`: **PASS**.
- Documentation sync subsequently advanced PR head to `99985aad21614dd7b6ee4ae9e63ce04f9a0199d6`.
- No provider operational/readiness, Phase 25 closure, or Phase 26 definition/closure is claimed.

## 2026-10-03 — Provider Management — ChatGPT Capability/Profile Focused Validation

- PR #292 focused backend provider suite validated at head `37f8afbeb2a7f57c17a90831d3bae31c7a2a4f95`.
- `pytest -q tests/test_provider_adapter_foundation.py tests/test_chatgpt_adapter.py tests/test_chatgpt_adapter_registry.py`: **14/14 PASS** in `0.04s`.
- `git diff --check`: **PASS**.
- Corrected the registry test to inspect a registered non-ready adapter with `get()`; `require()` remains the readiness-enforcing path.
- This validation does not claim provider operational readiness or Phase 25/26 closure.

## 2026-10-03 — Provider Management — Bundled Web Catalog Recovery — Final Local Validation

- PR #292 is locally validated at head `bcd409229f11a35bbacedf263a7a5169e1614f96` for the current Desktop implementation.
- Full Desktop suite: **187/187 PASS** via `cd desktop && flutter test`.
- `git diff --check`: **PASS**.
- Follow-up fixes removed the mandatory Web-provider login gate and stale authentication arguments from Desktop WebView/runtime call sites.
- Existing focused backend provider adapter evidence remains **12/12 PASS**; earlier focused Desktop provider/catalog/provider-definition evidence remains recorded in the detailed validation history.
- This slice does not claim provider operational readiness and does not define or close Phase 26.

## 2026-10-03 — Provider Management — Bundled Web Catalog Recovery

- Recorded local validation at `9c60a456d013868fde5a439488aad4e87d87fa86`: **12/12 backend provider tests PASS** and **15/15 Desktop provider/catalog tests PASS**.
- Added validation history for the bundled Web catalog recovery and catalog-backed provider creation flow.
- Moved the manual WebSocket client out of pytest collection as `backend/scripts/ws_client.py`.
- This slice does not claim provider operational readiness and does not define or close Phase 26.

## 2026-09-29 — Phase 25.7: Real Desktop E2E & Product Acceptance — Started

- Defined Issue #277 and the real developer-machine Desktop acceptance boundary.
- Required an unprefixed generic PROJECT request to traverse intent resolution, provider planning, durable materialization, routing, the existing ProjectExecutionLoop, canonical Action mutation, Workspace and verification.
- Defined exact local evidence requirements and preserved the rule that Phase 26 remains undefined until Phase 25 closes.

## 2026-09-29 — Phase 25.6: Domain-specific Admission Dependency Removed — Closed

- Removed the Flutter/Android Studio/counter recognizer from generic Project production admission.
- Preserved explicit legacy project/mission compatibility and provider-backed generic semantic admission.
- Local validation: 54 tests passed; compileall, diff checks and clean tree passed.

## 2026-09-29 — Phase 25 Batch 25.5: Generic Project Execution Composition — Closed

- Added `GenericProjectExecutionComposition` as the bounded durable generic Project → existing `ProjectExecutionLoop` composition seam.
- Preserved exact Project/Workspace/Plan identity and explicit `ProjectExecutableOperationBinding` admission.
- Reused existing Task routing, execution-state, verification, recovery, replan and revision authorities.
- Added focused acceptance coverage for successful execution, terminal re-entry protection, identity mismatch and missing durable Project.
- Local validation: **91/91 PASS; compileall PASS; diff checks PASS; clean working tree**.
- Validation history: `docs/history/PHASE25_BATCH25_5_VALIDATION_2026-09-29.md`.
- Batch 25.5 is **CLOSED — LOCALLY VALIDATED**; Batch 25.6 is next.

## 2026-09-29 — Phase 25.4: Capability / Modality-aware Task Routing — Closed

- Closed Batch 25.4 after developer-machine validation.
- PR #269 adds the generic Project-plan-to-existing-routing composition seam without introducing a second routing authority.
- Existing `TaskRouter`, `ProviderRoutingCoordinator`, `ProviderHealthTracker`, `ProviderQuotaTracker` and `ProjectTaskCapabilityRoutingBoundary` remain authoritative.
- Local validation: **91/91 PASS; compileall PASS; git diff checks PASS; working tree clean**.
- Validation record: `docs/history/PHASE25_BATCH25_4_VALIDATION_2026-09-29.md`.
- Batch 25.5 — Generic Project Execution Composition — is the next bounded Phase 25 slice.

## 2026-09-29 — Phase 25.3: Generic Project Materialization — Closed

- Closed Batch 25.3 after developer-machine validation.
- PR #268 merged to `main` at `85167d3c4d75349aab1bae76fa51d70fd5d25c45`.
- Added canonical Project control-plane materialization through existing `ProjectManager` persistence.
- Added exact identity preservation, idempotent retry, conflict-safe rejection and durable reload/reconstruction.
- Focused validation: **5/5 PASS**; Project lifecycle/preparation/restart-resume regressions: **36/36 PASS**; compileall and diff checks PASS; working tree clean.
- Validation record: `docs/history/PHASE25_BATCH25_3_VALIDATION_2026-09-29.md`.
- Batch 25.4 is the next bounded slice: Capability / Modality-aware Task Routing Integration (Issue #269).

## 2026-09-29 — Phase 25.2 Reconciliation / Batch 25.3 Definition

- Reconciled Phase 25.2 closure after merging provider-backed planning slices 25.2A and 25.2B.
- Confirmed PR #264 and PR #265 are merged to main.
- Defined Batch 25.3 — Generic Project Materialization & Durable Control Plane under Issue #266.
- Established the Batch 25.3 boundary and acceptance requirements without changing implementation authority.

## 2026-09-29 — Phase 25 Batch 25.1A: Canonical Five-Class Intent Resolution — Local Validation PASS

- Implemented the bounded Phase 25 five-class intent boundary: PROJECT / TASK / CHAT / QUESTION / AMBIGUOUS.
- Added provider `intent_class` / evidence normalization and fail-closed confidence handling at the Phase 25 admission boundary.
- Removed the legacy Flutter/Android Studio/counter recognizer as a prerequisite for generic unprefixed Project admission.
- Preserved explicit `project:` / `mission:` compatibility and existing downstream authorities.
- Added focused Batch 25.1A acceptance coverage.
- Developer-machine validation on `c2cfe9594bd412e0bce7d38d5a6b2c59751d010a`: **20/20 PASS; compileall PASS; git diff checks PASS; clean working tree**.
- Validation evidence: `docs/history/PHASE25_BATCH25_1A_VALIDATION_2026-09-29.md`.
- Batch 25.1 remains open until its canonical closure evidence is finalized; Phase 25 remains open.

## 2026-09-29 — Phase 25 Final Acceptance Audit — BLOCKED

## 2026-10-10 — Phase 25.7 — Reduce duplicate ChatGPT WebKit SSE payload

- The ChatGPT network probe now returns only the SSE buffer selected by the current interaction kind rather than serializing semantic and latest-response buffers together.
- Existing extraction/reconstruction and validation rules are unchanged.
- Local validation and real Desktop E2E are pending; no acceptance claim is made.

## 2026-10-10 — Phase 25.7 — Confirm provider SSE ownership boundary

- Compared the Flutter WebView capture path against the FastAPI route definitions. ChatGPT SSE is read directly from the WebView's /backend-api/f/conversation response; FastAPI's project and internal event routes do not produce that provider stream.
- Identified a concrete Flutter-side observation bound: the cloned Fetch reader stops after 64 chunks or 256 KiB, while the Dart bridge returns a 64 KiB tail. The supplied log's 65,536-character capture without a terminal marker is consistent with incomplete capture, but does not yet prove the provider's eventual terminal event was absent.
- No FastAPI change made; further change must be driven by a fresh local Desktop trace showing the reader bound or terminal-event handling is the failure point. Local validation and real Desktop E2E remain pending.

- 2026-10-10: Bounded recursive ChatGPT WebView network-probe iframe traversal (depth one, at most three frames) after the new macOS log continued to show repeated JavaScript-evaluation errors and zero probe records. This is unvalidated mitigation; local tests and real Desktop E2E remain pending.

## 2026-10-11 — Phase 25.7 — Remove eval-based wrapper from the ChatGPT network-probe installer

- Removed the `eval(${jsonEncode(installerScript)})` wrapper from `_installChatGPTNetworkRequestProbes` and passed `installerScript` directly to `runJavaScriptReturningResult`. ChatGPT's Content Security Policy has no `unsafe-eval`, so WebKit rejected the wrapper with `EvalError` before the installer ran.
- The installer is a self-contained IIFE that already returns `JSON.stringify({installed, ...})`, so the wrapper was unnecessary; the install check now reads `decoded['installed']`. Existing error diagnostics, fetch/XHR hooks, SSE collection, response extraction, semantic filters, and terminal-event logic are unchanged.
- Changed file: `desktop/lib/services/webview_bridge_service.dart`. Commit: `29b3b4219ac516ebc2e807d2dee3f9aee4462d6c`. Local validation on this branch: focused Flutter test 35/35 PASS, `flutter analyze` 0 errors / 0 new warnings, `git diff --check` clean.
- Real macOS Desktop E2E, workspace materialization, and `Batch25Acceptance` file read-back remain pending on the developer machine; the backend could not be started in the review environment (PyPI unreachable). Phase 25.7 is not accepted.

### 2026-10-11 — follow-up: full desktop regression suite and backend workspace-path probe

- Ran the full desktop suite on this branch: `flutter test` → **265/265 PASS** (webview subset 67/67). `flutter analyze` re-run → 0 errors, 2 pre-existing warnings, 0 new diagnostics.
- Started the MyAgent backend locally (CPython 3.12 venv, installed via a PyPI mirror) and confirmed the app's configured workspace is `/Users/milad/MyAgentWorkSpaces`.
- Exercised the backend workspace API directly to confirm the artifact write/read path works, producing byte-exact `README.md` (`Batch 25.7 acceptance artifact.`) and `acceptance.txt` (`PROJECT_E2E_OK`). This was an infrastructure probe only: the files were written by the probe, not by the ChatGPT model through the desktop app, so it is **not** Phase 25.7 acceptance. The probe files were removed afterwards so the real E2E starts clean.
- Backend startup rewrote three pre-existing `backend/data/requests/*.json` fixtures via its request-recovery pass; those are backend-owned files, unrelated to the installer fix, and left out of the fix commits.
- Still pending and unresolved: the interactive authenticated `flutter run -d macos` E2E and the `CHATGPT NETWORK PROBE INSTALL PASS` log check. Phase 25.7 is not accepted.

### 2026-10-11 — follow-up: engine-level proof that the CSP refusal belonged to the removed wrapper

- Extracted the probe installer from the Dart source (22,956 bytes / 486 lines, no escape left undecoded) and ran it on real engines without touching any repository file.
- JavaScriptCore executed it cleanly and it returned `installed: true`. Under a real WKWebView whose page carried `Content-Security-Policy: ... script-src 'self' 'unsafe-inline'` (no `unsafe-eval`), page-level `eval` was refused with the exact reported `EvalError`, while the installer executed as an allowed inline script and again reported `installed: true`.
- Conclusion: the only `eval()` on the failing path was the removed Dart wrapper; the installer itself contains none, so the CSP directive that refused the wrapper cannot refuse the installer.
- This is engine-level proof of the installer path, not the desktop E2E. The interactive authenticated run and the workspace artifact check remain pending, so Phase 25.7 is still not accepted.

### 2026-10-11 — follow-up: macOS Desktop build verified

- `flutter build macos --debug` on this branch succeeded: `✓ Built build/macos/Build/Products/Debug/desktop.app`, 126 MB, code-signed. The bundle was produced after commit `29b3b421`, so it embeds the corrected installer call. This satisfies the "app builds" criterion only.
- Build-tool side effects (`analysis_options.yaml` analyzer excludes and `MACOSX_DEPLOYMENT_TARGET` 10.15 → 12.0) were reverted to HEAD and intentionally not committed, keeping the fix diff minimal. Those same edits already existed uncommitted on the developer machine; the newer `webview_flutter_wkwebview` requires the bumped deployment target to build.
- Still not satisfied: app runs, WebView loads, probe installs, and the `Batch25Acceptance` artifact criteria. Phase 25.7 remains not accepted.

### 2026-10-11 — follow-up: platform return-value contract verified

- Verified from the installed plugin source that the installer's return value survives the real `webview_flutter_wkwebview` channel: the native delegate forwards `String`/`NSNumber` results unchanged, `runJavaScriptReturningResult` returns that value unchanged, and `_decodeJavaScriptResult` decodes the nested JSON string into the `Map` the new branch inspects. The direct-evaluation fix is therefore contract-compatible on both possible return shapes.
- Added `run_desktop_e2e.sh` outside the repository to run the Desktop E2E, capture the console log, count acceptance markers, list `CHATGPT NETWORK PROBE DIAGNOSTICS records=N` values, and run the artifact verifier. Validated against synthetic PASS and FAIL logs.
- Interactive `flutter run -d macos` E2E and the workspace artifact check remain pending. Phase 25.7 is not accepted.


## 2026-10-11 — Phase 25.7 diagnostics
- Restored a bounded `script_chars` field to the Network Probe installer failure log, with the counter declared outside the `try` block so the catch handler compiles.
- Diagnostic only; no root cause or E2E acceptance is claimed. Local validation after this edit is pending.


### 2026-10-11 — Phase 25.7: third macOS installer-failure report

- Recorded another developer `flutter run -d macos` trace: build/page load, bridge smoke, preflight, and inert 4–32 KiB payload probes pass, but the 22,953-character installer evaluation still fails before its entry marker.
- Probe records remain zero, the semantic-admission observer times out, and the bridge returns an empty non-JSON response. The varying iframe count (1 in this run, 2 in the previous run) does not change the observed failure boundary.
- No implementation fix or E2E acceptance is claimed. Exact generated-script capture and full native NSError detail remain the next diagnostic requirement; Phase 25.7 stays OPEN / NOT ACCEPTED, PR #295 draft/unmerged, Phase 26 blocked.

## 2026-10-11 — Phase 25.7 — capture exact installer source and native WebKit error (validation pending)

- Added debug-only indexed JSON chunks of the exact generated Network Probe installer on evaluation failure, plus bounded structured Flutter `PlatformException` fields (`code`, `message`, `details`).
- Source commit: `f4e6f20548e85959201cb3700fc27ecf94eeb603`. Diagnostic only; no root cause or E2E acceptance is claimed. Local formatting, focused tests, analyzer, and macOS E2E remain pending.

### Follow-up — diagnostic serialization safety
- Hardened native `PlatformException.details` serialization with a string fallback so logging an unexpected platform object does not suppress the source capture.
- Commit: `680199a81c400f85d899dfa41ce218c20b9b1aa6`; validation pending.


### Compile-fix follow-up — installer source capture scope
- Developer macOS build reported `Undefined name 'installerScript'` in the catch block that emits diagnostic chunks. The variable had been declared inside the `try`, so it was out of scope in `catch`.
- Commit `ac87ff271e701869c76b67355c6500aaf2913b3d` declares the string before `try` and assigns the generated installer inside `try`, making the same value available to the failure logger. This fixes the reported scope error by source inspection only; formatting, analysis, tests, and a macOS build are still pending.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Workspace exact-content creation/read-back is still outstanding and Phase 26 remains blocked.


### 2026-10-11 — Phase 25.7: installer newline escaping fix (validation pending)

- Inspection of the captured installer found three JavaScript string-literal newline escapes inside a non-raw Dart triple-quoted template that Dart would convert to physical line feeds, causing invalid JavaScript before the installer-entry marker.
- Commit `ebc240d184ef99de929c6497697e0a2c7f048b51` doubles the backslashes for both newline appends and the line-boundary lookup. Source-based diagnosis only; formatter, analyzer, tests, macOS runtime, and E2E acceptance remain unverified.
- Phase 25.7 remains OPEN / NOT ACCEPTED; exact Workspace artifact creation/read-back is required; Phase 26 remains blocked.


### 2026-10-11 — Existing-workspace artifact task admission (validation pending)

- The latest desktop log shows semantic admission accepted, but only one provider `/send` interaction is recorded; no provider-planning interaction or artifact read-back is evidenced. The existing integration can reject a PROJECT-classified request before planning when it targets an existing workspace and supplies root-relative file operations without a Project identity.
- The new bounded fallback routes only PROJECT-classified requests composed of allowlisted file/workspace UI operations, with at least one create/write-file operation and validated relative paths, to the ordinary provider execution path. Provider output still goes through the existing ActionProtocol validation boundary; this fallback does not execute NLU operations directly.
- Local tests, formatting, analyzer, and real desktop E2E have not been run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.


### 2026-10-11 — Preserve canonical semantic artifact paths and content

- Fixed `IntentConverter._extract_parameters` so text-based filename/content heuristics only fill missing canonical values; they no longer overwrite explicit per-operation `path` or `content`.
- Added a regression for the Batch 25.7 acceptance request with `README.md` and `acceptance.txt`, guarding against both paths being replaced by the version token `25.7`.
- Remote branch edit only. Local tests and actual Desktop UI E2E have not been run; Phase 25.7 remains OPEN / NOT ACCEPTED until both required artifacts are created and read back exactly.


## 2026-10-11 — Preserve admitted file-task operations through execution

- Fixed the handoff gap between semantic admission and execution: admitted TASK operations and bounded existing-workspace artifact PROJECT operations are now adapted to a canonical `StructuredIntent` and passed to the existing ActionProtocol/ActionValidator execution path.
- Kept the original `NaturalLanguageIntent` separately for admission diagnostics; the provider-supplied graph is not executed directly.
- Added regression coverage for exact multi-file paths/content and the bounded existing-workspace artifact route.
- Validation is pending on the developer machine; Phase 25.7 remains OPEN / NOT ACCEPTED until the real macOS desktop UI creates and reads back both exact artifacts.

- Follow-up source review found that `ExecutionEngine` previously ignored a supplied canonical `semantic_intent` for local execution and proceeded to provider routing. It now maps and executes pre-admitted `StructuredIntent` through the existing local action path before provider routing.
- Added focused regression coverage for this execution handoff.

### Fixed — Reduce WebKit pressure from Fetch stream probes (validation pending)

- The latest macOS trace shows `webContentProcessTerminated` while the ChatGPT conversation Fetch response is being observed. The Fetch probe no longer clones or reads response bodies; it records request/result metadata only, leaving DOM snapshot and XHR observation in place.
- This is a targeted mitigation based on the trace, not a confirmed root-cause fix. Local tests, analyzer and Desktop E2E remain pending.


### 2026-10-12 — Restore bounded conversation SSE capture (validation pending)

- The latest Desktop trace showed that metadata-only Fetch observation avoided body reads but left semantic capture empty, causing observer timeout and `provider_response_unsuccessful` despite conversation HTTP 200.
- Added asynchronous clone-reader capture only for `/backend-api/f/conversation`, bounded to 64 KiB and not awaited by the original Fetch response. Unrelated Fetch bodies remain metadata-only; a capped/truncated stream is not considered complete.
- Commit: `190c0b6a71b6cfd43c993ae56c86830ec289c34f`. Validation and actual Desktop E2E are pending; no acceptance claim is made.


### 2026-10-12 — Transfer full captured SSE through bounded WebKit bridge chunks (validation pending)

- The latest Desktop log records a 70,473-character ChatGPT SSE response containing intent/operation markers, but the semantic observer still returns an empty response and times out. The existing 64 KiB tail slice can discard response framing/content needed by extraction, and the capture reader can terminate before a larger response completes.
- Changed semantic-admission transport to retrieve consecutive 12 KiB slices and reassemble them in Dart before parsing; increased the bounded background capture budget to 128 KiB. Added test assertions for the chunk and capture limits.
- Commits: fbc2787a8c01fd879773e5c56a8a9c80a8d5067b, 9808b2448bfc600ee59ac0a2b32afb863d45c8de. Not locally validated; no claim of runtime fix or acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.


## 2026-10-13 — Route file verification graphs through local execution (validation pending)

- Removed the blanket TASK rejection for semantic graphs containing verification steps, replacing it with a fail-closed local-action adapter: unsupported operation kinds still reject before mutation.
- `read_file` is now an admitted local action; `verify_file_content` creates a local read-back action and records an exact-content postcondition for `ExecutionEngine` to check.
- Desktop UI visibility remains a separate evidence requirement. When requested, the result is explicitly unsuccessful with `workspace_ui_visibility.status=not_verified`; backend filesystem access alone cannot satisfy Desktop UI acceptance.
- Added regression assertions for graph adaptation and verification metadata. Tests have not been run in this editing environment; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-13 — Nested ChatGPT SSE terminal detection (validation pending)

- The live WebKit capture reader previously inspected only top-level `eventData.v` patches. Terminal status/end-turn patches nested inside patch values or message envelopes could be missed, causing capture to wait until the byte cap and remain incomplete.
- Runtime terminal detection and the Dart regression helper now inspect nested `v` and `message` structures with a depth bound of 32; existing finite byte limits and the rule that byte-cap exhaustion is incomplete remain unchanged.
- Added regression cases for nested status patches, nested message status, nested end-turn patches, and non-terminal status.
- Validation: not run in this remote-editing environment. Run `dart format`, the focused semantic extraction Flutter test, bridge service tests, `flutter analyze`, and real macOS Desktop E2E locally. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

---



## 2026-10-13 — Publish ChatGPT SSE capture before cancellation (validation pending)

- On a terminal SSE event, publish the captured text and terminal completion flags before requesting cancellation of the cloned response reader. Cancellation is now best-effort/non-blocking so observer visibility does not depend on cleanup completing.
- When the byte cap is reached, publish the captured partial text with completion flags false before best-effort cancellation; byte-cap exhaustion remains incomplete and cannot be accepted as a complete response.
- This addresses a possible cancellation/observer race suggested by the latest Desktop log; root cause is not confirmed. Flutter tests, analyzer, and real macOS Desktop E2E have not run here.


### 2026-10-13 — Semantic admission diagnostics follow-up

The latest real macOS Desktop run still captures a complete ChatGPT stream but fails semantic extraction (`semantic_resolution_failed`). Added content-safe diagnostics for semantic-admission event structure, including bounded decoding of nested JSON-string layers. This does not establish a fix; local formatting, focused tests, and another real Desktop E2E run are pending. Phase 25.7 remains OPEN / NOT ACCEPTED, Phase 26 remains blocked, and PR #302 remains open and unmerged.


### 2026-10-13 — Prevent premature ChatGPT semantic stream termination

The latest E2E trace showed a user-role message patch in the captured stream. The adaptive reader could stop on a `finished_successfully` / `end_turn` marker without confirming an assistant message had begun, causing semantic extraction to fail before workspace actions. The reader now ignores terminal-shaped patches until an assistant role has been observed; semantic-admission completion relies on the reader's completion flag. Local format/tests and real Desktop E2E are still pending. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked; PR #302 remains open/draft/unmerged.

## 2026-10-13 — SSE capture follow-up

The latest real Desktop rerun passed the targeted Flutter tests (41 and 7 tests) but failed Phase 25.7 acceptance. The capture completed at 14,207 characters with 9 valid JSON events and no extractable semantic response; the final observed assistant event was `model_editable_context`, not generated response text. The prior role-only terminal guard was insufficient. Follow-up commit `d5334dc66ee4d95f93bdc86479489c876e00d857` requires a user text event followed by a subsequent assistant text event before terminal status is actionable. The new change remains unvalidated locally and by E2E. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.


### 2026-10-13 — Scope semantic admission to assistant-authored SSE text (validation pending)

- The latest Desktop trace contained valid SSE events and a terminal capture, but no semantic response. Diagnostics identified assistant model_editable_context alongside user/system context, not a generated semantic answer.
- Semantic SSE reconstruction now accepts content fragments only after an assistant-authored text message establishes ownership; user, system, and model_editable_context envelopes clear the active buffer. Path-only content deltas are replayed only while that assistant message remains active.
- Added regression coverage for context-only semantic decoys and assistant text split across patch events. Latest source commit: 9d3d0a30aa9786e50bc6df1d81912218aacc6201; latest test-fixture commit: eab29e00c9e7689e551f7feb43f9a5b681886800.
- Local formatting, focused Flutter tests, analyzer, and real macOS Desktop E2E have not run after these edits. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked; PR #302 remains open/draft/unmerged.


### 2026-10-13 — Restore missing semantic JSON helper

- Restored `_findSemanticJson`, which was still referenced by semantic extraction but had been omitted during the SSE refactor.
- Added a recursion-depth guard and retained canonical semantic-template rejection.
- Fix commit: f3aa8585598c7793360df49106db8a780ae38271. Local test/analyzer validation remains pending.


### 2026-10-13 — Recover multiply encoded semantic payloads in assistant constants (validation pending)

- The real Desktop run captured a complete 20,431-character SSE stream with 17 valid JSON data events, but semantic extraction returned an empty response. The event batch included the allowlisted assistant constants path.
- Added bounded recursive decoding for encoded string values within assistant-owned `model_dil_v2/constants` patches and a regression test for a batched, multiply encoded payload.
- Code commit: `38883c34c20a64cb6adfe33320b2c454c437be61`; regression test: `06beef1a048f6687f8a1cb9e6e970ab884d62f1e`.
- Local formatting/tests/analyzer and real Desktop E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.


### 2026-10-13 — Local focused tests passed; Desktop E2E pending

The user reports 47 passing semantic extraction tests and 7 passing WebViewBridgeService tests after pulling the multiply encoded constants fix. `flutter analyze` completed with 68 issues, including 3 warnings in the service file, so analyzer is not clean. No fresh Desktop E2E result is available yet. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.


### 2026-10-13 — Add targeted semantic constants extraction diagnostics

Added content-free diagnostics at the allowlisted assistant-owned `model_dil_v2/constants` extraction branch after the latest complete Desktop SSE capture still failed semantic extraction. Logs include branch reachability, direct/encoded candidate success, and bounded string-shape counters; no provider payload values or keys are logged. Commit: `e05c340aded590aa981cb1ef21c6fa7c95ad3540`. Validation pending; Phase 25.7 remains OPEN / NOT ACCEPTED.


### 2026-10-13 — SSE string-event diagnostics

Added content-free structural diagnostics for string-valued SSE events after the latest capture showed the constants patch itself does not contain the semantic markers. Commit: 93812896e2d077f69c7a15be3496c38e011fcfb6. Validation pending; Phase 25.7 remains OPEN / NOT ACCEPTED.

## 2026-10-13 — Diagnose cross-channel semantic reconstruction (validation pending)

- Added content-free diagnostics for the exact combined assistant-text and assistant-owned constants candidate: character count, presence of required semantic markers, and whether a complete non-template semantic JSON object can be extracted.
- Added regression assertions for valid and invalid cross-channel joins; diagnostics are tested not to expose semantic goal text.
- This is diagnostic-only and does not prove the production payload's shape or fix the E2E failure. Dart formatting, focused Flutter tests, analyzer, and real macOS Desktop E2E have NOT RUN in this environment. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains blocked.

## 2026-10-13 — Distinguish missing semantic output from decode failure

- Added content-free diagnostics for completed SSE captures where assistant-owned text and allowlisted constants lack the required semantic markers.
- Added regression coverage that confirms ordinary assistant text is not accepted as semantic JSON and is not leaked into diagnostics.
- No local tests or real Desktop E2E were run; Phase 25.7 remains OPEN / NOT ACCEPTED.
