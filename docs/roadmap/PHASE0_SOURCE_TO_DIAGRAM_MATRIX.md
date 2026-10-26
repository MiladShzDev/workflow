

## 2026-10-26 — Startup transcript reconciliation broadened (VALIDATION PENDING)

- `backend/api/task.py::reconcile_terminal_conversation_turns` now reconciles any persisted terminal Task state associated with a conversation, rather than only failed states with the process-restart reason.
- Added `backend/tests/test_conversation_terminal_persistence.py::test_startup_reconciles_completed_task_without_client_polling` to cover the crash window after a completed Task is durable but before its assistant transcript turn is persisted, including idempotent repeated reconciliation.
- Commits: test `3f44f8755c7e20a06a31e8b798eeb8409586eb7d`; implementation `20a191702322f3d91c833be7ffc58fa7c6e1df8a`.
- Local validation pending. Phase 0 remains PARTIAL / IN PROGRESS and Project/Task lifecycle acceptance remains OPEN.
## 2026-10-26 — Startup transcript reconciliation validation result

- Developer-reported local regression validation: **11/11 tests passed** across `tests.test_conversation_terminal_persistence` and `tests.test_api_task_recovery`; targeted compileall and diff check returned without reported errors.
- Validation evidence is local output supplied by the developer. The focused startup-reconciliation row is validated; Phase 0 overall remains PARTIAL / IN PROGRESS and Project/Task lifecycle acceptance remains OPEN.

---## 2026-10-26 — Existing-plan projection retry and reconciliation audit

- Reused existing `ProjectControlPlaneMaterializer.reconcile_workspace_files(project_id)`; it reloads the durable Control Plane payload and rewrites the Workspace plan-file projection. No parallel recovery path was introduced.
- Added `test_existing_control_plane_projection_failure_preserves_state_and_reconciles` in `backend/tests/test_project_creation_admission.py`. It removes the projected `project-plan.json`, injects a projection failure on retry, verifies the pre-existing durable plan/workspace are retained, reconciles from Control Plane, and verifies a subsequent retry remains idempotent.
- Test commit: `3bc5b498a30f2bf1184de1fa56dc14f625307be4`.
- **Validation:** The developer reported the previous admission suite passed 4/4 before this new test was added. The new regression has not been run locally; no PASS is claimed for it. Source inspection only in this batch.
- **Remaining gap:** process restart/relaunch and Project/Task API + terminal conversation persistence integration are still unaccepted. Phase 0 remains PARTIAL / IN PROGRESS.

---



## 2026-10-26 — Project/Task admission path source audit

- `backend/api/providers.py::send_prompt` creates request state, runs semantic admission, and routes validated project plans only through `container.project_creation_admission.admit`. Success reports `planning_review_required` and `execution_queued: false`; admission exceptions return a generic `project_creation_failed` response and do not fall back to the ordinary worker.
- `backend/agent/project/project_creation_admission.py` composes bootstrap, control-plane materialization and a required `planning_review_required` state. For newly admitted projects it snapshots prior project state and compensates on failure; pre-existing durable control-plane plans are intentionally not rolled back.
- `backend/agent/project/project_control_plane_materializer.py` serializes the validated plan into the ProjectManager control plane and a workspace plan-file projection, and enforces idempotency/conflict checks for existing plans.
- `backend/api/task.py` validates request/conversation/provider identity inputs, calls `TaskRunner.run`, and lazily persists terminal conversation turns when task status is read or cancellation is requested. This read-triggered persistence needs integration coverage.
- Direct tests located: `backend/tests/test_provider_api_admission.py`, `test_project_creation_admission.py`, `test_project_api.py`, `test_api_task_request_identity.py`, `test_api_task_recovery.py`, and `test_conversation_terminal_persistence.py`.
- **Open gaps:** source inspection does not prove atomic durability across ProjectManager JSON state and workspace plan files; conflict/retry behavior with partially existing workspace projections needs explicit regression review; Task API ↔ conversation terminal persistence and real process restart are not accepted from these source reads alone.
- **Validation:** GitHub source inspection only; no local tests, compile, or diff validation executed in this batch. Do not mark lifecycle acceptance PASS.
# ماتریس نگاشت معماری MYAGENT — ممیزی فاز صفر

مبنای مخزن: `main`، commit مشاهده‌شده پیش از این batch: `e7e1bcef11e48f27e0be82613c8629dc349b67d6`. فهرست recursive درخت GitHub شامل ۱٬۳۴۲ ورودی بود و بریده نشده بود.

**محدودیت شواهد:** این ماتریس از موجودی فایل‌ها و مستندات منبع تهیه شده است. اجرای محلی تست‌ها، analyzer، formatter و E2E در این دور انجام نشده؛ وجود فایل به‌معنای پذیرش عملکرد نیست.

| بلوک | منبع موجود | تست‌های مستقیم شناسایی‌شده | وضعیت/شکاف |
|---|---|---|---|
| Agent Core / aggregation | `backend/agent/core/decision_aggregator.py` | `backend/tests/test_decision_aggregator.py`, `test_decision_aggregator_provider_set_contract.py` | منبع موجود؛ باید فقط نتیجه را انتخاب کند و Action اجرا نکند. Integration validation باز است. |
| Local Agent / Action boundary | `backend/agent/actions/protocol.py`, `validator.py`, `executor.py`, `registry.py` | `test_action_protocol.py`, `test_action_validator_identity.py`, `test_action_executor_contract.py`, `test_action_registry_security.py` در `backend/tests/` | مسیر canonical حفظ شود؛ اجرای regressionهای امنیتی محلی لازم است. |
| Context / conversation | `backend/agent/context/context_tracker.py`, `project_context.py`, `backend/api/conversations.py`, `backend/agent/storage/conversation_store.py` | `test_context_tracker.py`, `test_conversation_store.py`, `test_conversation_terminal_persistence.py` | چند primitive موجود؛ تفکیک transcript از ProjectContext و persistence باید محلی تأیید شود. |
| Provider Router / credentials | `backend/api/providers.py`, `backend/api/provider_definitions.py`, `backend/agent/core/decision_aggregator.py` | `test_dynamic_provider_routing_capability.py`, `test_provider_credential_resolver.py`, `test_provider_secrets.py`, `test_native_secret_store.py` | منبع و تست‌ها موجود؛ بررسی wiring و ذخیره امن secret و عدم duplicate execution هنوز لازم است. |
| Project / Task | `backend/api/project.py`, `backend/api/task.py`, `desktop/lib/services/project_service.dart`, `task_service.dart` | `test_project_creation_admission.py`, `test_project_lifecycle_persistence.py`, `test_project_execution_loop_resume.py`, `test_api_task_request_identity.py`, `test_api_task_recovery.py` | اجزا و تست‌ها موجود؛ `awaiting_plan_persistence` به‌تنهایی اثبات ذخیره پایدار نیست. Integration validation باز است. |
| WebView / Flutter Bridge | `desktop/lib/services/webview_bridge_service.dart`, `bridge_server.dart` | `desktop/test/services/webview_bridge_service_test.dart`, `desktop/test/webviews/webview_bridge_service_lifecycle_test.dart`, `webview_bridge_service_semantic_extraction_test.dart` | request identity/semantic capture در قرارداد توصیف شده؛ تست محلی و E2E باز است. |
| Monitoring | `backend/api/metrics.py`, `backend/agent/core/request_metrics.py`, `desktop/lib/services/metrics_service.dart`, `desktop/lib/screens/metrics_panel.dart` | `backend/tests/test_request_metrics_lifecycle.py`, `desktop/test/services/metrics_service_test.dart` | primitive موجود؛ پوشش end-to-end تأیید نشده. |
| Native Inference | `backend/api/native_inference.py`, `backend/agent/inference/`, `desktop/lib/services/native_inference_service.dart`, `desktop/lib/screens/native_inference_screen.dart` | مجموعه تست‌های native inference و runtime manifest در `backend/tests/` | PARTIAL/BLOCKED: پیکربندی trust بسته‌بندی‌شده خالی است؛ fail-closed حفظ شود؛ clean-machine install-to-generation اثبات نشده. |
| Desktop lifecycle | `desktop/lib/services/backend_supervisor.dart`, `desktop/macos/Runner/AppDelegate.swift` | تست‌های Desktop/macOS | منبع macOS موجود؛ validation محلی/بسته‌بندی باز؛ پشتیبانی Windows از این مرور تأیید نشده. |

## شرط بستن فاز صفر

- [ ] خواندن wiring کامل منبع برای هر بلوک تصویر، نه فقط نام فایل.
- [ ] ثبت API/contract/test برای تمام بلوک‌ها و اعلام صریح هر شکاف بدون منبع.
- [ ] اجرای محلی تست‌های مستقیم روی محیط توسعه‌دهنده و ثبت command/output واقعی در `docs/history/VALIDATION_LOG.md`.
- [ ] همگام‌سازی Project Context، changelog، validation log، root entrypoint و چک‌لیست.
- [ ] هیچ قابلیت یا تستی صرفاً بر اساس وجود فایل یا وضعیت CI پذیرفته نشود.


## 2026-10-26 — Terminal Task cancellation transcript integration

- Source gap identified in `backend/api/task.py::cancel_task`: the already-terminal early return skipped transcript reconciliation, although status reads and successful cancellation paths use the existing persistence helper.
- The terminal branch now reuses `_persist_terminal_conversation_turn`; a regression assertion is added to `backend/tests/test_api_task_recovery.py` and the request lifecycle contract documents the behavior.
- Validation is pending local execution. This is a narrow integration correction, not full Task/conversation lifecycle acceptance; Phase 0 remains PARTIAL / IN PROGRESS.


### Validation update — 2026-10-26

Developer-reported local validation for the terminal Task cancellation/transcript integration passed: focused unittest suite 11/11, `compileall` and `git diff --check` returned without errors. Evidence is developer-supplied; the assistant did not independently execute the commands. Phase 0 remains PARTIAL / IN PROGRESS and broader lifecycle acceptance remains OPEN.


## 2026-10-26 — Corrupt plan projection reconciliation regression (VALIDATION PENDING)

- Added a focused test for a syntactically corrupt Workspace `.myagent/planning/project-plan.json` projection. It verifies that `ProjectControlPlaneMaterializer.reconcile_workspace_files(project_id)` restores the projection from the durable Control Plane payload without mutating that payload.
- This reuses the existing reconciliation boundary; no duplicate recovery path or production code was added.
- Test commit: c1b10b2b2b189c1ddb86011df9bbdfaec88cffa5. Local validation remains pending; Phase 0 stays PARTIAL / IN PROGRESS and Project/Task acceptance stays OPEN.
