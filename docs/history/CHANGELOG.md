# Engineering Changelog

این سند فقط تاریخچه است؛ مرجع تصمیم معماری یا وضعیت فعلی نیست.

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
- `1d2db7a8c9db894bd0a2ab559654fbadab9e1523` — sync project context with final Task Execution Viewer validation
- `49a54ea365a3008751e4e3c2c49b4916a100ee00` — record Task Execution Viewer validation in current phase roadmap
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

## Phase 8 — Production Hardening
- `21db3b4617ef856e56d9c544da14a7970b3f6ac5` — Backend CI baseline
- `a11d1f29345aee5ca90c42457137a07e3834287c` — serialize semantic context safely
- `17424828a6ae2907710a50564fd01b73a01025b5` — fix execution-flow test fixture contract
- `d8ccbd5ed0fe898b0efa8c1f222de51836f04822` — malformed provider result resilience test
- `e50a7505083facb43afdc6994c437ceb0485e892` — RequestWorker → ExecutionEngine failure lifecycle test
- `a3e9e2ff4595c769f75cdc5a805ecc13aa87cbfa` — ActionExecutor execution-boundary failure injection tests
- `b51a0c3657b440eb2656fd78f6f0287cbba17133` — provider action validation E2E
- `73cf42e4125500429bc8b56955a981a86bfc0b89` — bound pending RequestWorker task resource usage
- `a71730b6f78e303b187e1479655eaef8efbe45c6` — validate pending request resource limit
- `04bd4c94a16d735c15ccff673af4b265cd424256` — add Task API queue-saturation integration coverage
- `719198b4d7faa831d5626e792cf9873ac84c8ed2` — expose task queue rejection as API failure

## Semantic / Action Foundation
- `84393c6c08199a8d955b09c5e600765dfae47aef` — semantic ActionMapper
- `6c036ab3610317d237093421b2396a81a1c3fbd6` — semantic tests
- `650dfd6912c288aa24f5b4edd22ae14e0f13e5d3` — unittest TestCase fix
- `d98ae724442bbc43c5f66f60dcbe7ace98132e4a5` — IntentConverter fix
- `6d56279475a543d774831e65179ee6d71ee94bf5` — full semantic flow tests
- `024a530db5f5c2ccd3eec5484c61ded6182cadf3` — strict ActionProtocol normalization
- `9a3b5d2c074b1203935489a560378c9f56e3f3a5` — ProviderBridge fail-closed
- `57ee8fe6653e5a139e1f7eb255bc1876baf2e792` — ActionProtocol tests

## Desktop / Observability / History
- `d192de0d376b979a9ef16b0e2de55329fa1fa7d6` — UI overflow fix
- `9159cc65442bb3f7d16b2c09a44be84fbd3d0416` — Task viewer Material isolation
- `1eb3211d20b8e437b065136fb324ffe5bfb3e658` — History viewer isolation
- `6542359a58532f6798056a3efda41db8e017fe01` — Workspace explorer isolation
- `66b787e9c5c8d27fee25718045a3c62d1a120f65` — cancellation UI

## Provider / Security
- `3cd3387cba2229ad83a5458ae7468b8b8d1b2b25`, `1959f07e8878b01a9597f4e57f162d21f6e2c415` — provider response contract/normalization
- `e717b9ed28414ca62b1f0f68b2be6c824120916c`, `941a7de16d87a130062b917c8c103f481d7746e1`, `4cdc51fcf5ce706eec59567215a8dc3fabea0b05` — command security
- `b0daab38c81c8deaf052c0d56cf491f49e5f61a6`, `f5f119375723fff827a1fb9d48f2192f9641099a`, `f5d2e805e138a3101d37f068b1db512a5aba9560` — provider integration

## Multi-Provider
- `f60b962306d4d10c07206d6f31d6d20026b6994d`, `77cf9709ad3a876946863dfb648a4ef95212e14a` — bounded execution contract/hardening
- `25e91eb05c8dc10cc20a7ebd5a9932f3f90664aa`, `e2f002c2db2e9f451d534819e286fcad74518835` — Decision/Aggregator
- `6f73c19445011697750a65f9a55cb290b0ac0fb1` — ExecutionEngine integration
- `8212659bf8e7093f8f97d2018b38430ce32369ba` — contract hardening
- `1a11feb018f0fbd9934654780425d806e7fc18e4` — regression tests

## Documentation Architecture Migration
این milestone ساختار documentation را از فایل‌های monolithic/domain-mixed به context، architecture، ADR، contracts، roadmap و history تفکیک می‌کند.
