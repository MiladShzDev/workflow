# Engineering Changelog

این سند فقط تاریخچه است؛ مرجع تصمیم معماری یا وضعیت فعلی نیست.

## Phase 10 — TaskExecutionViewer Cancellation
- `66ffb17a215d42fe8974c9a90075c4f6f4ae1a1e` — expose task cancellation in `TaskExecutionViewer` using the existing `TaskService.cancelTask()` contract; no backend protocol or lifecycle state changed
- `60c48a66d8d31908f63d4c714f7dfae8394ade9f` — add execution-viewer cancellation regression coverage
- Local Desktop validation on 2026-09-14 — focused TaskExecutionViewer **4/4 passed**; full `flutter test` **90/90 passed**; `flutter analyze` passed; `git diff --check` passed
- Validation record: `docs/history/PHASE10_TASK_EXECUTION_VIEWER_CANCELLATION_2026-09-14.md`

## Phase 10 — Backend Process-Restart Recovery Batch Coverage
- `d36e7b639bf6e681aef45bb2f6819f2074354aa3` — add batch process-restart recovery regression coverage for queued/running/completed requests
- `d45ad33516f00b7fea5c00509c3de6d88745a85` — record validation evidence
- Local Backend validation on 2026-09-14 — focused recovery **5/5 passed**; Task API recovery boundary **3/3 passed**; full backend **276/276 passed**

## Phase 10 — Backend Final Validation Documentation
- `ca1a1535c5df1f28efadc8889def24806cb8b8d1` — update final Backend validation record from 275 to 276 tests and record batch process-restart recovery evidence

## Phase 10 — TaskService Cancellation Response Contract Hardening
- `72c3f7bc8e89e2640f0036b3b9d7237fedc71eb1` — harden Desktop `TaskService.cancelTask()` request identity validation and require a confirmed `cancelled` terminal state before reporting successful cancellation
- `25523fa5fdcb0fe128f8c8522d1c6e308d239ebb` — add focused cancellation response contract regression coverage
- Local Desktop validation — focused cancellation **6/6 passed**; TaskService **13/13 passed**; full `flutter test` **70/70 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — MetricsService Contract Hardening
- `8388982c7ca9178ea1dee228ff4f0faaada5c10c` — harden Desktop `MetricsService` response parsing, status handling, timeout behavior, and required metric type validation
- `6d6447bc0e4b6e795851724c9d1ee25762c22238` — add focused MetricsService malformed-contract regression coverage
- `44b0b6630b33dc2e86ea93132b4fbb546f2f9dfb` — align TaskExecutionViewer metrics fixture with the actual backend seven-key metrics contract
- Local Desktop validation — focused MetricsService **4/4 passed**; TaskExecutionViewer **3/3 passed**; full `flutter test` **64/64 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — BridgeServer Response Failure Semantics
- `23624b1e5677062ac3f334aa40d404857d2917ac` — prevent `GET /response` from reporting `success: true` when no provider response is available
- `7119876f6e9027a78673c9153f8a9a4cb7074621` — add regression coverage for unavailable provider responses
- Validation pending local Desktop test execution

## Phase 10 — TaskHistoryViewer Pagination Lifecycle Hardening
- `804e1ebea44837d97bee1f39f8a6dd134747ffe8` — harden `TaskHistoryViewer` pagination lifecycle: clear in-flight pagination state on filter reset and preserve pagination state on load-more failure while exposing retry
- `edf312455698c1cf7b1a12d02181f1cca94841fa` — add focused regression coverage for load-more failure/retry and filter-reset race behavior
- `7abd308053d85ec360ccb1d25e35a2e6e16e2a4b` — correct pagination lifecycle regression assertion so it validates state/retry behavior without relying on an off-screen list item
- Local Desktop validation — pagination lifecycle focused **2/2 passed**; TaskHistoryViewer focused **12/12 passed**; full `flutter test` **60/60 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — ProviderService Polling Lifecycle Hardening
- `1dec73cceac789c6af23706a775ef182200e6145` — treat `cancelled` as terminal in Desktop `ProviderService` polling and add bounded polling timeout/interval controls
- `331c53321be9cad6917dc07fb76a87ded842e5c5` — fix ProviderService timeout test import for `TimeoutException`
- Local Desktop validation — focused ProviderService **9/9 passed**; full `flutter test` **54/54 passed**; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — AIWebView / Provider Lifecycle Hardening
- `c002b38a3a8005257d7376836c31b12af5d8eab7` — harden Desktop `ProviderService` response parsing, timeout/error handling, injectable HTTP client, and request identity validation
- `5d7c4057bd895f7bb1b6c5b0a40472ee052a30bb` — fix ProviderService test/import integration
- `dea81f3c93242f204c8ce5605df1a4ce12b0eabb` — add focused ProviderService malformed-response regression coverage
- `3aa95d387946547ebc26704787bdb28045e64dae` — harden `AIWebViewManager` provider lifecycle against disconnect/controller-ready races and clean bridge registration state
- `d6be5a6674ea01871523c5eca66c2267c1083c51` — add focused AIWebViewManager lifecycle regression coverage
- `bc0986d671bbd3aab9558f0d9be4c51406be15ee` — remove direct `WebViewBridgeService.register()` ownership from `AIWebView`; bridge registration remains owned by `AIWebViewManager`
- Local Desktop validation — ProviderService focused **7/7 passed**; full suite **52/52 passed** after lifecycle hardening; `flutter analyze` passed; `git diff --check` passed

## Phase 10 — Desktop Task Provider Selection Contract
- `36441c957b8b01d56dcf37630c898353bd652415` — expose optional `providerNames` through Desktop `TaskService.createTask()` and `queueTask()` and serialize it as the existing `provider_names` Task API field
- `7e5c3a42636faf2891d208a21fc6888a5f06f308` — add regression coverage for selected-provider payloads and legacy payload compatibility
- Local Desktop validation — focused `task_service_test.dart` passed; full `flutter test` **43/43 passed**, `flutter analyze` passed, `git diff --check` passed

## Phase 10 — Desktop Task Submission Rejection Hardening
- `674f3f6785ca072b7c9d07dde4e56bd33c423540` — restore `desktop/lib/main.dart` after accidental truncation and preserve the `queued['success']` rejection guard
- Local Desktop validation — `flutter test` **40/40 passed**, `flutter analyze` passed, `git diff --check` passed

## Phase 10 — Task API Provider Selection Boundary Hardening
- `152ccb6f7f5017dd27958f0a33b1ca704bd5b72d` — harden `POST /api/v1/task` `provider_names` validation to a non-empty list of non-empty strings
- `6da0e43560f6db6045b406226f7fd4539e831db9` — add regression coverage for malformed and valid `provider_names` payloads
- Local backend validation — focused `11/11` tests passed; full backend suite `142/142` tests passed

## Phase 10 — Desktop Task History & Execution Detail Integration
- `225b948098ce4fe804bf20e07eef13b4dea42f51` — route the remaining `main.dart` workspace file-open consumer through canonical `WorkspaceService`
- `4eea0455b0631f7a394c2efa2c85da7a7a3b7e94` — remove obsolete duplicate `desktop/lib/services/filesystem_service.dart` after consumer tracing
- `854efd514fa8b0e2f9085fb953dc90c1a621082b` — align Desktop `WorkspaceService.scanWorkspace()` with the backend `files` response contract and harden malformed payload parsing
- `83615b7d4d9f7f2da182d53bfeff5fff985cfce9` — add focused `WorkspaceService` contract tests
- `564d95b632427976e1680eb4b13ed4191d8bd6d9` — route Workspace Explorer through the canonical `WorkspaceService`
- `61a5c2b0c43aef6e307510e6010273580f0a3897` — add focused Workspace Explorer widget coverage
- `4d00e36569de000278179cf95e98eb40d4345916` — record Workspace Explorer → WorkspaceService consolidation validation evidence
- `dd77b4e5d6e16b6de269e8242cc38b4f4d4fc166` — sync canonical project context with final Workspace Explorer consolidation validation
- `64db8d5a09659e61e5c19a02fc5f95f8fcde9463` — sync project context with final Workspace Explorer consolidation validation
- `0b084ba` — connect Task History selection to Task Execution Detail
- `1af7a73` — preserve the task history detail navigation contract
- `1af6603` — open historical task details from the Execution Viewer
- `26eddff` — validate Task History detail navigation with focused widget tests
- `f4ceed87285dad026014ffae7e3df540b3d7fee7` — expose Task History navigation from the Desktop shell
- `36ebfde55b26472df6cb92853683e1fd974be645` — validate route-style Task History navigation
- `53445be162c143ee3ebfce0bf319fa426c39a150` — close Slice 10.2 validation in current-phase roadmap
- `1a50f6f983adb6b5d203eb7451be0cc686be6b10` — mark Slice 10.2 validation items complete
- `522e48ac29985c1a5a3db98af8e58296edf68b22` — close Slice 10.2 in roadmap
- `446aeaa635c454ec58a9588f0371d3884455e21a` — record Slice 10.2 validation evidence
- `520420aef46fac6f83c4e3c5a69428ab721cb669` — sync canonical project context after Slice 10.2 validation
- `bcb75a7d22a974246e4877f9ae0d5414025a82b0` — add Task Execution Viewer widget coverage
- `f256aa06008b699285029ac51e5b1649314daf2f2` — make MetricsService HTTP client injectable for deterministic tests
- `ea9a9970c04372068098940a4e0024649516a734` — align TaskService status test with fail-closed application-level failure behavior
- `e6f7ca41fb3ceea552e74bda2312b37a8d58765e` — align execution viewer metrics test with the existing nested metrics response contract
- `f695ee2c6e437c1a3bb533b272d328ec1ab6e049` — fail closed on recent-task request identity and correct sidebar Material context
- `9eb0dd448ce6e5549e4476d09715582ca4466318` — sync canonical context with Task Execution Viewer validation evidence
- `d84026ee4ddb8a80f2ac21cec9cae02f1550acde` — correct canonical context regression test reference
- `1d2db7a8c9db894bd0a2ab5596549ec9d` — sync project context with final Task Execution Viewer validation
- `49a54ea365a3008751e4e3c2c49b4916a100ee00` — record final Task Execution Viewer validation in current phase roadmap
- `f25e6f758bd79c8f28ea35c2966d2b1f0466933d` — record final Task Execution Viewer validation evidence
- `4eb2dcb657ed12e37b04156ea628883e08d7bc86` — cover execution viewer history navigation
- `95ab4a3ab10c75ae5922db2c45dd794c5a803bcd` — record final execution viewer navigation validation evidence
- `8ec27c247799673e1b424d07b1dea5046447ceb6` — sync current phase with final execution viewer navigation validation
- `ea08b6ce99c14226c4c2daa6348bfba1f45a6602` — sync canonical project context with final execution viewer navigation validation
- `2af6f9c6467de103c6deb093eb66f3c7ee83cfad` — complete TaskHistoryViewer pagination, status-filter, refresh, empty/error/retry coverage
- `4a81ca346f33a36e032ab8530b1c3e2924bda339` — record final TaskHistoryViewer validation evidence
- `c492596c473af740d42b92e547f7f47047d46768` — sync current Phase 10 roadmap with TaskHistoryViewer coverage validation
- `bef19909c5529d7acf9dcb98d452ac41c01f3e71` — sync project context with TaskHistoryViewer coverage validation
- `373bdf623bf9018108e023c666ace286d9c12eb5` — sync canonical project context with TaskHistoryViewer coverage validation
- `35f206c15bc7487ed948e42abddecc57adb82813` — extend TaskHistoryViewer contract/race coverage and normalize test imports
- `fd10062376597ee2c0c60c961bd1a30a01b5ba02` — sync final TaskHistoryViewer validation evidence
- `2aaac43b0db0c72a1996b17eb7b5e96311624053` — sync Phase 10 roadmap with latest TaskHistoryViewer validation
- `2d8155508ac48cadc83d5b98e4c222591045ee41` — sync canonical project context with latest TaskHistoryViewer validation
- `bd94de9dce15a2092d38d0c3b95459e839c91083` — strengthen duplicate TaskHistoryViewer load-more interaction coverage against the same pre-rebuild button target
- `9790dec51e17a1b4f2675a0ed54062caee74a4b0` — record strengthened load-more concurrency validation evidence
- `611d66dd270f78798257484a935a91c3b88f93e7` — sync Phase 10 roadmap with strengthened TaskHistoryViewer concurrency validation

## Phase 9 — Desktop ↔ Backend Integration & E2E Hardening
- `4a8706a6759d5f0fcc240d3b5d8ac3636fe69ef9` — inject HTTP client into `TaskService` for deterministic contract tests
- `842744ffbd68495349f89c16562601b80540a36b` — add six Desktop Task API contract tests
- `c2edf95326a709bb51b0d2258909810a07265160` — record Slice 9.1 validation evidence
- `56f0229b7f50f0ed15bccad07a31e21ed1b2cdc7` — close Slice 9.1 and define Slice 9.2
- `134cea882f26fb9769418b391d9f216d1a0ef5e9` — harden WebView bridge request validation
- `dc96bff40cc907807e56df31072a257ae4ca212f` — classify malformed bridge JSON as client error
- `42ad6cd040870827ea5143eda45d288de31386cc` — add WebView bridge boundary coverage
- `7354d40b366616899866257a3a17de08289eed6e` — align malformed payload expectation
- `faff53f2f07a1f6ec9dba5c36a790884aa72235b` — harden bridge lifecycle, timeout, cancellation and cleanup
- `a906c9674facaa6231305d54a3404a47f935d4fe` — add bridge cancellation endpoint
- `6173051ee0213688fa13c2e728773cb71db44fd8` — add bridge cancellation contract tests
- `3709deb00ea266bc69a44ff861bee05715562220` — propagate cancellation from ProviderBridge to Desktop Bridge
- `208d885eac3b95404dc5474b0b44df4c236fd3e3` — deduplicate propagated request cancellation
- `d6598caec10e0045354466ffb349a331698d1050` — add Task API request identity lifecycle coverage and align it with the actual state machine
- `490d0b76ae0a6be131c28c306fddffa790b7748f` — close Slice 9.4 in the current phase roadmap
- `caf048509c63013d7c9b38f7e1af69c2f2492271` — record final Slice 9.4 validation evidence
- `e4a96c8a65b27a15554d658f011209f2bccc24c7` — sync canonical project context after Phase 9 closure
