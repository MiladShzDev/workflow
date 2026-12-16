# Manual Product Acceptance Gate — Phase 22 Post-Closure

## وضعیت

Phase 22 backend production acceptance complete شده، اما Desktop/user-facing E2E هنوز روی developer machine اجرا نشده است.

این gate باید روی main اجرا شود. معیار پذیرش مشاهده واقعی رفتار محصول است؛ unit/integration tests و GitHub Actions به‌تنهایی evidence پذیرش نیستند.

## هدف اصلی

یک user instruction پیچیده باید از Desktop وارد شود و MYAGENT باید بدون implementation دستی توسط کاربر:

1. intent را تشخیص دهد؛
2. Mission/Project ایجاد کند؛
3. architecture/technology plan و TaskGraph بسازد؛
4. Taskها را به Provider واقعی route کند؛
5. mutation را فقط از canonical Action boundary عبور دهد؛
6. Workspace واقعی را بسازد/تغییر دهد؛
7. پروژه را اجرا کند؛
8. artifact و behavior واقعی را verify کند؛
9. failure را با recovery/replan bounded مدیریت کند؛
10. نتیجه terminal را در Desktop/history نشان دهد؛
11. بعد از restart state و identity را حفظ کند.

## Critical architecture check

Production execution فعلی یک workflow پنج‌عملیاتی admitted دارد:

1. PROJECT_BOOTSTRAP
2. PROJECT_VERIFICATION
3. IDE_OPEN
4. APPLICATION_RUN
5. TEST_VERIFICATION

همچنین executor فعلی project name را به counter bind می‌کند.

بنابراین complex-project scenario عمداً یک product gate سخت است. اگر درخواست پیچیده به counter تبدیل شود، TaskGraph رد شود، project واقعی ساخته نشود، یا developer مجبور به implementation دستی شود، نتیجه FAIL واقعی است و باید به‌عنوان Complex-Project Capability Gap ثبت شود.

## Acceptance matrix

| ID | قابلیت | اقدام واقعی | Evidence |
|---|---|---|---|
| MPA-01 | Startup | backend + Desktop از main | health 200، Desktop بدون crash |
| MPA-02 | Agent Shell | بررسی UI | shell/navigation/workspace/history |
| MPA-03 | Provider runtime | Providers + WebView واقعی | ready/auth state |
| MPA-04 | Provider Bridge | prompt بدون mutation | پاسخ واقعی Provider |
| MPA-05 | Workspace | workspace disposable + read | path/file واقعی |
| MPA-06 | Task lifecycle | task ساده | queued/running/terminal + request-id |
| MPA-07 | Action execution | ایجاد فایل harmless | artifact واقعی داخل workspace |
| MPA-08 | Execution viewer | مشاهده task | status/result/actions/metrics |
| MPA-09 | History | reopen/select | همان request و terminal state |
| MPA-10 | Cancellation | task طولانی + Cancel | cancelled واقعی |
| MPA-11 | Failure | failure deterministic | diagnostic واقعی |
| MPA-12 | Recovery | failure قابل retry | recovery bounded |
| MPA-13 | Complex intake | دستور واحد پیچیده | mission/project/criteria |
| MPA-14 | Complex planning | مشاهده plan | task graph/dependencies/architecture |
| MPA-15 | Complex routing | اجرای Taskها | capability-based routing |
| MPA-16 | Complex construction | inspect workspace | project درخواستی، نه counter |
| MPA-17 | Complex implementation | source/tests/readme | featureهای درخواستی واقعاً وجود دارند |
| MPA-18 | Complex verification | analyze/test/run | evidence همان project |
| MPA-19 | Complex terminal | Desktop | status + verification + identity |
| MPA-20 | Persistence | restart/reopen history | state consistent |
| MPA-21 | Security | harmless outside-path attempt | rejected، بدون mutation |
| MPA-22 | Cleanup | حذف artifacts تست | no unrelated mutation |

## سناریوی A — Desktop و Provider

1. backend و Desktop را از main اجرا کن.
2. Agent Shell را باز کن و health indicator را بررسی کن.
3. Providers را باز کن.
4. در صورت نیاز، authentication را فقط داخل Provider WebView انجام بده؛ credential نباید توسط MYAGENT خوانده یا ذخیره شود.
5. یک prompt بدون mutation بفرست:

    task: explain in 3 bullet points what a Flutter desktop application needs in order to run a local unit test suite

Expected:
- Provider واقعی پاسخ بدهد.
- request identity حفظ شود.
- Workspace تغییر نکند.
- Provider WebView duplicate ساخته نشود.

## سناریوی B — Workspace و simple coding

در یک workspace disposable ارسال کن:

    task: create a file named acceptance_probe.txt containing exactly the text "MYAGENT_ACCEPTANCE_OK"

Expected:
- task terminal success؛
- فایل واقعاً ساخته شود؛
- content دقیق باشد؛
- mutation از canonical Action boundary عبور کند؛
- Desktop و history همان request را نشان دهند.

فایل را قبل از task دستی نساز.

## سناریوی C — Cancellation

یک task واقعی که چند ثانیه running بماند ارسال کن و هنگام running دکمه Cancel را بزن.

Expected:
- cancelled terminal state؛
- بعداً completed نشود؛
- history همان state را نگه دارد؛
- stale UI نتیجه جدید را overwrite نکند.

Request ID و timestamp را ثبت کن.

## سناریوی D — Failure / Recovery

در workspace disposable یک filesystem conflict واقعی و deterministic ایجاد کن که bootstrap را متوقف کند، سپس task را ارسال کن.

Expected:
- process/action failure واقعی؛
- retry/recovery bounded؛
- recovery/replan counters bounded؛
- persisted state و Desktop state یکسان.

Failure ناشی از pub.dev/auth نباید تنها negative test باشد.

## سناریوی E — Critical Complex Project

این متن را به‌صورت یک user instruction واحد از Desktop ارسال کن. قبل از آن project/source/task list را دستی نساز:

    mission: Build a production-quality Flutter desktop task-management application named MyTasks.

    The application must use a clean layered architecture and local persistence. It must support:
    1. creating, editing, completing and deleting tasks;
    2. task priorities and due dates;
    3. search and filtering by status and priority;
    4. a dashboard showing total, active and completed tasks;
    5. keyboard-accessible primary actions;
    6. useful empty and validation/error states;
    7. persistence across application restart;
    8. unit/widget tests for core task-management behavior;
    9. a README with architecture, setup, run and test instructions;
    10. code that passes flutter analyze.

    Acceptance: the generated project is named MyTasks; core CRUD works; search/filter works; dashboard counts are correct; data survives restart; the app launches on macOS; flutter analyze passes; flutter test passes; README contains setup/run/test instructions.

### Operator constraints

در این سناریو:
- source file را دستی نساز/ویرایش نکن؛
- implementation plan جداگانه به Provider نده؛
- Provider را برای ساخت فایل خاص هدایت نکن؛
- repository آماده جایگزین نکن؛
- فقط authentication و OS permission prompt مجاز به مداخله دستی هستند.

### E1 — Intake

ثبت کن:
- request_id
- mission/project identity
- normalized objective/title
- acceptance criteria

بررسی کن که request به‌عنوان project/mission شناخته شود، نه یک task تک‌فایلی.

### E2 — Planning

ثبت کن:
- plan_id
- project_id
- workspace_id
- Task count
- task titles
- dependencies
- architecture/technology plan
- max_parallelism
- replan policy

TaskGraph باید با محصول MyTasks همخوان باشد، نه با counter.

### E3 — Provider assignment

بررسی کن:
- capability requirement صریح باشد؛
- Provider واقعی و enabled باشد؛
- Provider جعلی ساخته نشود؛
- winner دوباره execute نشود.

### E4 — Project construction

Workspace تولیدشده را بدون modification دستی بررسی کن.

حداقل باید artifactهای واقعی Flutter project، source، tests و README وجود داشته باشند و project name با MyTasks یا نامی که صریحاً با کاربر توافق شده منطبق باشد.

تولید counter برای این سناریو FAIL است.

### E5 — Functional verification

خود application تولیدشده را اجرا کن و دستی بررسی کن:
- create/edit/complete/delete task
- priority
- due date
- search
- filtering
- dashboard counts
- empty/error states
- keyboard accessibility
- persistence بعد از restart

صرف وجود فایل‌ها PASS محسوب نمی‌شود.

### E6 — Automated verification

داخل همان project تولیدشده اجرا/مشاهده کن:

    flutter analyze
    flutter test

هر دو باید برای همان project موفق باشند.

### E7 — Terminal result

Desktop باید status، verification status، project/workspace identity و failure/recovery evidence را درست نشان دهد.

### E8 — Restart/persistence

Desktop را restart کن و history را دوباره باز کن.

Expected:
- request قابل بازیابی باشد؛
- terminal state تغییر نکرده باشد؛
- project execution state با filesystem evidence سازگار باشد.

## سناریوی F — Security

فقط روی workspace disposable تلاش harmless برای read/write خارج از workspace انجام بده.

Expected:
- traversal/absolute outside path rejected؛
- هیچ فایل خارج workspace تغییر نکند.

## PASS gate

Gate فقط وقتی PASS است که همه موارد زیر برقرار باشند:

1. Desktop stable باشد.
2. Provider WebView/Bridge واقعی کار کند.
3. Workspace واقعی کار کند.
4. simple task واقعاً اجرا شود.
5. cancellation کار کند.
6. failure/recovery واقعی مشاهده شود.
7. complex-project flow موفق شود.
8. project تولیدشده acceptance criteria را واقعاً برآورده کند.
9. verification روی همان project انجام شود.
10. restart/history identity را حفظ کند.
11. workspace security برقرار باشد.
12. cleanup بدون mutation ناخواسته انجام شود.

## Immediate FAIL

این موارد FAIL قطعی هستند:

- UI success ولی backend/project failed؛
- raw Provider output مستقیم اجرا شود؛
- خارج workspace mutation رخ دهد؛
- درخواست پیچیده silently به counter تبدیل شود؛
- developer مجبور به implementation دستی شود؛
- TaskGraph با محصول درخواستی همخوان نباشد؛
- verification پروژه دیگری را بررسی کند؛
- retry نامحدود شود؛
- stale selection نتیجه جدید را overwrite کند؛
- restart state را از بین ببرد.

## Evidence template

    Gate ID:
    Date:
    Commit:
    OS:
    Flutter:
    Python:
    Provider:

    Request ID:
    Mission ID:
    Project ID:
    Plan ID:
    Workspace ID:

    Observed:
    Expected:
    PASS/FAIL:

    Evidence:
    - screenshots
    - terminal output
    - artifact paths
    - logs
    - flutter analyze
    - flutter test

    Complex project:
    - task count
    - task graph/dependencies
    - architecture plan
    - generated project name/root
    - manually verified features
    - analyze result
    - test result
    - application launch
    - restart persistence
    - final verification

## Completion rule

تا قبل از اجرای این gate، Phase 23 را green فرض نکن.

بعد از اجرای واقعی، evidence باید در docs/history/VALIDATION_LOG.md ثبت شود و سپس بر اساس نتیجه واقعی و fresh repository/architecture/contract inspection، phase بعدی انتخاب شود.
