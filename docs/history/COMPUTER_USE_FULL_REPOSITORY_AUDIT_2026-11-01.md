# ممیزی جامع Computer Use در Repository

**تاریخ:** 2026-11-01  
**Repository:** MiladShzDev/workflow  
**Branch:** main  
**روش:** تطبیق ایستای Source Code، تست‌های موجود و مستندات. تستی در این محیط اجرا نشده است؛ نتایج تست ذکرشده در این سند فقط شواهد ثبت‌شده/گزارش‌شده در Repository هستند.

## 1. خلاصه اجرایی

Computer Use در پروژه دو مسیر مستقل با بلوغ متفاوت دارد:

1. **Workspace / IDE Computer Use**: مسیر Phase 11/17 شامل Application/Window discovery، screen observation، ورودی کنترل‌شده، process boundary محدود و IDE workflow orchestration است. Adapter واقعی macOS و smoke test محدود macOS وجود دارد.
2. **Chat Computer Use**: Composer flag، Local Ollama/GGUF proposal، Approval Store، Approve/Reject UI، احراز هویت Desktop و یک مسیر Backend تک‌Action دارد. Execute و execution-status API نیز در Source وجود دارند و Use Case از AgentContainer ساخته می‌شود؛ اما API آن را با enabled=False می‌سازد، بنابراین اجرای OS همچنان غیرفعال است.

**نتیجه:** زیرساخت اصلی Workspace، Proposal/Approval، claim/recovery و One-Action Use Case موجود است. اولویت با بستن integration/composition gaps و هم‌راستا کردن مستندات است، نه ساخت مجدد این قابلیت‌ها.

| حوزه | Implementation | Composition | وضعیت نهایی |
|---|---|---|---|
| Workspace discovery/observation/input | موجود | مسیر Workspace/IDE | موجود؛ توسعه مجدد لازم نیست |
| Workspace process/workflow | موجود با محدودیت | تزریق dependency و policy parity باید اثبات شود | Integration gap |
| Chat Composer/flag | موجود | Provider Task و Local inference | موجود |
| Local proposal/approval | موجود | API و Store متصل‌اند | موجود |
| Execute/Status API | موجود | Use Case متصل، ولی disabled | موجود اما غیرفعال |
| Chat execution UI | ناقص | Execute/Cancel/status UI ندارد | Gap واقعی |
| Provider/WebView proposal extraction | ناقص | فقط flag transport اثبات شده | Gap واقعی |
| Adapter cooperative cancellation و verify loop | ناقص | admission/cancel fence بخشی از Backend است | Gap واقعی |
| Windows adapter | در tree بررسی‌شده اثبات نشده | ندارد | خارج از scope مگر نیاز محصول |

## 2. Implementation در برابر Composition

- **Implementation:** کلاس/متد/قرارداد خود قابلیت؛ مانند MacOSComputerAdapter یا ComputerUseApprovalStore.
- **Composition:** اتصال قابلیت به مسیر واقعی محصول؛ مانند ساخت Adapter با dependencyهای درست در AgentContainer، Action policy/registry و فراخوانی از Flutter.
- **Activation:** اجازه side effect در محیط واقعی. وجود API یا Use Case به معنی فعال بودن OS execution نیست.

ممکن است قابلیت پیاده‌سازی و تست شده باشد، اما در مسیر Chat یا composition اصلی در دسترس نباشد. وضعیت فعلی Execute API نمونه روشن آن است: route وجود دارد ولی Use Case با enabled=False ساخته شده است.

## 3. Inventory قابلیت‌های موجود

### 3.1 Workspace / IDE

| قابلیت | Source | محدودیت/مرز |
|---|---|---|
| Application discovery | backend/agent/computer_use/discovery.py و macos_discovery.py | کشف به‌تنهایی مجوز اجرای action نیست |
| Window discovery/metadata | discovery modules | FIND_WINDOW در ماتریس Phase 17 پشتیبانی‌شده نیست |
| Screen observation | screen_observation.py، macos_screen_observer.py، macos_screen_observation.py | Screen Recording permission، bounds و timeout |
| Launch/focus/close app | macos_adapter.py | close destructive است و باید policy/confirmation داشته باشد |
| Click/type/press key | input.py و macos_adapter.py | مختصات و متن محدود، key allowlist و Accessibility permission |
| Terminal/process | terminal.py و macos_adapter.py | محدود به Flutter/Dart و Workspace boundary؛ shell عمومی نیست |
| IDE workflow composition | workflow.py | تبدیل workflow step به Action |
| Sequential orchestration | orchestration.py | bounded، ترتیبی، timeout و stop-on-failure؛ cancellation بین stepها |
| Canonical Action dispatch | agent/actions/computer_use.py و computer_use/engine.py | ActionExecutor/Validator/Registry و policy/capability gate |

قابلیت‌هایی که در closure Phase 17 صریحاً unsupported ثبت شده‌اند: FIND_WINDOW، DOUBLE_CLICK، HOTKEY، SCROLL، DRAG و WAIT_FOR. وجود primitive مشابه یا امکان توسعه، پشتیبانی عملیاتی این Actionها را ثابت نمی‌کند.

### 3.2 Chat

| قابلیت | Source | وضعیت |
|---|---|---|
| Composer toggle و per-turn flag | desktop/lib/main.dart | موجود؛ default false |
| Provider Task flag | backend/api/task.py و desktop/lib/services/task_service.dart | موجود؛ در RequestState ثبت/منتقل می‌شود |
| Local Ollama/GGUF metadata | desktop/lib/services/native_inference_service.dart | موجود؛ identity envelope validate می‌شود |
| Local proposal generation/parsing | desktop/lib/main.dart | موجود؛ خروجی مدل untrusted است |
| Proposal admission/normalization | backend/api/computer_use_approvals.py | موجود؛ strict ActionProtocol و policy validation |
| Approval persistence | backend/agent/computer_use/approval_store.py | موجود؛ atomic JSON، digest، expiry، idempotency |
| Approve/Reject | API و ConversationTimeline | موجود؛ هر proposal مستقل |
| Local Desktop auth | backend/api/local_client_auth.py و dependency require_local_desktop_client | موجود |
| Execute API | POST /api/v1/computer-use/proposals/{proposal_id}/execute | موجود؛ disabled |
| Execution status API | GET /api/v1/computer-use/proposals/{proposal_id}/execution | موجود |
| One-Action Use Case | execution_use_case.py | موجود؛ claim، identity، digest، admission و ActionExecutor |
| Bounded coordinator | execution_coordinator.py | موجود؛ capacity bounded و worker supervision محدود |
| Execute/Cancel/status UI | conversation_timeline.dart | موجود نیست؛ فقط Approval/Reject |
| Provider/WebView extraction | — | ناقص |
| Observe/verify/model feedback loop | — | کامل نیست |

## 4. Capability Matrix: Workspace در برابر Chat

| Capability | Workspace / IDE | Chat | توضیح |
|---|---|---|---|
| Application discovery | موجود | primitive موجود؛ flow ناقص | proposal/action mapping لازم است |
| Window discovery | محدود | غایب | FIND_WINDOW در Phase17 unsupported |
| Screen capture | موجود | proposal قابل ثبت؛ اجرا disabled | feedback loop ناقص |
| Click | موجود | proposal/approval موجود؛ اجرا disabled | feature gate خاموش |
| Type text | موجود | proposal/approval موجود؛ اجرا disabled | هر Action approval جداگانه |
| Press key | موجود | proposal/approval موجود؛ اجرا disabled | allowlist |
| Launch/focus/close | موجود در macOS | proposal محدود؛ اجرا disabled | close destructive |
| Terminal/process | موجود، Workspace-scoped | در Chat policy مجاز نیست | authority عمومی Chat نیست |
| Multi-step workflow | موجود | نباید برای per-action approval استفاده شود | Chat هر Action را جدا تأیید می‌کند |
| Proposal extraction | نامربوط | Local موجود؛ Provider ناقص | خروجی مدل untrusted |
| Approval store/claim | نامربوط | موجود | single-process JSON |
| Execute/Status API | نامربوط | موجود اما disabled | endpoint ≠ activation |
| UI execution lifecycle | نامربوط | غایب | نیازمند توسعه |
| Cooperative OS cancellation | محدود | ناقص | admission lock معادل syscall cancellation نیست |
| Post-action verification | محدود | flow بسته غایب | باید تکمیل شود |
| Windows adapter | اثبات نشده | اثبات نشده | معماری cross-platform evidence نیست |

## 5. نگاشت قابلیت به کلاس، فایل و تست واقعی

فایل‌های تست زیر در درخت فعلی Repository وجود دارند. این ممیزی آن‌ها را اجرا نکرده است؛ وجود فایل تست به‌تنهایی PASS محسوب نمی‌شود.

| قابلیت | کلاس/ماژول | Source | تست واقعی |
|---|---|---|---|
| Action protocol/policy | ComputerUseEngine، ComputerUsePolicy، ActionProtocol | backend/agent/computer_use/engine.py، models.py، backend/agent/actions/computer_use.py | backend/tests/test_computer_use_contract.py، test_computer_use_semantic_contract.py، test_computer_use_action_integration.py |
| Adapter abstraction/hardening | ComputerUseAdapter | backend/agent/computer_use/adapter.py | backend/tests/test_computer_use_adapter_hardening.py |
| macOS app lifecycle/input | MacOSComputerAdapter، MacOSPointerKeyboardAdapter | backend/agent/computer_use/macos_adapter.py | backend/tests/test_macos_computer_use_adapter.py |
| Discovery | macOS discovery adapters | backend/agent/computer_use/discovery.py، macos_discovery.py | backend/tests/test_computer_use_discovery.py |
| Screen observation | MacOSScreenObservationAdapter | backend/agent/computer_use/screen_observation.py، macos_screen_observation.py، macos_screen_observer.py | backend/tests/test_macos_computer_use_adapter.py، test_computer_use_adapter_hardening.py |
| Real macOS smoke | macOS adapter | backend/agent/computer_use/macos_adapter.py | backend/tests/test_macos_computer_use_real_smoke.py؛ گزارش: docs/history/PHASE11_MACOS_COMPUTER_USE_REAL_SMOKE_2026-09-18.md |
| Guarded input | input requests/validator | backend/agent/computer_use/input.py و macos_adapter.py | test_macos_computer_use_adapter.py، test_computer_use_contract.py |
| Terminal/process boundary | TerminalProcessBoundary | backend/agent/computer_use/terminal.py | test_computer_use_execution_orchestration.py، test_macos_computer_use_adapter.py |
| IDE workflow | IDEWorkflowComposer | backend/agent/computer_use/workflow.py | backend/tests/test_computer_use_execution_orchestration.py |
| Sequential orchestration | ComputerUseExecutionOrchestrator | backend/agent/computer_use/orchestration.py | test_computer_use_execution_orchestration.py |
| Approval store | ComputerUseApprovalStore | backend/agent/computer_use/approval_store.py | backend/tests/test_computer_use_approval_store.py |
| Claim/finish/recovery | ComputerUseApprovalStore | backend/agent/computer_use/approval_store.py | backend/tests/test_computer_use_approval_execution_claim.py |
| Proposal/decision/execute API | FastAPI router | backend/api/computer_use_approvals.py | backend/tests/test_computer_use_approval_api.py |
| One-Action execution | ComputerUseExecutionUseCase | backend/agent/computer_use/execution_use_case.py | backend/tests/test_computer_use_execution_use_case.py |
| Bounded coordinator | ComputerUseExecutionCoordinator | backend/agent/computer_use/execution_coordinator.py | test_computer_use_execution_use_case.py |
| Request admission/cancel fence | RequestStateManager | backend/agent/core/request_state.py | request-state test modules و test_computer_use_execution_use_case.py |
| AgentContainer composition | AgentContainer.build_computer_use_execution_use_case | backend/core/agent_container.py | test_computer_use_execution_use_case.py و API integration tests |
| Composer flag | AgentHome/AgentShell | desktop/lib/main.dart | desktop/test/screens/agent_home_provider_selector_test.dart و widget tests |
| Local inference envelope | NativeInferenceService | desktop/lib/services/native_inference_service.dart | desktop/test/native_inference_service_test.dart |
| Proposal cards | ConversationTimeline | desktop/lib/widgets/conversation_timeline.dart | desktop/test/widgets/conversation_timeline_test.dart |
| Provider Task flag | Task API/TaskService | backend/api/task.py، desktop/lib/services/task_service.dart | Task API و TaskService test modules |

### شواهد تاریخی Phase 17

docs/history/PHASE17_CLOSURE_2026-09-20.md و batch reports نتایج زیر را ثبت می‌کنند:

- Batch 1: هشت focused و بیست regression test.
- Batch 2: بیست‌وهفت تست ترکیبی.
- Batch 3: چهارده focused و بیست‌وهشت combined.
- Batch 4: چهل‌ودو تست.
- Batch 5: سی‌ودو focused و Backend suite با 739 passed / 2 skipped.
- Batch 6: سی‌وهشت focused و Backend suite با 745 passed / 2 skipped.
- Batch 7: سی‌وهفت focused و Backend suite با 744 passed / 2 skipped.

این runها مجزا و هم‌پوشان‌اند؛ نباید جمع شوند و اجرای مجدد روی HEAD فعلی محسوب نمی‌شوند.

### شواهد CU-04C ثبت‌شده

docs/roadmap/CU-04C_EXECUTION_RUNTIME.md اجرای توسعه‌دهنده در 2026-11-01 را چنین ثبت کرده است:

    python -m unittest tests.test_computer_use_execution_use_case tests.test_computer_use_approval_execution_claim tests.test_computer_use_approval_store tests.test_computer_use_action_integration -v
    python -m compileall agent api tests

نتیجه ثبت‌شده: 36/36 PASS و compileall بدون خطای گزارش‌شده. این شواهد developer-reported هستند و اثبات فعال بودن OS execution نیستند.

## 6. Integration / Composition gaps واقعی

### G0 — Execute/Status route وجود دارد اما disabled است
AgentContainer دارای build_computer_use_execution_use_case است و API routeهای Execute و Status را دارد. API، Use Case را با enabled=False می‌سازد. اسناد قدیمی «نبود endpoint» اشتباه‌اند؛ عبارت دقیق فعلی «wired but disabled» است. فعال‌سازی feature gate تا عبور از acceptance نهایی ممنوع بماند.

### G1 — Local request identity با RequestState lifecycle یکپارچه نیست
Local Ollama/GGUF برای correlation، request_id می‌فرستد و proposal را ثبت می‌کند؛ اما باید اثبات شود هر Local request در RequestStateManager با computer_use_enabled=true و conversation ownership معتبر ثبت شده است. Use Case به RequestState و admission متکی است. synthetic/unowned request نباید مجوز اجرا باشد.

### G2 — Flutter و Backend Execute/Status schema باید دقیقاً هم‌تراز شوند
Backend Execute response شامل success، proposal_id، status و result_code است. Flutter client و tests باید همین contract را مصرف کنند و به فیلدهایی که Backend ارسال نمی‌کند وابسته نباشند. برای disabled/busy/unknown/conflict/succeeded/failed قرارداد DTO مشترک لازم است.

### G3 — UI چرخه execution را پوشش نمی‌دهد
ConversationTimeline فعلاً Proposal و Approve/Reject را نمایش می‌دهد و تصریح می‌کند Approval به‌تنهایی OS action اجرا نمی‌کند. Execute، Cancel، status polling و نتیجه sanitized در UI موجود نیستند.

### G4 — Provider/WebView proposal extraction ناقص است
computer_use_enabled به Task API می‌رسد، اما استخراج/normalization proposal از Provider output کامل نیست. Provider output untrusted است و correlation provider/model/request/conversation باید سمت Backend validate شود. Bearer token نباید به WebView برسد.

### G5 — Adapter-level cancellation و OS timeout
RequestStateManager cancellation را با admission/claim هماهنگ می‌کند؛ این معادل توقف syscall یا osascript در حال اجرا نیست. cancellation واقعی، worker lifecycle، timeout و unknown outcome باید در macOS acceptance اثبات شوند.

### G6 — Workspace process boundary در Composition
MacOSComputerAdapter می‌تواند ProcessManager و WorkspaceManager دریافت کند تا TerminalProcessBoundary ساخته شود. باید با تست composition اثبات شود این dependencyها در مسیر واقعی تزریق شده‌اند. Policy نیز باید actionهای مجاز را با adapter capability هم‌راستا کند؛ RUN_PROCESS نباید بدون Workspace boundary فعال شود.

### G7 — Destructive policy / prompt parity
CLOSE_APPLICATION در Adapter موجود است و Backend destructive بودن آن را تعیین می‌کند. Prompt، policy، confirmation و UI باید یک matrix واحد داشته باشند. صرفاً باز کردن allow_destructive راه‌حل قابل قبول نیست.

### G8 — Discovery/action mapping
Discovery implementation و تست دارد؛ اما Phase 17، FIND_WINDOW را unsupported می‌داند و mapping همه discovery outputs به Action/Workflow کامل نیست. فقط قابلیت‌های موردنیاز محصول باید تکمیل شوند.

### G9 — Platform coverage
در Source فعلی، adapter عملیاتی و evidence واقعی عمدتاً macOS است. Windows adapter را نباید از روی معماری یا قرارداد مشترک فرض کرد.

### G10 — Approval Store single-process
Approval Store مبتنی بر JSON اتمیک و محدود به یک process است. تا زمان storage تراکنشی cross-process، deployment چند worker با یک approval directory مجاز نیست و باید enforce/document شود.

## 7. اختلاف مستندات با Source Code

| سند | ادعای ناسازگار | وضعیت Source فعلی | اصلاح |
|---|---|---|---|
| MYAGENT_PROJECT_CONTEXT_UPDATED.md | CU-04C فاقد AgentContainer/FastAPI wiring و Execute endpoint است | builder و Execute/Status routes وجود دارند؛ disabled هستند | اصلاح به wired but disabled |
| docs/roadmap/CURRENT_PHASE.md | Use Case unwired و endpoint وجود ندارد | composition و routes وجود دارند | اصلاح current status |
| docs/backend/COMPUTER_USE_EXECUTION_RUNTIME_CONTRACT.md | API فقط proposal/list/decision/auth-check دارد | Execute و execution-status route وجود دارند | اصلاح Repository findings و API flow |
| docs/roadmap/CU-04C_EXECUTION_RUNTIME.md | بخش‌های مختلف هم no endpoint و هم routes wired می‌گویند | خود سند متناقض است؛ بخش‌های جدیدتر با Source منطبق‌اند | یک status جاری و حذف ادعاهای stale از بخش current |
| docs/backend/COMPUTER_USE_APPROVAL_LIFECYCLE.md | اگر no execute endpoint را current معرفی کند، قدیمی است | endpoint موجود ولی disabled | تفکیک approval از activation |
| docs/desktop/COMPUTER_USE_CHAT_APPROVAL_UI.md | Approval-only UI | با ConversationTimeline فعلی سازگار است | disabled status و فقدان Execute controls را حفظ/شفاف کند |
| docs/history/VALIDATION_LOG.md | گزارش‌های قدیمی no-wiring را به وضعیت جاری تعمیم می‌دهد | گزارش تاریخی در تاریخ خودش معتبر است | entry جدید append شود؛ تاریخچه rewrite نشود |
| docs/history/CHANGELOG.md | ورودی‌های قبلی no-wiring | تاریخچه‌اند؛ Source بعداً تغییر کرده | entry جدید append شود |
| docs/history/PHASE17_CLOSURE_2026-09-20.md | دامنه Workspace/IDE | با Chat runtime متفاوت است | دامنه Phase17 حفظ شود و به Chat تعمیم داده نشود |

History نباید retroactive بازنویسی شود. وضعیت جاری در Context، Current Phase و Contracts اصلاح شود و Validation Log/Changelog یک entry جدید دریافت کنند.

## 8. کارهایی که نباید دوباره پیاده‌سازی شوند

1. macOS app lifecycle و guarded pointer/keyboard adapter.
2. Screen Observation و screenshot bounds/permission handling.
3. ActionProtocol/ActionExecutor dispatch برای Computer Use.
4. Workspace IDE workflow composer/orchestrator.
5. Workspace-rooted TerminalProcessBoundary.
6. Proposal/Approval Store، digest، expiry و idempotent decisions.
7. one-time approval claim/finish/recovery.
8. execution DTO، bounded coordinator و One-Action Use Case.
9. Local Desktop authentication.
10. Composer flag و Proposal Approve/Reject UI.

این‌ها integration، hardening، policy parity یا validation می‌خواهند؛ نه implementation موازی.

## 9. ترتیب اجرای کار

### Batch A — Documentation reconciliation
- اصلاح Root Context و Current Phase.
- اصلاح Execution Runtime و Approval Lifecycle contracts.
- رفع تناقض CU-04C roadmap.
- ثبت audit در Validation Log و Changelog به‌عنوان ممیزی ایستا، بدون ادعای اجرای تست.
- حفظ اسناد History به‌عنوان شواهد تاریخی.

**پذیرش:** هیچ سند جاری نگوید endpoint یا AgentContainer composition وجود ندارد؛ همه بگویند execution path موجود ولی disabled است.

### Batch B — Request identity و API contract
- یکپارچه‌سازی Local Chat با RequestStateManager و conversation ownership.
- تست opt-in، cancellation، approval claim و admission برای Local و Provider.
- هم‌ترازی Execute/Status DTO بین FastAPI و Flutter.
- fail-closed برای identity ناقص/متناقض.

### Batch C — Composition و policy parity
- بررسی تزریق ProcessManager/WorkspaceManager به MacOSComputerAdapter.
- تطبیق policy، Action registry و adapter supported actions.
- تصمیم صریح برای RUN_PROCESS و CLOSE_APPLICATION.
- تست AgentContainer composition و policy matrix.

### Batch D — Chat execution UX و cancellation
- Execute صریح و مجزا از Approve.
- نمایش status، sanitized result و unknown terminal.
- cancel semantics و ممنوعیت retry خودکار unknown.
- macOS worker/process supervision و permission/timeout tests.

### Batch E — Provider/WebView و feedback loop
- proposal extraction سمت Backend.
- correlation دقیق provider/model/request/conversation.
- isolation کامل WebView از local token.
- post-action observation/verification و بازگرداندن نتیجه کنترل‌شده به مدل.
- هر Action بعدی نیازمند approval جدید.

### Batch F — قابلیت‌های جدید، فقط در صورت نیاز
فقط پس از A تا E درباره FIND_WINDOW، DOUBLE_CLICK، HOTKEY، SCROLL، DRAG، WAIT_FOR یا Windows adapter تصمیم بگیرید. هر capability باید implementation، policy، adapter، UI، tests و real OS acceptance مستقل داشته باشد.

## 10. Acceptance Criteria نهایی فعال‌سازی

### Identity و authority
- [ ] هر proposal به conversation/request/provider/model معتبر bind شده باشد.
- [ ] RequestState موجود، opt-in و متعلق به همان conversation باشد.
- [ ] Local و Provider از lifecycle یکسان استفاده کنند.
- [ ] WebView/Provider هرگز Bearer token محلی را دریافت نکنند.
- [ ] Action، parameters، timeout و destructive classification فقط از رکورد digest-bound سمت Backend بازسازی شوند.

### Approval و replay
- [ ] هر proposal دقیقاً یک Action را مجاز کند.
- [ ] هر Action approval مستقل و صریح داشته باشد.
- [ ] claim پیش از side effect به‌صورت atomic persist شود.
- [ ] اجرای concurrent فقط یک claimant داشته باشد.
- [ ] digest و identity قبل از dispatch دوباره validate شوند.
- [ ] unknown هرگز خودکار retry/replay نشود.
- [ ] expiry، restart recovery، duplicate decision و cancellation تست شوند.

### Composition و policy
- [ ] AgentContainer، ActionExecutor، ActionValidator، ActionRegistry، ComputerUseEngine و trusted adapter درست compose شده باشند.
- [ ] Policy، adapter capability و UI affordance دقیقاً هم‌راستا باشند.
- [ ] process فقط با Workspace-rooted boundary ممکن باشد.
- [ ] destructive action confirmation صریح و قابل audit داشته باشد.
- [ ] deployment تک-process تا جایگزینی JSON store enforce شود.

### Execution reliability
- [ ] coordinator bounded و بدون unbounded queue باشد.
- [ ] timeout، cancellation و worker completion deterministic باشند.
- [ ] cancellation قبل از admission مانع اجرا شود؛ semantics پس از admission روشن باشد.
- [ ] permission denial، app-not-found، timeout، adapter crash و partial side effect تست شوند.
- [ ] هیچ خروجی مدل مستقیم به OS یا shell dispatch نشود.
- [ ] مسیر اجرا فقط ActionExecutor → ComputerUseEngine → trusted adapter باشد.

### Flutter UX
- [ ] اثر Action و parameters قبل از approval نمایش داده شوند.
- [ ] Approve و Execute دو تصمیم جدا باشند.
- [ ] pending/approved/executing/succeeded/failed/cancelled/unknown/disabled درست نمایش داده شوند.
- [ ] unknown retry خودکار نداشته باشد.
- [ ] خطای permission و unsupported action قابل فهم باشد.
- [ ] Chat عادی با Computer Use خاموش regression نداشته باشد.

### Observation و verification
- [ ] observation قبل/بعد در موارد لازم با permission check انجام شود.
- [ ] verification بر evidence واقعی متکی باشد، نه ادعای مدل.
- [ ] نتیجه sanitized به مدل منتخب برگردد.
- [ ] Action بعدی proposal و approval جدید بخواهد.

### Platform و validation
- [ ] macOS Debug و Release credential lifecycle تست شوند.
- [ ] Backend focused و regression suites محلی اجرا شوند.
- [ ] Flutter focused tests، full suite و analyzer اجرا شوند.
- [ ] real macOS E2E شامل app lifecycle، screenshot، input، permission denial، timeout و cancellation انجام شود.
- [ ] Workspace non-regression اثبات شود.
- [ ] command، output، تاریخ و commit SHA در Validation Log ثبت شود.
- [ ] GitHub Actions جایگزین validation محلی نباشد.

**قانون فعال‌سازی:** تا زمانی که حتی یکی از معیارهای امنیت، identity، approval، replay، cancellation، permission یا real macOS acceptance برقرار نیست، enabled=False باقی بماند.

## 11. نتیجه ممیزی

1. Workspace Computer Use برای محدوده Phase 11/17 implementation واقعی دارد و نباید دوباره ساخته شود.
2. Chat از Composer تا Proposal/Approval و Execute/Status API و disabled One-Action Use Case پیش رفته است.
3. مسئله فعلی «نبود Execution API» نیست؛ API و composition موجودند، اما feature gate عمداً خاموش است.
4. گام نخست اصلاح مستندات جاری و بستن Request Identity، API/Flutter contract و Composition/Policy parity است.
5. پس از integration batchها فقط capabilityهایی توسعه یابند که در inventory واقعاً غایب‌اند و نیاز محصول آن‌ها تأیید شده است.

**وضعیت:** ممیزی ایستا تکمیل شد؛ تست محلی در این محیط اجرا نشده؛ OS execution همچنان disabled است و فعال‌سازی تأیید نشده است.
