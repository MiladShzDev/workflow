## 2026-12-06 — T3 rerun: 150 tests PASS; two Ruff findings corrected, lint rerun pending

The developer reran the exact 12-module Backend unittest selection on macOS/Python 3.14.6: **150 tests, OK**. Targeted `compileall` completed without diagnostics. The Ruff command reported two `I001` findings in the import blocks of `test_request_lifecycle.py` and `test_request_worker_reliability.py`; both test-only import blocks were corrected in commits `c9694bf1a073703525a0dc14c3636a0e6f33bb86` and `413dc33af787be8e472297b081273f87f7eabff8`. Post-correction Ruff rerun remains pending. This supersedes any earlier blanket statement that the current T3 source tree has passed the targeted Ruff gate. Full Backend, Flutter/Desktop, live WebView and overall COC-001 acceptance remain separate.

---

## 2026-12-03 — COC-001 T3 focused local validation PASS (DEVELOPER-REPORTED)

After pulling the T3 regression corrections on macOS, the developer reran the exact 12-module Backend unittest selection: **150 tests, OK**. The targeted Ruff command reported **All checks passed!**; `python -m compileall -q agent api tests` and `git diff --check` completed without errors. This closes the scoped T3 local-validation gate. It does not establish full Backend validation, Flutter/Desktop validation, live WebView behavior or overall COC-001 acceptance. This entry supersedes the earlier pending-validation notes below.

---

## 2026-12-03 — COC-001 T3 regression-test alignment correction (TEST FIX COMMITTED; LOCAL VALIDATION PENDING)

The developer's focused macOS run reported 150 tests with 1 failure and 3 errors, plus two Ruff I001 findings. Review traced the reported failures to stale regression fixtures/assertions rather than evidence of a production context-projection defect: the multi-Provider FakeContext omitted the ContextTracker.add_decision capability; the standalone CHAT/QUESTION response-only test still expected Project-owned mutation despite COC-001's Conversation owner and transient-context policy; and the Conversation response bridge assertion expected a synthetic request ID although the canonical Request identity must remain unchanged. Updated those regression fixtures/assertions and corrected the two import-order findings. No production authorization, memory ownership, provider dispatch, Action execution, or Request lifecycle behavior was relaxed or changed.

The developer-reported compileall and git diff --check completed without reported errors on the pre-correction tree. Post-correction local unittest, Ruff, compileall and diff-check remain PENDING. No T3 validation PASS is claimed; rerun the exact T3 command set after pulling this commit.

---

# COC-001 / T3 — Context Projection Enforcement

## 2026-12-03 — T3 source implementation committed (LOCAL VALIDATION PENDING)

**Contract:** COC-001 — Context Ownership and Provider Isolation  
**Decision:** ADR-131  
**Branch:** main  
**Scope:** Backend context projection only  
**Source status:** IMPLEMENTED IN SOURCE  
**Local validation:** PENDING  
**Acceptance:** OPEN

## 1. Scope delivered

T3 centralizes Backend context projection around the persisted MemoryOwnerScope and keeps the existing TaskRunner → RequestWorker → ExecutionEngine lifecycle and Action execution boundary intact.

### Conversation projection

- Added backend/agent/context/memory_context_projection.py as the shared owner-aware projection policy.
- Only a Conversation-owned request that has been definitively classified as response-only CHAT/QUESTION receives bounded transcript context.
- Transcript reads use only the exact conversation_id in MemoryOwnerScope and the existing 12,000-character ConversationStore.context() budget. The returned conversation identity, max_chars/context_chars accounting, message shape and complete/partial eligibility are checked before prompt construction.
- TASK/PROJECT execution intents do not inherit Chat transcript history. Project and Ephemeral scopes never query ConversationStore.
- An unavailable, missing, malformed or wrong-Conversation projection fails closed and is logged with Request ID plus bounded error type; raw prompt/transcript data is not logged.

### Project and Ephemeral execution projection

- RequestWorker derives the typed owner from persisted Request state and passes that exact MemoryOwnerScope to ExecutionEngine.
- ExecutionEngine validates the owner against project_id and persist_project_context. Project scope resolves only the exact Project ID; Conversation and Ephemeral scopes use _TransientExecutionContext and do not call _context_for_project.
- A mismatched Project ID, persistence flag or non-Project owner fails closed. Legacy direct Engine calls retain a narrow compatibility inference; production RequestWorker always supplies the persisted owner explicitly.
- Multi-Provider execution uses the same resolved context as single-Provider execution. Project telemetry is written only to the exact ProjectContext; Conversation/Ephemeral telemetry remains transient. Response-only single- and multi-Provider paths do not create Project task/provider-history entries, and response-only multi-Provider action proposals remain rejected.

### Prompt and metadata separation

- The bounded Conversation projection is passed as a transient provider_prompt alongside the original Request task.
- The original task remains the RequestState prompt and is used for local intent/routing, capability selection, event metadata and response envelopes. The transcript projection is not persisted as Request metadata or copied into Project telemetry.
- The same projected prompt is used for each Provider in a multi-Provider response-only request. Provider identity never selects a memory namespace.

## 2. Source and regression files

- backend/agent/context/memory_context_projection.py — canonical projection and scope validation.
- backend/agent/task_runner.py — response-only Conversation projection, fail-closed handling and separation of provider prompt from original task.
- backend/agent/execution/request_worker.py — forwards the persisted typed owner and transient projected prompt.
- backend/agent/execution/execution_engine.py — exact Project/Transient context selection, owner/flag consistency checks and provider-prompt scope fence.
- backend/tests/test_memory_context_projection.py — exact Conversation identity, bounded context, scope isolation, malformed projection and owner mismatch regressions.
- backend/tests/test_request_worker_context_scope.py — persisted owner propagation and transient prompt forwarding.
- backend/tests/test_request_worker.py, test_request_worker_reliability.py and test_request_lifecycle.py — existing Engine fixtures accept the canonical owner/persistence kwargs without changing their lifecycle assertions.
- backend/tests/test_execution_engine_context.py — Conversation/Ephemeral no-Project resolution, exact Project multi-Provider telemetry, response-only aggregation and prompt/metadata separation.

Source/test commits on main include: 0cd0c9d663a1a54694f679a46d26dc23745821ec, 72af05f0051b45bc21be8a66d733034192b47ccf, 1b898883ba0852943aa68e008bae75a8d0062bca, 5e7a1a804821e89806e886d05245643968dbc0d0, 2fe5a199e1d61af3b0c8089fffeff440d6e16391, 5e38f0bbd82663bec9dcb430c08260dff82f8f90, 960e4b41f6d7d237a01fad585ff2e86a250da473, d48dcd093566f2c4a5cdd2834f72f844394bb441, d98f97af3585102c4405459fdfd2c8ccbb6af907, c6b5ddabb8dfbe317331d4a02b49fb0c74bd3293, fc379e0067022c6761d806ea8eb8900b1f5fcd22, 1d1ea8cd07ffdfbecea137a5c9978f2cc6495e26, 174b376ccc62da0f1ebe907ed36920a6622704fd, 5cae372580842eeba70e5244357ce0258cb1bf49, ca935c6e1af8922ebc4917457c009a3e2b0aa00a, 7025a27898f22ef94e35391c7abf56bbbecdcadf, e6a2bc4bafab6d01b0d4e402e838c0db615f1a9a, 98e6aceda7d037cd3ff236827a62cef6b44485ed, 87fb4878dd37e2b0e1ca0c5cf31bed03c48f3ec3, 8de905fceaa024c5dcd9fb2878b10da642934b7c.

## 3. Safety and compatibility boundaries

- No Conversation or Project records were migrated, deleted or rewritten.
- No global default ProjectContext fallback was added.
- No Provider connection, credential, WebView thread or remote-history behavior was changed; those remain T4.
- No ActionProtocol, ActionValidator, ActionExecutor, cancellation, timeout or exactly-once execution behavior was redesigned.
- This is Backend source implementation only. It does not establish Flutter/Desktop or live WebView isolation.

## 4. Local validation boundary

**Not executed in this environment.** Per project rules, acceptance requires developer-local execution; GitHub Actions is not validation evidence.

Run from backend/ after pulling the current main:

~~~bash
python -m unittest tests.test_memory_context_projection tests.test_request_worker_context_scope tests.test_request_worker tests.test_request_worker_reliability tests.test_request_lifecycle tests.test_execution_engine_context tests.test_execution_engine_multi_provider tests.test_execution_engine_response_only tests.test_conversation_store tests.test_api_task_memory_owner_admission tests.test_api_provider_queue_saturation tests.test_task_runner_computer_use_feedback_recovery
ruff check agent/context/memory_context_projection.py agent/task_runner.py agent/execution/request_worker.py agent/execution/execution_engine.py tests/test_memory_context_projection.py tests/test_request_worker_context_scope.py tests/test_request_worker.py tests/test_request_worker_reliability.py tests/test_request_lifecycle.py tests/test_execution_engine_context.py
python -m compileall -q agent api tests
git diff --check
~~~

**Result:** PENDING — no local unittest, Ruff, compileall or diff-check PASS is claimed. T3 source implementation is complete; T3 validation acceptance remains OPEN until the exact local results are recorded in docs/history/VALIDATION_LOG.md.

## 5. T3 disposition

**Source implementation: COMPLETE. Local validation: PENDING.**  
**COC-001 T3 acceptance: OPEN.**  
**Next:** run the focused local Backend validation above. T4 — WebView fresh-thread isolation — remains a separate work package and must not be inferred from this Backend change.
