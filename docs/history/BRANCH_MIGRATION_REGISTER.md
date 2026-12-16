## 2026-10-17 — External editing decision resolved; CAS platform gate remains (ADR-049 BLOCKED)

**Resolved product input:** external editing must remain permitted while the Agent operates. Treat external IDE/editor/terminal/sync-client changes as legitimate concurrent writers. Do not select an ownership policy that depends on excluding them from Workspace writes.

**Updated decision path:** pursue only a proven atomic conditional replacement primitive for every supported backend OS/filesystem/mount/deployment combination. The product/deployment owner still needs to define that support matrix, and engineering must provide evidence that the chosen primitive atomically replaces only when the current target state matches `expected_prior_sha256`. A check-then-replace sequence, cooperative/process-local lock, staging, or read-back does not meet this requirement.

**Status:** BLOCKED / NOT ACCEPTED. Existing-file replacement remains fail-closed until the support matrix and per-target CAS guarantee are evidenced. New-file no-replace publication is unaffected. Runtime code unchanged; tests and validation NOT RUN.

---

## 2026-10-17 — Explicit product/deployment decision required for Workspace CAS (BLOCKED / NEEDS OWNER INPUT)

This entry converts the ADR-049 blocker into a bounded decision gate; it does not select a product policy on behalf of the owner.

**Decision questions that must be answered before implementation:**

1. **Backend deployment scope:** which backend OS, filesystem type, mount type, and container/virtualization configurations are officially supported for Workspace mutation? CI runners are not a substitute for this matrix.
2. **External editing semantics:** may a user or another process edit Workspace files in an IDE/editor/terminal/sync client while an Agent operation is in progress? The current product vision includes desktop coding and Computer Use; source review confirms IDE/GUI-mediated writes, so declaring these writers unsupported would be a product-level behavior change, not merely an internal refactor.
3. **Enforcement model:** if concurrent external editing is disallowed, what OS/container/filesystem permission boundary actually prevents those writers from modifying authoritative Workspace files during publication? A cooperative lock or documentation-only prohibition is insufficient.
4. **Conflict behavior:** when the target no longer matches `expected_prior_sha256`, the operation must fail without overwriting the newer content; rollback must never overwrite a newer/foreign version.

**Decision branches:**

- If external edits must remain possible, do not assume an in-process broker can establish CAS. Limit support to a target-specific primitive only after its atomic expected-state and durability semantics are evidenced for each declared filesystem; otherwise keep replacement disabled.
- If external edits are intentionally excluded during mutation, document the user-visible contract and identify the enforceable access-control mechanism before implementing a broker. A staging directory does not solve the final promotion race by itself.
- If neither condition can be met, keep `REPLACE_FILE` / `UPDATE_FILE` against existing targets blocked while preserving new-file no-replace creation.

**Current disposition:** no owner decision or supported backend filesystem matrix is evidenced in the inspected repository. Do not infer either. Runtime code unchanged; no tests or runtime validation run. See ADR-049 and `MYAGENT_PROJECT_CONTEXT_UPDATED.md`.

---
## 2026-10-17 — Backend target-platform evidence review (BLOCKED / NEEDS EVIDENCE)

- Static evidence: `.github/workflows/backend-ci.yml` specifies `ubuntu-22.04` / Python 3.12 for CI; `.github/workflows/desktop-ci.yml` specifies `macos-14` for desktop CI. These do not prove production backend support on either host, nor do they define Workspace filesystem types.
- `desktop/pubspec.yaml` is not a backend platform support declaration. The inspected `backend/requirements.txt` contains no declared specialized conditional filesystem replacement library. No repository deployment/container manifest was identified in the repository tree inspection; this is not proof that external deployment configuration does not exist.
- Linux `renameat2`, macOS `renamex_np`, and Windows `ReplaceFileW` still do not establish a documented atomic “replace iff current content SHA-256 equals expected” contract. Shared/network/FUSE/container filesystem semantics remain unspecified.
- Decision: keep existing-target replacement fail-closed. Before reconsidering primitive-based CAS, product/deployment owners must define backend OS + filesystem + mount combinations; otherwise pursue approved all-writer isolation/broker design. Status: BLOCKED / NEEDS EVIDENCE / NOT ACCEPTED.
- Source inspection only. No tests, formatter, analyzer, linter, build, link checker, CI, or Desktop E2E were run. Direct work on `main`; no branch created.

---

## 2026-10-17 — Workspace conditional replacement platform capability research (BLOCKED / NOT ACCEPTED)

- Reviewed the repository's Workspace filesystem implementation and platform references. The repo does not currently declare a backend OS/filesystem support matrix; Flutter's Windows-related metadata is not evidence that the Python backend's filesystem boundary supports Windows semantics.
- Reviewed documented native rename/replace APIs for Linux, macOS, and Windows. Linux `renameat2(RENAME_NOREPLACE)` prevents replacing an existing target, and `RENAME_EXCHANGE` swaps two paths; neither compares the target's content digest. macOS `renamex_np` flags documented here provide exclusive destination or swap behavior, not content-digest compare-and-swap. Windows `ReplaceFileW` performs replacement but its documented contract does not atomically assert an expected prior SHA-256.
- Therefore no reviewed native primitive implements the required single atomic operation “replace this path only if its current bytes hash to expected_prior_sha256”. This is not a claim that no specialized filesystem or application-specific mechanism can exist; it means option 1 is not established for the current project's unspecified support matrix.
- No runtime code was changed. Existing-file replacement remains fail-closed. Next decision is either to formally constrain supported environments and prove a suitable platform-specific primitive exists, or move to an isolation/broker architecture that actually controls all writers. Do not substitute check-then-replace or a cooperative lock.
- References: Linux man-pages `renameat2(2)` https://man7.org/linux/man-pages/man2/renameat2.2.html ; Apple/macOS `renamex_np` semantics https://keith.github.io/xcode-man-pages/rename.2.html ; Microsoft `ReplaceFileW` https://learn.microsoft.com/windows/win32/api/winbase/nf-winbase-replacefilew .
- Source/documentation research only. No tests, formatter, analyzer, build, CI, or E2E commands were run. Work is directly on `main`; no branch was created.

---

## 2026-10-17 — Workspace writer-path audit (BLOCKED / NOT ACCEPTED)

- Static review of `backend/agent/actions/command.py`, `backend/agent/command_executor.py`, `backend/agent/actions/process.py`, and `backend/agent/process_manager.py` shows that Workspace mutations are not exclusively routed through `FileSystemManager`: command actions permit `touch`/`mkdir`, and process actions run `flutter`/`dart` with Workspace cwd.
- Therefore an in-process lock around `FileSystemManager` cannot guarantee protection from all concurrent/foreign writes under the current architecture. Do not implement CAS as read/hash/check plus `os.replace`, and do not claim an advisory lock solves this.
- ADR-049 now records the two acceptable directions: a genuine atomic conditional filesystem primitive with a documented support matrix, or an architectural isolation/broker boundary that contains every writer (including subprocesses). Until evidence exists, existing-target replacement remains fail-closed.
- Source review only; no tests or runtime validation were run. No branch created; changes are on `main`.

---

## 2026-10-17 — Expected-state Workspace replacement design gate (BLOCKED / NOT ACCEPTED)

- Static architecture review confirms that a read/hash/check followed by ordinary replacement cannot guarantee atomic expected-prior-state compare-and-swap against concurrent or foreign writers.
- Existing-target writes remain intentionally rejected even when `expected_prior_sha256` matches. Atomic no-replace creation is not equivalent to conditional replacement.
- Recorded the safety gate in ADR-049 and clarified the Action Protocol contract. Do not enable existing-file replacement until the supported filesystem/coordinator guarantee is explicit and race-focused evidence exists.
- Tests and runtime validation were NOT RUN. This is a design blocker record, not implementation acceptance. Changes committed directly on `main`; no branch created.

---

## 2026-10-17 — Write action expected-state forwarding (TRANSFERRED — INCOMPLETE / NOT VALIDATED / NOT ACCEPTED)

- `backend/agent/actions/write_file.py` now reads `expected_prior_sha256` from the canonical `ActionRequest` and passes it to `FileSystemManager.write_text`; filesystem conflicts continue to be converted into unsuccessful `ActionResult` responses. Runtime handler commit: `1f896d185a839829329e16c0ab2cbb59e3c41bc1`.
- The ActionProtocol, ActionValidator, and TaskOutputContract changes recorded below now reach the filesystem publication API through the registered write handler. This is propagation, not safe replacement: `publish_text` intentionally fails closed for existing targets even when the digest matches because atomic compare-and-swap and ownership-aware reconciliation are not implemented. Do not claim end-to-end update/replace acceptance.
- Tests were not run; no new regression test was successfully committed in this step. Status remains NOT VALIDATED / NOT ACCEPTED.

---

## 2026-10-17 — Expected-prior-state contract propagation (TRANSFERRED — INCOMPLETE / NOT VALIDATED / NOT ACCEPTED)

- Extended canonical `write_file` ActionProtocol parameters with optional `expected_prior_sha256`; ActionValidator rejects malformed digests. `TaskOutputContract` now requires a valid expected prior SHA-256 for `REPLACE_FILE`/`UPDATE_FILE`, rejects a prior fingerprint for `CREATE_FILE`, and binds the expected digest into the canonical write action.
- Added/updated `backend/tests/test_task_output_contract.py` coverage for digest propagation and fail-closed missing expected state. Tests were NOT RUN.
- Commits: protocol `b04e6f2ab4c901194a0e800c2fd29f8fd77d8484`; validator `67b674374d1358f96f9be403c6ee7ca7589c989e`; contract `70ecbe9fb81b355b87de294144bc6af8e73c0215`; tests `3fbdc14251dbea6f73733d1b43e16f45b27ecdf9`, `b78736b790cfbca2ee9656f85cf2523ab9861ab6`.
- This is contract propagation only, not runtime enforcement end-to-end: the registered `write_file` action handler has not yet been located/updated to pass `expected_prior_sha256` to `FileSystemManager.write_text`. Do not claim existing-file CAS or ownership-aware replacement is implemented. Until that integration is made, replacement/update output is not accepted as complete; atomic existing-file CAS and reconciliation remain open.

---

## 2026-10-17 — Workspace publication boundary (TRANSFERRED — INCOMPLETE / NOT VALIDATED / NOT ACCEPTED)

- Added `FileSystemManager.publish_text` as the canonical fail-closed text publication entry point. It securely resolves the Workspace path, writes/fsyncs a same-directory temporary file, and publishes only with atomic no-replace hard-link semantics; a target created concurrently is a conflict, not an overwrite.
- `create_file` and `write_text` now route through this boundary. Existing-file replacement is deliberately blocked, including when the expected SHA-256 matches, because this cross-platform implementation has no atomic content compare-and-swap primitive. This prevents check-then-replace races but also means existing-file updates fail closed until a real CAS-capable coordinator/primitive is designed and wired through ActionProtocol/ActionExecutor.
- Added `backend/tests/test_workspace_publication.py` coverage for missing-target publication, existing-target conflict, stale prior fingerprint, matching fingerprint fail-closed behavior, and missing prior target. Tests were NOT RUN.
- Runtime commit: `c70b47c88caaed9867b899f21355ac990eb49900`, compatibility follow-up `c9deff33b47e1c7e59783f69d9445d31214d7b84`; test commit: `998db43fa46fb451e5f30767983fd0f3728d5372`.
- This does not yet implement atomic existing-file replacement, rollback/reconciliation, ownership-aware publication, or end-to-end artifact registration wiring. Do not treat this slice as accepted or validated.

---

## 2026-10-17 — Main-only implementation kickoff: artifact read-back hardening (NOT VALIDATED)

- Governing workflow rule was made explicit in `MYAGENT_PROJECT_RULES.md` section 11 and surfaced at the top of `MYAGENT_PROJECT_CONTEXT_UPDATED.md`: all changes must be made directly on `main`; creating new branches is prohibited unless the user explicitly changes the rule.
- Implemented a bounded `ArtifactManager.register` hardening slice in `backend/agent/domain/project_artifact.py`: every artifact registration now reads text through the secure `FileSystemManager.read_file` boundary, then compares UTF-8 byte size and SHA-256 against `file_metadata`, including unknown/legacy extensions. Invalid UTF-8 fails closed. Known registered formats still receive their format-specific validation; binary artifact registration remains fail-closed.
- Added regression coverage in `backend/tests/test_project_artifact.py` for invalid UTF-8 under an unknown extension and metadata/read-back size mismatch. Tests were added but NOT RUN.
- Commits: rules `786576f8ff94958bdb0545231fe66c818471ab85`; context `ac4cf251d76dccaf6cb4385fde00e0cd2b61ef01`; runtime `80b6d6ee9c2b577abcbab74e7dcec778d42946a7`, follow-up fail-closed guard `a3dca46122d6813127c54b8fb82e984ca59e5280`; tests `2678e12291b8f8c119846f26f2d643272b51734b`.
- This is a narrow safety improvement, not completion of artifact production. It does NOT provide atomic Workspace mutation, expected-prior-state compare-and-swap, concurrency-safe rollback/reconciliation, or automatic registration wiring after production execution. Those remain P0. No test, formatter, analyzer, linter, build, CI or Desktop E2E command was run; no branch was created.
- Status: TRANSFERRED — INCOMPLETE / NOT VALIDATED / NOT ACCEPTED. Keep PRs #298/#302/#305 open until their full capability and acceptance gaps are resolved.

---

## 2026-10-16 — Contract-led live audit of open PRs and execution/provider/SSE branches (NOT VALIDATED)

Current main compare baseline: `cb3a072b89e2e2241cb1424b2f3790d84808e1f6`. This is the baseline reported by live compare immediately before this documentation batch.

### Live PR state

| PR | Live state | Base → head | Exact head SHA | Decision |
|---|---|---|---|---|
| [#298](https://github.com/MiladShzDev/workflow/pull/298) | OPEN / DRAFT / `merged=false` / `mergeable=false` | `main` → `fix/existing-workspace-task-admission` | `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | Keep open; admission/execution integration and Phase 25.7 evidence remain unresolved. |
| [#302](https://github.com/MiladShzDev/workflow/pull/302) | OPEN / DRAFT / `merged=false` / `mergeable=true` | `fix/semantic-admission-verification-operations` → `fix/adaptive-chatgpt-sse-capture` | `b37533d2c4a7930f6d138ddc7c150f63105609d7` | Keep open; stacked base must not be retargeted blindly. The populated `merge_commit_sha` is NOT evidence of merge because `merged=false`. |
| [#305](https://github.com/MiladShzDev/workflow/pull/305) | OPEN / DRAFT / `merged=false` / `mergeable=false` | `main` → `fix/provider-capability-alias-routing-2026-10-15` | `0a24773588e9f27931ad4626ae06b675a9392592` | Keep open; artifact publication/registration gaps remain. |

### Live branch compare and capability classification

Ahead/behind values below are relative to the baseline above and describe Git history, not capability completion.

| Branch | Ahead / behind | Files in compare | Classification / action |
|---|---:|---:|---|
| `fix/execution-response-contract-2026-10-15` | 367 / 613 | 65 | DIVERGED; no wholesale port. Crosses provider planning, execution, artifact, semantic, Desktop and docs. |
| `fix/execution-response-envelope-regression-2026-10-16` | 371 / 613 | 65 | DIVERGED; same cross-layer footprint; no wholesale port. |
| `fix/execution-response-success-contract` | 2 / 3410 | 2 | DIVERGED; the paired regression test blob is identical to main (`59451ac8a0cf6bfa15793dae81238f2b7c806e1c`); branch engine is older/different. NO-PORT as a whole. |
| `fix/provider-definition-api-tests` | 0 / 3488 | 0 | No branch-only diff; no transplant. No corresponding open PR surfaced in live open-PR search. |
| `fix/provider-planning-json-only-response` | 0 / 611 | 0 | No branch-only diff; no transplant. No corresponding open PR surfaced in live open-PR search. |
| `fix/provider-bridge-preserve-provider-failure-reason` | 0 / 610 | 0 | No branch-only diff; no transplant. No corresponding open PR surfaced in live open-PR search. |
| `fix/phase25-7-semantic-sse-capture-limit` | 105 / 613 | 28 | DIVERGED; overlaps semantic admission, execution and Desktop; no whole-branch cherry-pick. |
| `fix/phase25-7-semantic-sse-capture-main` | 0 / 1159 | 0 | No branch-only diff; no transplant. |
| `fix/provider-capability-alias-routing-2026-10-15` | 369 / 613 | 65 | DIVERGED; alias routing and artifact-format slices already present on main; remaining artifact gaps are tracked below. |
| `fix/semantic-admission-verification-operations` | 103 / 613 | 28 | DIVERGED; PR #302 base; preserve stack relationship. |
| `fix/existing-workspace-task-admission` | 207 / 613 | 37 | DIVERGED; scoped execution-intent/scheduler/path matching is already on main; full acceptance unresolved. |
| `fix/adaptive-chatgpt-sse-capture` | 593 / 613 | 51 | DIVERGED; cancellation and terminal fallback slices already ported; broader lifecycle/recovery/E2E remains unresolved. |

### Contract-to-code findings and remaining work

Canonical contracts reread: `docs/00_PROJECT_CONTEXT.md`, `docs/02_SYSTEM_ARCHITECTURE.md`, `docs/03_ARCHITECTURE_DECISIONS.md`, `docs/protocols/PROVIDER_CONTRACT.md`, `docs/protocols/REQUEST_LIFECYCLE.md`, and the registered artifact-production section of Provider Contract. The contract requires provider output to remain untrusted and all Workspace mutations to pass through `ActionProtocol → ActionValidator → ActionExecutor`; ProjectExecutionLoop remains the sole project execution authority.

- **Artifact capability — PARTIAL / NOT VALIDATED / NOT ACCEPTED:** current production path validates known text formats before mutation and verifies exact Workspace read-back, byte size, SHA-256 and format afterwards. `ArtifactManager.register` also validates known text formats at the metadata boundary; generic `TaskOutputContractExecutor` has pre-mutation validation and post-mutation read-back. Binary output is unsupported. These are existing main capabilities, not a reason to copy the branch wholesale.
- **Highest-priority missing artifact slice:** transaction-safe publication/reconciliation and concurrency-aware expected-prior-state fingerprint/ownership. Do not implement blind rollback: it can overwrite concurrent user changes. Design mutation ownership and prior-state compare-and-swap first.
- **Next artifact integration gap:** automatically register verified production and generic-composition outputs through the existing `ArtifactManager` only after successful read-back, with lifecycle identity/operation identity preserved. The current Provider Contract explicitly says both execution paths are not yet automatically wired to registration after read-back. Keep this as a bounded implementation batch; do not introduce a second executor, writer or artifact authority.
- **PR #298 — PARTIALLY MIGRATED / UNRESOLVED:** scoped execution intent, scheduler checkpoint/resume and path/content matching are on main. Do not copy raw provider-planning exception text into correction feedback; main's exception-type-only behavior is intentionally privacy-safe. Next: close the admission/execution integration gap with contract-specific evidence, then the real unprefixed PROJECT acceptance chain.
- **PR #302 — PARTIALLY MIGRATED / UNRESOLVED:** ADR-047 pre-activation cancellation and ADR-048 bounded terminal semantic fallback failure are on main; fixed 1 MiB SSE cap remains. Adaptive capture, broader freshness/lifecycle/recovery, active-provider cancellation evidence and real Desktop acceptance remain unresolved.
- **Execution-response branches — UNKNOWN/UNRESOLVED at full scope:** no unique isolated safe hunk was established from the older success-contract branch; the two 65-file branches are cross-layer divergent. Preserve current engine, canonical response/Action boundaries, and failure privacy; continue by identifying an invariant-level defect, not transplanting an old engine.

### Closure/deletion decision

No open PR has all intended capability slices demonstrated complete or documented as superseded, so #298, #302 and #305 remain open. The three provider branches with zero commits ahead have no branch-only diff; this does not prove that a PR exists to close, and no matching open PR was returned by live search. No branch ref was moved or deleted. No runtime source was changed in this documentation batch.

Phase status unchanged: Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).

---

## 2026-10-16 — Latest live open-PR status after Desktop migration slices (NOT VALIDATED)

Compare baseline: `main` `8f754b4a2d48ebe8a464c36a9d1cba42b09c7a35`.

| PR | Live status | Base relationship | Compare at baseline |
|---|---|---|---|
| [#298](https://github.com/MiladShzDev/workflow/pull/298) | OPEN / DRAFT / `merged=false` | `main` | 207 ahead / 610 behind / 37 changed files |
| [#302](https://github.com/MiladShzDev/workflow/pull/302) | OPEN / DRAFT / `merged=false` | stacked on `fix/semantic-admission-verification-operations`, not main | 593 ahead / 610 behind / 51 changed files |
| [#305](https://github.com/MiladShzDev/workflow/pull/305) | OPEN / DRAFT / `merged=false` | `main` | 369 ahead / 610 behind / 65 changed files |

These are commit-history comparisons, not counts of missing features. PR #298's scoped execution-intent/scheduler/path matching behavior and PR #305's capability alias/Markdown/plain-text/output-format/generic read-back behavior are present on main. PR #302 has two additional bounded slices on main: one-shot pre-activation cancellation (ADR-047) and terminal semantic fallback failure after three consecutive misses (ADR-048). The fixed SSE capture budget remains 1 MiB.

**Final disposition for this audit:** none of the three PRs has all intended capabilities proven transferred or superseded, so none is closed. #298 remains unresolved on admission/execution integration; #302 remains unresolved on broader freshness/lifecycle/recovery and real Desktop acceptance; #305 remains unresolved on transactional Workspace publication, concurrency-safe rollback/reconciliation, and automatic ArtifactManager registration of verified output. No branch ref was deleted; the available GitHub connector has no branch-ref deletion operation.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #302 terminal semantic fallback failure bounded and ported (NOT VALIDATED)

### Contract gap and implementation
The canonical Request Lifecycle/Desktop Bridge contracts say finalized semantic-admission capture must fail closed instead of being misreported as the generic 60-second transport timeout. Main previously continued observing after a terminal SSE stream with no extractable network semantic payload, even when no fresh valid DOM/body fallback appeared.

Ported this scoped behavior from `fix/adaptive-chatgpt-sse-capture`:
- `desktop/lib/services/webview_bridge_service.dart`: for `semantic_admission` only, count consecutive missing/rejected fallback samples when capture is available, the SSE stream is terminal, and no network semantic response exists. After three consecutive misses (with the existing one-second poll interval), return `semantic_payload_missing` or `semantic_fallback_rejected`. A valid fallback resets the counter. Incomplete streams and other interaction kinds do not trigger the terminal gate.
- `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart`: added helper-level regression coverage for misses 1/2/3, incomplete stream, valid fallback, and rejected fallback.
- Updated Request Lifecycle and Desktop Bridge contracts; added ADR-048.
- The 1 MiB SSE capture cap remains unchanged. Adaptive 4–8 MiB capture was not adopted.

Status: **PARTIALLY PORTED — NOT VALIDATED — NOT ACCEPTED**. Regression tests were added but NOT RUN. This is not a real macOS Desktop E2E result and does not close PR #302. PR #302 remains OPEN / PARTIALLY MIGRATED / UNRESOLVED for freshness correlation, broader lifecycle/recovery coupling, active-provider cancellation proof, and real Desktop acceptance.

Commits: implementation `f598570da2988753dd68ce6a371b7b7960920efa`; tests `94cf79443b6c64f596407710b74635330ea52df7`; Desktop contract `2f82aa90e4d67113c80b8b0766fe1ead4c89e4de`; ADR-048 `333cdf9d8cdedd126b6c1820d55d8524826db8dc`; Request Lifecycle contract `0bac76688f21eaebb0da7e7610afa7351be3e7bb`.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Contract-driven reconciliation of open PR capabilities (NOT VALIDATED)

Live baseline: `main` at `2611a4b5f4aa781fe5d639ce91ca3a250ab6c159` before this audit entry.

| PR | Live state | Current disposition |
|---|---|---|
| [#298](https://github.com/MiladShzDev/workflow/pull/298) | OPEN / DRAFT / `merged=false`; head `fix/existing-workspace-task-admission` | PARTIALLY MIGRATED / UNRESOLVED. Canonical local-intent execution, `execution_intent` handoff, explicit-provider fallback, scheduler checkpoint/resume behavior, and path/content matching fixes inspected from the branch are already present on main. Main's planning correction intentionally sends only the exception type as feedback, avoiding the branch's raw exception text. The branch's complete divergent history is not proof of missing functionality; keep open for remaining admission/execution integration and acceptance gaps. |
| [#302](https://github.com/MiladShzDev/workflow/pull/302) | OPEN / DRAFT / `merged=false`; stacked on `fix/semantic-admission-verification-operations` | PARTIALLY MIGRATED / UNRESOLVED. Main already has the canonical Action envelope/fallback rejection, freshness-gated semantic fallback helpers, terminal/capture diagnostics, and a fixed 1 MiB SSE capture bound. The bounded one-shot pre-activation cancellation slice was just ported (ADR-047). Adaptive 4–8 MiB capture, broader cancellation signaling, and coupled Desktop lifecycle/process-recovery work were not adopted as a wholesale patch; local Desktop/E2E evidence remains absent. Do not retarget or merge the stacked PR blindly. |
| [#305](https://github.com/MiladShzDev/workflow/pull/305) | OPEN / DRAFT / `merged=false` | PARTIALLY MIGRATED / UNRESOLVED. Capability alias matching (`code-generation` ↔ `coding`), Markdown/plain-text generation/extraction, explicit `format_id`, format validation, exact read-back, and generic TaskOutputContractExecutor format/read-back checks are present on main. Main has stronger shared-boundary validation than the branch in the inspected paths. Remaining gaps are transaction-safe Workspace publication, concurrency-aware prior-state protection/rollback, and automatic ArtifactManager registration of verified production/generic output. Keep open. |

Fresh compare to current main reports Git-history divergence (not feature completeness): #298 207 ahead / 591 behind; #302 593 ahead / 591 behind; #305 369 ahead / 591 behind. Their changed-file sets overlap extensively because their histories are divergent; do not use those counts as feature inventories.

No open PR qualifies for closure: each still has unresolved capability/acceptance work. The GitHub connector exposes no branch-ref deletion operation; no branch was deleted and no ref was moved to simulate deletion. Scoped feature disposition is now explicit: already-on-main/superseded items need no duplicate transplant; incomplete items remain listed as first-priority follow-up work.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #302 bounded pre-activation cancellation slice ported (NOT VALIDATED)

### Contract and implementation disposition
Reviewed the live Request Lifecycle and Desktop Bridge contracts plus PR #302's cancellation changes. The prior main contract rejected cancellation for any inactive Desktop request, while the outer lifecycle requires queued cancellation to prevent execution. A narrow change is now on main:

- `desktop/lib/services/webview_bridge_service.dart`: `cancel` accepts a non-empty inactive request ID into a one-shot pending cancellation set bounded to 256 IDs. `send` consumes the marker synchronously before controller lookup, activation, or any await and returns `cancelled` without submitting the prompt. Blank IDs and capacity overflow fail closed.
- `desktop/test/services/webview_bridge_service_test.dart`: added regression coverage for one-shot consumption, preventing a later same-ID send from inheriting the old cancellation, and capacity overflow/reuse after tombstones are consumed.
- `docs/protocols/REQUEST_LIFECYCLE.md`, `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md`, and ADR-047 in `docs/03_ARCHITECTURE_DECISIONS.md` now document the contract.
- Source branch: `fix/adaptive-chatgpt-sse-capture` (PR #302). This is a scoped port only; adaptive 4–8 MiB SSE capture and the other coupled WebView lifecycle changes were NOT ported.

Status: **PARTIALLY PORTED — NOT VALIDATED — NOT ACCEPTED**. The regression test was added but not run. This does not establish that an active provider interaction is interrupted by page-level cancellation, and it is not real Desktop acceptance evidence. PR #302 remains OPEN / PARTIALLY MIGRATED / UNRESOLVED; its remaining SSE freshness/capture, lifecycle, recovery, and E2E gaps stay open. No branch ref was deleted.

Implementation commit: `b233a8a6fcbdd23e24fb1c712aba9b24ab202703`; regression test commits: `0d90f0d9342bce6573db6916b3e3f86bb0d65262`, `9951bd91d1ec79ad373e404311672e98df089717`; lifecycle contract: `59d0eace79c9dc35bc21748f96a623247206bc46`; Desktop contract: `481f2233958ae3ab5f2bb00eb0c88fcfee294e10`; ADR-047: `d724f1a4b643ff7ecd4db93a4f05b21222403835`.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Latest live branch disposition after artifact-boundary migration (NOT VALIDATED)

Audit baseline `main`: `78bc16aa9133298796ea02f1222afa1f9e887cdb`.

| PR | Live state | Base | Compare against the baseline |
|---|---|---|---|
| #298 | OPEN / DRAFT / `merged=false` | `main` | 207 ahead / 579 behind / 37 changed files |
| #302 | OPEN / DRAFT / `merged=false` | `fix/semantic-admission-verification-operations` (stacked non-main base) | 593 ahead / 579 behind / 51 changed files |
| #305 | OPEN / DRAFT / `merged=false` | `main` | 369 ahead / 579 behind / 65 changed files |

Counts are Git-history divergence only, not feature completeness. Keep all three PRs open: #298 still has unresolved admission/execution integration; #302 still has coupled SSE/request-lifecycle/Desktop evidence; #305 still lacks transaction-safe publication and automatic registration of verified output. No PR was merged or closed in this pass.

Completed/superseded scoped branches are recorded in the following contract-driven reconciliation entry. Their branch refs were not deleted because the available GitHub connector exposes no branch-ref deletion operation. Do not report branch deletion or use ref movement to simulate it.

Current artifact capability: PARTIAL / NOT VALIDATED / NOT ACCEPTED. Generic composition now prevalidates registered text formats and verifies Workspace read-back; ArtifactManager centrally validates registered formats for all registration callers. Remaining: concurrency-safe expected-prior-state transaction/rollback, automatic production and generic-path registration of verified artifacts, and local validation/real Workspace/Desktop acceptance.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — ArtifactManager centralized format validation (PARTIAL / NOT VALIDATED)

- Moved registered-format enforcement to the shared `ArtifactManager.register` boundary so direct lifecycle registration cannot bypass it. Known registered text extensions are read through the bound secure `FileSystemManager`, validated by the canonical artifact registry, and checked against actual byte-size/SHA-256 metadata before the registry record is stored.
- `SoftwareFactoryArtifactBoundary` now delegates validation to `ArtifactManager` rather than duplicating format checks. `ProjectLifecycleComposer.register_artifact` inherits the same rule through its existing ArtifactManager call.
- Binary artifact registration fails closed, including explicit `ProjectArtifactKind.BINARY` and registered binary extensions such as ZIP. Unknown legacy extensions remain compatible but do not imply registered-format validity.
- Added `ADR-046` to `docs/03_ARCHITECTURE_DECISIONS.md` and regression coverage in `backend/tests/test_project_artifact.py` for valid/invalid JSON, binary-kind rejection, and ZIP-extension rejection. Existing SoftwareFactory artifact tests now exercise the centralized manager path. Tests were NOT RUN.
- Commits: `1a48e5552600e3af90a65fc6a6c9dfc2e6c780cc`, `4600c96422046d651646d930fcf3ae826b4ce50b`, `07cb098c86ed0efed5e52c091d1665df695c055f`, `c97fe8fb1b3b87d6cad304fbed47312e61546f6b`, `52521b16230ce92bd1dccf0047e1b48786cd6030`, ADR `ba76e614f171d758bf86c9d044dc99fa7fa8f528`, Provider Contract `51330345a97db79c8aaedfef65f963b94b1cd545`.

This remains **PARTIAL / NOT VALIDATED / NOT ACCEPTED**. Registration validates the file at the registry boundary but is not a transaction spanning Workspace mutation, read-back, and registration. A post-mutation failure may leave a file changed without registered metadata. The production provider-task path is still not automatically connected to register verified output with ArtifactManager, and the generic TaskOutputContractExecutor does not register its verified result. The next batch must introduce concurrency-safe expected-prior-state protection plus safe rollback/reconciliation and then connect successful read-back to artifact registration. Do not close PR #305 yet.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Generic-composition artifact validation/read-back port (PARTIAL / NOT VALIDATED)

### Capability migrated from PR #305's contract boundary
The generic-composition `TaskOutputContractExecutor` now shares the registered text-artifact rules used by the project artifact registry:
- It infers registered text formats from known extensions or honors explicit `TaskOutputContract.format_id`; unsupported formats, extension mismatches, and binary formats fail closed.
- Registered formats require a `FileSystemManager` bound to the exact same `WorkspaceManager` instance as the canonical `ActionExecutor`; no private executor state or alternate mutation path is used.
- Candidate content is validated before Action execution. After Action success, the executor verifies exact Workspace read-back content, byte size, SHA-256, and format.
- `GenericProjectExecutionComposition.execute` now accepts and wires the secure `filesystem_manager` dependency. Unknown legacy source extensions such as `.py` keep the previous path without forced text-format registration.
- Regression coverage updated in `backend/tests/test_generic_project_execution_composition.py`; added constructor/boundary coverage in `backend/tests/test_task_output_contract_executor.py`. The invalid-JSON case asserts no Workspace mutation. Tests were NOT RUN.

### Explicit incomplete status
This is **PARTIAL / NOT VALIDATED / NOT ACCEPTED**. Read-back happens after the canonical Action may already have changed the Workspace. A concurrency-safe expected-prior-state transaction and rollback/reconciliation are not implemented, and this generic path does not register verified artifacts with `ArtifactManager`. The separate production provider-task path still is not automatically wired to register its verified read-back with `ArtifactManager`. Direct `ProjectLifecycleComposer.register_artifact` now inherits format validation through `ArtifactManager.register`, which is the shared registry boundary. Do not mark the overall artifact-production capability complete.

Implementation/test commits: `11c9658490adaac46cfc277da9139f0b66a37a47`, `1b9d5baff73a829b98bae73606fe2f8a5201a8e1`, `1abcef8a1c8aafd1d257598af5512186053c2db8`, `fc480e8c9dba9fa74f16cbf6e064d281ec88c95e`, `f452bc58d1e001288bbc074c1bc5063cab411991`, `d7a27a3f2d3e56e8d2581418c6cb506fa0d3dc1e`, `bbe1dc26748187fdcb44fa6b48581cd3dd37d2ef`, `c36d906d4288ec9941767b246993ca8f73dedcfa`.

Related scoped branch regression commit: `4ae9faf1e1bfada0b0cf95e3a0317dabb6fa4fce`. Contract review dispositions are recorded in the next register entry.

Next batch: implement concurrency-safe expected-prior-state protection plus safe rollback/reconciliation, then wire production provider-task verified read-back to `ArtifactManager` and ensure the lifecycle result includes the registered artifact metadata. Phase mapping for the source branch's Batch 25.8 label remains unresolved because main's Batch 25.8 is already assigned to Desktop UX/observability.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Contract-driven branch reconciliation: execution result, provider identity, and literal-content routing

### Canonical sources read
- `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, `docs/00_PROJECT_CONTEXT.md`, `docs/01_PRODUCT_VISION.md`, `docs/02_SYSTEM_ARCHITECTURE.md`, `docs/03_ARCHITECTURE_DECISIONS.md`.
- `docs/protocols/ACTION_PROTOCOL.md`, `docs/protocols/REQUEST_LIFECYCLE.md`, `docs/protocols/PROVIDER_CONTRACT.md`, `docs/backend/GENERIC_PROJECT_ORCHESTRATION_ARCHITECTURE.md`, `docs/backend/PHASE25_BATCH25_2A_PROVIDER_PLANNING_CONTRACT.md`.
- Current code inspected for ExecutionEngine ActionResult validation, ProviderService request identity, ProviderBridge failure-reason preservation, provider-planning JSON-only normalization, IntentConverter, and CodingTaskDecomposer.

### Bounded code/test migration
- Added `test_natural_language_literal_content_request_stays_on_local_semantic_path` to `backend/tests/test_coding_task_decomposer.py` from the scoped regression intent of `fix/mpa05-literal-file-content-routing`. Main already has the literal-content guard; the branch's older decomposer/execution code was not transplanted because main has stronger Markdown/plain-text shape validation and preserves fenced literal examples.
- Commit: `4ae9faf1e1bfada0b0cf95e3a0317dabb6fa4fce`.
- The test was added but NOT RUN.

### Scoped branch dispositions
| Branch | Capability status on main | Disposition |
|---|---|---|
| `fix/execution-response-success-contract` | COMPLETE / SUPERSEDED. Main validates Orchestrator result collection, per-action result shape, ActionRequest correlation and request identity before publishing per-action events; `backend/tests/test_execution_engine_action_results_contract.py` is byte-identical on branch and main. | No runtime transplant; no PR exists for this branch. |
| `fix/provider-request-identity-contract` | COMPLETE / SUPERSEDED. Main ProviderService validates exact queue success and non-empty request ID, validates returned status identity, and uses the 180-second polling budget; its regression test file is identical. The branch's older service reduces polling to 30 seconds and drops current lifecycle diagnostics, so that implementation is not copied. | No runtime transplant; no PR exists for this branch. |
| `fix/intent-converter-persian-file-content` | COMPLETE / SUPERSEDED. Its Persian file-content regression test is identical on main; main's IntentConverter additionally supports the canonical computer-use and other operation types that the older branch omits. | No runtime transplant; no PR exists for this branch. |
| `fix/mpa05-literal-file-content-routing` | SCOPED CAPABILITY COMPLETE / REGRESSION COVERAGE AUGMENTED. Literal-content requests are already excluded from provider artifact decomposition on main; added the missing English natural-language regression. Other older branch hunks were not transplanted. | Feature scope superseded; branch has no open PR. |
| `fix/provider-bridge-preserve-provider-failure-reason` | COMPLETE / PRESENT IN MAIN. Main preserves a provider's explicit `reason`, then `error`, and uses a stable fallback. Compare reports zero commits ahead of main. | No transplant needed; no PR exists. |
| `fix/provider-planning-json-only-response` | COMPLETE / PRESENT IN MAIN. Current provider planner explicitly requires a JSON object only and parses/validates structured responses. Compare reports zero commits ahead of main. | No transplant needed; no PR exists. |
| `fix/provider-definition-api-tests` | NO BRANCH-ONLY COMMITS. Branch head is behind main and has zero commits ahead. | Main already contains its history; no PR exists. |
| `fix/task-routing-result-lifecycle` | NO BRANCH-ONLY COMMITS. Branch head is behind main and has zero commits ahead. | Main already contains its history; no PR exists. |
| `fix/natural-language-provider-admission` | NO BRANCH-ONLY COMMITS. Branch head is behind main and has zero commits ahead. | Main already contains its history; no PR exists. |
| `fix/phase25-7-semantic-sse-capture-main` | NO BRANCH-ONLY COMMITS. Branch head is behind main and has zero commits ahead. | Main already contains its history; no PR exists. |

These are scoped feature dispositions, not claims that every historical commit in similarly named broad branches is semantically identical. The older broad branches `fix/execution-response-contract-2026-10-15` and `fix/execution-response-envelope-regression-2026-10-16` remain DIVERGED / UNRESOLVED as whole refs because they also contain coupled provider-planning, routing, artifact and execution changes; only their execution-result-contract slice is superseded by current main.

### Open PR disposition (live metadata + fresh compare against main)
- #298 — OPEN / DRAFT / `merged=false`; base `main`; 207 ahead / 546 behind / 37 changed files.
- #302 — OPEN / DRAFT / `merged=false`; base `fix/semantic-admission-verification-operations` (stacked, not main); 593 ahead / 546 behind / 51 changed files.
- #305 — OPEN / DRAFT / `merged=false`; base `main`; 369 ahead / 546 behind / 65 changed files.
These are Git-history divergence counts, not feature-completion counts. Keep all three open: their full cross-layer scopes are not proven complete or wholly superseded. #305's artifact-production slice remains PARTIAL / NOT VALIDATED as documented above; #298's admission/execution integration and #302's SSE/request-lifecycle/Desktop evidence remain unresolved.

### Branch/PR closure rule and current limitation
No PR exists for the scoped completed branches listed above, so there is no PR to close. The available GitHub connector does not expose a remote branch-ref deletion operation; branch refs are therefore retained rather than falsely reported deleted. Do not use a ref update to simulate deletion. If a future live PR is shown to contain only a fully migrated/superseded scope, close that PR only after rechecking its complete changed-file set and final merge status.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Partial PR #305 artifact-production capability ported (phase label unresolved; NOT VALIDATED)

### Contract-to-code reconciliation
PR #305's source document labels artifact production as Phase 25 Batch 25.8, but current main already uses Batch 25.8 for Desktop Project-Orchestration UX & Lifecycle Observability. That phase-label conflict is unresolved; this entry tracks the capability, not a phase renumbering or acceptance decision. The artifact contract requires declared format validation before mutation, canonical Action execution, exact Workspace read-back, and artifact evidence/registration. This audit compared PR #305's artifact path with current main and ported bounded validation/read-back/registration-validation portions without merging the divergent branch.

- `backend/agent/domain/task_output_contract.py`: added optional, normalized `format_id` with syntax validation. `backend/agent/domain/provider_project_planning.py` now includes `format_id` in the planning prompt's required shape and preserves it when normalizing provider output, so the field reaches the canonical TaskOutputContract. Existing plans without `format_id` remain source-compatible.
- `backend/agent/runtime/project_execution_application.py`: the production provider-task path now infers registered formats from the destination extension (or uses explicit `format_id`), validates candidate content before Action execution, and verifies exact content, byte size, SHA-256, and format again through the shared `FileSystemManager` after the canonical Action succeeds. Filesystem Actions and the side-effect reconciler now reuse that same manager.
- `backend/agent/domain/software_factory_artifact.py` now validates registered text formats against the real Workspace file before registering artifact metadata, checking content validity, size, SHA-256, and metadata consistency. `ArtifactManager.filesystem` exposes the same secure filesystem boundary read-only. A mismatch rollback removes only a newly created registry record and preserves a pre-existing one.
- Regression coverage added in `backend/tests/test_task_output_contract.py`, `backend/tests/test_provider_project_planning.py`, `backend/tests/test_provider_project_execution.py`, and `backend/tests/test_software_factory_artifact.py`. These tests are added but NOT RUN.
- Commits: contract `ed638ca4d03e2977f5c71d4c3d73ba2b7e738a4f`; production validation/read-back `74e96e9ad869119913dfde28de36f6daf46e4409`; contract tests `4c48943c0f31bef2f8d93e0f6f2da69e84caf367`; fail-closed regression `295340a9e16b4735893e6f7ee95c35de2160795f`; filesystem accessor `3a145312a5e8a8a7f72ca44e5fb179deb98006d3`; artifact registration validation `60d95c5245bd4ff8b65f0b92a4045674c53b39d6`; registration tests `fda5659fd1e5c6aaad4b175fee68165c7c4c81a4`; prior-record preservation fix `6dc27b932359ba68c5d636e669e12b1fc80384bb`; planning contract propagation `a4f7ef62140201f2fa91c2b89fb3bde3eab07e9e`; planning regressions `0a182856b188303e81b43985f10e6e08a4a71406`.

### Explicit incomplete status / next batch
This is **PARTIALLY PORTED — NOT VALIDATED — NOT ACCEPTED**. Read-back failure occurs after the canonical Action may already have mutated the Workspace; a concurrency-safe transaction, prior-state compare-and-swap, and rollback that cannot overwrite intervening user changes are still absent. `SoftwareFactoryArtifactBoundary` validates registered text formats before `ArtifactManager` registration, but the production provider-task path is not automatically connected to that boundary. `ProjectLifecycleComposer.register_artifact` now inherits registered-format validation from `ArtifactManager.register`. Generic-composition `TaskOutputContractExecutor` validates registered text formats before mutation and verifies exact Workspace read-back using the same `FileSystemManager` as the canonical `ActionExecutor`, but it does not provide transactional rollback or register verified artifact metadata. Binary artifact production remains unsupported; format registry validation is not a claim of general media production.

Next bounded batch: connect production task verification/read-back to `SoftwareFactoryArtifactBoundary` and `ArtifactManager` registration; route `ProjectLifecycleComposer.register_artifact` through the shared format-validation authority without duplicating validators; and design a Workspace mutation transaction with expected prior-state/fingerprint protection plus fail-safe rollback/reconciliation that cannot overwrite intervening user changes. Add regressions for create/replace, read-back failure, concurrent modification, existing registry entry preservation, registration failure, and binary-format rejection. Do not claim the artifact-production capability complete until local validation and required real Workspace/Desktop acceptance evidence exist; resolve the phase/batch label against canonical main documentation before changing roadmap status.

PR #305 remains OPEN / PARTIALLY MIGRATED / UNRESOLVED; no wholesale merge or branch deletion occurred. #298 and #302 remain open for their independent execution-admission and Desktop request-lifecycle gaps.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Follow-up source-level migration audit (baseline main 891967ba5bb1032e8303b8e9dd4cd8c9dd5bc25b)

### Fresh compare and PR state
A second live compare was run after the previous documentation commit. The main branch has advanced by the documentation-only context commit, so behind counts are now 508; these remain history counts, not capability counts.

| PR | Current state | Current compare to main | Decision |
|---|---|---|---|
| #298 | OPEN, unmerged, draft, non-mergeable | DIVERGED; 207 ahead / 508 behind; 37 files | KEEP OPEN. `backend/agent/actions/executor.py` is byte-identical to main, but `provider_project_planning.py` and `execution_engine.py` differ materially. Main has defensive provider capability metadata handling and privacy-safe correction feedback (exception type only); branch logs truncated exception text. Do not transplant branch planner wholesale. |
| #302 | OPEN, unmerged, draft; base is non-main `fix/semantic-admission-verification-operations` | DIVERGED from main; 593 ahead / 508 behind; 51 files | KEEP OPEN. Shared action executor is identical to main; execution-engine differences touch provider fallback and exact read-back flow, while adaptive SSE and request lifecycle remain cross-layer. Do not merge or retarget wholesale. |
| #305 | OPEN, unmerged, draft, non-mergeable | DIVERGED; 369 ahead / 508 behind; 65 files | KEEP OPEN. Shared action executor is identical to main; the branch output-contract executor adds FileSystemManager read-back checks, but depends on additional Workspace/publication behavior not present on main. Copying it alone does not establish atomic publish, concurrency-safe rollback, or registration failure semantics. |

### Source audit result
- Inspected the shared `backend/agent/actions/executor.py` at main and all three branch refs: all four blobs are identical (`6eb9dec55382d7b7d94b8e49eec73695d43dec90`). No transfer needed.
- Reconfirmed meaningful divergence in #298/#305 provider planning and #298/#302 execution engine. The branch versions are not safe isolated replacements; main contains stronger defensive capability handling and privacy-safe diagnostics.
- #305's output-contract executor is substantially different (main 127 lines; branch 200 lines) and introduces a read-back dependency plus format contract enforcement. Transplanting this module without its complete secure Workspace publication/rollback boundary is unsafe.
- No new dependency-complete, independent runtime slice was proven in this pass; no runtime code changed.
- #298, #302, #305 remain OPEN / PARTIALLY MIGRATED / UNRESOLVED. No PR meets the full-transfer/formal-supersession condition for closure. #307–#310 remain CLOSED / MERGED for their bounded scopes; earlier dispositions remain as recorded below.
- No branch ref deleted or force-updated. Branch-ref deletion is unavailable through the current connector.
- Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
- Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Live migration disposition (audit baseline main f10b70d8b913f288d1c790fafc692094f8b8d026)

### Fresh repository evidence
PR metadata and branch comparisons were re-read against this exact main commit. History divergence is not a count of missing features.

| PR | Live PR state | Compare at audit baseline | Decision |
|---|---|---|---|
| #298 `fix/existing-workspace-task-admission` | OPEN, unmerged, draft, non-mergeable | DIVERGED; 207 ahead / 505 behind; 37 changed files | KEEP OPEN. Scheduler slice and selected planning regression coverage are already on main; execution engine, application-intent integration, provider planning and semantic/Desktop bridge changes remain coupled and are not proven fully transferred or superseded. |
| #302 `fix/adaptive-chatgpt-sse-capture` | OPEN, unmerged, draft; based on non-main `fix/semantic-admission-verification-operations` | DIVERGED from main; 593 ahead / 505 behind; 51 changed files | KEEP OPEN. WebKit recovery (#307), visibility-verifier tests (#308), planning-repair tests (#309), and real Workspace write/read-back coverage (#310) are on main. Adaptive SSE capture, cancellation/request lifecycle, TaskRunner, verifier integration and Desktop bridge remain coupled. Do not retarget or merge wholesale. |
| #305 `fix/provider-capability-alias-routing-2026-10-15` | OPEN, unmerged, draft, non-mergeable | DIVERGED; 369 ahead / 505 behind; 65 changed files | KEEP OPEN. Capability aliases and Markdown/TXT extraction coverage are already represented on main, but output-contract enforcement and safe artifact publication/read-back/registration/rollback are not proven complete. |

### Final disposition for this pass
- No open PR has its entire intended capability scope proven transferred or formally superseded. Therefore **none of #298, #302, #305 qualifies for closure**.
- The output-contract executor test from #305 is not an independent safe transplant: it requires a Workspace read-back API/constructor absent on main. Copying the test alone would introduce an incompatible expectation; copying the divergent executor would leave publication/registration/rollback safety unproven.
- No additional dependency-complete runtime slice was established in this pass; no runtime code changed.
- #307–#310 are CLOSED / MERGED for their bounded slices. #299, #300, #301 and #304 are CLOSED / UNMERGED with scoped supersession/partial dispositions documented below. #306 is CLOSED / MERGED into #305's non-main base, not directly into main.
- No remote branch ref was deleted or force-updated. The available GitHub connector does not expose branch-ref deletion; preserve refs, especially stacked branches.
- Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).
- Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Final live migration re-audit (main f116f2a8257134b4c495a2182062939b0aab24b1)

### Latest branch state
Live GitHub PR metadata and compare results were re-read against this main snapshot. Ahead/behind counts are Git history, not missing-capability counts.

| PR | Live state | Compare to main | Decision |
|---|---|---|---|
| #298 `fix/existing-workspace-task-admission` | OPEN, unmerged; GitHub reports non-mergeable | DIVERGED; 207 ahead / 487 behind; 37 files | KEEP OPEN. Scheduler and existing-workspace regression slices are already on main, but provider planning, execution engine, application-intent integration, semantic routing, and Desktop bridge remain coupled. |
| #302 `fix/adaptive-chatgpt-sse-capture` | OPEN, unmerged; mergeable to its current base `fix/semantic-admission-verification-operations`, not directly to main | DIVERGED from main; 593 ahead / 487 behind; 51 files | KEEP OPEN. #307 WebKit recovery, #308 verifier regressions, #309 planning-repair tests, and shared Workspace Explorer slices are already on main. Adaptive SSE/capture, request/cancellation lifecycle, TaskRunner, verifier integration, and Desktop bridge still require reconciliation. Do not merge the stacked PR wholesale. |
| #305 `fix/provider-capability-alias-routing-2026-10-15` | OPEN, unmerged; GitHub reports non-mergeable | DIVERGED; 369 ahead / 487 behind; 65 files | KEEP OPEN. Alias/registry and output-contract foundations exist on main, but production artifact format enforcement and safe publication/read-back/registration are not complete. |

### Candidate-slice rejection
- Re-inspected #305's new `backend/tests/test_task_output_contract_executor.py`. It expects `TaskOutputContractExecutor(..., filesystem_manager=...)` and asserts secure read-back is mandatory for registered artifact formats. Current main's executor does not accept that parameter and does not perform that read-back. Copying this test alone would create a failing test; copying the branch executor would introduce an incomplete mutation/verification boundary. Therefore this candidate is NOT transferred.
- Rechecked the local-action test slice from #298/#305: the real Workspace write/read-back test is already present on main via PR #310. No duplicate transfer.
- No additional independent production slice was proven dependency-complete in this pass; no runtime code was changed.

### Closure and validation
- No open PR has its entire intended capability scope proven migrated or formally superseded. Keep #298, #302, and #305 open.
- #307, #308, #309, and #310 are CLOSED / MERGED. #299, #300, #301, and #304 are CLOSED / UNMERGED with capability dispositions documented in earlier entries; #306 is CLOSED / MERGED into #305, not main.
- No branch ref was deleted or force-updated. The available GitHub connector operations in this session do not expose a branch-ref deletion action; stacked refs are preserved.
- Tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions, and Desktop E2E were NOT RUN under project restrictions.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Real Workspace write/read-back regression migrated; open branches re-audited

### Transfer
- **PR #310** — [test: verify real workspace artifact writes and readback](https://github.com/MiladShzDev/workflow/pull/310) — CLOSED / MERGED into `main` at `f1e8d17bb79d1281cad08b4adb6b29c71b7b9034`.
- Added one regression test to `backend/tests/test_execution_engine_local_actions.py`. It exercises two local `create_file` actions against an isolated temporary Workspace and reads the files back through `FileSystemManager`. Runtime code already existed on main; no production implementation was copied from a divergent branch.
- The test file was read back and verified after writing. PR merge was confirmed by GitHub. Tests and all prohibited validation remain NOT RUN.

### Open-branch status
Compared against `main` `da75471a35f27e481b094e1bd7e9c377ea301939` immediately before this register-only update. Ahead/behind values are Git-history counts, not missing-feature counts.

| PR | State | Compare | Decision |
|---|---|---|---|
| #298 `fix/existing-workspace-task-admission` | OPEN, unmerged, non-mergeable | DIVERGED; 207 ahead / 486 behind; 37 files | KEEP OPEN. Scheduler/test and planning retry/privacy test coverage are present on main, but execution engine, application intent integration, semantic routing, Desktop bridge and remaining tests are not proven complete as an independent safe slice. |
| #302 `fix/adaptive-chatgpt-sse-capture` | OPEN, unmerged; stacked on #300-derived base | DIVERGED; 593 ahead / 486 behind; 51 files | KEEP OPEN. WebKit recovery (#307), workspace explorer slices, verifier regressions (#308), and bounded planning tests (#309) are on main; adaptive SSE/capture, cancellation/request lifecycle, visibility verification integration, TaskRunner and Desktop bridge still require cross-layer reconciliation. Do not merge the stacked branch wholesale. |
| #305 `fix/provider-capability-alias-routing-2026-10-15` | OPEN, unmerged, non-mergeable | DIVERGED; 369 ahead / 486 behind; 65 files | KEEP OPEN. Alias/registry foundations and related tests are represented on main. Production artifact format binding, secure Workspace read-back, concurrency-safe conditional publication/rollback, and ArtifactManager registration/failure semantics remain unresolved. |

### Closure decision
- No currently open branch is proven to have its entire intended capability transferred or formally superseded. Do not close #298, #302 or #305.
- #307, #308, #309 and #310 are CLOSED / MERGED. Their source branch refs have not been deleted. #299/#300/#301/#304 remain CLOSED / UNMERGED; #306 remains merged into #305, not main.
- No branch refs were deleted or force-updated. The available GitHub operations in this session do not expose a branch-ref deletion action.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Provider-planning correction regression tests migrated

Audit baseline before this transfer: `main` `f06db3694a1e9ab52ff203ad231b1da0af1d0c98`.

- **PR #309** — [test: cover provider planning repair privacy and failure paths](https://github.com/MiladShzDev/workflow/pull/309) — CLOSED / MERGED into `main` at `8f79c285b1ad3b293951e4fb6f1c291fcbf17b7d`.
- Transferred only `backend/tests/test_provider_project_planning.py` (+138 lines; 5 tests). The corresponding bounded retry and privacy-safe logging implementation already existed on main, so no runtime code from the divergent #298 stack was copied.
- Read-back from the migration branch matched the written file before PR creation. GitHub reported the PR mergeable; squash merge succeeded. Tests were NOT RUN.
- #298 remains OPEN: this closes only a test-coverage gap, not its remaining provider planning/execution/application/semantic/Desktop capability scope. #302 and #305 also remain OPEN; no entire open branch is proven fully migrated.
- Final compare after the merge and documentation updates (main `b3c4aad945e29704f732e578fef03f96b0543e7f`): #298 DIVERGED, 207 ahead / 482 behind (37 files); #302 DIVERGED, 593 ahead / 482 behind (51 files); #305 DIVERGED, 369 ahead / 482 behind (65 files). These are Git-history counts, not feature counts. No branch ref was deleted. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Fresh live comparison and closure decision

Audit baseline: `main` `e83a3d240cc3157b32d278bcc7ce915b61b46988`. Live PR states and file-level comparisons were refreshed against this snapshot.

| PR | Live status | Current compare against main | Decision |
|---|---|---|---|
| #298 `fix/existing-workspace-task-admission` | OPEN, unmerged, non-mergeable | DIVERGED; 207 ahead / 475 behind; 37 files | KEEP OPEN. Scheduler implementation and tests are exact matches on main; the remaining planning, execution, application-intent, semantic and Desktop bridge changes are coupled. No new dependency-complete runtime slice was proven safe. |
| #302 `fix/adaptive-chatgpt-sse-capture` | OPEN, unmerged; stacked on a non-main base | DIVERGED; 593 ahead / 475 behind; 51 files | KEEP OPEN. WebKit recovery and visibility-verifier regression coverage already transferred via #307/#308. Remaining SSE capture, deferred-task cancellation/diagnostics, request lifecycle and bridge changes are interdependent; no additional slice was merged. |
| #305 `fix/provider-capability-alias-routing-2026-10-15` | OPEN, unmerged, non-mergeable | DIVERGED; 369 ahead / 475 behind; 65 files | KEEP OPEN. Artifact capability registry and its tests are exact matches on main. Production publication/read-back/ArtifactManager registration still lacks a proven concurrency-safe transaction. No further safe slice was merged. |
| #307 | CLOSED / MERGED | WebKit process-recovery slice | Keep closed. |
| #308 | CLOSED / MERGED | Visibility-verifier regression tests | Keep closed. |

The ahead/behind figures are history divergence, not missing-capability counts. Rechecked exact matches: #298 scheduler implementation/test and #305 artifact registry/test already match main; do not copy them again. A #302 deferred TaskRunner diagnostics/cancellation transplant was rejected for this pass because its behavior depends on broader request lifecycle state; moving only its tests would test behavior absent from main. No entire capability scope of #298, #302 or #305 is proven transferred or superseded, so none is eligible for closure.

No runtime code was changed in this pass. Closed PRs #299/#300/#301/#304/#306 remain closed as previously recorded. No branch ref was deleted or force-updated; this connector does not expose branch-ref deletion. Tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions and Desktop E2E were NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Final disposition after latest safe-slice review (NOT VALIDATED)

Audit baseline: `main` `a86450ff2a5c7d65078ee73bff05b3278c7e3e81`.

- Rechecked PRs #298, #302 and #305 against this exact main snapshot. All three remain OPEN and divergent: #298 207 commits ahead / 472 behind (37 changed files); #302 593 ahead / 472 behind (51 files); #305 369 ahead / 472 behind (65 files). These counts are history divergence, not feature-completion measures.
- #307 and #308 are CLOSED / MERGED. #307 transferred the isolated WebKit process-recovery slice. #308 transferred test-only visibility-verifier replay/input-bound regression coverage. The #308 test file was read back from main.
- No additional safe code slice was merged in this review. In particular, #302's deferred TaskRunner diagnostics/cancellation changes are coupled to runtime lifecycle behavior; transferring only their tests would assert behavior not present on main, while transplanting the branch's broader TaskRunner changes would cross several unresolved lifecycle seams. Keep #302 open.
- #298 remains open because the remaining provider-planning/application-intent/execution/semantic/Desktop bridge changes are coupled and the branch is non-mergeable. #305 remains open because the full artifact publication/read-back/registration transaction is not established; do not claim the registry foundation alone completes artifact production.
- No open PR was closed based on partial migration. No branch refs were deleted or force-updated; the connector has no branch-ref deletion operation. Closed PR status does not imply its source branch ref was deleted.
- Tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions, and Desktop E2E were NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Visibility verifier regression slice merged; remaining branch disposition

Audit baseline after the test-only migration: `main` `8cf8b336a2ea5c088cfe2ce54917831fc423485e`.

- PR #308 [test: strengthen workspace visibility verifier regressions](https://github.com/MiladShzDev/workflow/pull/308) is CLOSED / MERGED at `8cf8b336a2ea5c088cfe2ce54917831fc423485e`. Its single-file, 45-line test-only slice adds regression cases for evidence replay after successful verification and invalid expected-path input bounds. The changed test file was read back from `main`; tests were NOT RUN.
- Source branch `migration/phase25-7-visibility-verifier-regressions-2026-10-16` was not deleted: the available GitHub connector has no branch-ref deletion operation. Do not claim that the branch ref was deleted.
- Fresh comparisons against this baseline: #298 OPEN, DIVERGED (207 ahead / 468 behind; 37 files); #302 OPEN, DIVERGED (593 ahead / 468 behind; 51 files); #305 OPEN, DIVERGED (369 ahead / 468 behind; 65 files). Ahead/behind values are history counts, not missing-capability counts.
- #298 remains open: provider planning/execution/application-intent/semantic and Desktop bridge changes are not proven complete or independently safe to transfer as a group.
- #302 remains open: WebKit recovery is already migrated by #307 and visibility-verifier baseline exists on main; remaining SSE capture, cancellation/lifecycle and bridge wiring are not fully reconciled.
- #305 remains open: capability registry foundation exists on main, but the complete safe artifact publication/verification/registration transaction is not proven complete.
- No whole divergent branch was merged, no PR was closed based on partial migration, and no branch ref was force-updated. #307 and #308 are closed/merged PRs; source branch refs are not confirmed deleted.
- Validation commands (tests, formatter, analyzer/linter, build, CI/GitHub Actions, link checker, Desktop E2E) were NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Refreshed live branch disposition (NOT VALIDATED)

Live audit baseline: `main` `70150d41094eb4902be83e2787c373358cb64785`. The audit re-fetched PR metadata and compared #298, #302 and #305 against this exact main snapshot.

| PR | GitHub state | Compare to main | Decision |
|---|---|---|---|
| #298 | OPEN / not merged / non-mergeable | DIVERGED; 207 ahead / 463 behind; 37 changed files | Keep open. Remaining provider planning, execution/application-intent integration, semantic conversion, diagnostics and Desktop bridge work are interdependent; no independent safe runtime slice was proven in this pass. |
| #302 | OPEN / not merged; base is `fix/semantic-admission-verification-operations` | DIVERGED; 593 ahead / 463 behind; 51 changed files | Keep open. WebKit process recovery is already on main via #307. TaskService terminal outcome work is present on main. Remaining SSE capture generation/transfer, request cancellation/lifecycle, visibility verification and bridge/runtime wiring need a coherent integration slice. |
| #305 | OPEN / not merged / non-mergeable | DIVERGED; 369 ahead / 463 behind; 65 changed files | Keep open. Registry foundation is on main, but production format-bound output contract, safe conditional publication, read-back, and ArtifactManager registration/failure semantics are not complete as one transaction. |
| #307 | CLOSED / MERGED | Four-file WebKit recovery slice merged at `169121aed7c2b5fd74b227bb8715bf9003ff8cde` | Correctly closed after merge. The source branch ref remains; branch-ref deletion is unavailable through the connector. |
| #299/#300/#301/#304 | CLOSED / UNMERGED | Previously audited | Keep closed; capabilities were already represented or superseded on main as recorded in this register. |
| #306 | CLOSED / MERGED into #305, not main | Stacked branch | Keep closed; its merge does not complete #305. |

The ahead/behind counts are Git-history divergence, not missing-feature counts. No whole divergent branch was merged. No additional independently safe runtime patch was established in this pass, so no runtime code was changed. No PR was closed merely because some of its capabilities had been transferred; #298/#302/#305 retain unresolved scope.

Branch refs were not deleted or force-updated. Tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions and Desktop E2E were NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Latest branch migration disposition (NOT VALIDATED)

- Live `main` at audit start: `6eaab0b210dc81e2e71c8c306185f7a566a073b8`.
- PR #307 remains **CLOSED / MERGED** at `169121aed7c2b5fd74b227bb8715bf9003ff8cde`. Its four changed files were read back from `main` and matched the merged source content. Its source branch ref still exists; this connector exposes no branch deletion operation.
- Current GitHub comparison against `main`:

| PR | State | Compare | Disposition |
|---|---|---|---|
| #298 | OPEN, not merged, non-mergeable | DIVERGED; 207 ahead / 460 behind; 37 files | KEEP OPEN. Remaining provider planning, execution/application integration, semantic conversion, diagnostics and Desktop bridge changes are cross-layer; no further independent safe slice was established in this audit. |
| #302 | OPEN, not merged; base is closed PR #300 branch | DIVERGED; 593 ahead / 460 behind; 51 files | KEEP OPEN. WebKit process recovery is transferred via #307. TaskService terminal outcomes are already present on main. Remaining adaptive SSE capture-generation/transfer, request cancellation/lifecycle, visibility verification and bridge wiring require broader integration review. |
| #305 | OPEN, not merged, non-mergeable | DIVERGED; 369 ahead / 460 behind; 65 files | KEEP OPEN. Artifact registry foundation is present; production contract-bound, concurrency-safe publish/read-back/registration transaction remains incomplete. |
| #299/#300/#301/#304 | CLOSED / UNMERGED | Previously reviewed | Keep closed; recorded capabilities are present or superseded as detailed above. |
| #306 | CLOSED / MERGED into #305, not main | Stacked on #305 | Keep closed; this does not complete #305. |
| #307 | CLOSED / MERGED into main | Four-file isolated WebKit recovery slice | Correctly closed after merge; branch ref not deleted. |

- Ahead/behind counts describe divergent commit history, **not** missing feature counts. Do not merge #298/#302/#305 wholesale or close them while their full intended capability scope is incomplete.
- The current pass did not identify another independently safe runtime slice after rechecking candidate diffs and call sites; no additional runtime code was changed. In particular, do not re-transplant TaskService terminal statuses already present on main.
- Branch refs were not deleted or force-updated. No branch deletion action is available through this connector; do not move refs as a substitute.
- Tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions and Desktop E2E were **NOT RUN**. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #305 safe foundational artifact-registry slice transferred

Audit baseline before this transfer: `main` `85395cc7c6264976803a814ebe2abe325697f319`. Current comparison counts against that baseline: #298 207 ahead / 438 behind (37 files), #302 593 / 438 (51 files), #305 369 / 438 (65 files). These counts measure divergent history, not missing capabilities.

- Transferred the isolated, side-effect-free artifact format registry from #305 to `main`: `backend/agent/domain/artifact_capability.py`, commit `9e7433274448e15508ff476a87d5bb34951a91e4`, source blob `53c8805b8f09fb44d1206e4063b6b8de933dce95`.
- Transferred its focused regression cases: `backend/tests/test_artifact_capability_registry.py`, commit `85395cc7c6264976803a814ebe2abe325697f319`, source blob `f9871961095d3284fb7f2e66d7e467a23f23d3f4`. Both files were read back from `main` and matched the reviewed source blobs exactly.
- This is a **foundation-only partial transfer**: registry resolution, format/extension matching, size/path bounds, text/JSON/CSV validation, dependency availability checks, and bounded ZIP-container validation are now present. It is not yet wired into the production output executor or canonical ArtifactManager registration.
- Keep #305 OPEN: production integration still needs format-bound Task contracts, validation before mutation, secure Workspace read-back, concurrency-safe expected-prior-state checks, and ArtifactManager metadata registration as one coherent acceptance boundary. Do not transplant the branch's current post-write failure path: it can leave a mutated Workspace file after read-back mismatch, and blind rollback could overwrite concurrent user changes.
- #298 and #302 remain OPEN because their remaining execution/admission and request lifecycle/capture changes are cross-cutting. #299/#300/#301/#304 remain CLOSED / UNMERGED; #306 remains CLOSED / MERGED into a non-main base. No source branch refs were deleted; stacked-history dependencies remain.
- No tests, formatter, analyzer, build, CI/GitHub Actions, link checker or Desktop E2E were run. Regression tests are added but **NOT RUN**. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Live state recheck and final branch disposition

Audit-start `main` SHA: `f67c96331e2d5d04bf4091726f468d66e35b27e2`. Live GitHub PR metadata was re-read for #298, #299, #300, #301, #302, #304, #305 and #306; open-branch comparisons were refreshed against that exact main snapshot. Ahead/behind counts describe divergent commit history, not missing capability counts.

| PR | Live state at recheck | Head SHA | Disposition |
|---|---|---|---|
| #298 `fix/existing-workspace-task-admission` | OPEN, unmerged, non-mergeable; 207 ahead / 433 behind; 37 files | `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | KEEP OPEN. Existing-workspace admission and several execution-path slices are already on main; remaining planning, scheduler/checkpoint, semantic execution and Desktop changes are not proven as one safe, dependency-complete transfer. |
| #299 `fix/workspace-ui-auto-refresh` | CLOSED, unmerged | `1d378bb4c699c5d94c5be7c15fd3705731ff8816` | PR already closed. Reviewed refresh capability and regression test are on main. Retain branch ref as stacked history depends on it. |
| #300 `fix/semantic-admission-verification-operations` | CLOSED, unmerged | `18da74cae6436f1a354657f6683b8abc7e91a390` | PR already closed. Reviewed semantic admission/verification and bounded diagnostics are on main. Retain branch ref because #302 is based on it. |
| #301 `fix/phase25-7-semantic-sse-capture-limit` | CLOSED, unmerged | `d143a5f8dcb175b663663cf112fdc4e38510d9da` | PR already closed. Diagnostic capability is represented; its 256 KiB cap is superseded by main's finite 1 MiB cap. Retain branch ref because stacked history depends on it. |
| #302 `fix/adaptive-chatgpt-sse-capture` | OPEN, unmerged; 593 ahead / 433 behind; 51 files | `b37533d2c4a7930f6d138ddc7c150f63105609d7` | KEEP OPEN. Adaptive capture, cancellation/request lifecycle, fallback freshness and WebKit recovery remain coupled. Preserve the 1 MiB cap and current cancellation contract until lifecycle reconciliation. |
| #304 `phase28-product-capability-correctness-acceptance` | CLOSED, unmerged | `a8d20e0de93765b55f1e00a144659ac84ed1549d` | PR already closed. Reviewed Phase 28 contract/docs are present. Phase 28 stays RESERVED / NOT ACTIVE. Retain source ref. |
| #305 `fix/provider-capability-alias-routing-2026-10-15` | OPEN, unmerged, non-mergeable; 369 ahead / 433 behind; 65 files | `0a24773588e9f27931ad4626ae06b675a9392592` | KEEP OPEN. Alias routing and safer Markdown/text extraction are on main. Format registry + format-bound output contract + production read-back + artifact registration still lack one concurrency-safe transaction. The source executor can report read-back failure after mutation without restoring prior state; naive rollback could overwrite concurrent user changes. |
| #306 `fix/execution-response-contract-2026-10-15` | CLOSED, merged into #305's non-main base | `f14989b4676315c800b068bb76baca897807225c` | Reviewed response-shape gate, regression cases and Desktop contract are represented on main. Capability transfer is complete for this scope; PR already closed. Preserve source ref unless a separate dependency audit proves deletion safe. |

**Branch closure rule:** no PR close action remains for #299/#300/#301/#304/#306 because they are already closed. Do not delete those Git refs: stacked-history dependencies remain. Keep #298/#302/#305 open until their remaining capability scopes are transferred and reviewed. No open PR was merged or closed in this recheck.

**Implementation result:** no new runtime code was ported in this pass. The only plausible remaining #305 artifact slice is not safe to transplant as isolated registry/executor code without the cross-boundary concurrency/rollback and artifact-registration contract. No tests, formatter, analyzer, build, CI/GitHub Actions, link checker or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Reconciled final disposition against current main

Audit baseline: `main` `3879b712525d5a9135d4addf4b6919b0df48c2b5`. Live PR metadata and compare results were refreshed again. Ahead/behind counts are divergent Git history, not missing-capability counts.

| PR | Live state | Capability-level disposition | Final branch/PR action |
|---|---|---|---|
| #298 `fix/existing-workspace-task-admission` @ `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | OPEN, unmerged; 207 ahead / 430 behind; 37 compared files | Existing-workspace admission is on `main`; the remaining diff spans planning, scheduler/checkpoint, execution/intent, Desktop bridge and regression contracts. No dependency-complete slice was verified safe to port in this pass. | KEEP PR OPEN. No whole-branch merge, no branch deletion. |
| #299 `fix/workspace-ui-auto-refresh` @ `1d378bb4c699c5d94c5be7c15fd3705731ff8816` | CLOSED, unmerged | Reviewed workspace-refresh capability and regression test are present on `main`. | PR already closed; keep closed. Preserve branch ref because stacked migration history depends on it. |
| #300 `fix/semantic-admission-verification-operations` @ `18da74cae6436f1a354657f6683b8abc7e91a390` | CLOSED, unmerged | Reviewed semantic verification admission, dependency normalization and bounded failure diagnostics are present on `main`. | PR already closed; keep closed. Preserve branch ref because #302 is based on this branch. |
| #301 `fix/phase25-7-semantic-sse-capture-limit` @ `d143a5f8dcb175b663663cf112fdc4e38510d9da` | CLOSED, unmerged | Interaction-aware capture diagnostics are present. Its 256 KiB limit is superseded by the current finite 1 MiB cap and must not be ported. | PR already closed; keep closed. Preserve branch ref because #302 history depends on it. |
| #302 `fix/adaptive-chatgpt-sse-capture` @ `b37533d2c4a7930f6d138ddc7c150f63105609d7` | OPEN, unmerged; 593 ahead / 430 behind; 51 compared files | Visibility verification and selected diagnostics are on `main`; adaptive capture, terminal recognition, cancellation/request lifecycle, fallback freshness and WebKit recovery remain coupled. | KEEP PR OPEN. Resolve lifecycle/cancellation contract before a bounded transfer; do not weaken the 1 MiB cap or current cancellation semantics. |
| #304 `phase28-product-capability-correctness-acceptance` @ `a8d20e0de93765b55f1e00a144659ac84ed1549d` | CLOSED, unmerged | Reviewed Phase 28 contract and roadmap documentation are on `main`; Phase 28 remains RESERVED / NOT ACTIVE. | PR already closed; keep closed. Preserve source ref; do not imply phase activation. |
| #305 `fix/provider-capability-alias-routing-2026-10-15` @ `0a24773588e9f27931ad4626ae06b675a9392592` | OPEN, unmerged; 369 ahead / 430 behind; 65 compared files | Capability alias routing, extension-aware extraction, `TaskOutputContract` and canonical `TaskOutputContractExecutor` already exist in part on `main`. The missing cohesive slice is format registry + format-bound contract + production validation/read-back + artifact registration. The branch can report a post-mutation read-back failure without restoring the prior workspace state; this is not safe to transplant unchanged. `FileSystemManager.write_text()` atomically publishes a complete new file, but the production path still lacks a transaction spanning format validation, expected prior-state checking, read-back verification, and ArtifactManager registration. The next eligible batch must introduce an explicit concurrency-safe rollback/commit contract (without overwriting an intervening user change), wire it through the canonical Action boundary, and include focused regression coverage before any branch closure. The defensive ActionExecutor logging change is already present on `main`, so do not duplicate it. | KEEP PR OPEN. Define and implement rollback-safe artifact mutation/registration across one complete production boundary before porting. |
| #306 `fix/execution-response-contract-2026-10-15` @ `f14989b4676315c800b068bb76baca897807225c` | CLOSED, merged into #305's non-main base | Bounded canonical Desktop execution-response gate, regression cases and bridge contract are present on `main`. This is a capability-level transfer, not a claim that all historical commits are ancestors of `main`. | PR already closed; keep closed. Preserve source ref unless a later explicit ref-deletion audit proves no stacked-history dependency. |

**Final decision:** #299, #300, #301, #304 and #306 have no PR-closing action left; their PRs are already closed. Their reviewed capability scopes are present or explicitly superseded as documented above. #298, #302 and #305 are not fully migrated and remain open. No branch refs are deleted: several closed branches are stacked bases, and PR closure is distinct from deleting a Git ref. No runtime code was changed in this audit because no additional dependency-complete, rollback-safe production slice was established. No tests, formatters, analyzers, builds, CI/GitHub Actions, link checker or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Capability-level transfer audit for closed and open migration PRs

Fresh GitHub PR metadata and source-file read-back were used. Compare counts below reflect divergent commit histories, not missing-capability totals.

### Closed PR capability disposition

| PR | Capability checked against `main` | Final disposition |
|---|---|---|
| #299 `fix/workspace-ui-auto-refresh` @ `1d378bb4c699c5d94c5be7c15fd3705731ff8816` | `desktop/lib/main.dart` contains task-terminal `refreshWorkspaceEntries()` and refresh-token increment; `desktop/lib/screens/workspace_explorer.dart` reacts to `refreshToken`; `desktop/test/screens/workspace_explorer_refresh_test.dart` exists on `main`; the validation log records the scope. | **CAPABILITY TRANSFERRED / PR ALREADY CLOSED.** Preserve source ref because it is part of the stacked migration history. No branch deletion. |
| #300 `fix/semantic-admission-verification-operations` @ `18da74cae6436f1a354657f6683b8abc7e91a390` | `backend/agent/semantic/nlu.py` recognizes `read_file`, `verify_file_content`, `verify_workspace_ui_visibility`, and `report_operation_results`; canonical dependency normalization and bounded provider-failure diagnostics are present. The regression test `backend/tests/test_semantic_admission_verification_operations.py`, WebView native error diagnostics, and bridge documentation are present on `main`. | **REVIEWED CAPABILITY SCOPE TRANSFERRED / PR ALREADY CLOSED.** This is not a claim that all historical commits were merged. Keep source ref as #302 uses it as its base. |
| #301 `fix/phase25-7-semantic-sse-capture-limit` @ `d143a5f8dcb175b663663cf112fdc4e38510d9da` | Its interaction-aware diagnostics and `at_capture_limit` evidence are present on `main`. The PR's proposed 256 KiB capture limit is not present; current `main` uses a 1 MiB finite limit with matching assertions. | **DIAGNOSTIC CAPABILITY TRANSFERRED; 256 KiB LIMIT SUPERSEDED, NOT PORTED. PR ALREADY CLOSED.** Do not reapply its stale cap. Preserve source ref as #302 is stacked on this history. |
| #304 `phase28-product-capability-correctness-acceptance` @ `a8d20e0de93765b55f1e00a144659ac84ed1549d` | Phase 28 contract, definition, roadmap registration, project context, changelog and validation entry are present on `main`; Phase 28 remains explicitly RESERVED / NOT ACTIVE. | **DOCUMENTATION SCOPE TRANSFERRED / PR ALREADY CLOSED.** No Phase 28 activation implied. Preserve source ref. |
| #306 `fix/execution-response-contract-2026-10-15` @ `f14989b4676315c800b068bb76baca897807225c` | Bounded canonical execution-response acceptance gate, regression cases and Desktop contract are present on `main`. | **CAPABILITY TRANSFERRED / PR ALREADY CLOSED AND MERGED INTO NON-MAIN BASE.** Preserve source ref; no claim of whole branch-history merge. |

### Open PR disposition — live heads rechecked

| PR | Live head | Compare against `main` | Final action |
|---|---|---:|---|
| #298 | `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | 207 ahead / 424 behind; 37 compared files | **KEEP OPEN.** Existing-workspace admission is on `main`, but remaining planning, scheduler/checkpoint, execution/intent and Desktop changes remain coupled. |
| #302 | `b37533d2c4a7930f6d138ddc7c150f63105609d7` | 593 ahead / 424 behind; 51 compared files | **KEEP OPEN.** Visibility verification and selected diagnostics exist on `main`; adaptive SSE capture, terminal detection, cancellation/lifecycle, semantic fallback freshness and WebKit recovery remain coupled. Preserve the current finite 1 MiB capture limit and cancellation contract. |
| #305 | `0a24773588e9f27931ad4626ae06b675a9392592` | 369 ahead / 424 behind; 65 compared files | **KEEP OPEN.** Alias routing and extension-aware extraction are on `main`; the artifact registry/format binding/read-back integration is not complete as a production slice. The branch executor can report read-back mismatch after mutation without restoring the prior file. Design rollback-safe transaction semantics before porting. |

**Final decision:** PRs #299, #300, #301, #304 and #306 are already closed; their reviewed capability scopes are transferred or explicitly superseded as stated above. No additional PR state change is required for them. Keep #298, #302 and #305 open because their remaining capabilities are not fully reconciled. Do not delete source refs, including stacked bases. No tests, formatter, analyzer, build, CI/GitHub Actions, link checker or Desktop E2E were run in this audit; code capability presence is not test-pass evidence. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Fresh live-head audit and final migration dispositions

Live PR metadata was re-read and open heads were compared with current `main`. Compare counts describe divergent Git history, not a count of missing capabilities.

| PR | Head / current state | Capability disposition | Final action |
|---|---|---|---|
| #298 | `fix/existing-workspace-task-admission` @ `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`; OPEN, unmerged; 207 ahead / 421 behind; 37 compared files | Existing-workspace admission exists on `main`, but the remaining PR diff still spans planning correction, scheduler/checkpoint semantics, execution/intent flow, Desktop bridge and regression contracts. No dependency-complete missing slice was verified safe for transfer. | KEEP OPEN. Do not merge or close; continue with a narrowly isolated admission/execution contract slice. |
| #302 | `fix/adaptive-chatgpt-sse-capture` @ `b37533d2c4a7930f6d138ddc7c150f63105609d7`; OPEN, unmerged; 593 ahead / 421 behind; 51 compared files | Workspace visibility verification exists on `main`; adaptive capture, terminal recognition, cancellation/lifecycle, semantic fallback freshness and WebKit recovery remain coupled. Main's finite capture bound and current cancellation contract must not be weakened by a partial port. | KEEP OPEN. Reconcile the request lifecycle and cancellation contract before any transport port. |
| #305 | `fix/provider-capability-alias-routing-2026-10-15` @ `0a24773588e9f27931ad4626ae06b675a9392592`; OPEN, unmerged; 369 ahead / 421 behind; 65 compared files | Capability alias matching and extension-aware Markdown/plain-text extraction are represented on `main`. Main also has `TaskOutputContract` and the canonical `TaskOutputContractExecutor`, but does not have the branch's artifact registry/format binding/read-back integration as a complete production slice. The branch executor can report read-back mismatch after mutation without restoring the prior file. | KEEP OPEN. Do not port the registry or executor unchanged; first define atomic/rollback-safe artifact mutation and integrate registry, output contract, Workspace read-back and production composition together. |
| #306 | `fix/execution-response-contract-2026-10-15`; CLOSED / merged into #305's non-main base | Its bounded Desktop execution-response acceptance gate, regression cases and bridge contract are independently present on `main` and were read back. This closes the reviewed capability scope, not every historical commit from its source branch. | COMPLETE for the reviewed capability; PR already closed. Preserve the source branch ref. |
| #299, #300, #301, #304 | CLOSED / unmerged | Closed for their recorded superseded, duplicate, or reserved scopes. Closure is not a claim that every historical commit was ported. Phase 28 remains RESERVED / NOT ACTIVE. | Keep closed; preserve source refs, especially stacked bases. |

**Decision:** no currently open PR is fully reconciled with `main`. Do not close #298, #302 or #305 yet: outstanding capabilities remain. #306 is the only reviewed bounded capability in this set marked complete on `main`; its PR was already closed. No source branch refs were deleted. Static metadata/source inspection and documentation read-back only; no tests, formatters, analyzers, builds, CI/GitHub Actions, link checker or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Continued live-head audit and safe-transfer decision

- Re-read live PR metadata and compared open heads against `main` snapshot `1c35c7e2758d5052a2da8f3aca6a8d3daa3d1ae9`. Counts are divergent commit history, not a count of missing capabilities:
  - #298 `fix/existing-workspace-task-admission` `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`: OPEN; 207 ahead / 418 behind; 37 changed files. Existing-workspace admission is already present on `main`; the remaining diff still crosses planning, scheduling, execution, semantic intent, Desktop and contracts. KEEP OPEN.
  - #302 `fix/adaptive-chatgpt-sse-capture` `b37533d2c4a7930f6d138ddc7c150f63105609d7`: OPEN; 593 ahead / 418 behind; 51 changed files. Visibility verification is already present on `main`; cancellation, lifecycle, terminal detection, capture bounds, fallback deadlines and UI recovery remain coupled. KEEP OPEN.
  - #305 `fix/provider-capability-alias-routing-2026-10-15` `0a24773588e9f27931ad4626ae06b675a9392592`: OPEN; 369 ahead / 418 behind; 65 changed files. Alias routing and extension-aware extraction are already represented on `main`. The branch adds format-bound artifact validation/read-back integration, but its executor can report read-back failure after mutation without restoring the previous Workspace file. Do not port unchanged; keep open until transaction atomicity/rollback and composition wiring are addressed together.
- Re-inspected #305's executor and contract against `main`: `main` currently routes output through canonical `ActionExecutor`; branch-only artifact registry/format contract is not yet a safe standalone runtime transplant. No isolated, dependency-complete runtime change was identified in this pass.
- Final PR dispositions remain: #299/#300/#301/#304 CLOSED / UNMERGED for their reviewed superseded or reserved scopes; #306 CLOSED / MERGED into #305's non-main base, with its bounded execution-response gate, regression cases and Desktop contract independently present on `main`. This is a capability-level transfer claim, not a claim that every historical branch commit is on `main`.
- No PR state changed in this pass because none of the three open branches is fully migrated. No source branch refs deleted. No whole-branch merge, runtime-code port, force operation or destructive ref operation performed.
- Static PR metadata, compare, source inspection and document read-back only. No tests, formatters, analyzers, builds, CI/GitHub Actions, link checker or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Final disposition matrix from live PR heads

Audit baseline: `main` commit `281cbe30f020712b231bf69673880bae8963dd99`. GitHub compare counts below describe divergent history, not missing-feature counts. The live PR metadata and current branch heads were re-read for this disposition.

| PR | Head branch | Current PR state | Migration disposition | Required action |
|---|---|---|---|---|
| #298 | `fix/existing-workspace-task-admission` | OPEN / unmerged | PARTIAL / NOT MIGRATED. Existing-workspace admission is on `main`, but remaining changes span planning, scheduling, execution, semantic intent, Desktop bridge and contracts. Compare: 207 ahead / 415 behind; 37 files. | KEEP OPEN. No whole-branch merge; next work must isolate and reconcile one complete execution/admission contract slice. |
| #299 | `fix/workspace-ui-auto-refresh` | CLOSED / unmerged | CLOSED AS SUPERSEDED for the reviewed scope; not evidence that every branch commit was ported. | Keep PR closed. Preserve source ref; no branch deletion. |
| #300 | `fix/semantic-admission-verification-operations` | CLOSED / unmerged | CLOSED AS SUPERSEDED for the reviewed scope; not evidence that every branch commit was ported. | Keep PR closed. Preserve source ref; no branch deletion. |
| #301 | `fix/phase25-7-semantic-sse-capture-limit` | CLOSED / unmerged | CLOSED AS SUPERSEDED for the reviewed scope; do not import a standalone capture-limit change that conflicts with current transport/lifecycle contracts. | Keep PR closed. Preserve source ref; no branch deletion. |
| #302 | `fix/adaptive-chatgpt-sse-capture` | OPEN / unmerged | PARTIAL / NOT MIGRATED. Visibility verification is on `main`; remaining cancellation, lifecycle, terminal-state, SSE bounds, fallback deadlines and UI recovery are coupled. Compare: 593 ahead / 415 behind; 51 files. | KEEP OPEN. Reconcile request lifecycle and cancellation contracts before considering a bounded transport port. |
| #304 | `phase28-product-capability-correctness-acceptance` | CLOSED / unmerged | CLOSED / RESERVED-SCOPE DOCUMENTATION; not a code-transfer completion claim. Phase 28 remains RESERVED / NOT ACTIVE. | Keep PR closed. Preserve source ref; no branch deletion. |
| #305 | `fix/provider-capability-alias-routing-2026-10-15` | OPEN / unmerged | PARTIAL / NOT MIGRATED. Capability aliases and extension-aware extraction are on `main`; artifact registry/producer integration remains absent as a complete safe slice. Compare: 369 ahead / 415 behind; 65 files. Its current executor can report read-back mismatch without restoring the previous Workspace file. | KEEP OPEN. Define and implement atomic/rollback-safe artifact transaction across contract, registry, filesystem boundary and production composition before porting. |
| #306 | `fix/execution-response-contract-2026-10-15` | CLOSED / merged into #305 branch (not directly merged to `main`) | CAPABILITY MIGRATED TO `main`. Its bounded execution-response acceptance gate, focused regression cases and Desktop contract were independently ported and read back on `main` (commits `c1e3aabaa7ddde1a0781dd02517a1113b4f48950`, `f6dee11fc79fe7c007bc3e7eaa324884a5cf7f2d`, `43b5ea9b68fd2b61ec959f7e4c419b097ce76800`). This confirms the reviewed capability, not a blanket claim that every commit from its source history is on `main`. | PR already closed. Keep source ref; no branch deletion. |

### Final branch/PR decision

- No currently open PR has all of its reviewed capabilities reconciled onto `main`; therefore #298, #302 and #305 must remain open. Closing them would conceal outstanding migration work.
- #299, #300, #301 and #304 stay closed for their reviewed superseded/reserved scopes. #306 stays closed because its bounded capability is already represented on `main`; its PR had already been merged into the non-main #305 base.
- Do not delete source branch refs: PR closure/merge status is separate from branch deletion, and the repository rules prohibit casual source-ref deletion.
- No whole-branch merges, force operations, or code changes were made in this audit. Validation is static metadata/source/document read-back only; no tests, formatters, analyzers, builds, CI or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Continued safe-port audit against live branch heads

- Compared the current open PR heads against the exact `main` snapshot `4d6ef4373410c32b01d43f43d3ce747a5a693f0b`. PR heads remain unchanged; ahead/behind counts describe divergent commit history, not a direct measure of missing functionality:
  - #298 `fix/existing-workspace-task-admission` at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`: 207 ahead / 412 behind; 37 changed files. KEEP OPEN. Existing-workspace admission already exists on `main`; the remaining branch changes are coupled across planning, scheduling, execution, semantic intent, Desktop bridge and regression contracts. No dependency-complete isolated slice was approved for port in this pass.
  - #302 `fix/adaptive-chatgpt-sse-capture` at `b37533d2c4a7930f6d138ddc7c150f63105609d7`: 593 ahead / 412 behind; 51 changed files. KEEP OPEN. Workspace visibility verification already exists on `main`. The remaining differences combine cancellation-before-activation, lifecycle/terminal transitions, adaptive SSE bounds, semantic fallback deadlines and UI/runtime recovery. Main's finite 1 MiB capture cap and current cancellation contract are retained; do not transplant a larger capture limit or partial cancellation changes.
  - #305 `fix/provider-capability-alias-routing-2026-10-15` at `0a24773588e9f27931ad4626ae06b675a9392592`: 369 ahead / 412 behind; 65 changed files. KEEP OPEN. Capability aliases and Markdown/plain-text extraction are already present on `main`. The branch's artifact capability registry and executor integration are not yet on main, but are a coupled production slice across output-contract format binding, registry validation, secure Workspace read-back/hash verification, composition wiring and failure/rollback behavior. The candidate executor returns failure after a read-back mismatch but does not restore the prior file; porting it as-is would risk a partial write, so it is NOT SAFE TO PORT unchanged.
- Closed dispositions reconfirmed from live PR metadata: #299, #300, #301 and #304 are CLOSED / UNMERGED for their reviewed duplicate or superseded scopes. #306 is CLOSED / MERGED into #305's non-main base; its bounded execution-response gate is independently present on `main`. These PRs remain closed. No source branch refs were deleted.
- No new runtime code was transplanted and no open PR was closed in this pass: no open branch has all of its capabilities fully reconciled, and the remaining code candidates need complete dependency and rollback handling. Whole-branch merges remain unsafe. Continue with a corrected artifact transaction contract before porting #305's producer path.
- Static GitHub metadata, source diff and read-back only. No tests, formatters, analyzers, builds, link checker, CI/GitHub Actions or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Continued live-head reconciliation and safe-port review

- Compared the live heads of #298, #302 and #305 against the audit-start `main` snapshot `41c5b339ee62f88013734512b1ae63100680d015`. PR heads are unchanged; counts below are GitHub compare counts from the common ancestor and must not be interpreted as a list of wholly missing capabilities:
  - #298 `fix/existing-workspace-task-admission` `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`: 207 ahead / 409 behind; 37 changed files. KEEP OPEN. Static read-back confirms `ApplicationIntentIntegration._is_existing_workspace_task` and its bounded existing-workspace artifact admission logic are already present on `main`. Remaining branch diffs still span provider planning, scheduling, execution, Desktop transport and regression contracts; no independent missing slice was safe to transplant in this pass.
  - #302 `fix/adaptive-chatgpt-sse-capture` `b37533d2c4a7930f6d138ddc7c150f63105609d7`: 593 ahead / 409 behind; 51 changed files. KEEP OPEN. `WorkspaceVisibilityVerifier` already exists on `main`, with explicit invalid/duplicate-path rejection. Branch differences include cancellation-before-activation state, controller lifecycle, adaptive 4 MiB/1–8 MiB SSE capture and terminal handling, semantic fallback deadlines, and UI evidence; these are interdependent. Main retains the finite 1 MiB cap. Do not port a larger cap or cancellation sub-slice without reconciling lifecycle contracts and tests.
  - #305 `fix/provider-capability-alias-routing-2026-10-15` `0a24773588e9f27931ad4626ae06b675a9392592`: 369 ahead / 409 behind; 65 changed files. KEEP OPEN. Capability alias matching and extension-aware Markdown/plain-text extraction already exist on `main`; branch differences in those files are comment/formatting or behavior that would weaken preservation of fenced Markdown examples. `backend/agent/domain/artifact_capability.py` remains absent on `main`, but it is coupled to output contracts, task-output executor, producer eligibility, secure read-back/hash verification and rollback; porting the registry file alone would create a disconnected capability.
- Closed dispositions reconfirmed: #299/#300/#301/#304 are CLOSED / UNMERGED for their reviewed duplicate or superseded scopes. #306 is CLOSED / MERGED into #305's non-main base; its bounded execution-response acceptance gate is independently present on `main`. No source branch refs were deleted.
- No new code was transplanted in this pass because the inspected deltas were either already represented by stronger main behavior or not dependency-complete. Do not close #298/#302/#305 until their remaining capabilities are transferred in coherent slices or superseded by an explicit architecture decision. No whole-branch merge.
- Static GitHub metadata, diff inspection and read-back only. No tests, formatters, analyzers, builds, link checker, CI/GitHub Actions or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Final live-head reconciliation (comparison baseline: main at 292c2b30e716f1b3346df7541a2df59843fe8f86)

- Refetched GitHub PR metadata and compared all three still-open migration heads against the `main` tip captured at audit start. PR heads are unchanged:
  - #298 `fix/existing-workspace-task-admission` at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`: 207 ahead / 402 behind; 37 changed files. KEEP OPEN. Existing-workspace admission still spans planning, scheduler/checkpoint, execution engine, intent integration, Desktop bridge and regression coverage.
  - #302 `fix/adaptive-chatgpt-sse-capture` at `b37533d2c4a7930f6d138ddc7c150f63105609d7`: 593 ahead / 402 behind; 51 changed files. KEEP OPEN. SSE capture changes are interleaved with terminal/cancellation lifecycle, semantic admission, Workspace visibility verification and WebKit recovery. Inactive-cancellation reason also conflicts with the current Desktop contract; do not transplant only one side of that contract.
  - #305 `fix/provider-capability-alias-routing-2026-10-15` at `0a24773588e9f27931ad4626ae06b675a9392592`: 369 ahead / 402 behind; 65 changed files. KEEP OPEN. Provider aliases/routing are already represented on `main`; remaining artifact-capability work needs a coherent producer/output-contract/verification/read-back/rollback integration. The registry alone is not a complete production capability.
- Reconfirmed dispositions: #299, #300, #301 and #304 are CLOSED / UNMERGED for duplicate or superseded reviewed scopes. #306 is CLOSED / MERGED into #305's non-main base; its bounded execution-response acceptance gate has been independently ported to `main` and read-back verified. These PR dispositions are final for their reviewed scopes; retain source refs because closed/stacked branches are not proof that deleting refs is safe.
- No additional source branch is fully reconciled in this pass, so no open PR was closed and no branch ref was deleted. Closing #298/#302/#305 now would discard unresolved capabilities; whole-branch merging is unsafe due to divergent histories and cross-cutting changes. Continue with isolated, dependency-complete ports only.
- Static metadata/diff comparison and source read-back only. No tests, formatters, analyzers, builds, link checker, CI/GitHub Actions or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Final disposition refresh after live PR/head comparison

- Refetched the live state of #298, #299, #300, #301, #302, #304, #305 and #306, searched the repository's open PRs, and compared the three still-open migration heads with current `main`.
- Exact open/unmerged heads:
  - #298 `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` — 207 ahead / 398 behind; 37 changed files. Keep OPEN: existing-workspace task admission remains coupled to planning, scheduler/checkpoint, execution and canonical-content protections.
  - #302 `b37533d2c4a7930f6d138ddc7c150f63105609d7` — 593 ahead / 398 behind; 51 changed files. Keep OPEN: SSE/semantic admission, terminal/cancellation behavior, and WebKit process recovery cross Desktop/backend lifecycle boundaries. The inactive-cancellation reason also conflicts with the current Desktop contract.
  - #305 `0a24773588e9f27931ad4626ae06b675a9392592` — 369 ahead / 398 behind; 65 changed files. Keep OPEN: the artifact capability registry and format binding require a cohesive producer/execution/Workspace read-back/verification/rollback integration; provider alias matching itself is already on `main`.
- Closed/unmerged and considered reconciled for their reviewed heads: #299, #300, #301, #304. They stay closed; source refs are retained. #306 is CLOSED / MERGED into #305's non-main base; its execution-response acceptance gate has been separately ported to `main` and read-back verified. Thus #306 is complete for its bounded PR scope, but its source ref is retained rather than deleted.
- No additional branch was safe to merge or close in this pass. Do not close #298/#302/#305 until their missing capabilities are either transferred and read-back verified or explicitly superseded by an approved architecture decision. Do not delete source refs merely because a PR is closed; stacked branches may depend on them.
- Static metadata and source comparison only. No tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #305 bounded provider-alias slice rechecked

- Compared the exact #305 head `0a24773588e9f27931ad4626ae06b675a9392592` against current `main` for `backend/agent/providers/capabilities.py`, `backend/agent/providers/routing.py`, and `backend/tests/test_provider_routing.py`.
- The provider capability alias implementation is already present on `main`: `CAPABILITY_ALIASES`, `canonical_capability()`, and `matching_capability_confidence()` exist in both main and the branch. The branch's changed comment wording is not a missing capability; do not port it as a duplicate. The routing and routing test files are identical at the inspected blob SHAs.
- The genuinely missing #305 slice is not a safe alias-only transfer: `backend/agent/domain/artifact_capability.py` exists only on the branch, and its consumers are coupled to `TaskOutputContract.format_id`, generic and production execution paths, artifact verification/read-back, rollback, and tests. The branch also changes many unrelated runtime, Desktop and documentation files. Do not port this registry or contract field in isolation.
- Current decision: no further code port and no branch-wide merge/closure. #305 remains OPEN / UNMERGED until the artifact-production integration is reconciled as a cohesive batch. #298 and #302 likewise remain OPEN / UNMERGED for their previously recorded coupled execution/lifecycle changes. Closed PRs #299, #300, #301 and #304 remain closed unmerged; #306 remains merged into its non-main base, with its isolated execution-response gate now on main.
- Static source comparison and read-back only. No tests, formatter, analyzer, build, CI/GitHub Actions, link checker or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Post-transfer branch-state reconciliation

- Refreshed all eight tracked PR metadata records after the #306 slice transfer. Exact open heads remain unchanged: #298 `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`, #302 `b37533d2c4a7930f6d138ddc7c150f63105609d7`, #305 `0a24773588e9f27931ad4626ae06b675a9392592`. All three remain OPEN / UNMERGED.
- Latest compare against `main` commit `cb0f31f99c5fe19873410c6c337498224d9d56b2` reports:
  - #298: 207 ahead / 396 behind, 37 changed files.
  - #302: 593 ahead / 396 behind, 51 changed files.
  - #305: 369 ahead / 396 behind, 65 changed files.
- Closed unmerged PRs #299, #300, #301 and #304 remain closed. PR #306 remains CLOSED / MERGED into the non-main base branch `fix/provider-capability-alias-routing-2026-10-15`; its isolated execution-response gate is now independently represented on `main` via the commits recorded above. This does not reconcile or accept the remaining #305 artifact-production slice.
- Decision: no additional branch-wide merge or closure. #298 and #302 still have coupled execution/lifecycle/transport changes; #305 still has the unresolved artifact-production integration. Preserve all source refs and histories.
- Static metadata/diff inspection only. No tests, formatter, analyzer, build, CI/GitHub Actions, link checker or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Safe transfer of PR #306 execution-response gate

- Live metadata confirms PR #306 (`fix/execution-response-contract-2026-10-15`, head `f14989b4676315c800b068bb76baca897807225c`) is marked merged, but its base was `fix/provider-capability-alias-routing-2026-10-15` (the non-main base associated with PR #305), not `main`. Therefore its GitHub “merged” state alone did not mean the capability had reached `main`.
- Reviewed the bounded #306 patch against current `main` and `docs/protocols/ACTION_PROTOCOL.md`. Ported only the execution response transport-shape gate, not the surrounding #305 branch snapshot:
  - `desktop/lib/services/webview_bridge_service.dart`: require a completed response with a non-empty `actions` list and each action containing a non-empty string `name` and `parameters` map before a stable DOM fallback can emit `execution_completed`. Invalid shape returns `execution_response_invalid`; no response body is logged.
  - `desktop/test/services/webview_bridge_service_test.dart`: added focused positive, incomplete-stream, plain-text, empty-actions, missing-parameters, wrong-shape and malformed-JSON cases.
  - `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md`: documented the early transport-shape gate and retained backend ActionProtocol/ActionValidator as the canonical authorization boundary.
- Read-back verified after each write:
  - Implementation commit `c1e3aabaa7ddde1a0781dd02517a1113b4f48950`, blob `ba6b6d06d831d38b45fccb741c4241ceacc0c1bc`.
  - Regression test commit `f6dee11fc79fe7c007bc3e7eaa324884a5cf7f2d`, blob `b9507da2c8e096f7f5576e800f90091734e8eae2`.
  - Contract documentation commit `43b5ea9b68fd2b61ec959f7e4c419b097ce76800`, blob `3e4093d300adad8da5b279ec0b3a73d762bfbfde`.
- This is a bounded code transfer, not a merge of #305 and not proof that every #306 behavior is accepted. No tests, formatter, analyzer, build, CI/GitHub Actions, link checker, or Desktop E2E were run. The regression test is added but unexecuted.
- PR disposition unchanged: #298, #302 and #305 remain OPEN / UNMERGED because their remaining scopes are not fully reconciled on `main`; #299, #300, #301 and #304 remain CLOSED / UNMERGED. PR #306 remains CLOSED / MERGED into its non-main base; source branch refs are not deleted.
- Phase gates unchanged: Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Fresh migration audit of remaining open heads

**GitHub state distinction:** PRs #298, #302 and #305 remain OPEN and UNMERGED because their remaining capabilities are not fully reconciled on `main`. “Migration item closed” in the table below refers only to a settled/rejected scope at an exact head SHA; it does not mean the GitHub PR itself is closed. PRs #299, #300, #301 and #304 are CLOSED / UNMERGED. No source branch refs are deleted.

- Re-read `MYAGENT_PROJECT_RULES.md`, the project context, and this register from `main`; re-fetched live PR metadata and compared each remaining tracked head against `main`. Exact heads at this audit:
  - #298 `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` — 207 commits ahead, 385 behind at compare time; 37 changed files. Its existing-workspace admission change touches provider planning, intent integration, execution engine, scheduler and Desktop WebView; no isolated safe slice was proven by static inspection.
  - #302 `b37533d2c4a7930f6d138ddc7c150f63105609d7` — 490 commits on PR metadata; latest compare against `main` reports 593 ahead / 388 behind because of diverged ancestry. Its SSE capture, terminal detection, semantic fallback freshness/correlation and Desktop/backend lifecycle changes are coupled. Do not merge wholesale or transfer a fragment before reconciling contracts, including the cancellation reason mismatch documented above.
  - #305 `0a24773588e9f27931ad4626ae06b675a9392592` — 369 commits ahead, 385 behind at compare time; 65 changed files. Alias routing and extension-aware Markdown/plain-text extraction are already on `main`, but the remaining artifact capability work spans output contracts, producer eligibility, semantic acceptance checks, Action binding, Workspace read-back/hash, rollback and composition. No safe independent port was established.
- Decision: do not merge or close #298, #302 or #305 at these unchanged heads. The requested closure rule applies when the full branch capability is already represented on `main`; that condition is not met for these three. Their source refs remain intact. #299, #300, #301 and #304 are already closed unmerged for their recorded dispositions.
- No code was transferred in this audit because the candidate diffs are coupled and the project rules require repository-first contract/safety reconciliation. Static inspection only; no tests, formatter, analyzer, build, CI/GitHub Actions, link checker or Desktop E2E were run.
- Phase gates unchanged: Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Explicit closure of superseded SSE cap PR #301

- Closed PR #301 (head `d143a5f8dcb175b663663cf112fdc4e38510d9da`) without merging. Its proposed 256 KiB SSE capture cap is not accepted: `main` retains the finite 1 MiB cap, and the safe content-free diagnostics subset has already been ported separately.
- The PR's remaining diff does not justify transferring the cap change or reopening the same migration item. The branch ref is retained; history was not deleted or rewritten.
- PR #301 state was read back as `closed`, `merged=false`. This is a migration disposition only, not Phase 25.7 acceptance. No tests, formatter, analyzer, build, CI or Desktop E2E were run.
- Open tracked migration PRs after this action: #298, #302 and #305. #298/#302 remain coupled/blocked; #305's remaining artifact-production work requires a cohesive architecture batch.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Explicit closure of fully reconciled PRs #299, #300 and #304

- At the user's explicit request, closed PR #299 (head `1d378bb4c699c5d94c5be7c15fd3705731ff8816`) without merging: its workspace refresh-only scope is already present on `main`, and main includes stronger refresh race/load-generation protections. This is a duplicate/superseded proposal, not a validation or Phase 25.7 acceptance.
- At the user's explicit request, closed PR #300 (head `18da74cae6436f1a354657f6683b8abc7e91a390`) without merging: the semantic verification operation/allowlist, bounded provider-failure reason, and regression-test scope are already represented on `main`. The separate test-strengthening observation remains a follow-up, not a missing runtime capability. The branch ref is retained; PRs #301/#302 still reference this branch as their base, so it was not deleted.
- At the user's explicit request, closed PR #304 (head `a8d20e0de93765b55f1e00a144659ac84ed1549d`) without merging: its Phase 28 contract, definition and roadmap content are already present on `main`. Phase 28 remains RESERVED / NOT ACTIVE.
- All three GitHub PR states (#299, #300, #304) were read back as `closed`, `merged=false`. Source branch refs were retained; no branch history was deleted or rewritten.
- Remaining open tracked PRs: #298 and #302 remain blocked as coupled changes; #301 has only its bounded diagnostics subset transferred and its 256 KiB cap proposal rejected; #305's artifact-production work remains a cohesive future batch.
- Static repository comparison only. No tests, formatter, analyzer, build, CI/GitHub Actions, link checker or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — FINAL DISPOSITION FOR TRACKED BRANCH MIGRATION (authoritative for the reviewed heads)

This section is the current decision ledger for the seven tracked PR heads below. It supersedes earlier entries only where they describe the same reviewed head and migration question; older entries remain as provenance. **“Closed” below means the migration item is closed for this exact source head, not that the GitHub PR is closed or that the capability is accepted/validated.** Do not re-review or re-transfer a closed item unless the source head changes, new concrete evidence identifies a main regression/gap, or a contract changes.

| PR | Final migration disposition for reviewed head | What is considered settled on `main` | What remains open (only if listed) | Reopen trigger |
|---|---|---|---|---|
| #298 `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | **OPEN — NO WHOLE-PR MERGE; REMAINING DIFF UNRECONCILED** | Existing-workspace admission, bounded planning correction, scheduler/checkpoint behavior and canonical-content protections already exist; preserve main's exception-type-only correction feedback. | Remaining execution/admission/Action/workspace/transport differences are coupled; no independently safe slice established. | New head or a specific isolated behavior gap with contract and safety evidence. |
| #299 `1d378bb4c699c5d94c5be7c15fd3705731ff8816` | **CLOSED — ALREADY PRESENT ON MAIN** | Workspace task-terminal refresh, sidebar refresh path and refresh regression test exist; main additionally has load-generation/race protection and request-scoped visibility polling. Do not copy the older Explorer implementation. | None for this PR's refresh-only migration scope. This is not runtime-test acceptance. | New head containing a demonstrably missing refresh behavior or new evidence of a main regression. |
| #300 `18da74cae6436f1a354657f6683b8abc7e91a390` | **CLOSED — ALREADY PRESENT ON MAIN, WITH DIAGNOSTIC FOLLOW-UP NOT PART OF MIGRATION** | Semantic verification operation names/allowlist, bounded provider-failure reason and regression-test file exist on main. Native exception-detail logging already exists; do not expand it without a privacy-safe contract. | Separate quality follow-up: the boolean/negative dependency-index test currently checks diagnostic classification rather than directly asserting canonicalization rejection. Tests were not run. | New head with a distinct safe implementation gap, or a separately scoped test-strengthening task. |
| #301 `d143a5f8dcb175b663663cf112fdc4e38510d9da` | **PARTIAL PORT COMPLETE; REMAINDER CLOSED AS NOT ACCEPTED FOR TRANSFER** | Bounded content-free SSE diagnostics subset was ported and read-back verified (implementation commit `5a2986e6c37dad4b5d59c25df2bb3b5c4e97074b`, test commit `193c10fb5978ad19534c60554e53445eb1b5628a`). | Keep main's finite 1 MiB cap; do not adopt the PR's 256 KiB cap. No test/runtime validation was run. | New capture failure evidence showing the 1 MiB contract is insufficient, plus local validation and a compatible contract. |
| #302 `b37533d2c4a7930f6d138ddc7c150f63105609d7` | **OPEN — BLOCKED AS A COHESIVE FUTURE BATCH** | Workspace visibility verifier, bounded scan/evidence endpoints and terminal-request guards exist on main; retain duplicate-path rejection, 1 MiB capture bound and terminal handling. | Request lifecycle/cancellation, semantic freshness/correlation, WebKit process recovery and Desktop/backend contracts remain coupled. Also reconcile `request_not_active` versus `cancellation_not_registered` before any cancellation-reason change. | A bounded architecture batch with reconciled API contract, source-head refresh, and local lifecycle/regression evidence. |
| #304 `a8d20e0de93765b55f1e00a144659ac84ed1549d` | **CLOSED — DOCUMENTATION ALREADY PRESENT ON MAIN** | Phase 28 acceptance contract, correctness definition and roadmap content are already represented on main; do not import the stale branch snapshot. | Phase 28 stays **RESERVED / NOT ACTIVE**. This is not Phase 28 activation or acceptance. | A new contract change not already present on main, reviewed against current roadmap/context. |
| #305 `0a24773588e9f27931ad4626ae06b675a9392592` | **OPEN — PARTIAL RECONCILIATION; ARTIFACT SLICE BLOCKED AS ONE FUTURE BATCH** | Capability alias matching/routing and extension-aware Markdown/plain-text extraction are already on main. Preserve fenced literal examples and existing fail-closed behavior. | Artifact producer registry, format-aware output contract, both executor paths, canonical Action binding, secure Workspace read-back/hash, metadata/rollback and acceptance predicates are coupled; binary output remains unsupported. Do not port the registry alone. | A cohesive architecture proposal with one format/verification authority, producer eligibility and requirement-specific checks, secure read-back/rollback, and local regression evidence. |

### Anti-repeat rule

- For each PR above, the disposition applies to the exact head SHA shown in the table. A source-head SHA change is the normal reason to compare again; unchanged heads must not be repeatedly re-audited merely because the PR remains open.
- A feature marked **ALREADY PRESENT ON MAIN** is closed as a migration item. Its presence does not imply its tests ran or that the feature is accepted for a phase.
- Do not delete or rewrite source-branch history to remove duplicate commits. Do not merge or close a PR as a side effect of recording this register.
- No tests, formatter, analyzer, build, CI/GitHub Actions, link checker, or Desktop E2E were run for this disposition. This is a static migration decision only.
- Phase gates remain unchanged: Phase 25.7 **OPEN / NOT ACCEPTED**; Phase 26 **BLOCKED**; Phase 28 **RESERVED / NOT ACTIVE**.

---

## 2026-10-16 — PR #298 focused main-vs-head safety check

- Re-read the live #298 file inventory and compared its focused patches for `backend/agent/domain/provider_project_planning.py`, `backend/agent/runtime/application_intent_integration.py`, and `backend/tests/test_application_intent_integration.py` against current `main`.
- The existing-workspace admission predicate and bounded conversion to `StructuredIntent` are already present on `main`; the focused integration regression cases are also present. Scheduler/checkpoint changes were previously confirmed present on main. These portions must not be ported a second time.
- One deliberate safety difference remains in provider-planning repair: `main` sends only `type(first_error).__name__` as correction feedback and truncates it again at the prompt boundary. PR #298 sends truncated `str(first_error)`, which can carry untrusted provider text or sensitive data into another provider request. Preserve the safer main implementation; do not port this diff.
- This focused review establishes no independent missing implementation slice in the examined #298 paths. Remaining changes overlap execution, Action validation, task lifecycle and Desktop transport contracts, so no partial code transfer is justified.
- Outcome: no code change, merge/close, branch creation/deletion, or destructive Git operation. Static inspection only; no tests, formatter, analyzer, build, CI/GitHub Actions or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Live branch topology and Phase 28 documentation reconciliation

- Re-read live project rules, root project context, migration register, open-PR inventory and PR metadata for #298, #299, #300, #301, #302, #304 and #305. All seven PRs remain OPEN / Draft / NOT MERGED.
- Confirmed the dependency topology from live PR metadata: #299 and #300 target `fix/existing-workspace-task-admission` (PR #298's head); #301 and #302 target `fix/semantic-admission-verification-operations` (PR #300's head). They are not independent main-targeted branches, and GitHub's `mergeable` metadata on #301/#302 is not acceptance evidence. Do not merge these stacked PRs directly or treat their reported mergeability as proof that the full stack is safe.
- Compared the Phase 28 documentation branch with current `main`. Git reports it as diverged (7 commits ahead, 914 behind at this comparison), but the contract `docs/protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md` and definition `docs/history/PHASE28_PRODUCT_CAPABILITY_CORRECTNESS_DEFINITION_2026-10-14.md` are already present on both refs with identical blob SHAs `c1da3f954d8a27e89e5d5c0d836c9794e4d3fa4b` and `622170a8bcf4d562849064679b2c964bc5bfb54a`. The roadmap section is also identical. The branch's context/changelog/validation-log changes do not justify importing a stale 7-commit documentation snapshot wholesale; no missing standalone documentation slice was established.
- Reconfirmed prior code decisions: #298/#299/#300/#302 span coupled execution admission, task lifecycle, semantic freshness/correlation, cancellation and Workspace verification; #301's cap proposal is superseded by main's finite 1 MiB bound and its safe diagnostics subset is already ported; #305's artifact capability work is a cohesive cross-file integration and not safe as an isolated module or partial executor path.
- Outcome: no code port, no PR merged/closed, no branch created/deleted, and no destructive Git operation. This checkpoint records only live topology and contract reconciliation. Static repository inspection only; no tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #305 Desktop response-transport dependency review

- Follow-up full-file review found additional PR #305 behavior not present in current `main`'s Desktop bridge: reject a completed execution stream when extraction yields no response; keep waiting rather than allowing a stable DOM snapshot to bypass an incomplete network stream; reject/wait on malformed execution candidates based on stream completion; and forward a complete but invalid planning candidate to the backend's bounded correction path. The PR also adds response-event structural diagnostics (event operation/path and bounded metadata, without response text).
- These changes are not a diagnostics-only isolated patch: response acceptance and wait/reject decisions change the transport contract for execution and planning and are interwoven with semantic-admission fallback, stream-completion state, extraction selection, request correlation, and backend correction. Moving only the logger would not resolve the recorded 108-byte non-JSON response, while moving only the rejection/wait branches could introduce false failures or timeouts if extraction/capture completion semantics differ. Do not port these fragments independently.
- Decision: keep PR #305 unmerged and defer this cohesive Desktop transport + backend planning/extraction behavior until its complete contract and local regression/E2E evidence can be reviewed. No code port or PR state change. Static source inspection only; no tests, formatter, analyzer, build, CI, or Desktop E2E run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #299/#300/#301/#304/#305 capability reconciliation (no additional code port)

- Refreshed live PR metadata and reviewed changed-file inventories plus focused patches. PRs #299, #300, #301, #304, #305 remain OPEN / Draft / NOT MERGED. Their current heads are respectively `1d378bb4c699c5d94c5be7c15fd3705731ff8816`, `18da74cae6436f1a354657f6683b8abc7e91a390`, `d143a5f8dcb175b663663cf112fdc4e38510d9da`, `a8d20e0de93765b55f1e00a144659ac84ed1549d`, and `0a24773588e9f27931ad4626ae06b675a9392592`. The live open-PR search still returns the same seven tracked PRs (#298, #299, #300, #301, #302, #304, #305).
- PR #299 Workspace refresh changes are already represented in `desktop/lib/main.dart` and `desktop/lib/screens/workspace_explorer.dart`; current main additionally carries request-generation/visibility-polling context. No refresh-only port is needed.
- PR #300's semantic verification operation names and bounded provider failure diagnostics are already present in `backend/agent/semantic/nlu.py`. Its native WebKit error logging change is also present on main, but includes exception message/details; do not duplicate or expand it without a specific privacy-safe diagnostic contract. This review did not establish an independent safe missing slice.
- PR #301's 256 KiB SSE capture proposal is superseded by the existing 1 MiB finite cap on main. Its diagnostics changes are already represented in the current bridge; no increase to the capture limit is warranted from the reviewed evidence.
- PR #304's Phase 28 acceptance contract and definition document are already on main; retain Phase 28 as RESERVED / NOT ACTIVE.
- PR #305's capability alias matching and extension-aware Markdown/plain-text artifact extraction are already represented in current main. The new artifact capability registry and its integration across output contracts, production execution, artifact read-back/metadata, rollback, composition and tests form a cohesive cross-file architectural unit; it is not safe to port as an isolated file or small subset. No additional standalone code port was justified in this review.
- Decision: no code port, no merge/close, no branch deletion/creation, and no destructive Git operation. Static source review only; no tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #298/#302 capability-level reconciliation (no additional code port)

- Re-read the project rules, root context, and this register from live `main`; reviewed the full changed-file inventories and targeted implementation patches for PR #298 and PR #302. Both PRs remain OPEN / Draft / NOT MERGED at heads `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` and `b37533d2c4a7930f6d138ddc7c150f63105609d7`. The live open-PR search still returns the same seven tracked PRs (#298, #299, #300, #301, #302, #304, #305).
- PR #298's existing-workspace admission fallback, local execution-intent adapter, bounded planning correction, and canonical-content preservation are already represented on `main`; no duplicate port is needed. Current `provider_project_planning.py` intentionally sends only the exception type as correction feedback, while the PR patch includes truncated raw exception text. Keep the safer main behavior; provider/error text is untrusted and may contain sensitive data or instruction-like content. The remaining PR #298 diff crosses semantic admission, planning, Action conversion/validation, task execution, and Desktop transport; no missing independent code slice was established.
- PR #302's Workspace visibility verifier and task API challenge/evidence endpoints already exist on `main`. Main also retains a finite 1 MiB ChatGPT SSE capture limit and terminal-marker handling. The proposed device-memory-adaptive 1–8 MiB capture would relax the current bound and is not justified by evidence that the 1 MiB cap is the active failure. The PR's task polling diagnostics include status/error text in debug output; this is not accepted as a safe standalone port. Remaining changes span request lifecycle, semantic fallback freshness/correlation, Workspace visibility verification, backend terminal guards, and WebView/task UI behavior; partial transfer risks inconsistent verification and cancellation semantics.
- Decision: no code port, no merge/close, no branch deletion/creation, and no destructive Git operation. This was static architectural/source review only. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #305 artifact-path dependency audit (no partial port)

- Re-read canonical project rules/context and refreshed live PR metadata before this review. PRs #298, #299, #300, #301, #302, #304, #305 are still OPEN / Draft / NOT MERGED; no new open PR was returned by the live search.
- Reviewed the current-main versions and PR #305 patches for `software_factory_artifact.py`, `task_output_contract.py`, `task_output_contract_executor.py`, `generic_project_execution_composition.py`, `project_execution_loop.py`, `provider_project_planning.py`, `coding_task_decomposer.py`, and `runtime/project_execution_application.py`; also reviewed the proposed new `artifact_capability.py`.
- New dependency finding: the proposed registry/read-back checks are wired into both the generic `TaskOutputContractExecutor` path and the existing runtime `_ProductionTaskExecutor` path. The former adds an optional `FileSystemManager` gate in generic composition, while the latter constructs/uses its own default registry and filesystem boundary. The software-factory registration boundary also performs format inference and read-back/hash checks independently. This needs an explicit single validation/format authority and production composition review before any subset can safely land.
- The new `backend/agent/domain/artifact_capability.py` does not exist on current `main`; its consumers change existing output-contract, execution, artifact registration, planning, and composition code. Porting the module alone would not activate it; porting consumers without the module breaks imports; porting only one executor path would leave inconsistent format-validation/read-back guarantees. No independently safe code slice was established.
- #305 remains BLOCKED FOR PORTING as a cohesive artifact-capability batch. Provider alias/routing remains already present on main. No code port, no PR merged/closed, no branch deleted, and no new branch created.
- Static source review only. No tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #304 stale-diff reconciliation and next safe-port decision

- Re-read the three canonical files on live `main`. Current blobs: `MYAGENT_PROJECT_RULES.md` `1bb0d39a04185b77b678b74cf1c6b26ba7dc0ba2`; `MYAGENT_PROJECT_CONTEXT_UPDATED.md` `bf4b92a0b93ceae7d636214bc79e3cb66616d8d2`; this register was `58ee16bb44c919b89d3ced271ad5b3a7325c2b5e` before this checkpoint.
- Re-fetched live metadata for PRs #298, #299, #300, #301, #302, #304, and #305. All remain OPEN / Draft / NOT MERGED. Current heads match the previously recorded SHAs; bases remain #298/#304/#305 on `main`, #299/#300 on `fix/existing-workspace-task-admission`, and #301/#302 on `fix/semantic-admission-verification-operations`. The open-PR search still returns the same seven PRs.
- Reconciled a misleading stale-base diff for #304: GitHub compare lists `docs/protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md` and `docs/history/PHASE28_PRODUCT_CAPABILITY_CORRECTNESS_DEFINITION_2026-10-14.md` as additions relative to the old merge base, but both files exist on current `main` and already contain the Phase 28 contract/definition. No duplicate docs port is warranted. Current main blobs: contract `c1da3f954d8a27e89e5d5c0d836c9794e4d3fa4b`; definition `622170a8bcf4d562849064679b2c964bc5bfb54a`. Phase 28 remains RESERVED / NOT ACTIVE.
- #305 remains unsuitable for a partial artifact port: the artifact registry, task output format contract, software-factory boundary, task-output executor, production execution/planning integration, canonical Action validation/execution, secure Workspace read-back, rollback/metadata, and tests are coupled. Provider capability alias matching is already on main. Preserve fenced literal handling and existing bounded execution/workspace invariants.
- #298/#299/#300/#301/#302 remain REVIEWED — NOT PORTED for the previously recorded reasons; this recheck found no new bounded code change with sufficient evidence to port independently.
- Outcome: no code port, no PR merged/closed, no source branch deleted, no new branch. Static GitHub/file review only; no tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #305 capability alias recheck (alias already on main; artifact path blocked)

- Re-read current `main` provider capability/routing files. `backend/agent/providers/capabilities.py` (blob `1de895a0f4c9ca6ded3c66ad9b78a0d2fb22759f`) already defines `CAPABILITY_ALIASES`, `canonical_capability`, and `matching_capability_confidence`; `backend/agent/providers/routing.py` (blob `b1fba358bee2ac8f4733d36cf64a4a46ed1110c6`) already uses `matching_capability_confidence`. Do not port these changes again.
- Re-inspected PR #305's current changed-file list and targeted patches. It remains a broad multi-file change spanning provider planning/routing, semantic and execution flow, artifact capability registry, output contracts, canonical Action execution, Workspace read-back, Desktop WebView bridge, tests, and acceptance/history docs. Artifact production changes remain BLOCKED / REQUIRES COHESIVE BATCH; no partial port.
- PR #301 remains unsuitable as an isolated improvement because its 256 KiB proposal is lower than main's existing 1 MiB capture bound. PRs #298/#299/#300/#302 remain reviewed but not ported due to existing main behavior or coupled admission/lifecycle/cancellation/verification boundaries. PR #304's primary contract documentation already exists on main.
- Outcome: no code port in this checkpoint; no PR merged or closed, no source branch deleted, and no branch created. This is a static review only. No tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

---

## 2026-10-16 — Full live PR recheck and migration decision (no new code port)

- Re-read the canonical rules, root project context, and migration register from `main`. Live blob SHAs at inspection: rules `1bb0d39a04185b77b678b74cf1c6b26ba7dc0ba2`; root context `8dead9fe4aab4496f8201e8a7a2e2a8ee7ed4ee8`; migration register `4b0e93ddf084edd1cde7a0b6c618939ec54ba85d`.
- Re-fetched PR metadata for #298, #299, #300, #301, #302, #304, and #305. All seven remain OPEN / Draft / NOT MERGED. Current head SHA and base:
  - #298: `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`, base `main`, mergeable=false.
  - #299: `1d378bb4c699c5d94c5be7c15fd3705731ff8816`, base `fix/existing-workspace-task-admission`, mergeable=false.
  - #300: `18da74cae6436f1a354657f6683b8abc7e91a390`, base `fix/existing-workspace-task-admission`, mergeable=false.
  - #301: `d143a5f8dcb175b663663cf112fdc4e38510d9da`, base `fix/semantic-admission-verification-operations`, mergeable=true.
  - #302: `b37533d2c4a7930f6d138ddc7c150f63105609d7`, base `fix/semantic-admission-verification-operations`, mergeable=true.
  - #304: `a8d20e0de93765b55f1e00a144659ac84ed1549d`, base `main`, mergeable=false.
  - #305: `0a24773588e9f27931ad4626ae06b675a9392592`, base `main`, mergeable=false.
- GitHub's current open-PR search returned these same seven PRs; no additional open PR appeared in that search. Mergeability is metadata only and is not acceptance evidence.
- Compared each source head against current `main`. No new bounded code port was justified: #298/#299/#300/#302 remain entangled with execution admission, task lifecycle, cancellation, semantic freshness/correlation, and Workspace verification; #301's 256 KiB proposal remains below main's 1 MiB capture bound and its diagnostic source depends on capture semantics; #304's contract/docs must not be duplicated; #305's artifact capability registry, output format contract, Action binding, secure read-back, metadata/rollback and production executor form one cohesive multi-file batch. No tests or runtime validation were executed.
- No source PR was merged/closed, no source branch was deleted, and no new branch was created. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.
- Validation restrictions honored: no tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. This checkpoint is a static repository/PR review, not a PASS or acceptance result.

---

## 2026-10-16 — PR #301/#304 live recheck (no new code port)

- Refreshed live PR metadata: #301 remains OPEN / Draft / NOT MERGED (head `d143a5f8dcb175b663663cf112fdc4e38510d9da`, base `fix/semantic-admission-verification-operations`, mergeable=true); #304 remains OPEN / Draft / NOT MERGED (head `a8d20e0de93765b55f1e00a144659ac84ed1549d`, base `main`, mergeable=false). Mergeability is GitHub metadata, not acceptance or validation.
- PR #301 changes the SSE capture limit from 128 KiB to 256 KiB and changes semantic-admission diagnostics to inspect a different capture source. Main already has a 1 MiB bounded capture limit; adopting the old lower limit would regress headroom, and the diagnostic-source change depends on the probe payload's capture semantics. No code/test patch was transferred.
- PR #304's Phase 28 contract and registration content are already present on main from the previously recorded documentation slice; no duplicate documentation was added. Phase 28 remains RESERVED / NOT ACTIVE.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED. Source PRs remain open and branches untouched.

---

## 2026-10-16 — PR #302 remaining SSE/semantic capture review (no code ported)

- Re-read live project rules, root context, migration register, and PR #302 status. PR #302 remains OPEN / Draft / unmerged at head b37533d2c4a7930f6d138ddc7c150f63105609d7.
- Recompared desktop/lib/services/webview_bridge_service.dart, desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart, desktop/test/services/webview_bridge_service_test.dart, and docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md on main versus the PR source.
- No additional source-only code was transferred. Remaining source changes include semantic fallback freshness/correlation, completed-stream failure classification, cancellation-before-activation, and broader SSE capture diagnostics. These are coupled to provider capture lifecycle, request cancellation, candidate ownership/freshness, and semantic admission. Static review alone does not establish that they preserve current request-generation and fail-closed invariants.
- The source's adaptive capture and broader terminal-detection changes remain unadopted; main retains the 1 MiB capture limit and explicit [DONE] completion handling. No tests or validation commands were run, per project rules.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #305 provider/artifact review (no code ported)

- Re-read live project rules, canonical root context, migration register, and PR metadata before review. PR #305 remains OPEN / Draft / unmerged at head `0a24773588e9f27931ad4626ae06b675a9392592`.
- Compared selected source/main files for capability routing, execution logging, semantic conversion, task execution, and provider project planning.
- `backend/agent/actions/executor.py`, `backend/agent/domain/project_execution_loop.py`, `backend/agent/semantic/intent_converter.py`, and `backend/agent/task_runner.py` are byte-identical on main and the PR source snapshot; no duplicate port was made.
- Capability alias matching is already present on main. The remaining `provider_project_planning.py` differences include documentation-intent contract changes and bounded correction-retry behavior. Main deliberately bounds correction feedback to the exception type and limits forwarded feedback length; the source forwards a truncated raw validation error. This is not safe to transplant as a small hunk because it changes planning contracts and provider feedback behavior, and may expose user-derived content.
- Phase 25.8 artifact capability/format registry changes remain deferred: they introduce a new artifact boundary and production registration/read-back integration not yet accepted under project gates. No part of that coupled change was ported.
- No code was transferred. No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302 workspace-verification delta review (no code ported)

- Re-read live rules/root context/register and PR #302 before review. PR #302 remains OPEN / Draft / unmerged at head `b37533d2c4a7930f6d138ddc7c150f63105609d7`.
- Compared source and main for `backend/agent/execution/workspace_visibility_verifier.py`, `backend/agent/execution/execution_engine.py`, and `backend/api/task.py`.
- No source-only hunk was promoted:
  - Main's verifier explicitly rejects duplicate normalized expected paths and validates the list before constructing the set. The source collapses normalized paths into a set before checking cardinality; main's behavior is stricter and was retained.
  - Main's task API checks whether the request is already terminal before exposing/submitting visibility evidence. The source omits these terminal-state guards in the corresponding handlers; main's guard was retained.
  - Execution-engine differences are intertwined with existing provider fallback and file read-back verification; no independent behavior change was justified.
- Existing workspace UI/service files and workspace explorer tests were confirmed identical between main and source, so no duplicate port was made.
- No code was transferred. No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302 request-cancellation race review (no code ported)

- Rechecked the live PR and compared `desktop/lib/services/webview_bridge_service.dart` on main (`c529c60ff66d05decb34ab07ad73b0480a7d3137`) and source (`6d0e6ca53441da015650575c98fffc6e22eda52e`).
- The source adds pending-cancellation handling for cancellation arriving before `send` activates, a bounded pending-ID set (256), request-to-controller association, and best-effort page-side cancellation signalling with JSON-encoded request IDs. These behaviors touch request activation/finish, controller lifecycle, and provider-side stream capture; they are not an isolated text-only hunk.
- Main's existing `cancel` only accepts currently active request IDs. The source's early-cancel behavior is plausible but requires careful lifecycle/race regression evidence to show pending IDs are consumed exactly once, not applied to a reused ID, and cannot leak/stale-cancel subsequent requests. No such validation was run under this workflow's restrictions, so no code was ported.
- The source also adds adaptive SSE capture bounds and terminal/fallback behavior in the same large service file; those remain deferred. PR #302 remains OPEN / Draft / unmerged at head `b37533d2c4a7930f6d138ddc7c150f63105609d7`.
- No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302 application-intent integration review (no code ported)

- Re-read the live project rules, root context, migration register, and PR #302 metadata before this pass. PR #302 is still OPEN / Draft / unmerged at head `b37533d2c4a7930f6d138ddc7c150f63105609d7`.
- Compared `backend/agent/runtime/application_intent_integration.py` on main (`16f301cbbf356f13acc2382b7062bb3fb32e78f9`) with the PR source (`46166e57bc16cbff1dd2f7070f4269344159744d`). The patch is a coupled semantic-routing/execution-contract change, not an isolated safe hunk:
  - changes unsupported TASK-graph handling to an explicit reject;
  - changes existing-workspace routing precedence when `workspace_name` is present and explicit project identity is absent;
  - expands executable/verification operation kinds and transforms `verify_file_content` into `read_file` with expected-content metadata;
  - transforms a provider `create_project` semantic label into a local `create_directory` operation;
  - adds path and verification policy checks and report-only-if-verified semantics.
- These deltas alter semantic admission, intent selection, and filesystem action mapping together. Static patch inspection cannot establish compatibility with all callers, workspace boundary enforcement, or correct verification result reporting. Because tests/build/analyzer are explicitly out of scope in this workflow, no code from this file was transferred.
- No code was transferred in this pass. No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302 WebKit recovery/cancellation reconciliation (no code ported)

- Reviewed live PR #302 patches for `desktop/lib/webviews/ai_webview.dart`, `ai_webview_manager.dart`, `provider_runtime.dart`, their manager tests, and `desktop/lib/services/bridge_server.dart`.
- WebKit content-process recovery is a coupled lifecycle change: it adds a termination callback to the WebView widget, advances manager generations and controller identity checks, changes the runtime key, and adds a listener-driven hidden-runtime rebuild path. It must be reviewed as one coherent lifecycle slice; transferring only one file could leave the recovery path incomplete. Because project instructions prohibit running tests/build/analyzer, this pass does not establish enough evidence to transfer the multi-file lifecycle change safely.
- The bridge-server delta changes only the failure reason from `request_not_active` to `cancellation_not_registered`. No contract or consumer compatibility evidence was established that justifies changing this externally visible reason string, so it remains unported.
- No code was transferred. PR #302 remains OPEN / Draft / unmerged; existing bounded slices remain PORTED — NOT VALIDATED. No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302 Desktop refresh and TaskRunner reconciliation checkpoint

- Re-read `desktop/lib/main.dart`, `desktop/lib/screens/workspace_explorer.dart`, `desktop/lib/services/workspace_service.dart`, and `backend/agent/task_runner.py` from live `main` and source head `b37533d2c4a7930f6d138ddc7c150f63105609d7`.
- `workspace_explorer.dart` and `workspace_service.dart` are byte-identical between main and source. In `main.dart`, main already calls `refreshWorkspaceEntries()` after task completion; that helper scans entries and increments `_workspaceRefreshToken`. Source instead increments the token then calls `loadWorkspaceConfig()`, which also resolves active/default workspace and scans entries. This is a meaningful behavioral difference, but replacing the existing helper may lose its independent refresh behavior and adding both paths would duplicate scans. No UI change was ported without a clearer contract for refreshing workspace selection versus entries.
- The source `backend/agent/task_runner.py` delta combines deferred-task ownership/cancellation, semantic-admission late-result handling, execution-intent selection, and deferred exception diagnostics. These touch request lifecycle and intent semantics together; no isolated hunk was transferred in this pass.
- Outcome: no new code transfer. PR #302 remains PARTIAL / RECONCILIATION REQUIRED; existing slices remain PORTED — NOT VALIDATED. No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302 SSE capture reconciliation checkpoint (no additional code ported)

- Live source review: PR #302 remains OPEN / Draft / NOT MERGED at head `b37533d2c4a7930f6d138ddc7c150f63105609d7`, targeting `fix/semantic-admission-verification-operations`; the PR is broad (34 files, 7,163 additions, 283 deletions) and is not a safe unit to merge wholesale.
- Re-read current `main` and source `desktop/lib/services/task_service.dart`. The status compatibility slice (`intelligence_proposed`, `clarify`, `rejected`) is already present on main. The remaining source delta is primarily poll/terminal diagnostic logging and `terminalDiagnosticSummary`; it formats task messages/reasons/errors into logs. This was not ported because those fields can contain uncontrolled execution/provider-derived text and the extra logging is not required for the status-state fix.
- Compared `desktop/lib/services/webview_bridge_service.dart`: main retains a fixed 1 MiB SSE cap, 64 KiB WebKit/network payload cap, request-generation isolation, and explicit `data: [DONE]` completion/cancellation. Source proposes a 4 MiB fallback and adaptive 1–8 MiB cap, plus broader status/end-turn terminal heuristics. No adaptive cap or heuristic terminal detector was ported: the source changes need further request-scoped provenance/false-positive analysis and must not weaken current bounds.
- Outcome: no new code transfer in this review pass; keep PR #302 PARTIAL / RECONCILIATION REQUIRED. Existing bounded slices remain PORTED — NOT VALIDATED. No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.



## 2026-10-16 — PR #302 terminal admission-state polling slice (NOT VALIDATED)

- Source: PR #302 `fix/adaptive-chatgpt-sse-capture`, head `b37533d2c4a7930f6d138ddc7c150f63105609d7`, base `fix/semantic-admission-verification-operations`. The PR remains OPEN / Draft / NOT MERGED.
- Ported only the task-status compatibility gap in `desktop/lib/services/task_service.dart`: `intelligence_proposed`, `clarify`, and `rejected` are now accepted by the status response guard and recognized as terminal by `waitForCompletion`, consistent with existing backend TaskRunner outcomes. This avoids polling those already-finalized requests until the three-minute timeout.
- Target commit: `ba9423a19227249fb9ed4d0363c6d97506b710a4`. Did not port PR #302's adaptive 4–8 MiB SSE budget, 4 MiB fallback, or older bridge diagnostic hunks. Current main's 1 MiB bounded capture and 64 KiB network/WebKit payload limit remain unchanged.
- No tests, formatter, analyzer, build, or Desktop E2E were run. Status: PORTED — NOT VALIDATED. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #304 Phase 28 contract and roadmap slice transferred (gated; not validated)

- Source PR #304 remains OPEN / Draft / NOT MERGED at head `a8d20e0de93765b55f1e00a144659ac84ed1549d` (base `main`). The existing definition document was already byte-identical on main; the missing `docs/protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md` and Phase 28 roadmap registration were the remaining safe documentation slice.
- Transferred the source contract verbatim, registered Phase 28 in `docs/roadmap/ROADMAP.md`, and added a concise Phase 28 status entry to `docs/00_PROJECT_CONTEXT.md`. This is planning/contract documentation only; no implementation code or activation gate changed.
- Target commits: contract `5e9e72844334cbbb1a002c27c68305a5e0cfd2cf`; roadmap `93b01b6349a53e29c1e645706878c30b13db95c7`. Other docs/context/register updates are recorded in their individual commit history.
- No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 28 remains RESERVED / NOT ACTIVE until Phase 25 accepted and merged, Phase 26 complete, and Phase 27 complete; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED.
# Branch-to-main Migration Register

Last reviewed: 2026-10-16
Repository: MiladShzDev/workflow

## Rules

- All implementation work is applied directly to main. Do not create branches, merge divergent PRs wholesale, close PRs, or delete source branches as part of this workflow.
- A feature is not considered validated merely because its code or tests exist on main.
- Each transferred slice must record source PR/branch/head, scope, exact files, source/target commits, dependencies, tests, commands actually run, results, known gaps and next action.
- Current phase gates remain: Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## Status definitions

- PORTED — NOT VALIDATED: bounded slice is committed to main; local validation remains pending.
- PRESENT ON MAIN — SOURCE REVIEWED: equivalent behavior is visible on main; this does not mean the source PR as a whole was merged.
- PARTIAL / RECONCILIATION REQUIRED: some behavior may exist on main, but the source branch's unique delta has not been fully reconciled.
- NOT PORTED — REVIEW REQUIRED: source feature remains a candidate; review code, contracts, dependencies and regressions before transfer.
- DO NOT PORT AS-IS: source content is stale or unsafe to transfer unchanged.
- RESERVED / GATED: do not activate until phase gates permit it.

## Migration ledger

| Source | Component/system | Files or scope | Provenance on main | Status and follow-up |
|---|---|---|---|---|
| PR #302, `fix/adaptive-chatgpt-sse-capture` (head `b37533d2c4a7930f6d138ddc7c150f63105609d`; base `fix/semantic-admission-verification-operations`) | Workspace API scoped directory listing | `backend/api/workspace.py` | target commit `10b047b6c3d65d0632724b8ffd0faf26f3ea4028`; source branch blob `a200cdace475b698358318b947175b7140de98e4` | PORTED — NOT VALIDATED. `GET /api/v1/workspace/scan` accepts optional workspace-relative `path` (default `.`) and delegates path containment/symlink protections to existing `filesystem.scan(path)`. Existing error mapping remains. No tests/formatter/analyzer/build/E2E run. Only this endpoint slice transferred; PR #302 remains unmerged. |
| PR #305, `fix/provider-capability-alias-routing-2026-10-15` (head `0a24773588e9f27931ad4626ae06b675a9392592`) | Defensive provider capability metadata handling in project planning | `backend/agent/domain/provider_project_planning.py` | target commit `68c717ac6bce33f6c351e6c8bc4b95148fe08616` | PORTED — NOT VALIDATED. Missing/non-callable capability readers and non-container/mixed-type metadata no longer break ranking or prompt vocabulary construction. Provider exceptions from a callable reader are not swallowed; planning semantics and normalization contracts unchanged. No tests/analyzer/formatter/build/E2E run. |
| PR #304, phase28-product-capability-correctness-acceptance (head `a8d20e0de93765b55f1e00a144659ac84ed1549d`) | Phase 28 acceptance definition (documentation only) | `docs/history/PHASE28_PRODUCT_CAPABILITY_CORRECTNESS_DEFINITION_2026-10-14.md` | target commit `9c84ba24933fc6ab626350a002ed0383d4a5da4d`; source blob `622170a8bcf4d562849064679b2c964bc5bfb54a` | PORTED — DOCUMENTATION ONLY; RESERVED / NOT ACTIVE. Defines scope, batches, gates and evidence; does not activate Phase 28 or claim validation. Tests/build/E2E not run. Phase 25 acceptance, Phase 26 and Phase 27 remain prerequisites. |
| PR #305, fix/provider-capability-alias-routing-2026-10-15 | Defensive routing diagnostics when optional routing outcome/session/decision fields are absent | backend/agent/domain/project_execution_loop.py | target commit b18efc2fdf4935c88dde6d4e06f0c1b33a049170; source PR head checked 2026-10-16 | PORTED — NOT VALIDATED. Logging now safely handles a missing routing outcome/session/decision instead of dereferencing nested fields. No routing policy, execution, or success semantics changed. No tests or other validation commands run. Review remaining unique PR #305 changes separately; do not merge the divergent PR wholesale. |
| PR #305, fix/provider-capability-alias-routing-2026-10-15 | Provider capability alias routing | backend/agent/providers/capabilities.py; backend/agent/providers/routing.py; backend/tests/test_provider_routing.py | c1b3a7d279327cd6d32c670f3f31110652343e5e; df0b7b55a684e02472da47f666d6df5f8c02193c; 5951270b123c0326cf8417beb866bf5ed278478a | PORTED — NOT VALIDATED. Tests were added but not run here. code-execution must remain distinct from coding. This is not the full PR #305. |
| PR #305 | Extension-aware Markdown/plain-text artifact extraction | backend/agent/execution/coding_task_decomposer.py; backend/agent/execution/execution_engine.py; backend/tests/test_coding_task_decomposer.py; backend/tests/test_execution_engine_coding_routing.py; provider/action contracts and history | 24a6ddf; 94dcdc5; 1d4ff64; 3a8e092; f6fa027; 9d1a5e8; 611f639; b0d09e0; 95f1185 | PORTED — NOT VALIDATED. Markdown and plain-text prompts/extraction use requested path/task. Focused tests remain unrun; Desktop E2E is not accepted. |
| PR #305 | Preserve fenced literal examples in Markdown/plain-text artifacts | backend/agent/execution/coding_task_decomposer.py; backend/tests/test_coding_task_decomposer.py | ecd4020; e4c29f3; 57c9f02 | PORTED — NOT VALIDATED. Fences are retained for document artifacts and unwrapped only for source-code extraction. Tests remain unrun. |
| PR #298, fix/existing-workspace-task-admission | Existing-workspace artifact-task admission and provider planning | Backend intent integration, provider project planning, scheduler/execution, action boundary, tests and Desktop bridge | No whole-branch merge. Branch is an ancestor of later cumulative PRs. | PARTIAL / RECONCILIATION REQUIRED. Identify current-main equivalents first; preserve ActionProtocol → ActionValidator → ActionExecutor. Port only bounded missing behavior. |
| PR #299, fix/workspace-ui-auto-refresh | Workspace UI refresh after agent task mutation | desktop/lib/main.dart; desktop/lib/screens/workspace_explorer.dart; desktop/test/screens/workspace_explorer_refresh_test.dart | 0d1e0abfe55ac1db651280b6135b675d0770fe88; 2b335932a080b3c7e729c3290f76885d96208ad1; 19bcfbef4977793658170154ee25e260160b885a | PORTED — NOT VALIDATED. Independent refresh slice transferred directly to main. Tests not run; PR #299 is not fully integrated. |
| PR #300, fix/semantic-admission-verification-operations | Semantic admission for read-back/exact-content/UI verification and rejection diagnostics | backend semantic resolver/admission implementation; backend/tests/test_semantic_admission_verification_operations.py | 8e88a7f873adb93cbed8691d757c4f02d3411d6a; e741176a6a362a7f386bce30845519bb91e8f895; documentation checkpoints 693b82fd51b971daffa4f499c0650ce2ae6efc4a and 808177c4265a2469917d2c10131608ccee7b4543 | PORTED — NOT VALIDATED. Recognition of read-back, exact-content verification, Workspace UI visibility and verified-result reporting was transferred; this is planning/canonicalization, not execution evidence. Test remains unrun. Reconcile further unique PR #300 diagnostics separately. |
| PR #301, fix/phase25-7-semantic-sse-capture-limit | ChatGPT SSE capture limit | Desktop WebView bridge and tests | Source PR proposes 256 KiB; current main documents a 1 MiB bound. | DO NOT PORT AS-IS. Do not regress to 256 KiB. Review any independent diagnostic change separately. |
| PR #302, fix/adaptive-chatgpt-sse-capture | Adaptive SSE bounds/terminal detection; semantic fallback; Workspace visibility verification | Desktop WebView/Workspace/task services; backend task execution/verifier; tests and protocol docs | No whole-branch merge; very large divergent diff with inherited #298/#300 content. Visibility slice target commits recorded below. | PARTIAL / RECONCILIATION REQUIRED. Workspace visibility is now PORTED — NOT VALIDATED as a bounded slice; SSE capture/terminal deltas still require separate audit. |
| PR #304, phase28-product-capability-correctness-acceptance | Phase 28 acceptance contract and roadmap | docs/protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md; Phase 28 definition; roadmap/context/history docs | Documentation-only branch; not merged. | RESERVED / GATED. Preserve unique material for later targeted reconciliation; do not activate Phase 28 or imply acceptance before its gates. |


## Additional migration provenance


- **PR #300 — WebKit semantic bridge failure diagnostics (bounded delta):** source branch `fix/semantic-admission-verification-operations`, source head `18da74cae6436f1a354657f6683b8abc7e91a390`. Ported bounded native `PlatformException` code/message/details logging (maximum 1200 serialized characters) and bounded non-native error text (maximum 500 characters) in `desktop/lib/services/webview_bridge_service.dart`; documented diagnostic scope and remaining E2E limitation in `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md`. Target commits: initial diagnostic slice `5b2928262bb7448dfd6dbe07112217e24dfc2716`; whitespace-normalization correction `054704f1e22d6fc421d528259bca0ad441fe4a31`; documentation `b7ba71787083714e6f05a6fa2b95956f78af36cd`. Existing failure reason and control flow are unchanged. This improves diagnosis only; it does not fix WebKit content-process termination. Status: PORTED — NOT VALIDATED; no tests, formatter, analyzer, build or Desktop E2E run.

- **PR #302 — SSE terminal metadata traversal (bounded delta):** source branch `fix/adaptive-chatgpt-sse-capture`, recorded source head `b37533d2c4a7930f6d138ddc7c150f63105609d7`. Compared the source terminal detector with main. Ported only recognition of ordinary `status: finished_successfully` and `end_turn: true` fields nested in provider message envelopes, plus a maximum traversal depth of 32. Existing JSON-patch terminal markers and explicit `data: [DONE]` recognition remain intact. Files: `desktop/lib/services/webview_bridge_service.dart`, `desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart`. Target commits: implementation `d503d05562eeec754b2ca67d0d324a555d2ce3cd`; tests `15258d32bee72fcb262d821a83a9208929b632a6`. Status: PORTED — NOT VALIDATED. Tests were added but not run. The source branch's adaptive 4–8 MiB capture budget was deliberately NOT ported: main retains the established 1 MiB SSE cap, 64 KiB per-field transfer limit, chunked transfer completeness checks, and capture-generation isolation. No new terminal heuristics based on status text, end-turn guesses, or elapsed time were introduced. Remaining follow-up: local focused tests and Desktop E2E after the Workspace visibility slice is validated.
- **PR #302 — Workspace Visibility Verification (bounded cross-layer system):** source branch `fix/adaptive-chatgpt-sse-capture`, source head `b37533d2c4a7930f6d138ddc7c150f63105609d7`. Scope: request-scoped verifier and regression tests; challenge/evidence API; AgentContainer wiring; ExecutionEngine waits for Desktop evidence and independently checks exact read-back content; Desktop service, Workspace Explorer nested-directory/render evidence/polling lifecycle, main request ID wiring; architecture and request-lifecycle docs. Files: `backend/agent/execution/workspace_visibility_verifier.py`, `backend/tests/test_workspace_visibility_verifier.py`, `backend/api/task.py`, `backend/core/agent_container.py`, `backend/agent/execution/execution_engine.py`, `desktop/lib/services/workspace_service.dart`, `desktop/lib/screens/workspace_explorer.dart`, `desktop/lib/main.dart`, `desktop/test/services/workspace_service_test.dart`, `desktop/test/screens/workspace_explorer_test.dart`, `docs/03_ARCHITECTURE_DECISIONS.md`, `docs/protocols/REQUEST_LIFECYCLE.md`, `docs/history/CHANGELOG.md`, `docs/history/BRANCH_MIGRATION_REGISTER.md`, `docs/00_PROJECT_CONTEXT.md`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`. Target commits: `42ea7d90b59eefba5aa676460d7ae7643cd52831`, `d15a6e3ef1e8e534f537f8f3e69a7dcd28a0034a`, `90e5e73398eef0e4ffb1e529f3c2c49f745145df`, `d15d58a9ec91a1c49ea0bb5a604dd6750b8d2b01`, `de03719c94e8f12b614e619aab36f0db7afdbb89`, `282208e5927b3cbf2e89f65d3f831156cd04156c`, `0c7e25564c92ba58150362ce3380717d23795b10`, `220349ebb52005007861e8bd157b1f22fcb925ee`, `0c9fb493fb3353da1caf210b60971df74428ebc0`, `48a6bfc3d803967a00dd9d9645df3abf50373ef4`. Status: PORTED — NOT VALIDATED. Tests are added but not run. Known gaps: challenge state is in-memory; real Desktop timing/lifecycle unverified; Explorer can temporarily navigate to target directories; no API endpoint integration tests. Next: audit remaining PR #302 SSE deltas, then locally validate this full slice before acceptance.

- The following PR #298 and #302 slices were already transferred directly to main. These are code transfers, not acceptance evidence.

- **PR #298 — provider-planning response-shape correction:** implementation and focused tests; commits `0961ada8955a8c4094c36cc3c0dfc4c8633ad7c3`, `e3eeb56d1905f17e147937d29617337e8ad67dbb`. Status: PORTED — NOT VALIDATED.
- **PR #298 — existing-workspace routing and canonical execution intent:** runtime intent integration, TaskRunner, IntentConverter, ExecutionEngine and regression tests; commits `bb9c18abcfada900a0a23afe9879cb04b06e3e4f`, `abbd9d8dcc0d8fc53aaffcafb60f7fd30f0b3a48`, `d883855b7cfd298178700c5d1982c510a3e308ca`, `1ebe6b9df1ae83af731775d4f2ca1f8bd9504009`, `3071b2daf5bb5e85bd453ea3c318fb0c103ded17`, `79df10c6dae633125f65ae4d8a5c5222b62540dd`, `29f7fc2e2437e195714cf3a6a856b98741736a84`, `4a9d7b9344c22878a2441c2f14fd7571bedd274e`. Status: PORTED — NOT VALIDATED; complete existing-workspace flow remains unaccepted.
- **PR #298 — execution test fixture correction:** `backend/tests/test_project_execution_application.py`; commit `b4ba8dc85fc65d3add6a15a8041f448178fc3d0c`. Status: PORTED — NOT VALIDATED.
- **PR #298 — bounded ChatGPT SSE bridge foundation:** `desktop/lib/services/webview_bridge_service.dart` and tests; commits `88ce5f8ad12a909cfecc739de3bb88e8fec1ea65`, `00a9a7be58a434cf37c4edc1dca25e6c380c1c18`, `74bfbd4d40e59d04041170609908404e2f00eeab`. Scope includes bounded 1 MiB capture, generation isolation, chunked transfer, incomplete-transfer rejection and strict planning-envelope extraction. Status: PORTED — NOT VALIDATED; real Desktop E2E pending.
- **PR #302 — fresh Semantic DOM/body-delta fallback:** WebView bridge and focused tests; commits `b76bcbadc16e0abd47cdc7c578934a260b8f5d65`, `efa9a76a4440858f225dbf1ab114fa940173175a`. Status: PORTED — NOT VALIDATED; adaptive 4 MiB capture budget was not ported.
- **PR #302 — explicit SSE terminal marker handling:** WebView bridge; commit `5e44cb51dcc0afcfc499bdd805f133c358fa6202`. Explicit `data: [DONE]` ends capture; status/end-turn heuristics were intentionally excluded. Status: PORTED — NOT VALIDATED.

## Current GitHub comparison snapshot (2026-10-16)

| PR | Head branch | Source head SHA | Declared base | Comparison with main | Decision |
|---|---|---|---|---|
| #298 | fix/existing-workspace-task-admission | 7b14f04bcd34ea92fc9ab8302512925cdf448ea4 | main | Diverged, 207 ahead / 166 behind | Keep open; no wholesale merge |
| #299 | fix/workspace-ui-auto-refresh | 1d378bb4c699c5d94c5be7c15fd3705731ff8816 | #298 branch | Diverged, 82 ahead / 166 behind main | Keep open until unique deltas are reconciled |
| #300 | fix/semantic-admission-verification-operations | 18da74cae6436f1a354657f6683b8abc7e91a390 | #298 branch | Diverged, 103 ahead / 166 behind main | Review remaining semantic slice |
| #301 | fix/phase25-7-semantic-sse-capture-limit | d143a5f8dcb175b663663cf112fdc4e38510d9da | #300 branch | Diverged, 105 ahead / 166 behind main | Do not port obsolete limit |
| #302 | fix/adaptive-chatgpt-sse-capture | b37533d2c4a7930f6d138ddc7c150f63105609d7 | #300 branch | Diverged, 593 ahead / 166 behind main | Split into bounded slices |
| #304 | phase28-product-capability-correctness-acceptance | a8d20e0de93765b55f1e00a144659ac84ed1549d | main | Diverged, 7 ahead / 712 behind main | Targeted docs reconciliation only when gates allow |
| #305 | fix/provider-capability-alias-routing-2026-10-15 | 0a24773588e9f27931ad4626ae06b675a9392592 | main | Diverged, 369 ahead / 166 behind main | Bounded slices already ported; remaining delta not assumed present |

Ahead/behind values are ancestry metadata, not counts of useful unique changes or proof of equivalence. Mergeability metadata is not a safety verdict. No PR/branch was merged, closed, reset, force-pushed or deleted during this audit.

## Validation evidence

- The PORTED entries above have source/target provenance and regression tests, but validation is pending unless a later entry records exact local commands and results.
- No tests, analyzer, formatter, build or Desktop E2E were executed for this inventory update.
- Local execution is required for acceptance; CI alone is insufficient.
- Do not infer Phase 25.7 acceptance, Phase 26 completion or Phase 28 activation from these ports.

## Next migration order

1. Validate the transferred Workspace visibility system locally, including backend API lifecycle and real Desktop render timing; resolve the recorded Explorer navigation UX gap. The bounded PR #302 SSE terminal metadata delta is now ported but NOT VALIDATED.
2. PR #300: reconcile any remaining semantic-admission diagnostics after accounting for the read-back/exact-content/visibility operation slice already ported.
3. PR #298: reconcile remaining existing-workspace admission behavior against current main and the prior PR #305 ports.
4. PR #304: defer Phase 28 contract activation; later reconcile unique documentation without changing gate status.
5. Re-audit remaining unique changes in #299, #301 and #305 before any PR closure decision.

Every future migration entry must include source PR/branch/head SHA, source commits, component boundary, exact files, dependencies, tests added/changed, commands actually run, results, target commit SHA, known gaps and follow-up action.

## 2026-10-16 — PR #298 residual-slice reconciliation (no new code port)

- Re-read the open Draft PR #298 at source head `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` (base `main`) and compared its remaining patches in `backend/agent/runtime/application_intent_integration.py` and `backend/agent/execution/execution_engine.py` with current `main`.
- The canonical execution-intent adaptation, existing-workspace routing, local ActionMapper/ActionProtocol path, and explicit-provider fallback logic are already present in current `main`; transferring the same hunks again would duplicate existing behavior. The existing-workspace flow remains NOT ACCEPTED until the full acceptance/validation gates are met.
- No code commit was warranted by this comparison. PR #298 remains OPEN / Draft / NOT MERGED. No tests, formatter, analyzer, build, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #300 residual semantic-diagnostics reconciliation (no duplicate code)

- Re-read open Draft PR #300 at source head `18da74cae6436f1a354657f6683b8abc7e91a390` and compared the semantic resolver, regression test, and WebView diagnostic slice against current `main`.
- The bounded provider-failure reason/provider diagnostics, field-level semantic rejection diagnostics, verification-operation allowlist and prompt, regression file, and bounded WebKit native-error logging are already present on `main`. No additional unique code hunk was justified; copying the source patches again would duplicate behavior. Older PR documentation text was not copied because it is historical and already represented in the migration ledger.
- PR #300 remains OPEN / Draft / NOT MERGED. No tests, formatter, analyzer, build, or Desktop E2E were run. Status remains PORTED — NOT VALIDATED; Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #305 artifact-capability cluster reviewed; deferred as a unit

- Source PR #305 remains OPEN / Draft / NOT MERGED at head `0a24773588e9f27931ad4626ae06b675a9392592`, base `main`. Reconciled the current source patch inventory against `main`.
- Existing capability aliases, Markdown/plain-text extraction, defensive routing diagnostics, provider capability metadata guards, and bounded provider-planning correction are already ported in prior slices. The scheduler file is byte-identical at current source/main heads.
- The remaining Batch 25.8 artifact-capability cluster is not a safe isolated hunk: `backend/agent/domain/artifact_capability.py` is absent from main and is coupled to `TaskOutputContract.format_id`, production executor pre/post validation, canonical Workspace read-back, ArtifactManager metadata registration/rollback, and format-specific tests/docs. Porting only the new registry or only the contract field would create incomplete or unused behavior; porting the full cluster needs a separate dependency-aware review. Therefore no code was transferred in this pass.
- Preserve canonical ActionProtocol → ActionValidator → ActionExecutor and the shared FileSystemManager/ArtifactManager boundaries. Do not infer binary artifact production is supported; source explicitly keeps binary production fail-closed/text-only pending canonical binary read-back.
- No tests, formatter, analyzer, build, or Desktop E2E were run. PR #305 remains open/Draft; this is a scope decision, not acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #299 and PR #301 residual branch reconciliation

- PR #299 (fix/workspace-ui-auto-refresh, source head 1d378bb4c699c5d94c5be7c15fd3705731ff8816, base fix/existing-workspace-task-admission) remains OPEN / Draft / NOT MERGED. Its refresh-token implementation and widget test are already present on current main; the test file is byte-identical at the compared refs. main has a substantially evolved WorkspaceExplorer, so replacing it with the older source file would regress unrelated functionality. No code was copied.
- PR #301 (fix/phase25-7-semantic-sse-capture-limit, source head d143a5f8dcb175b663663cf112fdc4e38510d9da, base fix/semantic-admission-verification-operations) remains OPEN / Draft / NOT MERGED. Its 256 KiB SSE capture-cap increase is stale and was not ported: current main uses a 1 MiB bounded SSE capture cap, 12 KiB chunks, and a separate 64 KiB network/WebKit payload limit. The source diagnostic hunks also target an older bridge shape; no isolated code hunk was justified without reconciling the evolved request-generation, completeness, and diagnostic paths.
- This is a source comparison and migration decision only. No tests, formatter, analyzer, build, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #305 Markdown extraction delta review (no code ported)

- Re-read the current rules, canonical root context, migration register, and live PR metadata. PR #305 remains OPEN / Draft / unmerged at head `0a24773588e9f27931ad4626ae06b675a9392592`.
- Compared `backend/agent/execution/coding_task_decomposer.py` on main (blob `3f4ae13c6c7dfcee1351f9378b7c8f4d7272e14d`) and PR source (blob `91e1e6bc623ecb6128009f5b39bb151ce363d079`). Main includes the source's Markdown/plain-text generation and structure checks, plus additional literal-content-request exclusion and preserves fenced examples for .md/.txt artifacts rather than stripping their inner fences.
- The source version globally unwraps code fences before format-specific extraction, which can corrupt legitimate fenced examples in documents and lacks main's literal-content guard. Replacing or transplanting this extraction block would regress behavior; no code was ported.
- Related scheduler and execution/semantic files inspected in this pass are byte-identical between main and PR source. No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #305 provider capability-reader robustness review

- Rechecked the live PR set and compared `backend/agent/semantic/nlu.py` on main (blob `d567e793af8f9c7da30bd90a2760da01de20111d`) with PR #305 source (blob `a8cf41072f8d9865a4f64eb84531423d6054e823`). The source guards a missing/non-callable `capabilities` method and non-collection return values; main invokes the method directly.
- No code was ported: treating malformed provider capability metadata as an empty set may silently admit a connected provider with a broken contract into semantic-interpreter selection. A safer change needs an explicit provider contract/failure policy and focused evidence, not just defensive fallback. Capability alias normalization is already present on main.
- Other reviewed provider capability/routing changes are either already represented on main or previously assessed; artifact capability production remains a coupled deferred slice. No tests, formatter, analyzer, build, link checker, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #302 residual patch inventory and PR #304 documentation reconciliation

- Re-read the canonical project rules/context and migration register from `main`; checked live PR metadata. PR #302 remains OPEN / Draft / NOT MERGED at head `b37533d2c4a7930f6d138ddc7c150f63105609d7`; PR #304 remains OPEN / Draft / NOT MERGED at head `a8d20e0de93765b55f1e00a144659ac84ed1549d`.
- Re-reviewed the remaining PR #302 patch inventory. The execution-engine verification integration, request lifecycle/deferred-run ownership, semantic application-intent routing, API evidence handlers, and Desktop/WebView cancellation/lifecycle changes are coupled across trust, request identity, cancellation, and UI evidence boundaries. The verifier implementation on main also retains stricter duplicate-normalized-path rejection than the source. No additional isolated code hunk is safe to transfer from this static review.
- PR #304 is documentation-only Phase 28 registration. Its contract/definition/roadmap registration is already represented on main; Phase 28 remains RESERVED / NOT ACTIVE and must not be activated by this migration pass.
- No code was transferred. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. This is a static reconciliation checkpoint, not validation or acceptance. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #298/#300/#301 residual reconciliation

- Live metadata rechecked: PR #298 is OPEN / Draft / NOT MERGED at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`; PR #300 is OPEN / Draft / NOT MERGED at `18da74cae6436f1a354657f6683b8abc7e91a390`; PR #301 is OPEN / Draft / NOT MERGED at `d143a5f8dcb175b663663cf112fdc4e38510d9da`.
- Compared remaining PR #298/#300 candidate files against `main`. `backend/agent/actions/executor.py`, `backend/agent/domain/task_scheduler.py`, `backend/agent/semantic/intent_converter.py`, `backend/agent/semantic/nlu.py`, and `backend/agent/task_runner.py` are already identical to their reviewed source versions at the inspected refs; no duplicate hunks were copied.
- PR #301 still proposes raising the SSE capture cap from 128 KiB to 256 KiB and includes diagnostic changes against an older bridge baseline. Main already has the 1 MiB bounded capture foundation; the 256 KiB cap is obsolete and remains rejected. Native WebKit error-detail logging was not transplanted because exception details are not proven free of sensitive content.
- No code was transferred in this pass. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. This is a static comparison only; Phase 25.7 remains OPEN / NOT ACCEPTED, Phase 26 BLOCKED, and Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #298/#299/#305 dependency-boundary review

- Re-read canonical rules, root project context, migration register, and live PR metadata from `main`. PR #298, #299, and #305 remain OPEN / Draft / NOT MERGED at heads `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`, `1d378bb4c699c5d94c5be7c15fd3705731ff8816`, and `0a24773588e9f27931ad4626ae06b675a9392592`, respectively.
- PR #299's Workspace refresh behavior and regression test are already represented on main; the source Explorer implementation is older than current main and was not copied over it.
- Rechecked the remaining PR #298/#305 production-path differences. Execution-engine/provider routing and application-intent changes interact with action admission, durable operation intent/outcome reconciliation, verification, and provider-planned routing. The Batch 25.8 artifact-capability changes span a new registry, output-contract format IDs, production executor checks, canonical Workspace read-back, artifact metadata/rollback, and tests. No independent safe hunk was established without introducing partial contract behavior.
- No code was transferred. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only; Phase 25.7 remains OPEN / NOT ACCEPTED, Phase 26 BLOCKED, Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #298 explicit-provider fallback and admitted-intent execution review

- Re-read project rules, root context and register from `main`; PR #298 remains OPEN / Draft / NOT MERGED at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`.
- Inspected its remaining execution-engine and application-intent patches. The source adds direct execution of pre-admitted structured local intents and broadens fallback to an explicitly selected provider when local semantic resolution raises. These changes interact with the admission-to-execution contract, provider selection semantics, action validation, and the existing execution path; the fallback also logs exception text, which is not established as safe for logs. No partial hunk was ported.
- The proposed existing-workspace predicate accepts a bounded operation vocabulary and path strings, but a static patch review alone does not establish full safety across canonical path resolution, symlink/workspace boundaries, action validation, and UI evidence. No code was transferred.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #305 artifact production seam and routing follow-up

- Re-read `MYAGENT_PROJECT_RULES.md`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, and this register from `main`. PR #305 remains OPEN / Draft / NOT MERGED at `0a24773588e9f27931ad4626ae06b675a9392592`.
- Rechecked provider capability/routing diffs: the functional alias matching and routing integration are already present on main; the remaining differences are comments/formatting only. No duplicate or cosmetic code was ported.
- `backend/agent/execution/coding_task_decomposer.py` on main intentionally preserves fenced examples in Markdown and text artifacts; the PR source globally unwraps fenced blocks and can corrupt literal document content. Main was retained.
- The artifact production seam remains incomplete as a coherent vertical slice: source introduces `format_id`, a new capability registry, format validators, executor integration, Workspace read-back/hash checks, and ArtifactManager metadata/rollback. These components depend on each other and the canonical text-only Action/filesystem contract; no subset was copied into production without its complete integration and validation evidence. Binary output remains fail-closed.
- No code was transferred. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #300 semantic-admission and PR #302 visibility/bridge follow-up

- Re-read project rules, updated context, and this register from `main`. PR #300 remains OPEN / Draft / NOT MERGED at `18da74cae6436f1a354657f6683b8abc7e91a390`; PR #302 remains OPEN / Draft / NOT MERGED at `b37533d2c4a7930f6d138ddc7c150f63105609d7`.
- PR #300's `backend/agent/semantic/nlu.py` is byte-identical to main (`d567e793af8f9c7da30bd90a2760da01de20111d)); no transfer needed. Its dependency normalization and additional semantic operation kinds are already present on main. Native WebView error-detail logging was not ported because bounded exception details are not proven free of sensitive content.
- PR #302's workspace scan endpoint is byte-identical to main (`a200cdace475b698358318b947175b7140de98e4`). The visibility verifier source collapses duplicate expected paths into a set before validating count; main retains stricter duplicate-path rejection. The source task endpoint also lacks main's request-terminal guards on evidence handling. No source hunk was transferred.
- Remaining PR #302 bridge changes are lifecycle/request-correlation coupled; no safe isolated code change was established in this review. No code was transferred.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — PR #298/#299 live residual review checkpoint

- Re-read `MYAGENT_PROJECT_RULES.md`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, and this register from `main`. Live GitHub metadata confirms PR #298 remains OPEN / Draft / NOT MERGED at head `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` (37 files); PR #299 remains OPEN / Draft / NOT MERGED at head `1d378bb4c699c5d94c5be7c15fd3705731ff8816` (6 files).
- PR #299's task-terminal Workspace rescan, refresh-token signal, and widget regression test are already represented on `main`. Its source `WorkspaceExplorer` is older than current main, so no stale overwrite or duplicate test was copied.
- Re-reviewed PR #298's remaining admission/execution/planning changes. Direct admitted-intent execution, explicit-provider fallback, existing-workspace routing, provider planning correction and canonical Action path cross semantic admission, provider selection, durable execution/verification and Workspace safety. The fallback's exception-text logging is not established as privacy-safe, and static source review does not prove canonical path/symlink and UI-evidence gates. No isolated new hunk was justified; no code was transferred.
- Static reconciliation only. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. PR #298 and #299 remain OPEN / Draft / NOT MERGED. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #304/#305 final documentation and artifact-boundary recheck

- Rechecked live open PR inventory and source patches. Open Draft PRs observed: #298, #299, #300, #301, #302, #304 and #305; all remain unmerged at their checked heads. No additional open PR was returned by the repository search.
- PR #304's Phase 28 contract, definition, roadmap registration, and NOT RUN validation record are already present on main. No duplicate documentation was copied; Phase 28 remains RESERVED / NOT ACTIVE and its activation gate is unchanged.
- PR #305's remaining artifact-capability implementation still spans the registry, output contract, production executor, canonical Workspace read-back/hash verification, artifact metadata/rollback, and associated regression tests. No complete, independently safe slice was identified; binary production remains fail-closed. Existing Markdown behavior on main continues to preserve fenced literal examples.
- No code was transferred in this pass. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302 terminal-status and SSE boundary recheck

- Re-read `MYAGENT_PROJECT_RULES.md`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, and this register from `main`; rechecked live open PR metadata and the current PR #302 patch. PR #302 remains OPEN / Draft / NOT MERGED at head `b37533d2c4a7930f6d138ddc7c150f63105609d7`.
- `desktop/lib/services/task_service.dart` on main (`01c81e80be0ba29983df3c865fc82eb2bf916aca`) already recognizes `intelligence_proposed`, `clarify`, and `rejected` as terminal states; the validation log records the bounded port (`ba9423a19227249fb9ed4d0363c6d97506b710a4`). No duplicate change was copied.
- `desktop/lib/services/webview_bridge_service.dart` on main (`c529c60ff66d05decb34ab07ad73b0480a7d3137`) already has the 1 MiB bounded SSE capture limit and explicit `[DONE]` detection. PR #302's adaptive cap and broad terminal heuristics were not copied because request-generation ownership, completion evidence, cancellation and late-result behavior are coupled. The source bridge-server cancellation reason rename was not copied without confirming all consumers and compatibility expectations.
- Remaining PR #302 changes still cross execution verification, request terminal-state guards, deferred-run ownership, semantic routing and WebView lifecycle/cancellation. No further isolated safe hunk was justified; no code was transferred.
- Static review only. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #298 scheduler and provider-planning residual audit

- Re-read project rules, root context and this register from `main`; refreshed live metadata and patches. PR #298 remains OPEN / Draft / NOT MERGED at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`; GitHub currently reports it non-mergeable.
- Verified `backend/agent/domain/task_scheduler.py` and `backend/tests/test_task_scheduler.py` are byte-identical between `main` and the PR head (blob SHAs `bf933a8212c7560bf87468b9df8cdc2d3714f7f3` and `fa03845916e43942e222f8821189afc8d63d00dd`). The scheduler resume/checkpoint changes are already present; no duplicate transfer.
- Re-inspected provider planning and execution patches. The planning correction sends truncated raw exception text (up to 240 characters) back to the provider; this is not established as free of user/provider data, while main's correction path deliberately bounds feedback to safer metadata. The explicit-provider fallback logs exception text and bypasses the fail-closed semantic path on broad failures. The local admitted-intent execution and semantic parameter/content normalization changes are coupled to admission, canonical Action validation, Workspace boundaries and verification; no isolated safe hunk was established.
- No code was transferred. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only; Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #300/#301 semantic diagnostics and capture-cap audit

- Re-read `MYAGENT_PROJECT_RULES.md`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, and this register from `main`; refreshed live PR metadata and patches. PR #300 remains OPEN / Draft / NOT MERGED at `18da74cae6436f1a354657f6683b8abc7e91a390`; PR #301 remains OPEN / Draft / NOT MERGED at `d143a5f8dcb175b663663cf112fdc4e38510d9da`.
- `backend/agent/semantic/nlu.py` at main and PR #300 is byte-identical (SHA `d567e793af8f9c7da30bd90a2760da01de20111d`); the main resolver already includes `read_file`, `verify_file_content`, `verify_workspace_ui_visibility`, and `report_operation_results`. The regression-test path also already exists on main, so no duplicate file was copied.
- PR #300's native WebKit diagnostic serializes `PlatformException` code/message/details. Although truncated, those fields are not proven free of sensitive or page-derived content; the diagnostic-only logging change was not ported. A WebKit process termination remains a reported failure, not a validated recovery.
- PR #301 changes the capture limit to 256 KiB, while main currently uses a 1 MiB cap and explicit `[DONE]` detection. The source patch therefore does not provide a safe improvement over main and was not copied.
- No code was transferred. Static review only; no tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302/#305 bounded residual review

- Re-read the canonical rules, root context and migration register from `main`; refreshed live metadata and patches. PR #302 remains OPEN / Draft / NOT MERGED at `b37533d2c4a7930f6d138ddc7c150f63105609d7`; PR #305 remains OPEN / Draft / NOT MERGED at `0a24773588e9f27931ad4626ae06b675a9392592`. GitHub reports #305 non-mergeable at the checked head.
- PR #302's remaining edits are coupled across deferred task ownership/cancellation, semantic admission and late-result handling, Workspace visibility evidence, API terminal guards, and WebView request lifecycle. Previously ported visibility verification, bounded workspace scan, and terminal-status/SSE behavior must not be overwritten with older or less defensive source variants. No additional isolated safe code hunk was established.
- PR #305's remaining artifact-capability slice spans registry/output contract, production executor wiring, canonical Workspace read-back/hash verification, ArtifactManager registration/rollback and regression coverage. The source changes are not a self-contained safe transfer; binary production must remain fail-closed, and existing Markdown extraction on main must continue preserving fenced literal examples. No additional code was transferred.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #299/#304 refresh-path and Phase 28 audit

- Refreshed live PR metadata/patches after re-reading canonical project rules, root context and this register from `main`. PR #299 remains OPEN / Draft / NOT MERGED at `1d378bb4c699c5d94c5be7c15fd3705731ff8816`; PR #304 remains OPEN / Draft / NOT MERGED at `a8d20e0de93765b55f1e00a144659ac84ed1549d`. GitHub reports both non-mergeable at the checked heads.
- PR #299's refresh test already exists byte-identically on main (`desktop/test/screens/workspace_explorer_refresh_test.dart`, blob SHA `e5fb59b1bf287d4feae159de86e8c0df4d91643f`). The current main already has the task-terminal refresh token and sidebar refresh path. The older source `WorkspaceExplorer` lacks main's load-generation/race protection and structured refresh behavior; do not overwrite main with the older version. No code was copied.
- PR #304's Phase 28 contract and definition documents are already byte-identical on main (blob SHAs `c1da3f954d8a27e89e5d5c0d836c9794e4d3fa4b` and `622170a8bcf4d562849064679b2c964bc5bfb54a`). Phase 28 remains RESERVED / NOT ACTIVE; no duplicate docs were copied.
- No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Static review only. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #298/#300 execution and semantic-boundary audit

- Re-read canonical rules/context/register from `main` and refreshed live metadata/patches. PR #298 remains OPEN / Draft / NOT MERGED at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`; PR #300 remains OPEN / Draft / NOT MERGED at `18da74cae6436f1a354657f6683b8abc7e91a390`. GitHub reports both non-mergeable at the checked heads.
- PR #298 scheduler implementation and regression test are byte-identical to main (blobs `bf933a8212c7560bf87468b9df8cdc2d3714f7f3` and `fa03845916e43942e222f8821189afc8d63d00dd`). The defensive ActionExecutor validation log change is also already present identically on main (`6eb9dec55382d7b7d94b8e49eec73695d43dec90`).
- Main's provider-planning correction path is safer than the source variant: it sends only the exception type, bounded to 120 characters, rather than raw exception text, and already has privacy-safe lifecycle diagnostics. Do not copy the source's raw error feedback. Remaining admitted-intent execution, semantic parameter/path normalization and provider-action reconciliation cross Action validation, Workspace boundaries, planning contracts and verification; no isolated safe code hunk was established.
- PR #300's semantic resolver already has the verification operation guidance and allowed operation names on main; `backend/agent/semantic/nlu.py` has main blob `d567e793af8f9c7da30bd90a2760da01de20111d`, and the relevant regression-test path is already present. Native WebKit `PlatformException` code/message/details logging remains unported because page-derived/native details are not proven free of sensitive content; it is diagnostics, not a fix for process termination.
- No code was transferred. No tests, formatter, analyzer, build, link checker, CI, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

---

## 2026-10-16 — PR #305 artifact capability contract completeness review

- Re-read the live project rules, root context, migration register, and PR metadata. PRs #298, #299, #300, #301, #302, #304, and #305 remain OPEN / Draft / NOT MERGED; the live open-PR search returned the same seven PRs.
- Deepened the static review of PR #305's artifact registry and its production/verification consumers. The new registry currently registers validators and extension mappings, not producer adapters; `ArtifactRequirement.acceptance_checks` is validated for syntax/uniqueness but no consumer evaluates those checks. The design contract calls for producer capability/modality eligibility and explicit requirement-specific semantic acceptance predicates, so the implementation does not yet satisfy the full Phase 25 Batch 25.8 contract.
- The implementation is also text-only end-to-end: the provider contract returns `str`, canonical create/write Actions require text, ZIP is only structurally validated as bytes in the registry and cannot be produced/read back by the current Workspace path. The PR's own definition correctly says binary production remains unsupported; therefore ZIP registration must not be interpreted as an end-to-end binary capability.
- This reinforces the existing no-partial-port decision: the registry, TaskOutputContract format binding, both generic and production executor paths, shared secure filesystem read-back, artifact metadata/rollback, producer decomposition, and acceptance evidence must be reconciled as one bounded architectural batch. Do not port the validator registry alone or claim the broader producer/verification contract is complete.
- Outcome: no code port; no PR merged/closed; no branch deleted/created; no destructive Git operation. Static source inspection only; no tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — PR #302 WebKit process-recovery and lifecycle-boundary audit

- Rechecked live PR #302 and compared its WebView runtime files against `main`. The PR adds a `webContentProcessTerminated` handler, invalidates the matching controller using controller identity and lifecycle generation, advances the generation so Flutter creates a new `AIWebView` State, and reconnects the provider through `ProviderRuntime`. Main currently has no equivalent process-termination recovery path.
- Follow-up static tracing resolves the earlier initial-load concern: `buildView()` calls `_startLoading()`, which adds the provider to `_createdProviders` synchronously and does not notify listeners on that path. Therefore `needsRuntimeRebuild()` does not become true from ordinary initial loading alone. The remaining acceptance gap is that current tests cover manager transitions, not the complete `ProviderRuntime`/Widget lifecycle or real WebKit process termination/recovery.
- This remains a multi-file runtime-resilience slice across `ai_webview.dart`, `ai_webview_manager.dart`, and `provider_runtime.dart`, plus focused lifecycle tests. No code port is accepted without the required local Flutter validation and lifecycle evidence.
- Deferred-task cancellation remains coupled to RequestWorker cancellation, RequestStateManager terminal-state integrity, and late-result guards; no isolated backend hunk was accepted. The same PR’s network/SSE capture and semantic fallback changes remain a separate coupled transport/admission slice.
- Outcome: no code port; no PR merged/closed; no branch deleted/created; no destructive Git operation. Static source inspection only. No tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

- Additional contract check: PR #302 changes the `POST /cancel` inactive-request reason from `request_not_active` to `cancellation_not_registered`, but `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md` still specifies `request_not_active`. Do not port this one-line change independently; first reconcile the HTTP contract, backend/Desktop consumers, and regression expectations. No code was changed for this finding.


## 2026-10-16 — PR #301 safe SSE diagnostic subset port

- Reviewed PR #301's exact two-file patch against current `main`. The 256 KiB capture-cap change was rejected: main intentionally retains its existing 1 MiB cap, and the PR's smaller value is not supported by evidence as a fix.
- Ported only the bounded, content-free diagnostics subset to main: semantic-admission diagnostics now inspect the `semantic_sse` capture and its matching `semantic_sse_complete` flag (rather than reporting the unrelated latest-SSE fields), and diagnostic metadata includes `at_capture_limit`. Added a regression assertion for the new metadata field while preserving the existing 1 MiB cap expectation.
- Commits: implementation `5a2986e6c37dad4b5d59c25df2bb3b5c4e97074b`; test `193c10fb5978ad19534c60554e53445eb1b5628a`.
- Read-back verified on main: implementation blob `e5d7afbd6eca35e0b6852f766e818bb2b8a8ba28`; test blob `19a25636d7eafec404b37352615b3fbae3dbb7a9`.
- Validation is static only. No tests, formatter, analyzer, build, CI, or Desktop E2E were run. The test assertion is added but NOT RUN. This does not establish Phase 25.7 acceptance; Phase 25.7 remains OPEN / NOT ACCEPTED, Phase 26 BLOCKED, and Phase 28 RESERVED / NOT ACTIVE.



## 2026-10-16 — PR #299/#300 exact main read-back and regression-scope review

- Rechecked live PR metadata and exact changed-file patches for #299 and #300 against current `main`. Both remain OPEN / Draft / NOT MERGED; #299 head is `1d378bb4c699c5d94c5be7c15fd3705731ff8816` and #300 head is `18da74cae6436f1a354657f6683b8abc7e91a390`. Their target is PR #298's branch, not `main`, so neither is eligible for direct whole-branch merge.
- PR #299's implementation and refresh widget test are already on `main`: `desktop/lib/main.dart` blob `c4b7d071caea2a61d6912b476acee4eba8daa5f9`, `desktop/lib/screens/workspace_explorer.dart` blob `7486805126d787dc1357774b4f6576ea554ba33a`, and `desktop/test/screens/workspace_explorer_refresh_test.dart` blob `e5fb59b1bf287d4feae159de86e8c0df4d91643f`. Main's explorer additionally has load-generation protection and request-scoped visibility polling; no duplicate or older refresh code should be copied.
- PR #300's semantic-admission implementation and regression test are already on `main`: `backend/agent/semantic/nlu.py` blob `d567e793af8f9c7da30bd90a2760da01de20111d` and `backend/tests/test_semantic_admission_verification_operations.py` blob `16b33cadf27aa34342a1aa9f7c4cdbb76be7c121`. The verification operation allowlist, non-negative integer dependency normalization, bounded provider failure reason, nine-step semantic graph test, and dependency diagnostics do not need another transfer.
- The PR #300 native WebKit error-detail logging is also present in current `desktop/lib/services/webview_bridge_service.dart` (blob `e5d7afbd6eca35e0b6852f766e818bb2b8a8ba28`). Its bounded exception message/details are not proof of sensitive-content exclusion and do not resolve WebKit process termination. Do not expand this diagnostic path or treat it as runtime recovery evidence without a privacy-safe contract and local reproduction.
- Review note: the current dependency “rejects boolean and negative indexes” test asserts the diagnostic helper's classification, rather than directly asserting canonicalization rejects those payloads. This is a potential test-strengthening follow-up, not a missing PR migration slice; it was not changed here.
- Outcome: no code port, no PR merge/close, no branch creation/deletion, and no destructive Git operation. Static source/patch inspection and main read-back only. No tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Live migration disposition against main `12333abeaccc9f99e7f4835cad58b6db1d05904a`

This is the current audit snapshot for the migration decision. The SHA above is the observed `main` HEAD before this documentation update; do not treat it as the resulting HEAD after these documentation commits. Live PR metadata was fetched directly from GitHub API. Ahead/behind counts below describe commit-history divergence, not capability completeness. No tests, formatter, analyzer, build, link checker, CI/GitHub Actions, or Desktop E2E were run.

| PR | Live state | Reviewed head SHA | Compare to audit-start main | Capability disposition | PR/ref action |
|---|---|---|---|---|---|
| #298 `fix/existing-workspace-task-admission` | OPEN, unmerged, non-mergeable | `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | 207 ahead / 441 behind; 37 compared files | Existing-workspace admission and selected intent/action-path capabilities are represented on main, but the remaining diff includes provider planning, scheduler, execution engine, application-intent integration, semantic conversion, and Desktop bridge behavior/tests. No complete dependency-safe residual slice was established in this pass. | KEEP OPEN. Do not merge the divergent branch or close the PR. Preserve branch ref. |
| #299 `fix/workspace-ui-auto-refresh` | CLOSED, unmerged | `1d378bb4c699c5d94c5be7c15fd3705731ff8816` | Not re-compared for this pass; previous exact main read-back recorded above | Workspace refresh behavior and its regression test are on main; current explorer includes additional load-generation/race protections. Do not copy the older implementation over main. | Already closed; no further close action. Preserve ref because it is stacked on #298. |
| #300 `fix/semantic-admission-verification-operations` | CLOSED, unmerged | `18da74cae6436f1a354657f6683b8abc7e91a390` | Not re-compared for this pass; previous exact main read-back recorded above | Reviewed semantic verification operations, dependency normalization, bounded failure diagnostics, and regression coverage are present on main. | Already closed; no further close action. Preserve ref because #302 is stacked on it. |
| #301 `fix/phase25-7-semantic-sse-capture-limit` | CLOSED, unmerged | `d143a5f8dcb175b663663cf112fdc4e38510d9da` | Not re-compared for this pass; previous exact main read-back recorded above | Safe capture diagnostics are represented on main. Its proposed 256 KiB limit is superseded; main keeps the finite 1 MiB limit. | Already closed; no further close action. Preserve ref because stacked history depends on it. |
| #302 `fix/adaptive-chatgpt-sse-capture` | OPEN, unmerged | `b37533d2c4a7930f6d138ddc7c150f63105609d7` | 593 ahead / 441 behind; 51 compared files | Remaining scope is cross-cutting: adaptive capture and terminal detection, request/cancellation lifecycle, semantic fallback freshness, and WebKit process recovery. The inactive-cancellation reason differs from the current Desktop bridge contract (`cancellation_not_registered` vs `request_not_active`). Main has no equivalent WebKit process-termination recovery path. | KEEP OPEN. Reconcile lifecycle/consumer contracts and transfer only dependency-complete slices. Preserve ref. |
| #304 `phase28-product-capability-correctness-acceptance` | CLOSED, unmerged | `a8d20e0de93765b55f1e00a144659ac84ed1549d` | 7 ahead / 987 behind; 7 compared files | Documentation-only Phase 28 definition and product-capability acceptance contract are recorded on main; Phase 28 remains RESERVED / NOT ACTIVE. This disposition does not mean Phase 28 is accepted or activated. | Already closed; no further close action. Preserve ref pending explicit history/dependency audit. |
| #305 `fix/provider-capability-alias-routing-2026-10-15` | OPEN, unmerged, non-mergeable | `0a24773588e9f27931ad4626ae06b675a9392592` | 369 ahead / 441 behind; 65 compared files | Alias routing, extension-aware Markdown/plain-text extraction, canonical output contract/executor foundations, and the side-effect-free artifact format registry with focused tests are present in main. Still not proven complete: format-bound contract enforcement in production, producer capability/semantic acceptance enforcement, secure Workspace read-back, concurrency-safe prior-state compare/commit, and ArtifactManager registration/failure semantics. The branch’s post-mutation read-back failure behavior is not safe to port as-is; blind rollback can overwrite intervening user changes. The registry's ZIP validation does not make end-to-end binary production supported. | KEEP OPEN. Do not close until the entire production mutation/verification/registration boundary is safely integrated and reviewed. Preserve ref; #306 is stacked on this branch. |
| #306 `fix/execution-response-contract-2026-10-15` | CLOSED, merged into #305 (not main) | `f14989b4676315c800b068bb76baca897807225c` | Not separately re-compared for this pass | The reviewed bounded canonical execution-response gate, invalid-response rejection before completion, regression cases, and Desktop bridge contract are represented on main. This is a capability-level disposition, not a claim that all branch ancestry is in main. | Already closed/merged; no further close action. Preserve ref until stacked-history audit permits deletion. |

### Final decision for this audit

- **No PR is newly closed by this pass.** #299, #300, #301, #304, and #306 were already closed; the current open PRs #298, #302, and #305 still have untransferred or unreconciled production scope.
- **No branch ref is deleted.** PR closure and Git ref deletion are separate decisions; the closed branches remain useful as stacked-history bases or provenance.
- The artifact registry/test slice previously transferred from #305 remains in main (commits `9e7433274448e15508ff476a87d5bb34951a91e4` and `85395cc7c6264976803a814ebe2abe325697f319`). It is a foundation, not the full Artifact Transaction.
- No runtime code was changed in this audit because no additional production slice could be proven dependency-complete and safe to transfer without resolving concurrency, rollback, and registration semantics.
- Validation remains static only. Tests and all other prohibited validation commands were NOT RUN. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.


## 2026-10-16 — Follow-up live audit against `main` `11d75f4febd60f5de7411e24828a8a5f47285ce9`

This follow-up re-read live PR metadata and compared the three open migration branches against the then-current `main`. Counts are Git-history divergence only. No tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions, or Desktop E2E were run.

| PR | Live state / head | Current compare | Remaining capability decision | Close decision |
|---|---|---|---|---|
| #298 `fix/existing-workspace-task-admission` | OPEN; `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | 207 ahead / 444 behind; 37 files | Changed files span provider planning, scheduler, execution engine, intent integration, ActionExecutor diagnostics, Desktop bridge and tests. Existing-workspace admission is represented on main, but this cross-layer remainder is not a dependency-complete safe slice based on current evidence. | KEEP OPEN; no merge/close. |
| #302 `fix/adaptive-chatgpt-sse-capture` | OPEN; `b37533d2c4a7930f6d138ddc7c150f63105609d7` | 593 ahead / 444 behind; 51 files | Diff spans execution engine, task runner/API, workspace visibility verification, cancellation/request lifecycle, Desktop WebView/SSE bridge, recovery and tests. This is not only an adaptive byte-budget patch; request lifecycle and UI/runtime behavior are coupled. | KEEP OPEN; no merge/close. |
| #305 `fix/provider-capability-alias-routing-2026-10-15` | OPEN; `0a24773588e9f27931ad4626ae06b675a9392592` | 369 ahead / 444 behind; 65 files | Alias routing, extension-aware text extraction, output-contract foundations and artifact registry/test slice are represented on main. The production mutation/read-back/ArtifactManager registration transaction remains incomplete; no concurrency-safe conditional publication/rollback contract has been established. | KEEP OPEN; no merge/close. |

### Closure and branch-ref disposition

- No currently open PR in this migration set has been proven to have its entire intended capability scope transferred or formally superseded. Do not close #298, #302, or #305.
- #299, #300, #301 and #304 are already CLOSED / UNMERGED; #306 is already CLOSED / MERGED into #305, not main. Their capability-level dispositions remain as recorded in the preceding audit section. No additional close operation is needed.
- No branch refs were deleted. Closed PRs and branch refs are separate; the stacked-history branches remain preserved until their dependencies/provenance are explicitly audited.
- This follow-up found no independent runtime patch that could be safely transplanted without copying a larger cross-layer diff or weakening current contracts. No runtime code changed.
- Validation was NOT RUN under project restrictions. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.


## 2026-10-16 — File-level reconciliation of already-present capabilities

This pass inspected exact live file contents on `main` against the open branch heads. The following are **file/capability-level matches**, not proof that the whole PR is complete:

- **#298:** `backend/agent/domain/task_scheduler.py` and `backend/tests/test_task_scheduler.py` have identical Git blob SHAs on `main` and `fix/existing-workspace-task-admission` (`bf933a8212c7560bf87468b9df8cdc2d3714f7f3`, `fa03845916e43942e222f8821189afc8d63d00dd`). Do not copy these files again. Provider planning, execution, application integration, and Desktop bridge remain divergent.
- **#302:** `desktop/lib/screens/workspace_explorer.dart` and `desktop/test/screens/workspace_explorer_test.dart` have identical Git blob SHAs on `main` and `fix/adaptive-chatgpt-sse-capture` (`7486805126d787dc1357774b4f6576ea554ba33a`, `b93227429d522328a704d948285e8eea31db6497`). Do not copy these files again. `desktop/lib/services/webview_bridge_service.dart`, its tests, execution engine, request lifecycle, and visibility verification still differ.
- **#305:** `backend/agent/domain/artifact_capability.py` has identical blob SHA on `main` and the branch (`53c8805b8f09fb44d1206e4063b6b8de933dce95`). Provider routing source lines also match line-for-line despite a different blob SHA. Do not reapply the alias/registry slice. `backend/agent/execution/coding_task_decomposer.py` on main additionally preserves Markdown/plain-text document fences; the older branch version lacks that guard and must not overwrite main. The output-contract executor and SoftwareFactory registration code still diverge and require a complete, concurrency-safe transaction design before any transfer.
- **PR disposition:** these exact file matches close only those scoped sub-capabilities. None proves every intended capability and dependency in #298, #302, or #305 has landed or been formally superseded. Keep all three PRs OPEN. #299/#300/#301/#304 remain already CLOSED/UNMERGED; #306 remains already CLOSED/MERGED into #305, not main. No PR state or branch ref was changed.
- **Validation:** no tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Disposition review for closed PRs and remaining migration scope

### Capability disposition

- **#299 `fix/workspace-ui-auto-refresh`: capability superseded on `main`.** Its regression test `desktop/test/screens/workspace_explorer_refresh_test.dart` is byte-for-byte identical on the branch and `main` (blob `e5fb59b1bf287d4feae159de86e8c0df4d91643f`). The branch's older `desktop/lib/main.dart` and `workspace_explorer.dart` differ from `main`; do not restore those versions. The current `main` Workspace Explorer is the newer implementation and its dedicated refresh test is already present. PR is already CLOSED / UNMERGED. Mark the feature as superseded/transferred at capability level, not as a merged PR.
- **#304 `phase28-product-capability-correctness-acceptance`: documentation capability present on `main`.** The Phase 28 definition and acceptance contract have exact matching blob SHAs on the branch and `main` (`622170a8bcf4d562849064679b2c964bc5bfb54a`, `c1da3f954d8a27e89e5d5c0d836c9794e4d3fa4b`). Phase 28 remains RESERVED / NOT ACTIVE. PR is already CLOSED / UNMERGED; capability disposition is superseded/transferred at file level, not a merged PR.
- **#300 and #301:** remain CLOSED / UNMERGED. Their reviewed semantic verification and SSE capture proposals are represented or superseded by newer main behavior as described in the preceding audit; the older #301 256 KiB capture-limit patch must not replace the current 1 MiB policy.
- **#306:** remains CLOSED / MERGED into #305, not main. The execution-response contract capability is represented on main, but this does not mean #305's entire ancestry is complete.
- **#298, #302, #305:** remain OPEN. File-level checks found already-present slices, but their remaining cross-layer scope is still incomplete. Do not merge or close them.

### Branch-ref cleanup

No branch ref was deleted. The available GitHub connector exposes PR close/update and read operations but no branch-ref deletion action in this session; do not claim the refs were deleted. PRs #299/#300/#301/#304/#306 are already closed in GitHub. Preserve branch refs unless an authorized deletion path and dependency audit are available; never delete stacked-history refs merely because their PR is closed.

### Validation and phase gates

No tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions, or Desktop E2E were run. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.


## 2026-10-16 — Final live disposition snapshot (main fe8accc89a2f21c9d2dd680f49a5cd89b48ea1e8)

Live GitHub metadata and compare endpoints were re-read for PRs #298–#306 in this migration set. These counts are current Git-history divergence against `main`, not a count of missing features.

| PR | Live state | Head branch / SHA | Compare against main | Decision |
|---|---|---|---|---|
| #298 | OPEN, not merged; GitHub reports non-mergeable | `fix/existing-workspace-task-admission` / `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | DIVERGED; 207 ahead, 453 behind; 37 files | KEEP OPEN. Existing-workspace admission and scheduler slices are already present, but provider planning, execution, application integration, diagnostics, Desktop bridge and tests are not proven complete as an independent safe patch. |
| #299 | CLOSED, not merged | `fix/workspace-ui-auto-refresh` / `1d378bb4c699c5d94c5be7c15fd3705731ff8816` | Stacked on #298 | PR already closed. Refresh test is identical on main; old UI implementation is superseded. Capability disposition: PRESENT/SUPERSEDED, not merged. |
| #300 | CLOSED, not merged | `fix/semantic-admission-verification-operations` / `18da74cae6436f1a354657f6683b8abc7e91a390` | Stacked on #298 | PR already closed. Reviewed operation/diagnostic capability is present or superseded by current main behavior; do not transplant its old branch snapshot wholesale. |
| #301 | CLOSED, not merged | `fix/phase25-7-semantic-sse-capture-limit` / `d143a5f8dcb175b663663cf112fdc4e38510d9da` | Stacked on #300 | PR already closed. Its 256 KiB capture-limit proposal is superseded by the current main policy; do not restore it. |
| #302 | OPEN, not merged; GitHub reports mergeable to its current non-main base | `fix/adaptive-chatgpt-sse-capture` / `b37533d2c4a7930f6d138ddc7c150f63105609d7` | DIVERGED from main; 593 ahead, 453 behind; 51 files | KEEP OPEN. The PR is stacked on closed #300, and the remainder spans capture, cancellation/request lifecycle, execution engine, visibility verification, WebKit recovery and Desktop integration. Do not merge to main directly. |
| #304 | CLOSED, not merged | `phase28-product-capability-correctness-acceptance` / `a8d20e0de93765b55f1e00a144659ac84ed1549d` | Documentation branch | PR already closed. Phase 28 definition and acceptance contract match main exactly; capability present. Phase 28 remains RESERVED / NOT ACTIVE. |
| #305 | OPEN, not merged; GitHub reports non-mergeable | `fix/provider-capability-alias-routing-2026-10-15` / `0a24773588e9f27931ad4626ae06b675a9392592` | DIVERGED; 369 ahead, 453 behind; 65 files | KEEP OPEN. Routing/registry foundations are present. Output contract format binding and safe publication/read-back/ArtifactManager registration transaction remain incomplete. |
| #306 | CLOSED, merged into #305 (not main) | `fix/execution-response-contract-2026-10-15` / `f14989b4676315c800b068bb76baca897807225c` | Base is #305 branch | PR already closed and merged to a non-main base. Its canonical execution-response gate is represented on main; this does not complete #305. |

### Final disposition for this migration pass

- **No open PR is eligible for closure**: #298, #302 and #305 each retain untransferred cross-layer capability or unresolved acceptance invariants. Closing any now would falsely imply completion.
- **Closed PRs stay closed**: #299, #300, #301, #304 and #306 already have their correct GitHub PR states. Their capability-level status is recorded above; closing a PR does not delete its source branch ref.
- **No branch ref was deleted or force-updated.** This connector session exposes branch creation/ref update but no branch deletion operation. Do not emulate deletion by moving refs or rewriting history. Preserve stacked refs until an authorized delete path and dependency audit are available.
- **No additional runtime code was transferred in this pass.** The remaining candidate changes were rechecked against current main and still require either a broader cross-layer reconciliation or the concurrency-safe artifact transaction contract; a partial transplant would risk incorrect completion reporting or overwrite/rollback races.
- **Validation:** tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions and Desktop E2E were NOT RUN, in accordance with project restrictions. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Isolated WebKit recovery slice migrated

### Transfer completed

- **PR #307** — [Recover provider WebViews after WebKit termination](https://github.com/MiladShzDev/workflow/pull/307): **CLOSED / MERGED** into `main` at `169121aed7c2b5fd74b227bb8715bf9003ff8cde`.
- The PR was cut from the current `main` and transferred only the isolated WebKit content-process recovery capability from the stacked #302 work. It changes four files: `desktop/lib/webviews/ai_webview.dart`, `desktop/lib/webviews/ai_webview_manager.dart`, `desktop/lib/webviews/provider_runtime.dart`, and `desktop/test/webviews/ai_webview_manager_test.dart`.
- The change detects WebKit process termination, invalidates only the matching controller generation, rebuilds the hidden provider WebView, and rejects stale termination callbacks that could tear down a replacement controller. All four files were read back from GitHub after writes; the focused PR compare showed exactly these four files.
- PR #307 is already closed by merge. The source branch ref was not deleted because this connector does not expose branch deletion. This transfer does **not** mean the whole source PR #302 is complete.

### Current open-PR snapshot against main `169121aed7c2b5fd74b227bb8715bf9003ff8cde`

| PR | State | Compare against current main | Decision |
|---|---|---|---|
| #298 | OPEN, not merged, non-mergeable | DIVERGED; 207 ahead, 457 behind; 37 files | KEEP OPEN; provider planning/execution/application/diagnostics/Desktop scope remains cross-layer. |
| #302 | OPEN, not merged; stacked on closed #300 | DIVERGED; 593 ahead, 457 behind; 51 files | KEEP OPEN; WebKit recovery slice is now on main via #307, but adaptive SSE, request/cancellation lifecycle, visibility verification and remaining Desktop bridge/runtime changes are not fully reconciled. Do not merge this stacked branch wholesale. |
| #305 | OPEN, not merged, non-mergeable | DIVERGED; 369 ahead, 457 behind; 65 files | KEEP OPEN; format-bound contract enforcement and concurrency-safe artifact publication/read-back/registration remain incomplete. |

Ahead/behind figures describe Git history, not the number of missing features. No remaining open PR has its full intended capability scope migrated or formally superseded. Closed PRs #299/#300/#301/#304 remain closed; #306 remains merged into #305, not main.

### Validation and cleanup

- Tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions and Desktop E2E were **NOT RUN** per project restrictions.
- No branch refs were deleted or force-updated. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Live reconciliation against current main b7cb344ae728605ca6436a41cbf4a24096af394a (NOT VALIDATED)

### Live GitHub evidence

- Audit baseline: `main` HEAD `b7cb344ae728605ca6436a41cbf4a24096af394a`, fetched from the live branch ref before documentation updates.
- #298 `fix/existing-workspace-task-admission`: OPEN, unmerged, draft, non-mergeable; head `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`; compare is DIVERGED, 207 ahead / 490 behind, merge base `e7b21f2c3861d96d501c3af6f8fcbf13b2c8f252`. The current diff still spans provider planning, execution engine, application-intent integration, semantic intent conversion, TaskRunner, Desktop bridge, and dependent tests. Output-contract-related test changes depend on runtime/data-contract changes in the same branch; no independent safe slice was proven in this review. **Disposition: Partially migrated / unresolved; KEEP PR OPEN.**
- #302 `fix/adaptive-chatgpt-sse-capture`: OPEN, unmerged, draft; base is stacked branch `fix/semantic-admission-verification-operations`, head `b37533d2c4a7930f6d138ddc7c150f63105609d7`; compare to main is DIVERGED, 593 ahead / 490 behind, merge base `e7b21f2c3861d96d501c3af6f8fcbf13b2c8f252`. The branch still combines adaptive SSE capture, terminal-marker handling, semantic fallback, TaskRunner deferred lifecycle/cancellation, verifier integration, and Desktop bridge/service changes. The deferred TaskRunner test depends on lifecycle behavior changed in the same branch; copying the test alone is not safe. **Disposition: Partially migrated / unresolved; KEEP PR OPEN.**
- #305 `fix/provider-capability-alias-routing-2026-10-15`: OPEN, unmerged, draft, non-mergeable; head `0a24773588e9f27931ad4626ae06b675a9392592`; compare is DIVERGED, 369 ahead / 490 behind, merge base `e7b21f2c3861d96d501c3af6f8fcbf13b2c8f252`. Capability registry foundations are present on main, but the branch's production output-contract executor adds format validation and read-back after mutation without proving concurrency-safe conditional publication, prior-state preservation, atomic commit, safe rollback, and ArtifactManager registration/failure semantics as one complete transaction. The branch's executor regression test also expects the missing filesystem-manager/read-back behavior and cannot be transplanted alone. **Disposition: Partially migrated / unresolved; KEEP PR OPEN.**

Ahead/behind values are Git-history divergence, not feature counts. The compare results include documentation drift from the stacked histories; do not copy branch-wide context/changelog/validation files over current main.

### Closed and stacked PRs

- #306 is CLOSED / MERGED at `f14989b4676315c800b068bb76baca897807225c`, but its base is #305's non-main branch. This does **not** prove that #306's change reached main; its execution-response contract behavior must be reconciled against current main before marking it transferred.
- #307 CLOSED / MERGED into main at `169121aed7c2b5fd74b227bb8715bf9003ff8cde` (isolated WebKit recovery only).
- #308 CLOSED / MERGED into main at `8cf8b336a2ea5c088cfe2ce54917831fc423485e` (visibility verifier regression tests only).
- #309 CLOSED / MERGED into main at `8f79c285b1ad3b293951e4fb6f1c291fcbf17b7d` (provider planning regression tests only).
- #310 CLOSED / MERGED into main at `f1e8d17bb79d1281cad08b4adb6b29c71b7b9034` (real Workspace write/read-back regression test only).
- #299, #300, #301 and #304 are CLOSED / UNMERGED according to live PR metadata. Existing register entries describe their reviewed dispositions; closure alone is not evidence of merge. #301 has a non-null merge_commit_sha in metadata despite `merged=false`; do not classify it as merged without confirming commit ancestry/content on main.

### Decision and limits

- No additional runtime/test slice was transferred in this pass: the candidate changes inspected were coupled to untransferred runtime contracts or request lifecycle, and copying them independently would be unsafe. No whole divergent branch was merged.
- Keep #298, #302 and #305 open. No branch is proven fully Transferred or fully Superseded across its entire intended capability scope, so none of these open PRs qualifies for closure.
- PRs already closed remain closed; source branch-ref deletion was not performed. The available connector exposes no branch-ref deletion operation. Do not claim remote branch refs were deleted.
- This reconciliation updates evidence only; no runtime code was changed. Tests, formatter, analyzer/linter, build, link checker, CI/GitHub Actions, and Desktop E2E: **NOT RUN (project constraint)**.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Final feature-level disposition refresh (NOT VALIDATED)

This entry supersedes earlier statements in this register where later live file-content inspection provides stronger evidence. The audit is feature-scoped; a PR merge SHA or a closed PR is not, by itself, proof that all intended code reached main.

### Reconciliation outcomes

| PR | Live PR state | Feature-level disposition on current main | Action |
|---|---|---|---|
| #298 | OPEN, unmerged, non-mergeable; head `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | Partially migrated / unresolved. Scheduler, scheduler tests, and bounded ActionExecutor diagnostic behavior are present; remaining admission/planning/execution/semantic/Desktop changes are coupled and not proven fully transferred. | KEEP OPEN; do not merge wholesale. |
| #299 | CLOSED, unmerged; head `1d378bb4c699c5d94c5be7c15fd3705731ff8816` | Superseded on main: Workspace refresh test/path exists, and main has stronger load-generation/race handling than the branch's older implementation. | PR already closed; no further close action. Source ref deletion unavailable. |
| #300 | CLOSED, unmerged; head `18da74cae6436f1a354657f6683b8abc7e91a390` | Relevant semantic-verification operation guidance is present on main; this audit does not certify every historical branch commit as transferred. | PR already closed; retain bounded/superseded classification, not whole-history merge. |
| #301 | CLOSED, unmerged according to live metadata; head `d143a5f8dcb175b663663cf112fdc4e38510d9da`; metadata has a non-null merge SHA despite `merged=false` | Partially migrated / superseded. The semantic SSE diagnostic selection and `at_capture_limit` metadata are present on main; the branch's 256 KiB capture limit is intentionally not adopted because main retains the 1 MiB bound. The inconsistent merge metadata is not used as evidence. | PR already closed; do not mark whole PR fully transferred. |
| #302 | OPEN, unmerged, stacked on #300; head `b37533d2c4a7930f6d138ddc7c150f63105609d7` | Partially migrated / unresolved. WebKit recovery was transferred via #307; adaptive SSE, terminal/fallback behavior, deferred request/cancellation lifecycle, verifier and bridge changes remain coupled. | KEEP OPEN; do not retarget/merge wholesale without contract reconciliation. |
| #304 | CLOSED, unmerged; head `a8d20e0de93765b55f1e00a144659ac84ed1549d` | Superseded/transferred at the intended documentation scope: Phase 28 acceptance contract/definition is present on main. Phase 28 remains RESERVED / NOT ACTIVE. | PR already closed; no further close action. |
| #305 | OPEN, unmerged, non-mergeable; head `0a24773588e9f27931ad4626ae06b675a9392592` | Partially migrated / unresolved. Registry foundations exist, but production output-contract execution and concurrency-safe publish/read-back/registration/rollback transaction are not proven complete. | KEEP OPEN; do not merge wholesale. |
| #306 | CLOSED, merged into #305 branch; head/merge SHA `f14989b4676315c800b068bb76baca897807225c` | **PR-specific feature transferred/superseded on main by content evidence.** The current main bridge service has the complete canonical Action-envelope validator and DOM-fallback rejection guard. Equivalent regression coverage exists in `desktop/test/services/webview_bridge_service_test.dart` (the source patch placed it in a different test file). This is a content-level finding, not a claim that the PR merge commit is an ancestor of main. | PR already closed. Do not merge #305 ancestry merely to bring in #306. Remote branch deletion not performed. |
| #307 | CLOSED, merged to main | Transferred bounded WebKit process-recovery slice. | Complete for the stated slice only. |
| #308 | CLOSED, merged to main | Transferred bounded Workspace visibility verifier regression coverage. | Complete for the stated slice only. |
| #309 | CLOSED, merged to main | Transferred bounded provider-planning repair/privacy/failure regression coverage. | Complete for the stated slice only. |
| #310 | CLOSED, merged to main | Transferred bounded real Workspace action/read-back regression coverage. | Complete for the stated slice only. |

### Final decision

- No currently open PR (#298, #302, #305) has its entire intended feature scope proven transferred or formally superseded. Keep all three open; do not close them on partial similarity or historical merge metadata.
- PR-specific #306 behavior is already present on main and its PR is already closed. #299 and #304 are superseded at their scoped feature/documentation level; #301 is only partially migrated because its capture-limit change was deliberately not adopted. #300's scoped semantic guidance is present, but this entry does not certify every historical commit as transferred.
- No additional runtime code was changed in this pass. No branch ref was deleted, and no remote branch deletion is claimed.
- Validation commands remain prohibited for this task: tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: **NOT RUN (project constraint)**.
- Phase 25.7: OPEN / NOT ACCEPTED. Phase 26: BLOCKED. Phase 28: RESERVED / NOT ACTIVE.


## 2026-10-16 — Follow-up source/blob audit (NOT VALIDATED)

This follow-up checks actual source blobs at current `main` and the live heads of #298, #302, and #305. It refines the prior feature-level disposition without treating branch age, merge metadata, or matching filenames as transfer proof.

### Additional source-level evidence

- **#298 — transferred/superseded slices confirmed by exact blob equality:**
  - `backend/agent/domain/task_scheduler.py`: main and #298 head both blob `bf933a8212c7560bf87468b9df8cdc2d3714f7f3`.
  - `backend/tests/test_task_scheduler.py`: both blob `fa03845916e43942e222f8821189afc8d63d00dd`.
  - `backend/agent/semantic/intent_converter.py`: both blob `ac29f3396a66cd98a6a424f95e0e20d347d25922`.
  - `backend/agent/task_runner.py` and `backend/agent/runtime/application_intent_integration.py` already contain the `execution_intent` handoff on main. The planning adapter also already has a single bounded correction attempt; main intentionally sends only the exception type as correction feedback, rather than the branch's truncated exception message, to preserve privacy.
  - Do not replace current `execution_engine.py` or `project_execution_application.py` with #298 versions: both are materially divergent, and main has a different/newer implementation surface. Related branch tests are not independently portable without reconciling those runtime contracts.
- **#302 — keep unresolved:** main already has the DOM fallback canonical Action-envelope guard in `desktop/lib/services/webview_bridge_service.dart` (blob `ba6b6d06d831d38b45fccb741c4241ceacc0c1bc`). The branch's bridge file is materially divergent (main length 134,091 chars; #302 head length 182,243 chars), spanning SSE capture, lifecycle, and fallback behavior. No additional isolated slice was proven safe in this pass.
- **#305 — safe alias slice already represented on main:** `backend/agent/providers/capabilities.py` defines `code-generation` → `coding` normalization, and `backend/agent/providers/routing.py` uses `matching_capability_confidence`. The branch's changes to `task_output_contract.py` and `task_output_contract_executor.py` are not equivalent to main: the branch adds format-aware validation/read-back behavior whose complete publication/registration/rollback guarantees remain unproven. Do not port the executor/test slice alone or merge the branch wholesale.

### Decision after follow-up

- No new runtime code was written: the independently safe #298 scheduler/intent-converter slices and the #305 capability-alias behavior are already present on main; the remaining diffs require contract-level integration and local validation evidence.
- #298 = **PARTIALLY MIGRATED / UNRESOLVED — KEEP OPEN**.
- #302 = **PARTIALLY MIGRATED / UNRESOLVED — KEEP OPEN**.
- #305 = **PARTIALLY MIGRATED / UNRESOLVED — KEEP OPEN**.
- #299/#300/#301/#304 remain closed as recorded above; #306's PR-specific response guard is present on main by content inspection; #307–#310 remain complete only for their explicitly scoped slices. No branch-ref deletion is claimed.
- Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: **NOT RUN (project constraint)**. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Final live migration disposition refresh (NOT VALIDATED)

Audit baseline: `main` `5d17e237f086ab1513e562bbfc29eb29cb515578`. Live GitHub PR metadata and compare endpoints were re-read before this update.

| PR | Current state | Final feature-level disposition | Decision |
|---|---|---|---|
| #298 | OPEN, unmerged, draft, non-mergeable; head `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | **Partially migrated / unresolved.** Scheduler and scheduler tests plus semantic intent-converter content match main; execution-intent handoff and bounded planning correction are already present. Main intentionally preserves exception-type-only correction feedback. Execution engine, project execution application, Desktop bridge and related tests remain materially divergent/coupled. | KEEP OPEN. Do not merge the divergent branch wholesale or close it. |
| #302 | OPEN, unmerged, draft; base is stacked branch `fix/semantic-admission-verification-operations`, head `b37533d2c4a7930f6d138ddc7c150f63105609d7` | **Partially migrated / unresolved.** WebKit process recovery is on main through #307; canonical Action-envelope validation/DOM-fallback rejection and some Workspace/terminal behavior are already present. Adaptive SSE, terminal/fallback edge cases, deferred request/cancellation lifecycle, verifier integration and Desktop bridge changes remain coupled. The current PR base is not main. | KEEP OPEN. Do not merge or retarget blindly. |
| #305 | OPEN, unmerged, draft, non-mergeable; head `0a24773588e9f27931ad4626ae06b675a9392592` | **Partially migrated / unresolved.** Capability alias normalization and artifact capability-registry foundation are on main. The format-aware executor and output contract are materially divergent; atomic/conditional publication, prior-state preservation, real read-back, ArtifactManager registration/failure handling, rollback safety and retry/idempotency are not proven as one complete transaction. Its executor test depends on missing runtime/API behavior and is not portable alone. | KEEP OPEN. Do not merge the divergent branch wholesale or close it. |

### Current comparison facts

Against the audit baseline above, live compare results are DIVERGED: #298 = 207 ahead / 499 behind (37 compared files); #302 = 593 ahead / 499 behind (51 compared files); #305 = 369 ahead / 499 behind (65 compared files). These are Git-history divergence figures, not missing-feature counts. #302's compare was against main for audit purposes even though the PR itself is stacked on a non-main base.

### Closed PRs and branch cleanup

- #299, #300, #301 and #304 remain CLOSED / UNMERGED; retain their scoped superseded/partial dispositions above. Closure is not proof of full branch transfer.
- #306 remains CLOSED / MERGED into #305's non-main base; its reviewed canonical Action-envelope/fallback guard and equivalent regression coverage are present on main by content inspection. This is not a claim that the #306 merge commit is an ancestor of main.
- #307, #308, #309 and #310 remain CLOSED / MERGED to main for their explicitly bounded recovery/test slices only.
- No currently open PR has its entire intended capability scope proven transferred or formally superseded. Therefore no open PR qualifies for closure in this audit. No remote branch ref was deleted; branch-ref deletion is unavailable through the current connector.

No runtime code was changed during this refresh because the remaining candidate changes depend on coupled runtime contracts and, for #305, a transaction-safety boundary that is not yet proven. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: **NOT RUN (project constraint)**. Phase 25.7: OPEN / NOT ACCEPTED; Phase 26: BLOCKED; Phase 28: RESERVED / NOT ACTIVE.


## 2026-10-16 — Additional capability-level verification (NOT VALIDATED)

This pass inspected live main blobs against the current heads of #302 and #305 after the preceding register refresh. It found additional capability overlap, but no complete open branch qualifies for closure.

### #305 — Markdown/plain-text artifact generation is already present on main

- backend/agent/execution/coding_task_decomposer.py: main blob 3f4ae13c6c7dfcee1351f9378b7c8f4d7272e14d; #305 head blob 91e1e6bc623ecb6128009f5b39bb151ce363d079. Main contains the Markdown-specific prompt, plain-text prompt, Markdown heading/list extraction and requested bullet-count checks. Main additionally preserves fenced examples for .md/.txt documents, so the branch version is not a safer replacement.
- backend/tests/test_coding_task_decomposer.py: main blob 3dfa677be8f30e7f9699adc35897e4b8b829a1cc; #305 head blob ed8865238f5903725048a2c38a6e16572f71625b. Main includes the Markdown/plain-text tests and extra fenced-code/literal-content regressions.
- backend/tests/test_artifact_capability_registry.py is exact-blob identical between main and #305 head: f9871961095d3284fb7f2e66d7e467a23f23d3f4.
- Scoped disposition: provider response-to-Markdown/plain-text prompt and extraction behavior, plus the artifact registry test file, are transferred/superseded by current main content. This does not close #305: software_factory_artifact.py and task_output_contract_executor.py still materially diverge, and the branch's publication/registration/rollback transaction remains unproven.

### #302 — terminal SSE handling is present; adaptive memory-scaled capture is not

- Main desktop/lib/services/webview_bridge_service.dart blob ba6b6d06d831d38b45fccb741c4241ceacc0c1bc has terminal [DONE] handling, a finite chatGPTSseCaptureByteLimit = 1024 * 1024, and at_capture_limit / terminal_marker_seen diagnostics. The branch bridge blob is 6d0e6ca53441da015650575c98fffc6e22eda52e; it includes deviceMemory-scaled bounds but lacks main's at_capture_limit marker.
- Main desktop/test/webviews/webview_bridge_service_semantic_extraction_test.dart blob 19a25636d7eafec404b37352615b3fbae3dbb7a9; #302 head blob 4c78c90e742d66ca6caf343f6be201b11feeaf2d. Main contains terminal and capture-limit coverage. The branch's adaptive scaling is not transplanted because main deliberately retains a fixed 1 MiB bound; do not infer that device-memory scaling or every branch lifecycle change has transferred.
- Scoped disposition: terminal-marker handling and capture-limit diagnostics/tests are present on main. Adaptive deviceMemory scaling is not adopted. #302 remains partially migrated/unresolved due to the rest of its coupled lifecycle, fallback, verifier and bridge changes and its stacked non-main base.

### Final action after this pass

No runtime code changed: the candidate capabilities above were already present on main, often in a stricter or more complete form. Keep #298, #302 and #305 open. No branch refs were deleted. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: **NOT RUN (project constraint)**. Phase 25.7: OPEN / NOT ACCEPTED; Phase 26: BLOCKED; Phase 28: RESERVED / NOT ACTIVE.


## 2026-10-16 — Live branch compare refresh: execution-response and provider/SSE branches (NOT VALIDATED)

Live comparison baseline: `main` `746c578467a4f115a6b62ffcfdf405f010a300be`. These are Git-history comparisons, not capability counts. Relevant live compare results:

| Branch | Ahead / behind main | Changed files | Classification / action |
|---|---:|---:|---|
| `fix/execution-response-contract-2026-10-15` | 367 / 611 | 65 | DIVERGED / NO WHOLE-BRANCH PORT; overlaps artifact, provider-planning, execution, semantic and Desktop changes. |
| `fix/execution-response-envelope-regression-2026-10-16` | 371 / 611 | 65 | DIVERGED / NO WHOLE-BRANCH PORT; same broad cross-layer footprint as the contract branch, not an isolated envelope-only diff. |
| `fix/execution-response-success-contract` | 2 / 3408 | 2 | REVIEWED FILES; test file is byte-identical to main; branch execution engine is an older, substantially different implementation. NO-PORT without a contract-aligned isolated hunk. |
| `fix/provider-definition-api-tests` | 0 / 3486 | 0 | No branch-only commits relative to main; SUPERSEDED/ANCESTOR CONTENT, no transplant. |
| `fix/provider-planning-json-only-response` | 0 / 609 | 0 | No branch-only commits relative to main; SUPERSEDED/ANCESTOR CONTENT, no transplant. |
| `fix/provider-bridge-preserve-provider-failure-reason` | 0 / 608 | 0 | No branch-only commits relative to main; SUPERSEDED/ANCESTOR CONTENT, no transplant. |
| `fix/phase25-7-semantic-sse-capture-limit` | 105 / 611 | 28 | DIVERGED / REVIEW REQUIRED; overlaps semantic admission, execution and Desktop bridge. Do not cherry-pick as a whole. |
| `fix/phase25-7-semantic-sse-capture-main` | 0 / 1157 | 0 | No branch-only commits relative to main; no transplant. |
| `fix/provider-capability-alias-routing-2026-10-15` | 369 / 611 | 65 | DIVERGED; alias routing and artifact/planning paths are already present on main per source inspection; no wholesale port. |
| `fix/semantic-admission-verification-operations` | 103 / 611 | 28 | DIVERGED / stacked base for PR #302; lifecycle and semantic code is coupled. Keep base relationship intact. |
| `fix/existing-workspace-task-admission` (PR #298 head) | 207 / 611 | 37 | DIVERGED; scoped intent/admission and scheduler behavior are documented as present on main; full PR scope remains unresolved. |
| `fix/adaptive-chatgpt-sse-capture` (PR #302 head) | 593 / 611 | 51 | DIVERGED / STACKED; bounded cancellation and terminal semantic fallback slices are on main; adaptive capture and broader lifecycle/freshness/E2E remain unaccepted. |

PR search still returns #298, #302 and #305 in the open-PR set. The latest available search result does not expose a fresh structured `merged` boolean for each PR, so this entry does not infer merge state from a merge SHA. No PR was closed, no branch ref was moved or deleted, and no runtime code was changed in this compare-only audit.

### Contract/evidence disposition

- Main's root project context and Provider Contract retain the required canonical `LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace` boundary and the explicit PARTIAL status for artifact production.
- The current main `backend/agent/execution/execution_engine.py` includes current routing/capability-profile, semantic-intent and workspace-verification integration absent from the older `fix/execution-response-success-contract` version. Its paired `test_execution_engine_action_results_contract.py` is identical to main (blob `59451ac8a0cf6bfa15793dae81238f2b7c806e1c`), so that branch does not provide a unique test slice to port.
- Artifact production remains PARTIAL / NOT VALIDATED / NOT ACCEPTED: transaction-safe Workspace publication, concurrency-aware expected-prior-state protection/rollback, and automatic ArtifactManager registration after verified production/generic read-back remain open. Do not change the canonical Batch 25.8 naming to fit the branch's artifact label.
- Phase status unchanged: Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Contract-led final disposition of open capability PRs (NOT ACCEPTED)

Fresh live inspection of PR metadata and the changed source files confirms the following final disposition for this pass. Git ahead/behind counts are not treated as capability completion evidence.

| PR / branch | Current state | Contract-level disposition | Main migration decision | Closure decision |
|---|---|---|---|---|
| [#298](https://github.com/MiladShzDev/workflow/pull/298) `fix/existing-workspace-task-admission` | OPEN / DRAFT, merged=false; head `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | PARTIAL / NOT ACCEPTED. Scoped intent/scheduler/path handling is represented on main, but end-to-end admission → provider planning → canonical Action → exact Workspace read-back is not established. | No wholesale transplant: branch spans execution, semantic, Desktop bridge and scheduler files, and current main has privacy-safe exception handling and newer lifecycle code. Continue with a bounded admission integration slice only after contract-level gap is identified. | KEEP OPEN; not all capability scope is migrated or superseded. |
| [#302](https://github.com/MiladShzDev/workflow/pull/302) `fix/adaptive-chatgpt-sse-capture` | OPEN / DRAFT, merged=false; stacked on `fix/semantic-admission-verification-operations`; head `b37533d2c4a7930f6d138ddc7c150f63105609d7` | PARTIAL / NOT ACCEPTED. Bounded cancellation and terminal semantic fallback pieces are on main; adaptive capture and the broader freshness/lifecycle/recovery/Desktop acceptance chain remain unresolved. | Preserve the stacked base. Do not transplant the branch as a whole: 51 changed files cross execution engine, APIs, bridge, UI and verification. Adaptive memory scaling is not adopted absent a contract need. | KEEP OPEN; base/head lifecycle scope is not fully migrated. |
| [#305](https://github.com/MiladShzDev/workflow/pull/305) `fix/provider-capability-alias-routing-2026-10-15` | OPEN / DRAFT, merged=false; head `0a24773588e9f27931ad4626ae06b675a9392592` | PARTIAL / NOT ACCEPTED. Alias routing and extension-aware artifact validation are represented in main, but transactional publication/reconciliation and automatic ArtifactManager registration after verified production/generic read-back remain open. | No wholesale transplant: 65 files touch shared execution/provider/semantic/Desktop paths. Source comparison found the branch's `coding_task_decomposer.py` lacks main's newer behavior preserving fenced Markdown/text documents; branch software-factory artifact registration code is not copied without reconciling the current shared ArtifactManager and Workspace boundary. | KEEP OPEN; artifact lifecycle scope is incomplete. |

### Additional branch dispositions confirmed

- `fix/provider-definition-api-tests`, `fix/provider-planning-json-only-response`, `fix/provider-bridge-preserve-provider-failure-reason`, and `fix/phase25-7-semantic-sse-capture-main` have no branch-only file diff in the latest recorded compare. Treat their contents as ancestor/superseded rather than porting them. No corresponding open PR was found for the zero-diff branches in the latest open-PR search. This does not itself authorize deleting their refs.
- `fix/execution-response-contract-2026-10-15`, `fix/execution-response-envelope-regression-2026-10-16`, `fix/execution-response-success-contract`, `fix/phase25-7-semantic-sse-capture-limit`, and `fix/semantic-admission-verification-operations` remain divergent/cross-layer; no whole-branch merge or cherry-pick is safe based on the current evidence.
- No branch ref was deleted in this pass. No open PR was closed, because none of #298/#302/#305 has all of its contract-level capability scope migrated or documented as fully superseded.
- Runtime source code was not changed in this pass: source inspection did not identify a missing isolated branch-only hunk that could be safely transplanted without risking regressions. This is an explicit no-port decision, not a claim that the branches are complete.
- First implementation work on main must start with the incomplete items, in this order: (1) design ownership-aware, expected-prior-state/fingerprint-aware Workspace publication and safe reconciliation; never blindly rollback over concurrent user changes; (2) register production and generic artifacts through the existing ArtifactManager only after exact Workspace read-back while preserving operation/lifecycle identity; (3) close the #298 admission-to-execution integration gap and demonstrate the real unprefixed PROJECT acceptance chain; (4) close #302 lifecycle/recovery/active-provider-cancellation and real Desktop acceptance gaps.
- Phase status remains: Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).

## 2026-10-16 — Follow-up source-level branch-only hunk review (NOT VALIDATED)

Follow-up inspection compared actual current main source files against PR head versions and fetched targeted PR patches for the three open PRs.

- **#298 / scheduler:** backend/agent/domain/task_scheduler.py has the same blob on main and fix/existing-workspace-task-admission (bf933a8212c7560bf87468b9df8cdc2d3714f7f3). The proposed initial_completed_task_ids behavior is therefore already present; no scheduler transplant is needed.
- **#305 / generic output contract:** TaskOutputContract already has format_id on main, and TaskOutputContractExecutor already contains registered-format validation and Workspace read-back checks. The branch adds or reshapes adjacent wiring but does not justify replacing the current executor. The branch's coding_task_decomposer.py does not preserve the newer main behavior that avoids unwrapping outer code fences for .md/.txt document artifacts; importing it would regress the contract.
- **#305 / software-factory artifact registration:** the branch adds format registry checks and metadata comparison around ArtifactManager.register, but the current main implementation has a newer shared ArtifactManager authority boundary. The branch code is not copied as a whole because its post-registration cleanup is not a transaction-safe Workspace publication mechanism and cannot close the outstanding concurrent-mutation/reconciliation gap.
- **#302:** targeted patch retrieval for desktop/lib/services/webview_bridge_service.dart did not return a usable patch. No inference of equivalence or completeness is made from that missing patch; the PR remains PARTIAL / NOT ACCEPTED.
- The fresh open-PR search still surfaced only #298, #302 and #305, and a fresh metadata read still reports each as OPEN / DRAFT with merged=false. No PR closure is justified. No source-code port was made because reviewed candidate hunks were already present, superseded by safer main behavior, or not sufficiently isolated to merge without weakening current contracts.

Next main implementation remains the previously ordered unfinished work: ownership- and prior-state-aware Workspace publication/reconciliation; post-read-back ArtifactManager registration with preserved lifecycle identity; the full #298 admission-to-execution acceptance chain; then the #302 lifecycle/recovery/cancellation/Desktop acceptance gaps.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Fresh open-PR contract disposition (NOT VALIDATED)

Fresh GitHub metadata and current canonical contracts were re-read for the open migration set. This is a source-level review only; no validation commands were run.

- **PR #298** remains OPEN and unmerged; head `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`, base `main`. Scheduler behavior is already identical on main. Remaining admission-to-execution/path reconciliation is not isolated from semantic admission, Action validation, Workspace security, and verification. Status: **PARTIAL / NOT ACCEPTED; KEEP OPEN**.
- **PR #302** remains OPEN and unmerged; head `b37533d2c4a7930f6d138ddc7c150f63105609d7`, base `fix/semantic-admission-verification-operations`. Main already contains the bounded 1 MiB SSE capture limit and earlier cancellation safeguards, but complete adaptive capture, lifecycle/recovery, active provider cancellation evidence, and real Desktop acceptance remain unresolved. Status: **PARTIAL / NOT ACCEPTED; KEEP OPEN**.
- **PR #305** remains OPEN and unmerged; head `0a24773588e9f27931ad4626ae06b675a9392592`, base `main`. Main already has `TaskOutputContract.format_id` and registered-format validation/read-back in `TaskOutputContractExecutor`. The branch's planning retry proposes passing `str(first_error)` as provider correction feedback; this was not copied because exception detail may contain untrusted/user-derived content. The software-factory artifact hunk checks metadata but does not establish ownership-aware transactional publication or safe reconciliation under concurrent Workspace changes. Status: **PARTIAL / NOT ACCEPTED; KEEP OPEN**.
- Current canonical `ACTION_PROTOCOL.md` requires atomic target replacement after complete write and no-replace move semantics, while explicitly not claiming race closure for guarded fallback. Any future artifact lifecycle change must use existing Action/Workspace authorities and must not add blind rollback that overwrites concurrent user changes.
- **No runtime code was ported in this pass.** Reviewed candidates are already present on main, unsafe to transplant as written, or coupled to unresolved architectural work. This is a deliberate no-port decision, not a claim of branch completion.
- No PR was closed and no branch ref was deleted. Do not close/delete any of these branches until all capability scope is migrated or explicitly superseded with source-level evidence.
- Priority for initial implementation work on main remains: (1) ownership/prior-state-aware Workspace publication and reconciliation; (2) ArtifactManager registration only after exact Workspace read-back, preserving operation identity; (3) complete #298 admission-to-execution acceptance chain; (4) #302 lifecycle/recovery/provider cancellation and real Desktop acceptance.
- Phase status remains Phase 25.7 **OPEN / NOT ACCEPTED**, Phase 26 **BLOCKED**, Phase 28 **RESERVED / NOT ACTIVE**.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Continued live PR capability/closure gate (NOT VALIDATED)

Fresh GitHub metadata and PR descriptions were re-read after the previous register entry. Current PR states remain:
- #298 OPEN / DRAFT / `merged=false`, base `main`, head `fix/existing-workspace-task-admission` at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`.
- #302 OPEN / DRAFT / `merged=false`, base `fix/semantic-admission-verification-operations`, head `fix/adaptive-chatgpt-sse-capture` at `b37533d2c4a7930f6d138ddc7c150f63105609d7`.
- #305 OPEN / DRAFT / `merged=false`, base `main`, head `fix/provider-capability-alias-routing-2026-10-15` at `0a24773588e9f27931ad4626ae06b675a9392592`.

### Reconciliation decisions

- **#298 — PARTIAL / NOT ACCEPTED / KEEP OPEN.** Its stated existing-workspace fallback must not admit arbitrary provider-supplied operations. The safe acceptance chain still needs explicit Project identity fallback policy, allowlisted operation kinds, canonical relative-path/content validation, Action boundary enforcement, and exact Workspace/read-back evidence. Scheduler and scoped path matching already on main; do not re-port them.
- **#302 — PARTIAL / NOT ACCEPTED / KEEP OPEN.** Adaptive 1–8 MiB capture and terminal-marker detection are coupled to bounded resource use, terminal/freshness semantics, fallback selection and request lifecycle. Main retains the 1 MiB cap and already has bounded terminal fallback failure plus pre-activation cancellation. Do not increase the capture cap or transplant the entire bridge implementation without source-level review of all coupled behavior and real Desktop acceptance.
- **#305 — PARTIAL / NOT ACCEPTED / KEEP OPEN.** PR description confirms capability aliases, extension-aware Markdown/plain-text extraction and shape checks, but main already has these scoped behaviors and newer output-contract/read-back boundaries. PR also describes diagnostic additions: only content-free metadata may be considered; raw SSE, provider response text, prompts, exception strings or page-derived content must not be logged. Transaction-safe Workspace publication, prior-state ownership/fingerprint reconciliation and post-read-back ArtifactManager registration remain open gaps.

### Closure gate

No PR is closed because none has evidence that its complete intended scope is migrated or superseded. #302 remains stacked on its existing base and is not retargeted. No branch ref was deleted; no deletion capability was used. Git ahead/behind counts and a populated merge_commit_sha are not evidence of capability completion or PR merge. This audit changed documentation only; no runtime code was changed because the remaining slices are coupled to unresolved safety/lifecycle contracts or are already represented on main.

Implementation order on main remains:
1. Design ownership + expected-prior-state fingerprint checks for Workspace publication and reconciliation; never blind-rollback over concurrent user changes.
2. Connect production and generic verified read-back to the existing ArtifactManager while preserving operation/request/lifecycle identity.
3. Complete #298 admission-to-execution/path reconciliation and exact artifact acceptance.
4. Complete #302 lifecycle/freshness/recovery and active-provider cancellation evidence; then obtain real Desktop acceptance.

Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Additional migration-ref source comparison (NOT VALIDATED)

A fresh branch inventory and targeted main-versus-branch file reads were used to check whether recent `migration/*` refs or older provider/intent refs contain additional safe, missing capability slices. Compare counts are history metadata only.

- `migration/existing-workspace-real-action-readback-test-2026-10-16`: the changed test file `backend/tests/test_execution_engine_local_actions.py` has identical blob SHA on main and branch (`4a2a11902b129fd3277a7e47e3f00cc2e128cbd1)); no transfer needed.
- `migration/phase25-7-visibility-verifier-regressions-2026-10-16`: `backend/tests/test_workspace_visibility_verifier.py` is identical on main and branch (blob `eda48c72aadaa1ec3e72fc128afd2ad951bd4870)); no transfer needed.
- `migration/provider-planning-repair-regression-tests-2026-10-16`: branch version of `backend/tests/test_provider_project_planning.py` is older/shorter than main (branch blob `4e487588859961ba20fe9180350882a4f9a1abdc`; main blob `f2a870fc7806edd66320f18fe6772f59dcdd1782`). Main includes later privacy-safe correction failure assertions; do not replace main with the branch version.
- `migration/phase25-7-webkit-process-recovery-2026-10-16`: compare shows Desktop WebView manager/runtime and tests diverged (4 commits ahead, 165 behind). No whole-file transplant; lifecycle/recovery changes need focused review against current cancellation, process ownership and terminal-state contracts.
- `fix/intent-converter-persian-file-content`: branch intent converter is older/shorter than main (branch blob `42434d58bf7a53f72f9cb8ff72c03262ebc940bd`; main blob `ac29f3396a66cd98a6a424f95e0e20d347d25922`). Keep main; do not regress current content-extraction behavior.
- `fix/provider-request-identity-contract`: branch `desktop/lib/services/provider_service.dart` is older than main (branch blob `5acef6dbc604d30115162402933b092a512bd8c9`; main blob `272aa614f3d83c2670bb27d21b5fe2f04171cd08`). No replacement; request identity and polling semantics must be compared as a focused contract slice if any unique behavior is later found.
- `fix/task-routing-result-lifecycle` and `fix/natural-language-provider-admission` currently compare as behind-only with no branch-only file changes; no transplant is indicated.

These refs do not currently appear as open PRs in the fresh repository-wide open-PR search. This is not proof that the refs may be deleted; no deletion was performed. No source-code changes were made in this pass because the reviewed migration test files are identical to main, other candidates are older than main, or the remaining diff is coupled to lifecycle/security behavior and has not been isolated safely.

Closure/deletion rule remains: preserve refs until every capability is either present on main or explicitly superseded with source-level evidence. Current open PRs #298, #302 and #305 remain PARTIAL / NOT ACCEPTED / KEEP OPEN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Contract-first source reconciliation (NOT VALIDATED)

Canonical contracts were freshly re-read from `main` before deciding whether any branch-only code could be safely transferred. Source-level evidence for this pass:

- `docs/protocols/PROVIDER_CONTRACT.md` blob `0ab6d2e80ae4648d079707b882006e5e1b7b17b0`: provider output is untrusted; artifact output must pass the canonical Action boundary; registered text formats require exact Workspace read-back, byte-size, SHA-256 and format checks. The document explicitly marks transactional publication and production/generic ArtifactManager registration as incomplete.
- `docs/protocols/REQUEST_LIFECYCLE.md` blob `e6e1f65711c408faf63877aed4b42e7eae613da3`: queued cancellation must prevent execution; terminal states cannot be overwritten by late responses; cancellation acknowledgement must not claim an already-active provider was stopped without evidence.
- `docs/protocols/ACTION_PROTOCOL.md` blob `7d04762eaad37df1985436fe233cc5795353fad8`: mutations remain behind ActionProtocol → ActionValidator → ActionExecutor; writes must preserve existing targets on failed publication; no-replace and race limitations must be represented honestly.
- `docs/03_ARCHITECTURE_DECISIONS.md` blob `10b977b31738ed52bcf9050dd8a6a43b5dd6d5e3`: ADR-046 keeps ArtifactManager as shared registration/format-validation authority; ADR-047 covers bounded pre-activation cancellation; ADR-048 explicitly keeps the SSE capture budget bounded and does not authorize increasing it.

### File-level transfer decisions

- **#298 / `backend/agent/domain/task_scheduler.py`: already complete on main.** Current main and PR head both resolve to blob `bf933a8212c7560bf87468b9df8cdc2d3714f7f3`, including `initial_completed_task_ids`. No transplant.
- **#302 / `desktop/lib/services/webview_bridge_service.dart`: partial and not safe to transplant wholesale.** Main blob `3e2f5da7237547303df5b455c71c7092cc1c1d37` preserves the 1 MiB cap, bounded terminal fallback and cancellation tombstones. PR head blob `6d0e6ca53441da015650575c98fffc6e22eda52e` changes the cap to 4 MiB and introduces 1–8 MiB adaptive limits. This conflicts with ADR-048's explicit bounded-capture decision and is coupled to freshness, terminal detection, fallback choice and lifecycle handling. Do not import the bridge wholesale or raise the cap. Keep #302 open.
- **WebKit recovery migration ref:** `desktop/lib/webviews/ai_webview_manager.dart` is identical on main and `migration/phase25-7-webkit-process-recovery-2026-10-16` (blob `4591d85a50ade0246bfb2ae801273c14e101029a`); `desktop/lib/webviews/provider_runtime.dart` is also identical (blob `4e2fbbb0b15bad767892f05bd751b04f1ab5d366`). This does not prove the entire branch is superseded: its remaining WebView/test diffs are lifecycle-coupled and remain unresolved. Preserve the ref.
- **#305 / output contract:** `backend/agent/domain/task_output_contract.py` differs, but the branch version (`f9012f67f79a50d8b5f72fe3d6e032f6828f7b8b`) is older/less readable than main (`9a3a4af7bbb101c2a792a607867b4ff0e7e11a19)); both have `format_id`. `backend/agent/project/task_output_contract_executor.py` also differs (main `5f2fc5cdd5fdf040189c008acd92a3004c1c11e1`, branch `0b1d24cfd6ae61e7ab204a6057c69b32dd240739`), but main already performs registered-format validation and exact Workspace read-back. Do not replace main with the branch version.
- **#305 / `coding_task_decomposer.py`: keep main.** Main blob `3f4ae13c6c7dfcee1351f9378b7c8f4d7272e14d` preserves the newer document-artifact handling that avoids stripping legitimate Markdown/plain-text fenced content. Branch blob `91e1e6bc623ecb6128009f5b39bb151ce363d079` does not preserve that behavior.
- **#305 / `software_factory_artifact.py`: no wholesale transplant.** Main blob `6faee019c21e242380a74eb7ce5198d796d30819` uses the shared ArtifactManager boundary. The branch version (`f6786bdea7294f1c6db1e94ab1979c722616cefa`) adds format/read-back handling but does not establish transactional Workspace publication, ownership/prior-state fingerprint checks, or concurrency-safe reconciliation.

### Current dispositions and next work

- **#298 — PARTIAL / NOT ACCEPTED / KEEP OPEN.** Finish the admission-to-execution chain only through explicit Project identity policy, allowlisted operation kinds, canonical relative path/content validation, canonical Action execution and exact Workspace read-back evidence. Do not admit arbitrary provider-supplied operations.
- **#302 — PARTIAL / NOT ACCEPTED / KEEP OPEN.** Complete bounded capture/freshness/lifecycle/recovery and active-provider cancellation evidence without violating ADR-048; real Desktop acceptance is still missing.
- **#305 — PARTIAL / NOT ACCEPTED / KEEP OPEN.** Capability aliases, Markdown/plain-text handling and output-contract/read-back pieces are represented on main; remaining work is ownership/prior-state-aware transactional publication/reconciliation and ArtifactManager registration after exact read-back with request/operation identity preserved. Do not pass raw exception strings/provider content into correction prompts or diagnostics.
- **No branch or PR is declared complete by this audit.** No PR was closed and no remote branch ref was deleted. The available connector does not expose a branch-ref deletion operation, and open PR closure would be premature while the cross-layer scopes remain incomplete.
- **Initial main implementation order:** (1) ownership + expected-prior-state fingerprint-aware Workspace publication/reconciliation; (2) register verified production and generic artifacts through the existing ArtifactManager after exact read-back, preserving operation/lifecycle identity; (3) complete #298 admission-to-execution acceptance; (4) finish #302 lifecycle/freshness/recovery/cancellation and real Desktop acceptance.

Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Open-PR patch-level safety review (NOT VALIDATED)

The current open-PR patches were fetched and reviewed beyond the prior filename/SHA comparison. Current metadata still shows #298 OPEN / unmerged, #302 OPEN / unmerged (stacked on `fix/semantic-admission-verification-operations`), and #305 OPEN / unmerged. No merge/close decision is inferred from ahead/behind counts.

- **#298 planning correction is not safe to transplant as written.** `backend/agent/domain/provider_project_planning.py` passes `str(first_error)[:240]` as correction feedback to the Provider. Exception messages can include rejected content or user-controlled details; this conflicts with the privacy-safe rule to send only content-free, bounded error categories. A future repair should use an allowlisted stable reason code and keep the single bounded retry and strict normalization/materialization checks. This finding is recorded as an incomplete safety requirement, not imported.
- **#298 execution/admission changes are cross-layer, not an isolated helper.** The patch changes `execution_engine.py`, application intent integration, runtime composition, task runner, semantic conversion and Desktop bridge alongside tests/docs. It therefore cannot be safely cherry-picked as a small capability slice without proving the full request identity, Action boundary and exact Workspace read-back chain. Existing Scheduler change is already identical on main. Keep #298 PARTIAL / NOT ACCEPTED.
- **#302 is a broad cross-layer patch, not just adaptive SSE capture.** Its changed files include execution engine, application integration, task runner, APIs, workspace services, Desktop bridge/WebViews, lifecycle/action contracts and tests. The bridge-specific adaptive cap conflicts with ADR-048's explicit 1 MiB budget. Do not transplant the patch wholesale or retarget/close the stacked PR before reviewing and resolving the complete dependency chain. Keep #302 PARTIAL / NOT ACCEPTED.
- **#305 repeats the same unsafe planning-feedback change** (`str(first_error)` in the correction prompt), and its routing/artifact changes span the execution loop, output contract, registry, executor, runtime and Desktop bridge. Previously identified main improvements in Markdown fenced-content handling and exact registered-format read-back must be preserved. No broad cherry-pick is safe; keep #305 PARTIAL / NOT ACCEPTED.
- **No capability is declared complete from patch volume, tests added, or a mergeability flag.** The project rule forbids running tests, analyzers, builds, CI or Desktop E2E here; consequently these branches cannot gain validation/acceptance status in this pass.
- **Final disposition this pass:** no runtime source change, no PR closed, no remote branch deleted. The connector has no branch-ref deletion operation. Open-PR capability work remains prioritized on main in the order already specified above, with the privacy-safe planning correction requirement added explicitly.

Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Targeted branch-source comparison and final closure gate (NOT VALIDATED)

This pass re-read the current root project entrypoint, canonical Provider/Request Lifecycle/Action contracts, ADRs, current open-PR metadata, and selected source files at both main and PR heads. Current live PR state is #298 OPEN/DRAFT (base main, head `7b14f04bcd34ea92fc9ab8302512925cdf448ea4`), #302 OPEN/DRAFT (base `fix/semantic-admission-verification-operations`, head `b37533d2c4a7930f6d138ddc7c150f63105609d7`), and #305 OPEN/DRAFT (base main, head `0a24773588e9f27931ad4626ae06b675a9392592`). None is merged.

### Fresh source evidence

- **#305 capability aliases:** main `backend/agent/providers/capabilities.py` blob `1de895a0f4c9ca6ded3c66ad9b78a0d2fb22759f` and PR-head blob `556a62611f864c956e032810774172ea06069100` both define the `code-generation` → `coding` alias and normalize only at matching time. The PR's routing capability is already present on main; no transfer needed.
- **#305 artifact extraction:** main `backend/agent/execution/coding_task_decomposer.py` blob `3f4ae13c6c7dfcee1351f9378b7c8f4d7272e14d` is newer than PR-head blob `91e1e6bc623ecb6128009f5b39bb151ce363d079` and preserves the explicit-literal-content/local-semantic guard plus newer Markdown/plain-text behavior. Do not replace it with the branch version.
- **#298 admission/execution:** main and PR head versions of `application_intent_integration.py` and `execution_engine.py` have materially divergent blobs (main `16f301cbbf356f13acc2382b7062bb3fb32e78f9` / `c3a0f2acda6ee96b4c4be0f946cdcf3bac84376d`; branch `90aaa0be2d2d19a319965521611389f8a83825ce` / `e4929e16417e62c64b1085c0433679ec8c20b5d8`). The fallback is not an isolated helper: accepting it without the full Project identity, allowlist, canonical Action and exact Workspace read-back chain would bypass the intended acceptance proof. Keep the capability incomplete; do not transplant these files wholesale.
- **#302 bridge:** main bridge blob `3e2f5da7237547303df5b455c71c7092cc1c1d37` retains the 1 MiB SSE capture budget, bounded terminal fallback and pre-activation cancellation tombstones. PR head blob `6d0e6ca53441da015650575c98fffc6e22eda52e` changes the capture budget and request-controller/lifecycle handling. This remains coupled to ADR-048 bounded-resource policy, freshness, terminal semantics and cancellation; no bridge transplant.
- The canonical contracts continue to require untrusted Provider output to pass the Action boundary, exact Workspace read-back for registered formats, lifecycle-safe cancellation, and honest limits around concurrent publication/reconciliation. The remaining ArtifactManager wiring and ownership/prior-state-aware publication are not proven complete by any of these PR heads.

### Final disposition for the currently open migration set

- **#298: PARTIAL / NOT ACCEPTED / KEEP OPEN.** Complete Project identity fallback policy, operation allowlist/path/content validation, canonical Action execution and exact Workspace read-back acceptance.
- **#302: PARTIAL / NOT ACCEPTED / KEEP OPEN.** Complete freshness, terminal/lifecycle/recovery and active-provider cancellation evidence while preserving the 1 MiB capture cap unless an explicit architecture decision changes it; real Desktop acceptance is outstanding.
- **#305: PARTIAL / NOT ACCEPTED / KEEP OPEN.** Routing aliases and Markdown/plain-text extraction are already represented on main. Remaining work is safe ownership/prior-state-aware publication/reconciliation and production + generic ArtifactManager registration only after exact Workspace read-back, preserving request/operation identity. Never pass raw exception strings or provider/page content into correction prompts or diagnostics.

No currently open PR satisfies the closure gate: none has all intended capability scope transferred or explicitly superseded with source-level evidence. Therefore no PR was closed. The available GitHub connector has no remote branch-ref deletion operation, so no branch was deleted. Previously merged bounded-slice PRs are not evidence that these three broader PR scopes are complete.

First implementation work on main remains ordered as: (1) ownership/expected-prior-state fingerprint-aware Workspace publication and safe reconciliation; (2) ArtifactManager registration after exact read-back for production and generic paths with identity preserved; (3) #298 admission-to-execution acceptance; (4) #302 lifecycle/freshness/recovery/cancellation and real Desktop acceptance.

Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Additional branch-ref capability triage (NOT VALIDATED)

This pass extended the source review beyond the three open PRs to selected existing refs that have execution-response, literal-file-content, provider-failure, or WebKit recovery scope. The canonical project entrypoint and current main context, system architecture, ADRs, Provider Contract, Request Lifecycle, and Action Protocol were read before disposition. Compare ahead/behind counts were used only to identify candidates; they were not treated as proof of implementation or closure.

### Selected branch evidence and decisions

- **fix/execution-response-success-contract — no transfer.** The branch's backend/agent/tests/test_execution_engine_action_results_contract.py is byte-identical to main (blob 59451ac8a0cf6bfa15793dae81238f2b7c806e1c). The branch's backend/agent/execution/execution_engine.py blob 759cc91e286a983212a10b7008a6c78e226d2063 is a 303-line older source snapshot, while main's blob c3a0f2acda6ee96b4c4be0f946cdcf3bac84376d is 744 lines and already contains explicit validation for result collection shape/count, request identity, action-result success, acceptance checks, and visibility verification. Do not transplant the older source file.
- **fix/mpa05-literal-file-content-routing — no transfer.** Its coding_task_decomposer.py blob 94774edef2d028505118f9e4673454fef679cd77 is an older/shorter implementation than main blob 3f4ae13c6c7dfcee1351f9378b7c8f4d7272e14d. Main already contains explicit literal-content routing plus newer document-artifact and Markdown/plain-text handling. Its remaining semantic/execution diffs are not a proven independent missing capability; preserve main.
- **fix/real-product-persian-file-content — no transfer.** Its backend/agent/semantic/action_mapper.py is identical to main (blob b8b1d9e45797ae926e20f92512dfab8204b1dfc8). No source change is needed for that file.
- **fix/phase25-7-semantic-sse-capture-limit — partial, do not transplant wholesale.** Its diff spans execution engine, semantic admission/NLU, application integration, task runner, Desktop bridge and documentation. This is lifecycle- and Action-boundary-coupled and overlaps the unresolved #298/#302 acceptance scope; no isolated, safe improvement was established in this pass. The related fix/phase25-7-semantic-sse-capture-main ref is behind-only against main.
- **fix/execution-response-contract-2026-10-15 and fix/execution-response-envelope-regression-2026-10-16 — partial, do not transplant wholesale.** Both contain a broad, heavily diverged multi-layer snapshot including a proposed artifact capability registry, provider planning, output-contract execution and a large Desktop bridge diff. The source-level changes are not isolated from Provider trust, Action execution, artifact registration/read-back and lifecycle contracts; no whole-file or broad patch transfer is safe.
- **fix/provider-planning-json-only-response, fix/provider-bridge-preserve-provider-failure-reason, fix/task-routing-result-lifecycle, fix/natural-language-provider-admission, and fix/phase25-7-semantic-sse-capture-main — no transfer indicated by current compare.** These refs are behind-only against main with zero branch-only changed files in the compare response. This does not independently authorize deletion of the remote refs.
- **migration/phase25-7-webkit-process-recovery-2026-10-16 — partial, keep ref.** Four branch-only commits touch WebView lifecycle/recovery and tests. This remains coupled to process ownership, request cancellation and terminal-state correctness; no safe isolated source slice was established.

### Disposition and work queue

No runtime source code was changed in this pass: reviewed candidates were already represented by newer main code, byte-identical to main, behind-only, or cross-layer/lifecycle-coupled without a safely isolated improvement. This is a source-comparison decision, not a claim that all those branch refs are complete.

The three current open PRs remain:
- #298 PARTIAL / NOT ACCEPTED / KEEP OPEN.
- #302 PARTIAL / NOT ACCEPTED / KEEP OPEN.
- #305 PARTIAL / NOT ACCEPTED / KEEP OPEN.

No PR was closed and no remote branch was deleted. The available connector does not expose a remote branch-ref deletion operation. Do not close or delete any ref until its complete intended capability is demonstrably on main or explicitly superseded with source-level evidence.

First implementation priorities on main remain:
1. Ownership/expected-prior-state fingerprint-aware Workspace publication and safe reconciliation, without overwriting concurrent user changes.
2. ArtifactManager registration for production and generic output only after exact Workspace read-back, preserving request/operation identity.
3. Complete #298 admission-to-execution and exact artifact acceptance.
4. Complete #302 lifecycle/freshness/recovery/active-provider cancellation evidence and real Desktop acceptance.

Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Re-audit of all live open PR capabilities (NOT VALIDATED)

Audit baseline: `main` at `c9bcee322206784bbc7c761582ed064a5884d294`. Canonical contracts reread: `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, `docs/02_SYSTEM_ARCHITECTURE.md`, `docs/protocols/ACTION_PROTOCOL.md`, `docs/protocols/REQUEST_LIFECYCLE.md`, and `docs/protocols/PROVIDER_CONTRACT.md`.

### Live open PR inventory and disposition

| PR | Live state / base | Main-relative compare | Capability decision |
|---|---|---:|---|
| [#298](https://github.com/MiladShzDev/workflow/pull/298) | OPEN / DRAFT / `merged=false`; base `main`; head `fix/existing-workspace-task-admission` at `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | 207 ahead / 626 behind; 37 changed files | PARTIAL / NOT ACCEPTED / KEEP OPEN. Existing-workspace task admission is a genuine remaining end-to-end gap, but the branch crosses provider planning, semantic conversion, execution engine, application integration, scheduler and Desktop bridge. Existing intent handoff/scheduler/path-matching slices are already represented on main. Do not import branch wholesale. Raw provider-planning exception text in correction feedback remains disallowed; use bounded, allowlisted reason codes. |
| [#302](https://github.com/MiladShzDev/workflow/pull/302) | OPEN / DRAFT / `merged=false`; stacked base `fix/semantic-admission-verification-operations`; head `fix/adaptive-chatgpt-sse-capture` at `b37533d2c4a7930f6d138ddc7c150f63105609d7` | 593 ahead / 626 behind against main; 51 changed files | PARTIAL / NOT ACCEPTED / KEEP OPEN. Main already has bounded terminal semantic fallback, pre-activation cancellation and content-free diagnostics; fixed 1 MiB capture cap is intentional under ADR-048. Do not port adaptive 1–8 MiB capture or retarget/merge this stacked PR blindly. Freshness/lifecycle/process recovery, active-provider cancellation proof and real Desktop acceptance remain unresolved. |
| [#305](https://github.com/MiladShzDev/workflow/pull/305) | OPEN / DRAFT / `merged=false`; base `main`; head `fix/provider-capability-alias-routing-2026-10-15` at `0a24773588e9f27931ad4626ae06b675a9392592` | 369 ahead / 626 behind; 65 changed files | PARTIAL / NOT ACCEPTED / KEEP OPEN. Capability alias matching, Markdown/plain-text extraction, explicit format contract and exact read-back checks already exist on main in equal or stronger form. Remaining ArtifactManager auto-registration and transaction/concurrency-safe publication are not complete. Broad artifact registry and execution changes are coupled; no wholesale transplant. |

### Contract-driven classification

- **Complete and already present on main (no duplicate transfer):** `code-generation` ↔ `coding` matching without equating `code-execution` to coding; extension-aware Markdown/plain-text generation/extraction; explicit `format_id`; registered text-format validation; exact Workspace read-back checks; bounded semantic terminal fallback; pre-activation cancellation; existing request/Action envelope validation; canonical Action mutation boundary.
- **Partial capability worth completing, but no isolated safe patch proven in this pass:** existing-workspace admission through provider execution to exact artifact acceptance (#298); semantic-admission capture freshness and full Desktop lifecycle/recovery/cancellation evidence (#302); transaction-safe Workspace publication plus automatic registration after read-back (#305).
- **Not accepted for transfer:** PR #298’s cross-layer execution/application changes; PR #302’s adaptive capture budget and broad WebView lifecycle changes; PR #305’s broad artifact-capability registry/publication changes. They are either already represented on main in stronger form or coupled to invariants that require focused implementation and evidence. Git ahead/behind counts are history divergence, not feature-completion metrics.
- **Architecture invariant:** provider output remains untrusted; all Workspace mutation stays within `ActionProtocol → ActionValidator → ActionExecutor`; `ProjectExecutionLoop` remains the sole project execution authority. No parallel writer/executor or blind rollback is permitted.

### Implementation queue — first work when implementation resumes on main

1. **P0 — Workspace publication ownership and concurrency safety:** design an expected-prior-state fingerprint/ownership protocol and reconciliation strategy; never rollback over concurrent user edits.
2. **P0 — Verified artifact registration:** connect production and generic composition paths to the existing `ArtifactManager` only after exact Workspace read-back, preserving request/operation identity and failure semantics.
3. **P1 — #298 acceptance chain:** complete admission → execution → canonical Action path → exact requested file content → Workspace read-back, with real unprefixed PROJECT/Desktop evidence.
4. **P1 — #302 lifecycle completion:** complete freshness correlation, bounded recovery, active-provider cancellation proof and real Desktop acceptance while preserving the current bounded capture contract.
5. **Validation remains mandatory before acceptance:** the project constraint forbids running tests, formatter, analyzer/linter, build, link checker, CI or Desktop E2E in this workflow; therefore no branch is marked validated or accepted here.

### Closure and branch-ref status

No open PR has all intended capability slices proven transferred or explicitly superseded. #298, #302 and #305 remain open. No branch was deleted or moved; this connector does not expose a remote branch-ref deletion operation. No runtime source change was made in this audit because no independent safe missing code slice was proven. Documentation-only register update.

Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Continuation pass: live PR metadata and acceptance evidence (NOT VALIDATED)

Re-read the current open PR descriptions and metadata against the architecture contracts. The three open PRs remain drafts and unmerged:
- #298: `state=open`, `draft=true`, `merged=false`; latest stated diagnosis is PROJECT-classified root-relative file operations without resolvable Project identity, rejected before provider planning. The proposed narrow fallback is still not proven through real Desktop exact-content read-back.
- #302: `state=open`, `draft=true`, `merged=false`; the PR metadata includes a non-null `merge_commit_sha`, but this is not evidence of a merged PR and must not be treated as acceptance. The proposal still conflicts with ADR-048 where it enlarges the fixed 1 MiB capture budget. Fresh fallback freshness checks do not replace complete lifecycle/recovery/cancellation acceptance.
- #305: `state=open`, `draft=true`, `merged=false`; its description confirms the original provider routing / Markdown extraction issue and later privacy-safe diagnostics. Current main already contains the alias and extension-aware extraction behavior; diagnostics alone do not prove the exact artifact path works end to end.

No PR has a complete, independently safe missing capability slice proven ready for transfer in this pass. No runtime source change, PR closure, or branch deletion was performed. Preserve the four implementation priorities listed above. Do not close branches merely because a merge SHA exists, and do not interpret compare ahead/behind counts as completion evidence. The remote branch deletion operation remains unavailable through the connected GitHub actions.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Exact-ref verification of previously isolated migration branches (NOT VALIDATED)

This pass checked exact file blob identities on each migration ref against current `main`, not just commit ancestry or compare counts. Canonical Action/Request Lifecycle/Provider contracts remain in force.

### Refs with all scoped files already identical to main

- `migration/phase25-7-webkit-process-recovery-2026-10-16`: all four compare-listed files are identical by blob to main: `desktop/lib/webviews/ai_webview.dart` (`4552ebb048a903999993e3ef8b4d2e22d412748e`), `desktop/lib/webviews/ai_webview_manager.dart` (`4591d85a50ade0246bfb2ae801273c14e101029a`), `desktop/lib/webviews/provider_runtime.dart` (`4e2fbbb0b15bad767892f05bd751b04f1ab5d366`), and `desktop/test/webviews/ai_webview_manager_test.dart` (`2229bb29c4bc233736b7acb2db96d50e0f2b02eb`). The four commits are therefore superseded in content on main; no code transfer is needed.
- `migration/existing-workspace-real-action-readback-test-2026-10-16`: the only changed file `backend/tests/test_execution_engine_local_actions.py` is identical to main (blob `4a2a11902b129fd3277a7e47e3f00cc2e128cbd1`). Scoped test capability already exists on main.
- `migration/phase25-7-visibility-verifier-regressions-2026-10-16`: the only changed file `backend/tests/test_workspace_visibility_verifier.py` is identical to main (blob `eda48c72aadaa1ec3e72fc128afd2ad951bd4870`). Scoped regression coverage already exists on main.

**Disposition:** these three refs are `SUPERSEDED BY MAIN CONTENT`; no PR was identified for these refs in the live open-PR inventory, so there is no PR to close. The available GitHub connector still has no remote branch-ref deletion operation; their remote refs have not been deleted. Do not claim branch deletion. Exact blob equality establishes content presence only, not test execution or acceptance.

### Refs deliberately retained

- `migration/provider-planning-repair-regression-tests-2026-10-16`: one test file has a branch-only change relative to the merge base, but prior/current main contains stronger privacy-safe correction assertions and the branch version is older/narrower. No test transplant made without validating its assertions against current production behavior.
- `migration/phase25-7-webkit-process-recovery-2026-10-16` process recovery is not considered validated merely because its scoped files match main; lifecycle/cancellation/Desktop acceptance remains pending under Phase 25.7.

No runtime source code was changed. No PR was closed. The three refs proven content-identical are documented as superseded, but remote branch deletion is unavailable through the connected actions. Keep the four implementation priorities above and the overall Phase 25.7 OPEN / NOT ACCEPTED state.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Open-PR source-delta review and safe-transfer decision (NOT VALIDATED)

Refreshed the live open-PR inventory and reviewed changed runtime hunks for #298, #302 and #305 against the canonical Provider, Request Lifecycle and Action Protocol contracts. The inventory still contains these three open draft PRs; no additional open PR appeared.

### PR #298 — existing-workspace admission: PARTIAL / KEEP OPEN

- The branch proposes routing bounded existing-workspace operations through the established execution path, but Phase 25.7 acceptance still requires real Desktop provider-planning/execution, canonical Action validation, exact file-content read-back and visible Workspace evidence.
- Source delta includes passing str(first_error)[:240] from Provider planning normalization into the correction prompt. This can disclose provider-derived/user-controlled validation text and is not a safe slice to transplant. Correction feedback must be an allowlisted reason code, not raw exception text.
- The admission changes are coupled to NLU adaptation and require proof that unsupported operation graphs fail closed and explicit Project identity still uses the ProjectExecutionLoop. No runtime slice transferred.

### PR #302 — SSE and lifecycle: PARTIAL / KEEP OPEN

- The adaptive 1–8 MiB capture budget remains incompatible with ADR-048's fixed 1 MiB ceiling; do not transplant it.
- The patch also introduces extra verification-operation adaptation (verify_file_content, UI visibility and reporting) inside application intent integration. This is not a safe isolated change: exact read-back, UI evidence, operation-result semantics and lifecycle terminal-state handling must remain aligned with the existing verification protocol. Do not transplant these operations as a partial shortcut.
- Generation-keyed WebKit process recovery and related manager tests were independently compared with the migration recovery ref; the scoped file blobs already match current main. No duplicate transfer is needed, but that does not validate process recovery end-to-end.
- Freshness-gated semantic fallback still does not establish complete request correlation, active-provider cancellation, bounded recovery and actual Desktop acceptance.

### PR #305 — routing and Markdown artifact output: PARTIAL / KEEP OPEN

- Capability alias matching and extension-aware Markdown/plain-text extraction are already present in main or overlap stronger current behavior. The remaining ArtifactManager publication/read-back and concurrency-safe Workspace publication are coupled to artifact lifecycle and failure semantics; no independent missing safe slice was established.
- Generic transplant is prohibited because the branch is broad and heavily diverged.

### Additional branch comparison

- fix/execution-response-success-contract is substantially behind and diverged, touching the execution response contract and its regression test. No transplant was made because the exact historical delta must be reconciled with current response/terminal-state contracts before reuse.
- fix/phase25-7-semantic-sse-capture-main and fix/provider-bridge-preserve-provider-failure-reason are behind main with no branch-only file delta reported by the compare operation; no transfer is required from those refs based on this evidence.

### Final disposition for this pass

No runtime code or test code was changed: every newly inspected candidate either already exists in main, conflicts with a binding architecture decision, or is coupled to an unproven end-to-end contract. PR #298, #302 and #305 remain OPEN / DRAFT / NOT ACCEPTED. No PR was closed because no PR has all intended capability slices transferred or explicitly superseded. Remote branch deletion remains unavailable through the connected GitHub actions, so no branch deletion is claimed.

Implementation-first queue for the next main work session remains:
1. P0 — Workspace publication ownership/concurrency safety and expected-prior-state reconciliation; never blindly roll back over concurrent user edits.
2. P0 — Verified Artifact registration only after exact secure Workspace read-back, preserving request/operation identity and failure semantics.
3. P1 — #298 full admission → provider execution → canonical Action path → exact requested file → read-back and real Desktop evidence.
4. P1 — #302 freshness correlation, bounded lifecycle recovery, active-provider cancellation proof, fixed ADR-048 capture budget and Desktop acceptance.
5. P1 — #305 routing/artifact behavior only where current main lacks it, followed by transaction-safe publication/reconciliation.

Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE. This register is an evidence/status update, not an acceptance claim.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).

## 2026-10-16 — Follow-up source review: artifact publication and execution-response branches (NOT VALIDATED)

Re-read the current canonical entrypoint, system architecture, ADRs, Provider Contract, Request Lifecycle, and Action Protocol before comparing the latest open PR heads and the divergent execution-response branches. Current source was inspected directly on `main`; this section supersedes older statements below wherever they imply that production/generic Workspace read-back is absent.

### Current main capability baseline (source-verified, not runtime-validated)

- `backend/agent/runtime/project_execution_application.py` already validates registered text-format provider output before canonical Action binding and verifies exact Workspace read-back content, byte size, SHA-256, and format after Action success through the shared secure `FileSystemManager`.
- `backend/agent/project/task_output_contract_executor.py` already performs registered-format validation plus exact Workspace read-back and metadata checks. It requires `FileSystemManager` and `ActionExecutor` to share the same `WorkspaceManager`; identity mismatches fail closed.
- `ArtifactManager.register` is the central registered-format validation authority, and direct lifecycle registration inherits that check. `SoftwareFactoryArtifactBoundary` delegates to this authority; unsupported binary registration fails closed.
- These checks do **not** make Workspace mutation + read-back + metadata registration one transaction. A post-mutation read-back failure can leave the file changed. Production and generic Task execution are still not automatically wired to register a verified artifact in `ArtifactManager` after exact read-back.
- The canonical Action boundary remains `ActionProtocol → ActionValidator → ActionExecutor`; `ProjectExecutionLoop` remains the sole project execution authority. No parallel writer, executor, scheduler, or recovery authority is permitted.

### Additional branch delta disposition

- `fix/execution-response-envelope-regression-2026-10-16` and `fix/execution-response-contract-2026-10-15` remain broad, heavily diverged cross-layer snapshots. Their `artifact_capability.py` is byte-identical to current main. Their `task_output_contract_executor.py` is older/weaker than main: it does not enforce the same WorkspaceManager identity binding and has less strict constructor-time format/workspace checks. No file transplant or wholesale merge is justified.
- The branch's additional `SoftwareFactoryArtifactBoundary` read-back code duplicates checks now centralized by `ArtifactManager.register`; its metadata cleanup does not make the preceding Workspace mutation transactional or provide expected-prior-state ownership/reconciliation. Do not transplant it as a concurrency-safety fix.
- `fix/execution-response-success-contract` remains unsuitable for source transplant: its execution-engine snapshot is older than main and its focused result-contract test is already identical to main.
- `migration/provider-planning-repair-regression-tests-2026-10-16` remains untransferred because its branch-only test is older/narrower than main's privacy-safe correction assertions.
- PR #298 remains PARTIAL / NOT ACCEPTED: no proven complete real Desktop admission → provider execution → canonical Action → exact file content → read-back chain. Raw `str(first_error)` correction feedback is not safe.
- PR #302 remains PARTIAL / NOT ACCEPTED: adaptive 1–8 MiB capture conflicts with ADR-048's fixed 1 MiB cap. Terminal semantic fallback and pre-activation cancellation are already on main; freshness/correlation, full lifecycle recovery, active-provider cancellation evidence and real Desktop acceptance remain open.
- PR #305 remains PARTIAL / NOT ACCEPTED: capability aliases, Markdown/plain-text extraction, explicit format contract, format validation and Workspace read-back already exist on main in equal or stronger form. Missing work is transaction/ownership-safe publication and automatic ArtifactManager registration after read-back, preserving request/operation identity.

### Updated implementation-first queue

1. **P0 — Workspace publication ownership and concurrency safety:** define expected-prior-state fingerprint/ownership and reconciliation; never blindly roll back over concurrent user edits.
2. **P0 — Verified Artifact registration:** wire production and generic execution to the existing `ArtifactManager` only after exact secure Workspace read-back, preserving project/task/operation identity and failure semantics.
3. **P1 — #298 acceptance:** close the full admission-to-exact-artifact evidence chain with real unprefixed PROJECT/Desktop evidence.
4. **P1 — #302 lifecycle:** complete freshness correlation, bounded recovery and active-provider cancellation proof while preserving ADR-048's 1 MiB cap; obtain real Desktop acceptance.
5. **P1 — execution-response branches:** only reconsider a narrowly isolated delta if it is absent from current main and independently satisfies the response/terminal-state contracts; do not transplant the divergent snapshots.

### Final disposition for this pass

No new runtime or test code was transferred because each newly inspected candidate was already present in stronger form on main or coupled to unproven transaction/lifecycle contracts. PRs #298, #302 and #305 remain OPEN / DRAFT / PARTIALLY MIGRATED / NOT ACCEPTED. No PR qualifies for closure because its full intended capability set is neither proven transferred nor formally superseded. Remote branch-ref deletion remains unavailable through the connected GitHub actions; no branch deletion is claimed. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

## 2026-10-16 — Consolidated remaining-capability review for open PRs #298, #302, #305 (NOT ACCEPTED)

This pass re-fetched all three live PR heads and compared remaining implementation deltas with current `main` and the binding architecture contracts. This is a disposition record, not runtime validation.

### PR #298 — existing-workspace admission and planning handoff

- **Already superseded on main:** scheduler final-batch checkpoint/resume behavior in `backend/agent/domain/task_scheduler.py` is byte-identical between the PR head and main. Do not transplant it again.
- **Do not transfer:** the branch passes `str(first_error)[:240]` into provider correction feedback. Provider responses and validation messages are untrusted and may include user-controlled content. Current main passes only the exception type, which is safer; retain that behavior.
- **Remaining candidate:** existing-workspace request admission/execution-intent handoff in `application_intent_integration.py`, together with production Action binding and exact requested-file acceptance in `project_execution_application.py`. These changes are coupled to identity resolution, NLU operation normalization, output-contract matching and the canonical Action path; divergent file snapshots are not a safe transplant.
- **Disposition:** no runtime transfer. Keep PR open for a bounded, real Desktop acceptance chain: unprefixed PROJECT admission → provider planning/execution → canonical ActionProtocol/ActionValidator/ActionExecutor → exact expected file content and secure Workspace read-back, with request/project/task/operation identity preserved. Unsupported operation graphs must fail closed.

### PR #302 — SSE capture, semantic fallback, verification operations and visibility evidence

- **Do not transfer:** adaptive capture budgets (4 MiB default, 1–8 MiB bounds) violate ADR-048's fixed 1 MiB capture ceiling. The byte limit must not be raised to compensate for extraction or transport failures.
- **Already present in main:** terminal semantic fallback and bounded pre-activation cancellation are present in the current architecture/source baseline. The WebKit recovery branch's scoped files were separately found byte-identical to main in the prior comparison; identical content is not E2E acceptance.
- **Remaining candidate:** `WorkspaceVisibilityVerifier` and the new `verify_file_content`, `verify_workspace_ui_visibility`, and `report_operation_results` operation adaptation. These are not accepted as an isolated transfer because event correlation, freshness, operation results, UI evidence and request terminal-state semantics must agree. The current branch is substantially diverged across Desktop bridge, task service, Workspace UI and backend intent/lifecycle paths.
- **Disposition:** no runtime transfer. Keep PR open pending proof of freshness and request correlation, bounded recovery, cancellation of an already-active provider, fixed 1 MiB capture behavior, and real Desktop acceptance. A completed SSE stream alone does not prove semantic admission or a successful artifact task.

### PR #305 — provider capability aliases and artifact publication

- **Already present on main:** `backend/agent/domain/artifact_capability.py` is byte-identical to the PR head. Capability alias routing and extension-aware Markdown/plain-text extraction overlap current behavior or are coupled to the execution path; no wholesale transplant.
- **Weaker than main:** the PR's `task_output_contract_executor.py` does not enforce the same `WorkspaceManager` identity binding and strict constructor-time checks as main. Do not replace the main implementation with it.
- **Remaining candidate:** the branch adds real Workspace text read-back checks to `SoftwareFactoryArtifactBoundary` before calling the existing `ArtifactManager`. This is directionally useful as defense-in-depth, but it duplicates registered-format/content metadata checks and does not make Workspace mutation, read-back and registration transactional. A read-back failure can still leave the file mutated; no ownership/expected-prior-state reconciliation is supplied.
- **Disposition:** do not transplant the boundary patch as a transaction-safety fix. Treat automatic verified Artifact registration after exact secure read-back as P0 integration work shared by production and generic Task paths, and design Workspace publication around expected-prior-state fingerprints/ownership and concurrency-safe reconciliation before claiming atomicity.

### Consolidated transfer decision

- **Safe isolated runtime transfers from these three heads in this pass: none.**
- **Superseded by main:** scheduler checkpoint/resume delta in #298 and the artifact capability registry source in #305; previously compared scoped WebKit recovery/migration files remain content-identical to main. This supersedes only those exact scoped contents, not the full PRs or their end-to-end goals.
- **Must remain open:** #298, #302 and #305 are still OPEN / DRAFT / PARTIALLY MIGRATED / NOT ACCEPTED. Their complete intended capability sets are neither proven accepted nor formally superseded. Do not close them or claim remote branch deletion.
- **P0 implementation order:** (1) expected-prior-state/ownership-safe Workspace publication and reconciliation; (2) register a verified Artifact in the existing ArtifactManager only after exact secure Workspace read-back while preserving request/project/task/operation identity and failure semantics.
- **P1 acceptance order:** (3) complete #298's real Desktop PROJECT → Action → exact read-back chain; (4) complete #302's correlated freshness, bounded recovery and active-provider cancellation proof under the 1 MiB cap; (5) reconsider #305 only for a narrowly isolated gap not already covered by main.
- Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 remains BLOCKED; Phase 28 remains RESERVED / NOT ACTIVE.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).

## 2026-10-16 — Live GitHub recheck after handoff (source-only; NOT ACCEPTED)

Live metadata and scoped file-content checks were refreshed against GitHub. This confirms the previous disposition; it does not provide runtime or Desktop acceptance evidence.

| PR | State | Draft | Merged | Base SHA | Head SHA | Current disposition |
| --- | --- | --- | --- | --- | --- | --- |
| #298 | OPEN | true | false | `ad340a803a1ca7851b1880b881a3661a40a3850d` | `7b14f04bcd34ea92fc9ab8302512925cdf448ea4` | Keep open; no safe isolated runtime transfer established |
| #302 | OPEN | true | false | `18da74cae6436f1a354657f6683b8abc7e91a390` | `b37533d2c4a7930f6d138ddc7c150f63105609d7` | Keep open; retain fixed 1 MiB cap; coupled lifecycle work remains unaccepted |
| #305 | OPEN | true | false | `cd3de6591e099b73c0ce258d38d204a7f469463b` | `0a24773588e9f27931ad4626ae06b675a9392592` | Keep open; alias/extraction overlap main; publication gap remains blocked |

Fresh content-SHA comparisons confirm the exact scoped files below are identical between main and the respective head:
- #298: `backend/agent/domain/task_scheduler.py` — blob `bf933a8212c7560bf87468b9df8cdc2d3714f7f3`.
- #305: `backend/agent/domain/artifact_capability.py` — blob `53c8805b8f09fb44d1206e4063b6b8de933dce95`.

Fresh content-SHA checks also confirm the following files remain different and must not be replaced wholesale:
- #298: `backend/agent/runtime/application_intent_integration.py` — main `16f301cbbf356f13acc2382b7062bb3fb32e78f9`; head `90aaa0be2d2d19a319965521611389f8a83825ce`.
- #305: `backend/agent/project/task_output_contract_executor.py` — main `5f2fc5cddf5df040189c008acd92a3004c1c11e1`; head `0b1d24cfd6ae61e7ab204a6057c69b32dd240739`.
- #302: `desktop/lib/services/webview_bridge_service.dart` — main `3e2f5da7237547303df5b455c71c7092cc1c1d37`; head `6d0e6ca53441da015650575c98fffc6e22eda52e`.

The refreshed patch inventory still shows broad, divergent changes (#298: 37 files; #302: 34 files; #305: 65 files). No runtime code was transferred. The existing P0 priorities remain (1) ownership/expected-prior-state-aware Workspace publication and reconciliation, and (2) verified Artifact registration through the existing ArtifactManager only after exact secure read-back, preserving request/project/task/operation identity. Do not close any PR: every PR still has unresolved capability or acceptance requirements. No remote branch deletion was performed or claimed.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint).


## 2026-10-16 — Contract-led follow-up migration (PARTIAL / NOT VALIDATED)

### Safe slice ported from PR #302

- Commit: `3e03d00fa84a1c5879176c30c707703b40e5c5ae`.
- File: `desktop/lib/services/webview_bridge_service.dart`.
- Change: moved the initial Provider response snapshot into the request's existing `try/finally`. If WebView/JavaScript snapshot acquisition throws, the existing `_finishRequest(requestId)` cleanup now runs rather than leaving the request marked active. This is a narrow lifecycle-safety improvement and does not change SSE limits or execution authority.
- Source was taken from the independently useful cleanup invariant in PR #302, not from its full divergent file. Main retains the 1 MiB SSE cap and the existing terminal semantic fallback.
- Post-write verification completed: fetched `main` file SHA is `ca31565320335a5743a8ffd2c8e1e61269da2a1f`; exact expected cleanup placement and 1 MiB SSE cap were confirmed. This verifies source content only, not runtime correctness. No test, formatter, analyzer, build, CI, link checker, or Desktop E2E was run (project constraint).

### Branch capability completeness and disposition

| PR | Contract-led capability status on branch | Main status after this slice | Final disposition |
|---|---|---|---|
| #298 `fix/existing-workspace-task-admission` | PARTIAL / NOT ACCEPTED. Scheduler checkpoint/resume and existing-workspace admission overlap main; scoped scheduler blob is identical. Remaining admission/execution integration and Phase 25.7 exact read-back acceptance are not established. | No additional runtime change from this PR in this pass; application integration differs but is coupled to execution identity and downstream lifecycle. | KEEP OPEN. Not all branch code/capabilities are transferred; do not close or delete branch. |
| #302 `fix/adaptive-chatgpt-sse-capture` | PARTIAL / NOT ACCEPTED. Terminal handling/fallback and pre-activation cancellation overlap main; this pass additionally ports exception-safe initial-snapshot cleanup. Adaptive 4–8 MiB/deviceMemory capture remains intentionally unadopted. Controller-bound active cancellation, freshness/correlation/recovery, and Desktop acceptance remain unresolved. | One bounded lifecycle cleanup improvement is now on main; full bridge file remains divergent. | KEEP OPEN. Not all branch code/capabilities are transferred; do not close or delete branch. |
| #305 `fix/provider-capability-alias-routing-2026-10-15` | PARTIAL / NOT ACCEPTED. Alias routing, text artifact contracts and format/read-back slices overlap main. Remaining production ArtifactManager registration and transaction-safe Workspace publication are not proven complete. | Do not replace main executor: main's scoped implementation differs and preserves stricter identity/security checks. | KEEP OPEN. Not all branch code/capabilities are transferred; do not close or delete branch. |

### Required first work when implementation resumes on main

1. P0 — design and implement ownership- plus expected-prior-state/fingerprint-aware Workspace publication/reconciliation; never blind-rollback a concurrent writer.
2. P0 — connect production/generic outputs to the existing ArtifactManager only after exact secure Workspace read-back, preserving request/project/task/operation identity, size and digest checks, and failure semantics. Do not introduce a second executor, filesystem writer, scheduler, verifier or artifact authority.
3. P1 — finish #298's real Desktop Project → Action → exact read-back acceptance; #302's request freshness/correlation, bounded recovery and active-Provider cancellation proof without enlarging the 1 MiB cap; then reassess only isolated remaining #305 gaps.

No branch qualifies for closure because none has all branch-only capabilities transferred or explicitly superseded with evidence. No PR was closed and no remote branch ref was deleted. Phase 25.7 remains OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Follow-up source comparison and final disposition check (NOT VALIDATED)

This follow-up re-read the live main TaskOutputContractExecutor and the same file at PR #305 head after the previous register entry. Source blob evidence:

- main backend/agent/project/task_output_contract_executor.py: `5f2fc5cdd5fdf040189c008acd92a3004c1c11e1`.
- PR #305 head backend/agent/project/task_output_contract_executor.py: `0b1d24cfd6ae61e7ab204a6057c69b32dd240739`.
- main docs/protocols/PROVIDER_CONTRACT.md: `0ab6d2e80ae4648d079707b882006e5e1b7b17b0`.

The PR #305 executor snapshot is not a safe transplant: compared with current main, it does not preserve the constructor's requirement that the ActionExecutor have a WorkspaceManager and that the secure FileSystemManager share that exact same WorkspaceManager instance. It also does not solve the documented missing ArtifactManager registration after exact read-back, nor ownership/expected-prior-state-safe publication. Keep the current main implementation; no runtime slice from this executor is accepted in this pass.

### Closure gate — refreshed

- **#298 — KEEP OPEN / PARTIALLY MIGRATED / NOT ACCEPTED.** Existing Workspace admission and scheduler pieces do not prove the full admission → canonical Action → secure read-back chain or the real Desktop acceptance requirement.
- **#302 — KEEP OPEN / PARTIALLY MIGRATED / NOT ACCEPTED.** Keep ADR-048's 1 MiB SSE capture cap. The exception-safe snapshot cleanup slice is already on main; the remaining freshness/correlation/recovery and active-Provider cancellation evidence is unresolved.
- **#305 — KEEP OPEN / PARTIALLY MIGRATED / NOT ACCEPTED.** Capability registry is already on main; the branch executor is weaker than main's identity/security guards and does not close publication transaction or post-read-back registration gaps.

No branch is eligible for closure/deletion because unresolved branch-only capabilities remain. The connected GitHub actions available in this session expose PR state updates but no remote branch-delete operation; therefore no branch deletion was performed or claimed. Reassess closure only after each branch's complete capability inventory is marked transferred or demonstrably superseded with evidence.

**First implementation queue on main remains:** (P0) ownership- and expected-prior-state/fingerprint-aware Workspace publication/reconciliation; (P0) registration through the existing ArtifactManager only after exact secure read-back with identity and failure semantics preserved; (P1) real Desktop acceptance for #298 and request freshness/correlation/bounded recovery/active cancellation proof for #302; then reassess remaining #305 slices. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Audit of four standalone migration branches (NOT VALIDATED)

Fresh `main` vs branch blob checks were performed for the scoped files of four migration-prefixed branches. These are separate from the three currently open PRs.

| Branch | Evidence | Disposition |
|---|---|---|
| `migration/existing-workspace-real-action-readback-test-2026-10-16` | `backend/tests/test_execution_engine_local_actions.py` is byte-identical to main, blob `4a2a11902b129fd3277a7e47e3f00cc2e128cbd1`. | **ALREADY IN MAIN / SUPERSEDED.** No test slice remains to transfer. |
| `migration/phase25-7-visibility-verifier-regressions-2026-10-16` | `backend/tests/test_workspace_visibility_verifier.py` is byte-identical to main, blob `eda48c72aadaa1ec3e72fc128afd2ad951bd4870`. | **ALREADY IN MAIN / SUPERSEDED.** Main already contains the stronger/current verifier regression set. |
| `migration/phase25-7-webkit-process-recovery-2026-10-16` | All four scoped files are byte-identical to main: `desktop/lib/webviews/ai_webview.dart` `4552ebb048a903999993e3ef8b4d2e22d412748e`; `desktop/lib/webviews/ai_webview_manager.dart` `4591d85a50ade0246bfb2ae801273c14e101029a`; `desktop/lib/webviews/provider_runtime.dart` `4e2fbbb0b15bad767892f05bd751b04f1ab5d366`; `desktop/test/webviews/ai_webview_manager_test.dart` `2229bb29c4bc233736b7acb2db96d50e0f2b02eb`. | **ALREADY IN MAIN / SUPERSEDED.** No runtime or test changes remain to transfer. |
| `migration/provider-planning-repair-regression-tests-2026-10-16` | Branch test blob `4e487588859961ba20fe9180350882a4f9a1abdc` differs from main `f2a870fc7806edd66320f18fe6772f59dcdd1782`; main's file is newer/larger (735 lines vs 693) and contains newer assertions absent from the branch snapshot. | **SUPERSEDED BY MAIN / NO TRANSFER.** Do not copy the older test file over main. Its branch-only state is not a safe additive patch without a focused diff and validation. |

These four branches do not appear among the current open PR results; the only open PRs in this audit are #298, #302 and #305. A Git branch itself is deleted rather than “closed”. The connected GitHub actions available in this session do not expose a remote branch-delete/ref-delete operation, so these four superseded branch refs were **not deleted**. They are eligible for deletion by a repository maintainer after confirming the above blob evidence. No PR was closed as a substitute for deleting a branch.

### Current open PR closure gate

- #298 — **KEEP OPEN / PARTIAL / NOT ACCEPTED**: full admission-to-canonical-Action-to-exact-read-back path and real Desktop acceptance remain unproven.
- #302 — **KEEP OPEN / PARTIAL / NOT ACCEPTED**: retain ADR-048's 1 MiB SSE cap; active Provider cancellation and request freshness/correlation/recovery remain unresolved. Existing bounded snapshot-cleanup slice is already on main.
- #305 — **KEEP OPEN / PARTIAL / NOT ACCEPTED**: the branch executor does not preserve main's stronger WorkspaceManager identity guards and does not complete transactional publication or ArtifactManager registration after exact secure read-back.

Implementation-first queue remains P0 ownership/expected-prior-state-safe Workspace publication/reconciliation; P0 existing ArtifactManager registration only after exact secure read-back; then P1 acceptance/lifecycle evidence for #298/#302 and a fresh isolated-gap review for #305. No new runtime code was transferred in this audit. Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Follow-up audit of execution-response and semantic-SSE branches (source-only; NOT VALIDATED)

Audit scope: live main content plus additional refs not dispositioned in the previous four-standalone-branch pass. No tests, formatters, analyzers, linters, builds, CI, link checks, or Desktop E2E were run.

| Branch | Live compare to main | Source evidence | Disposition |
|---|---:|---|---|
| fix/execution-response-success-contract | 2 ahead / 3445 behind; 2 files | backend/tests/test_execution_engine_action_results_contract.py is byte-identical to main (blob 59451ac8a0cf6bfa15793dae81238f2b7c806e1c). Its backend/agent/execution/execution_engine.py is an older implementation (branch blob 759cc91e286a983212a10b7008a6c78e226d2063; main blob c3a0f2acda6ee96b4c4be0f946cdcf3bac84376d) predating current provider routing, semantic-intent, visibility-verifier, and lifecycle safeguards. | SUPERSEDED BY MAIN / NO TRANSFER. Eligible for deletion after confirming no external dependency; remote ref deletion is unavailable here. |
| fix/provider-bridge-preserve-provider-failure-reason | 0 ahead / 645 behind; no files | No branch-only commits relative to main. Current NaturalLanguageIntentResolver diagnostic preserves the bounded machine-readable provider failure code without logging response content; main has a focused regression test. | ALREADY IN MAIN / NO TRANSFER. Eligible for deletion; remote ref deletion unavailable here. |
| fix/phase25-7-semantic-sse-capture-main | 0 ahead / 1194 behind; no files | No branch-only commits relative to main. | ALREADY IN MAIN / NO TRANSFER. Eligible for deletion; remote ref deletion unavailable here. |
| fix/phase25-7-semantic-sse-capture-limit | 105 ahead / 648 behind; broad divergent tree | Its semantic-admission operation test is already present on main (main blob 16b33cadf27aa34342a1aa9f7c4cdbb76be7c121; branch blob 0240fd9c3f4437c6b7f10ac9a4f61570fdd40246). Main's semantic NLU already normalizes non-negative integer dependency indexes and preserves bounded provider failure reasons. Main retains the documented 1 MiB SSE capture cap; do not import the branch's narrower capture-limit variant or merge its divergent runtime snapshot wholesale. Coupled semantic-NLU, execution, and bridge changes are not individually proven superseded. | PARTIALLY SUPERSEDED / NEEDS EVIDENCE. No isolated transfer established; keep the ref until the remaining branch-only capability inventory is reviewed. |
| fix/execution-response-contract-2026-10-15 | 367 ahead / 648 behind; 65 files | Broad cross-layer divergence across provider planning, semantic conversion, execution engine, artifact capability/output contracts, Desktop bridge, tests and docs. Runtime files overlap unresolved #298/#302/#305 areas; history counts are not capability counts. | NEEDS EVIDENCE / DO NOT DELETE. No wholesale merge; continue file-by-file inventory. |
| fix/execution-response-envelope-regression-2026-10-16 | 371 ahead / 648 behind; 65 files | Broad cross-layer divergence substantially overlaps the prior execution-response branch. Bridge and validation-log diffs are not independent proof of a safely portable feature. | NEEDS EVIDENCE / DO NOT DELETE. No wholesale merge; continue file-by-file inventory. |

### Closure and next-work gate

- Open PRs #298, #302, and #305 remain OPEN / PARTIALLY MIGRATED / UNRESOLVED. First implementation work on main remains: (P0) ownership- and expected-prior-state-safe Workspace publication/reconciliation; (P0) register artifacts with ArtifactManager only after exact secure Workspace read-back while preserving identity and failure semantics; then (P1) complete real Desktop acceptance for #298 and request freshness/correlation plus active-provider cancellation evidence for #302.
- Branches classified SUPERSEDED / ALREADY IN MAIN are deletion candidates, not deleted: the connected GitHub operations expose no remote branch-ref deletion operation. No PR was closed as a substitute.
- The two broad execution-response branches and semantic-SSE capture-limit branch remain preserved because the full capability inventory is incomplete. Compare counts are not feature-completion evidence.
- Validation remains NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — Follow-up execution-response inventory and branch disposition (SOURCE-ONLY; NOT VALIDATED)

Live main ref at this audit: `5f159b1b2d26b28ce03b182d566828c603dfbebc`. No runtime files were changed in this pass. No tests, formatter, analyzer, linter, build, link checker, CI, or Desktop E2E were run.

### Fresh live compare

| Branch | Ahead / behind main | Files in compare | Capability disposition |
|---|---:|---:|---|
| `fix/execution-response-contract-2026-10-15` | 367 / 651 | 65 | `NEEDS EVIDENCE` for remaining cross-layer unique behavior; no wholesale port |
| `fix/execution-response-envelope-regression-2026-10-16` | 371 / 651 | 65 | `NEEDS EVIDENCE` for remaining cross-layer unique behavior; no wholesale port |
| envelope branch compared with contract branch | 4 / 0 | 3 | Only Desktop bridge regression tests and two history docs differ; no distinct runtime change found |
| `fix/phase25-7-semantic-sse-capture-limit` | 105 / 651 | 28 | `PARTIALLY SUPERSEDED / NEEDS EVIDENCE`; retain |
| `fix/execution-response-success-contract` | 2 / 3448 | 2 | `SUPERSEDED BY MAIN` for the scoped regression test; old engine snapshot not accepted |
| `fix/provider-bridge-preserve-provider-failure-reason` | 0 / 648 | 0 | `ALREADY IN MAIN`; no branch-only diff |
| `fix/phase25-7-semantic-sse-capture-main` | 0 / 1197 | 0 | `ALREADY IN MAIN`; no branch-only diff |

Counts are commit-history metadata, not feature completion. The compare baseline is the live main SHA above and can change after subsequent commits.

### File-level evidence gathered for the two broad branches

The following current-main blobs were compared with both execution-response branches:

- `backend/agent/execution/coding_task_decomposer.py`: main `3f4ae13c6c7dfcee1351f9378b7c8f4d7272e14d`; both branches `91e1e6bc623ecb6128009f5b39bb151ce363d079`.
- `backend/agent/project/task_output_contract_executor.py`: main `5f2fc5cdd5fdf040189c008acd92a3004c1c11e1`; both branches `0b1d24cfd6ae61e7ab204a6057c69b32dd240739`. Preserve main's exact shared WorkspaceManager identity and read-back checks.
- `backend/agent/execution/execution_engine.py`: main `c3a0f2acda6ee96b4c4be0f946cdcf3bac84376d`; both branches `b9cd91e5c189023eee94fedfc4aa771b23013eba`. Branch snapshot is older and is not safe to replace wholesale.
- `backend/agent/runtime/application_intent_integration.py`: main `16f301cbbf356f13acc2382b7062bb3fb32e78f9`; both branches `90aaa0be2d2d19a319965521611389f8a83825ce`. Identity and request lifecycle coupling remains unresolved.
- `backend/agent/domain/provider_project_planning.py`: main `c74ee02ce1edff040fb022da5e4d52643ee74835`; both branches `7be8c97c96f5be4e3b0a22e122702012a54484fe`. The structured documentation-intent capability is already present in main; the branch version is not a missing feature to transplant.
- `backend/agent/domain/task_scheduler.py`: identical blob `bf933a8212c7560bf87468b9df8cdc2d3714f7f3` on all three refs (`ALREADY IN MAIN`).
- `backend/agent/domain/artifact_capability.py`: identical blob `53c8805b8f09fb44d1206e4063b6b8de933dce95` on all three refs (`ALREADY IN MAIN`).
- `backend/agent/providers/capabilities.py`: main `1de895a0f4c9ca6ded3c66ad9b78a0d2fb22759f`; branches `556a62611f864c956e032810774172ea06069100`. Observed difference is comment wording only.
- `backend/agent/providers/routing.py`: main `b1fba358bee2ac8f4733d36cf64a4a46ed1110c6`; branches `e70727cfcb83a14d8b85bd2667f074315631b194`. No standalone behavioral improvement was established by the inspected difference.
- `desktop/lib/services/webview_bridge_service.dart`: main `ca31565320335a5743a8ffd2c8e1e61269da2a1f`; branches `b250724137b765214460470256b400c6b83e5f75`. The bridge change is coupled to request/SSE lifecycle and needs deeper hunk-level review before any transfer.
- `backend/tests/test_task_output_contract_executor.py` differs, while `backend/tests/test_artifact_capability_registry.py` is identical (`f9871961095d3284fb7f2e66d7e467a23f23d3f4`). Tests were inspected as source only and not run.

### Safe transfer decision

No new runtime hunk from these two 65-file branches was accepted in this pass: the inspected differences were older implementations, already-present capabilities, comment-only changes, or cross-layer lifecycle changes whose safety could not be isolated from available evidence. This is `NEEDS EVIDENCE`, not a claim that every remaining branch change is redundant. Continue inventorying each remaining file/capability and accept a bounded improvement if its canonical Action, Workspace ownership, failure semantics, and lifecycle contracts can be demonstrated.

### Branches eligible by content, but remote deletion unavailable

The following refs have no remaining branch-only capability identified in the scoped audit and are content-eligible for deletion after a final compare: `fix/execution-response-success-contract`, `fix/provider-bridge-preserve-provider-failure-reason`, `fix/phase25-7-semantic-sse-capture-main`, `migration/existing-workspace-real-action-readback-test-2026-10-16`, `migration/phase25-7-visibility-verifier-regressions-2026-10-16`, `migration/phase25-7-webkit-process-recovery-2026-10-16`, and `migration/provider-planning-repair-regression-tests-2026-10-16`. This is a deletion-candidate classification, not a claim that refs were deleted. The connected GitHub tool set exposes no remote branch-ref deletion operation; no PR was closed as a substitute for branch deletion.

The three open PRs remain unresolved and open: #298 (admission/real Desktop acceptance), #302 (freshness/correlation, bounded recovery and active-provider cancellation evidence), and #305 (transaction-safe Workspace publication and ArtifactManager registration after exact read-back).

### First implementation work when coding resumes on main

1. Design and implement Workspace publication/reconciliation with ownership and expected-prior-state protection; do not use blind rollback that could overwrite concurrent changes.
2. Wire verified production and generic-composition output into the existing ArtifactManager only after exact secure read-back, preserving request/operation identity and failure semantics.
3. Resume PR #298 Desktop acceptance and PR #302 active request lifecycle work only after P0 contracts are implemented or their dependency is made explicit.

Status remains: Phase 25.7 `OPEN / NOT ACCEPTED`; Phase 26 `BLOCKED`; Phase 28 `RESERVED / NOT ACTIVE`.


## 2026-10-16 — Continued branch inventory and safe design transfer (NOT VALIDATED)

### Safe transfer completed

- Transferred the branch-only design definition from `fix/execution-response-contract-2026-10-15` into `docs/history/PHASE25_BATCH25_8_GENERAL_ARTIFACT_PRODUCTION_CAPABILITY_DEFINITION_2026-10-15.md` (main commit `b5ea5361e74022460cfcdc8263ce58b785d5c752`). Only the normative capability definition, target flow, non-goals, and acceptance criteria were transferred. Branch-specific implementation-progress notes were deliberately excluded so branch claims are not presented as main evidence.
- Classification: `TRANSFERRED — INCOMPLETE` for the artifact-production design specification; implementation/acceptance remains incomplete. This is a documentation transfer, not a runtime capability claim.

### Continued source comparison and disposition

- `fix/execution-response-contract-2026-10-15`, `fix/execution-response-envelope-regression-2026-10-16`, and `fix/provider-capability-alias-routing-2026-10-15` remain cross-layer divergent. Current main already has the artifact capability registry and secure text read-back slice, but no independently safe runtime hunk was established in this pass. The branch's older `task_output_contract_executor.py` snapshot does not preserve main's `ActionExecutor.workspace_manager` identity guard and exact shared `FileSystemManager` boundary; it was not copied.
- `fix/adaptive-chatgpt-sse-capture` and `fix/semantic-admission-verification-operations` contain active-provider/page cancellation and controller-lifecycle changes not yet proven compatible with main's request lifecycle. The safe snapshot-acquisition try/finally behavior is already present on main. No cancellation code was transplanted; active-provider cancellation remains `NEEDS EVIDENCE`.
- `fix/phase25-7-semantic-sse-capture-limit` remains `NEEDS EVIDENCE`: do not raise the 1 MiB SSE cap or bypass ADR-048's bounded terminal fallback without request-correlated evidence.
- The unique artifact-production definition was absent from main and has now been transferred as a standalone specification. Its remaining implementation work is explicitly incomplete: ownership/expected-prior-state-safe publication and reconciliation; ArtifactManager registration only after exact secure read-back; binary-safe production; and end-to-end acceptance.

### Branch / PR closure decisions

- Open PRs #298, #302, and #305 remain open because their unique capabilities are not fully resolved. No PR was closed.
- The previously identified no-diff/superseded refs remain deletion candidates only after a final compare. The connected GitHub tools available here do not expose remote branch-ref deletion, so no branch was deleted and no deletion is claimed. PR closure is not a substitute for deleting a branch ref.
- Current live main baseline at the start of this continuation was `beb1673858f6ddc7afa88fcb51f2e5a42de853c4`; the design transfer created commit `b5ea5361e74022460cfcdc8263ce58b785d5c752`. Commit ahead/behind counts are historical comparisons and must not be interpreted as capability completion.

### First implementation work when coding resumes on main

1. Implement Workspace publication/reconciliation with explicit ownership and expected-prior-state comparison; no blind rollback over concurrent user changes.
2. Wire production and generic-composition outputs to the existing ArtifactManager only after exact secure read-back, preserving Task/request/operation identity and failure semantics.
3. Keep binary production fail-closed until byte-oriented canonical Action/write/read-back and registered structural validation are implemented.
4. Continue PR #298 admission/real Desktop acceptance and PR #302 active-provider cancellation/freshness/recovery only with request-correlated evidence.

Tests / formatter / analyzer / linter / build / link checker / CI / Desktop E2E: NOT RUN (project constraint). Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Literal file-content routing improvement transferred (NOT VALIDATED)

### Transfer completed into main

Source branches reviewed: `fix/mpa05-literal-file-content-routing`, `fix/persian-content-intent-converter`, `fix/intent-converter-persian-file-content`, and `fix/real-product-persian-file-content`.

A narrow, independently reviewable improvement from the literal-content routing work was transferred without replacing current main snapshots:

- Added a bounded English `containing exactly the text ...` / `with the text ...` extraction pattern to `backend/agent/semantic/intent_converter.py` and `backend/agent/semantic/action_mapper.py`.
- Added focused regression cases in `backend/tests/test_intent_converter_literal_content.py` and `backend/tests/test_action_mapper_literal_content.py` for the exact literal `MYAGENT_ACCEPTANCE_OK` and destination `acceptance_probe.txt`.
- Main blob SHAs after transfer: `backend/agent/semantic/intent_converter.py` = `8c72cf69f37ae1e69be27d66f8a99219dcaf2f3a`; `backend/agent/semantic/action_mapper.py` = `2cb07051a4443e06d0f5c764daabb5fc511adc22`; new tests = `b235902924791786366698cdc1c11a42b2514e43` and `8f50163b3876e9702b1727b760122e1ca254bd4d`.
- The existing path/action normalization and canonical Action boundary are unchanged. This is a parsing improvement only; it is not proof of Workspace mutation or artifact verification success.

Disposition: the literal-content extraction hunk is `TRANSFERRED — INCOMPLETE` pending the project's allowed validation and real canonical execution evidence. The older `coding_task_decomposer.py` and `execution_engine.py` snapshots from `fix/mpa05-literal-file-content-routing` were not copied because main has newer implementations and the branch's broad routing tests are coupled to its older engine shape. `fix/persian-content-intent-converter` contains an older converter snapshot; main's current converter is more complete and was preserved. The `fix/real-product-persian-file-content` regression test is byte-identical to the existing main test, so it needed no transfer.

### Additional branch decisions

- `fix/provider-request-identity-contract`: its request-identity contract/test files are already byte-identical to main; the service diff does not establish an additional safe behavioral improvement. `ALREADY IN MAIN / NEEDS NO TRANSFER`.
- `fix-command-recovery-verification`: its runtime and test snapshots are substantially older than main's production execution boundary and recovery/reconciliation wiring. No branch snapshot was copied; `SUPERSEDED BY MAIN` for the inspected scoped files, with no claim that runtime recovery acceptance has been validated.
- `fix/provider-runtime-build-notify` and `fix/provider-runtime-restore`: lifecycle changes remain broader than the isolated hunk reviewed here; no runtime transplant was made. Keep `NEEDS EVIDENCE` until controller generation, disposal, notification, and WebView lifecycle behavior are reconciled against main.

Open PRs #298, #302, and #305 remain unresolved and open. Branch-ref deletion is still unavailable through the connected GitHub operations; no branch deletion or PR closure is claimed. Tests / formatter / analyzer / linter / build / CI / Desktop E2E were NOT RUN. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.

## 2026-10-16 — Follow-up review: literal-content and Desktop provider-runtime branches (SOURCE-ONLY; NOT VALIDATED)

### Literal-content routing branch
- Rechecked live compare for `fix/mpa05-literal-file-content-routing`: 12 commits ahead / 2448 behind, with remaining file diffs in the decomposer, execution engine, analyzer, action mapper, intent converter and related tests.
- Main already has the literal-content guard in `CodingTaskDecomposer`, broader Markdown/plain-text extraction safeguards, and the narrow English literal-content extraction hunk previously transferred to `IntentConverter` and `ActionMapper`. The branch's decomposer/execution snapshots are older and do not justify replacing main. Its analyzer is an older snapshot without the current resolver integration. No additional code hunk was accepted.
- Final scoped disposition: **SUPERSEDED BY MAIN** for the inspected literal-content routing capability; this is not a claim that all historical branch content is equivalent. No open PR was found for this branch. The remote branch ref remains because the connected GitHub operations expose no branch-ref deletion action; it was not deleted.

### Persian literal-content branches
- `fix/persian-content-intent-converter` (2 ahead / 3448 behind) and `fix/intent-converter-persian-file-content` (2 / 3442): their scoped Persian regression coverage is already present on main; main's converter supports additional canonical operation types absent from the older branch snapshots. **SUPERSEDED BY MAIN** for inspected scope; no duplicate runtime port.
- `fix/real-product-persian-file-content` (2 / 3451): scoped ActionMapper regression file is identical to main. **ALREADY IN MAIN** for inspected scope; no duplicate port.

### Desktop provider-runtime branches
- `fix/provider-runtime-build-notify` (2 / 3448) and `fix/provider-runtime-restore` (11 / 3450) were compared against current manager/runtime/panel implementations. Main now includes lifecycle generation guards, disposed-state checks, manager listener notification, controller registration/reconciliation, runtime restore behavior, and a substantially expanded provider panel. The branch snapshots lack current lifecycle/controller guards or are materially older. No isolated behavior could be safely transplanted without regressing main's lifecycle contract.
- Disposition: **SUPERSEDED BY MAIN for inspected lifecycle slices; NEEDS EVIDENCE for any broader claimed runtime-restoration behavior**. This is source review only; no runtime lifecycle acceptance is claimed. Branch refs remain because deletion is unavailable through the connected GitHub operations; no PR closure was used as a substitute.

### Other scoped comparisons
- `fix-command-recovery-verification` (5 / 1960): inspected runtime/test deltas are older than current main and the scoped runtime is superseded; no additional code port accepted. Do not infer full end-to-end recovery acceptance from this classification.
- `fix/provider-request-identity-contract` (4 / 2450): its provider-service change is older than main; the contract/test deltas do not establish an independent behavioral improvement. No transplant.

No tests, formatter, analyzer, linter, build, link checker, CI, or Desktop E2E were run. No branch ref was deleted and no PR was closed in this pass.

Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-16 — Four-step disposition of PR #298 / #302 / #305 (source-only; NOT VALIDATED)
### Step 1 — Refresh canonical context and live PR metadata
- Re-read `MYAGENT_PROJECT_RULES.md`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, this register, `docs/history/CHANGELOG.md`, `docs/protocols/PROVIDER_CONTRACT.md`, and `docs/history/VALIDATION_LOG.md`.
- Live PR state: #298 OPEN / DRAFT, base `main`, head `fix/existing-workspace-task-admission`, 37 changed files, `mergeable=false`; #302 OPEN / DRAFT, base `fix/semantic-admission-verification-operations`, head `fix/adaptive-chatgpt-sse-capture`, 34 changed files, `mergeable=true`; #305 OPEN / DRAFT, base `main`, head `fix/provider-capability-alias-routing-2026-10-15`, 65 changed files, `mergeable=false`. These are metadata only, not validation.
- #302 is stacked (#298 → #300 → #302). Its main-vs-head commit count includes ancestor history and must not be treated as its incremental scope.

### Step 2 — Static capability comparison against current main
| PR | Disposition of unique capability | Remaining blocker |
|---|---|---|
| #298 existing-workspace task admission | Partially transferred; keep open | End-to-end existing-workspace request must create both expected files with exact secure Workspace read-back and UI visibility; no false success. Resolve merge conflicts and reconcile remaining diff file-by-file. |
| #302 bounded SSE / semantic fallback | Narrow pieces already in main; keep open | Do not accept proposed 4 MiB/adaptive 1–8 MiB budget over main's 1 MiB cap without request-correlated evidence. Active-provider cancellation, request freshness/correlation, stale-generation rejection and failure-path acceptance remain unproven. Resolve stacked dependency in order. |
| #305 provider routing / artifact generation | Routing and text-format foundations exist on main; keep open | Ownership- and expected-prior-state-safe Workspace publication/reconciliation and ArtifactManager registration only after exact secure read-back remain incomplete. Preserve shared FileSystemManager / ActionExecutor identity and fail-closed binary behavior. |

No wholesale merge or additional runtime hunk was accepted in this pass. Current provider contract explicitly says read-back is not transactional and the production provider-task path is not automatically wired to ArtifactManager after verified read-back.

### Step 3 — Acceptance evidence gate
For #298: locally run the focused backend regression suite listed in the PR and relevant backend suite; then perform real macOS Desktop E2E against an existing workspace. Record exact commands/results, file paths, exact expected/read-back contents, Workspace UI visibility without restart, and failure behavior in `docs/history/VALIDATION_LOG.md`.

For #302: locally run focused Flutter tests, formatter/analyzer and real macOS Desktop E2E, including incomplete stream, stale baseline, fresh valid semantic response, pre-activation cancellation and cancellation during active provider work. Preserve the 1 MiB cap and ADR-048 bounded terminal fallback unless separately justified by correlated evidence. Diagnostics must not expose prompt/response body.

For #305: locally run focused backend tests and compile checks listed in the PR, focused Desktop bridge test and analyzer, then real macOS Desktop E2E. Demonstrate extension-aware output, rejection of explanation/refusal as artifact, exact content/byte-size/SHA-256 read-back, registration-after-read-back ordering, and concurrency/foreign-owner/read-back/registration failure safety.

### Step 4 — Live disposition and next action
- Posted a concrete disposition/acceptance-gate comment on each PR: #298 comment 6230638018; #302 comment 6230638328; #305 comment 6230638827.
- **All three remain OPEN / DRAFT / unresolved.** None is safe to close or merge based on current source-only evidence. Closure can be reconsidered only after the unique capability is either safely transferred and documented as incomplete/superseded, or deliberately rejected with rationale, and the appropriate acceptance evidence is recorded. Closing is not a substitute for merge or branch deletion.
- First implementation dependency on main remains P0: ownership- and expected-prior-state-safe Workspace publication/reconciliation; then exact secure read-back and ArtifactManager registration through the existing boundary; then PR #298 Desktop acceptance and PR #302 active-provider lifecycle evidence.

Tests, formatter, analyzer, linter, build, link checker, CI and Desktop E2E: NOT RUN (project constraint). No PR was closed and no branch ref was deleted. Phase 25.7 OPEN / NOT ACCEPTED; Phase 26 BLOCKED; Phase 28 RESERVED / NOT ACTIVE.


## 2026-10-17 — Universal portability requirement for Workspace CAS (BLOCKED / OWNER DECISION RECORDED)

- Product owner requirement: support Linux, Windows, and macOS across any filesystem type and deployment environment; external Workspace editing remains permitted.
- Decision is recorded in [Issue #311 comment](https://github.com/MiladShzDev/workflow/issues/311#issuecomment-6233527286). It does not establish that atomic expected-SHA-256 replacement is technically available on every such environment.
- Existing-target replacement remains fail-closed unless a correct CAS primitive is proven for the actual environment. Do not substitute preflight hash plus replace, advisory locking, or read-back. New-file no-replace guarantees remain separately qualified by platform/filesystem support.
- Documentation-only update; no runtime code or validation was performed. ADR-049 remains BLOCKED / NOT ACCEPTED.