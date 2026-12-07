## 2026-12-05 — Debug-only XPC execution bridge (SOURCE COMMITTED; TARGET VALIDATION PENDING)

Implemented a compile-time Debug-only execution gate in OfflineRuntimeService. Release/Profile remain disabled. The Service advertises execution only after the existing signed Worker, App Group staging, effective sandbox/inheritance, no-network and managed CPython readiness checks pass. Backend now obtains that capability through the app-bundled signed OfflineRuntimeClient probe; the Direct PyPI Diffusers consent review remains non-installable by default and becomes approvable only when the exact Debug capability and all bounded diagnostics validate. The provider rechecks the capability immediately before consuming approval.

The implementation does not introduce arbitrary commands/arguments, environment-variable switches, a public debug bypass, broader entitlements, network access for Worker, or an unsandboxed fallback. The existing reviewed PyPI wheel inventory, local-only fixed Worker command sequence, output-manifest validation and Installer-owned atomic publication remain the only install route. Release/Profile behavior remains fail-closed.

**Source state:** implementation and focused regression source are committed to `main`. **Validation:** pending developer-local Backend pytest/Ruff/compileall, clean Debug build, Runner XCTest, code-signature/entitlement inspection, Runner-hosted capability probe, and actual in-app PyPI → XPC → Installer → import acceptance. This source change does not close the target-Mac security or real-install gates.

---

## 2026-12-04 — Prevent XCTest base-entitlement injection into Offline Runtime XPC Service (SOURCE COMMITTED; MACOS VALIDATION PENDING)

The isolated Worker and Worker embedded in an independently built XPC Service were signed with only the required App Sandbox/inheritance entitlements. In the Runner artifact produced by the XCTest build, both the embedded Service and Worker contained XCTest temporary-exception entitlements, which the strict Worker signing allowlist correctly rejects.

Set `CODE_SIGN_INJECT_BASE_ENTITLEMENTS = NO` explicitly on the OfflineRuntimeService Debug and Release configurations. Keep the Runner target's XCTest signing behavior unchanged, and keep the Worker target's existing `NO` setting. This prevents the Service's base-entitlement injection from adding test-only capabilities to the nested Worker during Service signing. The Worker validator remains strict; no temporary exception is allowlisted. Swift and Backend execution gates remain false.

**Validation pending:** developer-local clean Runner XCTest, inspection of the embedded Service and Worker signatures, and a fresh Runner-hosted capability probe. This source change is not yet runtime acceptance.

---

## 2026-12-04 — Managed CPython bundle validation diagnostics (SOURCE COMMITTED; TARGET VALIDATION PENDING)

The Worker capability probe now reports a fixed, allowlisted `managed_python_bundle_failure_code` when the pinned CPython bundle fails structural validation. Categories distinguish bundle path/ancestor layout, each required directory, Worker/interpreter/shared-library/license file checks, ARM64 Mach-O checks, and Provenance readability, JSON, schema and pinned-value failures. The Service promotes the Worker category into its existing bounded `diagnostics.failure_code` as `managed_python_<category>`. No filesystem path, errno, raw error, file contents or environment data is returned.

The validation predicate remains fail-closed and retains its existing filesystem checks; the prior Boolean API remains as a compatibility wrapper. This diagnostic does not relax file validation, execute package commands, invoke pip, install wheels or enable Runtime publication. Both execution gates remain false. Target-macOS Xcode build, Runner XCTest and a fresh Runner-hosted capability probe are pending.

---

### 2026-12-04 — Worker runtime probe diagnostic instrumentation (SOURCE COMMITTED; TARGET VALIDATION PENDING)

The read-only Runner capability response now carries structured, bounded diagnostics that distinguish: Service-side Worker Process launch failure, timeout, abnormal/non-zero termination, missing/oversized/invalid Worker response; Worker-side failure to inspect effective entitlements; sandbox disabled, sandbox inheritance disabled, or network-client entitlement enabled; and managed CPython bundle invalidity, process launch failure, timeout, termination, exit, output and exact-version failures. Only fixed allowlisted codes and bounded booleans/status values cross XPC. No raw error descriptions, private paths, environment values or arbitrary subprocess output are exposed.

The Worker protocol response keeps `execution_enabled=false`; the Service continues to invoke only `--protocol-version`. The managed Python probe remains limited to `python3.14 --version` and is skipped unless effective sandbox/inheritance are enabled and network-client entitlement is disabled; it does not run pip, create an environment or install packages. Both execution gates remain false. Source instrumentation is not runtime acceptance: clean macOS build, Runner XCTest and a fresh Runner-hosted capability probe remain pending.

---

### 2026-12-04 — Worker Runtime-output → managed Installer handoff focused validation PASS (developer-reported)

Source inspection on current `main` confirms this integration is already implemented: `RuntimeConsentCandidateProvider._install_diffusers_approved()` receives the `OfflineRuntimeXPCInstallResult`, passes its `runtime_output` to `RuntimeManifestV2Installer.install_diffusers_wheelhouse_runtime_output()`, and discards the request-owned XPC transfer in a `finally` block. The Installer revalidates the wheelhouse candidate and output identity, copies the exact manifest inventory into its own private staging using descriptor-relative no-follow I/O, fsyncs the staged tree, then uses the existing publication marker, atomic rename and Registry transaction to publish an inactive `direct_upstream_pypi` record.

Developer-reported focused local validation from `backend/`:
```bash
python -m pytest -q \
  tests/test_runtime_consent_provider.py \
  tests/test_runtime_consent_workflow.py \
  tests/test_diffusers_offline_runtime_installer.py
```
**Result:** 86 passed, 1 non-failing AnyIO `CallSpec2` deprecation warning, 4 subtests passed.

This closes the focused Backend source/regression validation for the handoff. It does not establish a live signed-XPC package run, effective OS sandbox/network denial, target-Mac real installation, live crash-recovery acceptance, activation, readiness or MPS inference. Both execution gates remain false. The historical entries below describe earlier intermediate states and are superseded by this checkpoint.

---

## 2026-12-04 — Backend Consent and Desktop Install remain fail-closed pending XPC acceptance

The native XPC Service still reports `execution_enabled=false`. Backend now mirrors that state with `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED = False`: a Diffusers Direct Upstream PyPI review may be shown, but `approval_ready=false` / `installable=false`, and the approval API rejects approval before consuming the one-time decision. Desktop displays the explicit reason and keeps the Install Diffusers control disabled. This prevents a user-facing Install action from consuming consent and then failing at the native hard gate.

Do not flip the Backend constant or Swift `workerExecutionEnabled` independently. Both may be enabled only after live signed Helper/Worker XPC execution, effective sandbox inheritance, network denial, workspace confinement, and real macOS installation/recovery acceptance pass.

Backend gate and regression: `0881530987aaf1020239310291a60b52982b9fdb`. Desktop gate and widget regression: `fa59ed8a4c1ef40d6334c5f5344c35cadd825795`. Local validation pending.

---

## 2026-12-04 — Direct PyPI Install uses the signed XPC Worker (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

**Product workflow clarification:** the primary in-app Diffusers Install flow is Direct Upstream PyPI. The user does not build, select, or import a ZIP. The separate `offline_bundle` path remains a distinct local-transfer workflow and is not the normal Install experience.

**Implementation:** after a server-owned metadata review and one-time user consent, Backend resolves the pinned official PyPI wheel closure, downloads the exact wheel files, verifies each size and SHA-256 against PyPI release metadata, and transfers those wheels to the signed XPC Worker. The XPC transfer boundary compares the copied wheel inventory (filename, size and digest) against the reviewed inventory **before any Worker package command runs**. The Worker then runs only the fixed Create → Install → Validate sequence. Backend validates the returned Runtime-output manifest and uses Installer-owned staging, atomic publication and Registry transaction to publish an inactive record with `source_kind=direct_upstream_pypi`.

The Worker currently embeds CPython 3.14.10; therefore the Direct PyPI candidate is exposed only for CPython 3.14. The UI now labels the action “Install Diffusers” and states that wheels are downloaded from official PyPI. Trust remains accurately scoped: PyPI release metadata and byte digests are checked, but publisher identity and signed-candidate binding are not independently verified.

**Security gate:** no unsandboxed fallback was added. Keep `workerExecutionEnabled=false` and Backend `execution_enabled=false` until the actual signed macOS Helper/Worker confinement, network denial, and end-to-end installation acceptance are proven.

Source commit: `e5a6fdbdffe756d7f3cee66f428980105027481b`. XPC inventory binding, Installer/provider/UI regression tests: `9fdb48c31d0dedba3c5da466ad5f5fd65ba1f294`. Local validation of these new changes is pending; no test PASS is claimed.

---

## 2026-12-04 — Batch 3 Helper/Backend Runtime output receiver source and local validation PASS

Added the signed Helper `--collect-runtime-output` command and a Backend `DiffusersOfflineXPCStageClient.collect_runtime_output()` receiver for the existing Service manifest/chunk XPC contract. The output manifest is schema v2 and carries safe POSIX permission bits as well as relative path, type, size and SHA-256. The helper materializes the output under a request-owned App Group transfer directory with a 0600 identity marker, strict no-follow creation, bounded 256 KiB chunk reads, per-file digest checks and fsync. Backend independently validates the owner marker, exact manifest schema/identity, duplicate keys, entry hierarchy, exact filesystem inventory, owner/type/link-count/mode/size/digest and cleans only a transfer with the exact request owner marker.

**Validation PASS (developer-reported):** Python compileall completed; targeted Ruff reported `All checks passed!`; the focused pytest suite reported **33 passed, 2 warnings**; the XPC receiver unittest module reported **13 tests, OK**. The focused output-manifest/chunk XCTest passed, followed by the full macOS `RunnerTests` suite reporting **`TEST SUCCEEDED`**. Exact commands, result bundle paths and evidence boundaries are recorded in `docs/history/VALIDATION_LOG.md`.

**Not yet connected:** Backend currently returns the verified App Group Runtime path; it does not yet copy the tree into Installer-owned private staging or invoke the existing Installer publication transaction. No new Registry or activation path is added. `workerExecutionEnabled=false` and `execution_enabled=false` remain mandatory.

**Validation boundary:** these tests validate the receiver and native Runner test scope represented by the local runs. They do not prove live signed-XPC Worker execution, effective sandbox/network denial, Installer transaction integration, real offline installation, atomic Registry publication or activation. Batch 3 remains PARTIAL/BLOCKED.

---


## 2026-12-04 — Batch 3 focused Python and Runner XCTest validation

Developer-reported local validation passed for the focused Python suite (**33 pytest + 13 unittest**) and the macOS `RunnerTests` workspace run (**TEST SUCCEEDED**). The output-manifest/chunk and hostile-inventory/manifest-decoder native regressions passed. The pytest warnings are limited to the AnyIO `CallSpec2` deprecation and the duplicate-ZIP fixture warning. The focused output-manifest test also passed independently after the manifest-v2 mode-field correction. Full commands, result bundles and evidence limits are recorded in `docs/history/VALIDATION_LOG.md`.

This closes focused source/test validation only. The Helper and Backend receiver can materialize and verify the Runtime under the request-owned App Group transfer directory, and Backend returns that verified path. It still does not copy the tree into Installer-owned private staging or connect it to the existing publication transaction. No real install, effective sandbox/network denial, Registry publication or activation is established. Keep `workerExecutionEnabled=false` and `execution_enabled=false`; Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-04 — Batch 3 progress after target-Mac Runner XCTest

Developer supplied a successful macOS Xcode RunnerTests run (**TEST SUCCEEDED**). The new output-manifest/chunk and hostile-inventory/manifest-decoder regressions are included in the reported passing suite. See `docs/history/VALIDATION_LOG.md` for the evidence and its limits.

**Source state:** Service-side fixed Worker command dispatch, durable create → install → validate sequencing, Runtime output manifest and bounded chunk-read XPC methods, and Runner-side manifest validation are present on `main`. This is not end-to-end output transfer: the signed helper/Backend still need to retrieve the manifest/chunks, validate and copy the Runtime into Installer-owned private staging, and connect that staging to the existing managed Installer transaction.

**Gate:** keep `workerExecutionEnabled=false` and `execution_enabled=false`. The reported XCTest does not establish effective Seatbelt/network denial, signed live-XPC execution, actual offline installation, atomic Registry publication or activation. Batch 3 remains PARTIAL/BLOCKED.

**Next implementation slice:** complete the helper + Backend bounded Runtime-output receiver and verify it against the existing manifest/chunk XPC contract; then wire only the verified output into `RuntimeManifestV2Installer.install_diffusers_offline_bundle()`, preserving Installer ownership of consent, private staging, atomic publication, Registry transaction and crash recovery.

---

## 2026-12-03 — Verified wheel stage copied into private Worker workspace (SOURCE + REGRESSION COMMITTED; MACOS VALIDATION PENDING)

The XPC Service's existing `verifyStage` operation now completes the staging handoff: after exact App Group stage ownership/inventory/digest validation and Worker readiness recheck, it creates a fresh workspace below the service's private TMPDIR and copies only the declared wheel files into `wheels/`. It creates private `tmp/` and `home/` directories and a 0600 owner marker containing the exact install request. Copying is descriptor-relative/no-follow, uses 64 KiB bounded reads, validates regular-file owner/link-count/mode/size, verifies source and destination SHA-256, fsyncs, and cleans partial workspaces while retaining the marker if bounded cleanup fails. The Worker receives no App Group path and no caller-selected path. Request decoding now limits aggregate wheelhouse size to 2 GiB.

`discardStage` removes only the workspace with the exact request owner marker before discarding the matching App Group stage. This is a staging-only handoff: no XPC Worker command dispatch, command-sequence state, Runtime output transfer, or managed Installer bridge is added. `execution_enabled=false` remains mandatory.

**Regression source:** RunnerTests cover exact copied bytes, private directory/file modes, owner-marker contents and mismatch retention, cleanup, symlinked workspace-root rejection and aggregate-size overflow. Source commits: `13b8b505`, `9ba62083`, `2e4240a5`, `4a924455`, `6667f635`, `b772f372`, `e681e0c8`, `e7ac7bba`; owner-marker mismatch regression `30430df4`.

**Validation:** the previous developer-reported 63/63 Runner XCTest PASS predates this slice. No post-change macOS Xcode build/XCTest has been run; this slice is SOURCE + REGRESSION COMMITTED, not locally validated. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — Worker fixed-command execution core implemented (LOCAL MACOS VALIDATION PENDING)

Implemented the Worker-side fixed command planner and bounded subprocess lifecycle for the three plan commands. The Worker derives its pinned CPython and venv paths internally; accepts no caller-selected executable, shell, path or environment; checks the signed XPC Service parent and sandbox entitlements; verifies wheel files again with no-follow opens and SHA-256; and uses no-shell process-group launches with one request deadline, cancellation, 256 KiB stdout/stderr bounds and strict response encoding. The command plans are covered by new RunnerTests source for venv creation, local-only wheel installation, environment validation, symlink rejection, stage mismatch and writable-workspace rejection.

**Not wired yet:** the XPC Service still invokes only `--protocol-version`. It does not create/copy the private Worker workspace, dispatch commands, enforce the create → install → validate sequence, or transfer validated Runtime output. The managed Installer and Registry lifecycle are unchanged. `execution_enabled=false`; do not execute packages or publish/activate a Runtime.

Source commits: Worker `33c6e9a8`, `451f2597`, `6f3eac4d`, `56a63f91`, `92763f48`, `8566310e`, `f6ad8293`, `93b49a03`; shared protocol/planner `42e496e1`, `893f1bc0`, `acbd2f91`, `5061c967`; RunnerTests `6b0ff2c5`, `0412a80e`, `6e7c1012`. Local macOS Xcode build, XCTest, effective sandbox/network confinement and real installation have not been run after this change. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — Focused Python validation PASS; platform acceptance remains blocked

Developer-reported local macOS evidence: the focused three-module unittest command passed **36/36** after the staging-path canonicalization regression fix; targeted compileall completed successfully for the six affected Python source/test files. After the subsequent import-only commits `1efd8822722348b2057ed28d9555cb1cfd654dcb` and `44f8c4f55d085f340624a4fa4aca4a3aa04bafab`, the developer reran the same targeted Ruff scope and received **All checks passed!**. The unittest/compileall run predates only those import-formatting changes; Ruff evidence is from the revision containing them.

This closes focused Python unit/lint/compile validation for the listed files. It does not prove effective Seatbelt/App Sandbox network or filesystem confinement, native XPC/Worker execution, a successful offline wheel install, Registry publication/activation, publisher trust review or MPS inference. Batch 3 remains PARTIAL/BLOCKED. Keep `execution_enabled=false`; do not enable package execution or Registry publication until the required target-Mac isolation and real-install gates pass.

---

## 2026-12-03 — Staging path alias validation correction (SOURCE + REGRESSION COMMITTED; LOCAL REVALIDATION PENDING)

The latest developer run reached command validation and failed because macOS exposed the temporary stage through lexical `/var/folders/...` while the stage root had already been canonicalized to `/private/var/folders/...`. The validator now rejects a symlink at the final executable component, resolves the candidate strictly, and checks the resolved executable's containment under the canonical stage root. This permits an alias path only when its resolved target remains inside the exact stage; it does not permit a final executable symlink or an escape from staging. Regression coverage includes an aliased parent path and final-component symlink rejection.

The supplied Seatbelt log still reports optional runtime denials, but this run's traceback occurs before sandbox launch. Do not broaden Seatbelt permissions based on those unrelated log entries. Post-fix macOS validation is pending; Batch 3 remains PARTIAL/BLOCKED and Worker execution/Registry publication remain disabled.

---

## 2026-12-03 — Exact Homebrew formula-bin vnode allowance (SOURCE + REGRESSION COMMITTED; LOCAL REVALIDATION PENDING)

The latest developer-provided Seatbelt log narrowed the venv bootstrap failure to metadata denial on Homebrew's intermediate formula executable path, `/opt/homebrew/Cellar/python@3.14/3.14.6/bin/python3.14`. The `opt/<formula>/bin/python` path resolves through two symlink layers: the public `opt/<formula>` alias and the formula-level `bin/python` link to the framework executable. The profile now separately validates and allows only that exact formula-level path for read/metadata, together with its parent-directory metadata traversal. It does not grant a Homebrew subtree, extra process-exec/file-map scope for the intermediate symlink, writes outside stage, or network access.

The macOS host/staging smoke test now runs with `-S --without-pip`, keeping its purpose limited to interpreter/venv creation and staged interpreter execution rather than implicitly invoking ensurepip or scanning global site-packages. Regression assertions cover the exact formula-bin vnode and its metadata path. Source/test commit: `d29a9685de6faf88552b516ba405514a8e512ea8`.

Developer-reported pre-fix validation on the preceding revision: 34 focused tests, 33 passed / 1 Seatbelt integration failure; Ruff had one XPC import-order finding (corrected in `81aefad69b7d76a353d78f8c92813818e489e65f)); compileall passed. Post-fix local unittest, Ruff and compileall remain pending. The Seatbelt/network-confinement acceptance gate remains BLOCKED until target-Mac evidence passes.

---

## 2026-12-03 — Homebrew sandbox alias regression correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

The developer's local focused run reported 32/33 tests passing; the remaining macOS Seatbelt venv-bootstrap test failed with "Operation not permitted" for /opt/homebrew/opt/python@3.14/bin/python3.14. The same run reported an unclosed stderr-pipe ResourceWarning, five Ruff findings in the XPC adapter, and successful compileall. Source commit fce11e9bee21640cf2738e417b7dce6ce3bb4bcd corrects exact Homebrew Cellar/opt alias resolution, adds a path-bound regression, closes the drained stderr pipe and fixes the Ruff findings. Post-fix local tests/Ruff/compileall remain pending. This is not sandbox acceptance: keep execution and Registry publication disabled until the target-host suite and effective confinement/network-denial checks pass.



## Batch 3 — frozen implementation boundary (2026-12-03)

This section is the execution boundary for all remaining Batch 3 work. It does not change the acceptance criteria above and does not authorize bypassing any security gate.

**In scope — Managed Offline Runtime Installer only:**

1. **Worker command dispatch and lifecycle:** implement only the fixed protocol commands `create_environment`, `install_wheels`, and `validate_environment`; use the pinned app-bundled CPython 3.14.10; validate the request and stage identity before dispatch; use fixed executable/argument construction (never shell or caller-selected executables); enforce request deadlines, cancellation, bounded stdout/stderr and process termination; return a strict bounded response.
2. **Runtime output transfer:** transfer the completed managed environment from the isolated Worker to installer-owned staging using a bounded protocol. Validate every entry's relative path, file type, ownership, size, inventory and digest; reject symlinks, hardlinks, traversal, special files, unexpected entries and mutation during transfer; fsync and clean partial output on every failure.
3. **macOS isolation:** preserve App Sandbox and inherited Worker sandbox; enforce network denial and filesystem confinement at the OS boundary; verify effective entitlements and the actual signed XPC peer identities. The known Seatbelt startup failure is a blocker. No unsandboxed fallback, broad root read/write grant, network entitlement or sandbox removal is allowed.
4. **Managed installer integration:** connect the XPC stage/execute/output lifecycle to `RuntimeManifestV2Installer.install_diffusers_offline_bundle()`. The Installer remains the sole owner of consent-bound candidate revalidation, private staging, consistency checks, atomic publication, Registry transaction and crash recovery. Do not introduce a second installer, Registry or activation path.
5. **Regression coverage:** cover accepted/rejected commands, malformed and stale requests, cancellation and timeout, process/output bounds, wheel mutation, output traversal/symlink/hardlink/special-file attacks, network denial, filesystem confinement, cleanup, no partial Registry writes and preservation of the previously active Runtime.

**Required transaction:** verified transferred bundle + exact consent → verified XPC wheel stage → fixed Worker execution in the confined sandbox → validated bounded Runtime output transfer → Installer consistency checks → atomic inactive Runtime publication. Any failure before publication must remove only transaction-owned staging and leave the prior Registry and active Runtime unchanged.

**Out of scope:** bundle builder (Batch 2); UI, bundle picker and Desktop workflow (Batch 4); target-Mac real-install acceptance (Batch 5); model weights, MPS inference and CogVideoX (Batch 6). Publisher identity, signature and human security review remain separate evidence gates and must not be inferred from hashes.

**Execution ownership:** implementation, code review, regression-test authoring/fixing and documentation synchronization are performed on `main`. Developer-local macOS/Xcode/XCTest, effective-entitlement, live-XPC, Seatbelt/network-confinement and real-install validation must be reported from actual target-host output. A source-level or Linux-equivalent smoke test cannot close those gates. Until the target-host evidence exists, keep Worker execution and Registry publication fail-closed and report Batch 3 as PARTIAL/BLOCKED.

**Current next implementation slice:** add the Service-side fixed Worker command dispatch and durable create → install → validate sequence only after the staging slice passes local macOS build/XCTest; then implement bounded Runtime output transfer and end-to-end Installer integration. Effective sandbox/network confinement remains a hard gate. This is a scope lock, not a completion or validation claim.
## 2026-12-03 — Managed CPython launch readiness preflight (SOURCE + REGRESSION; MACOS VALIDATION PENDING)

Worker readiness now requires the pinned runtime's actual `python3.14 --version` process to exit successfully and emit exactly `Python 3.14.10\n`. The executable path is fixed under the app's `Contents/Resources/managed-cpython`; no caller-supplied executable, arguments, environment or working directory is accepted. The probe uses a minimal fixed environment, a one-second deadline, SIGTERM followed by SIGKILL escalation, and a 64-byte exact-output bound. It executes no wheel or package code. Added regression coverage for exact version output, version drift, trailing output and oversized output. Commits: `481c169307f54330b07e3bb2bb67156a77f46e2f`, `facea52f062dbdfb580eb21d09a42296175864f5`, `eb7152c5c51f9850ee1cdf1f2764c540f8542db4`, `d0754c2739ef389dcc0b5d08284048d2aca49f69`, `1b857c93ccbdf639acdd3fc70b652070842ef440`, `13ede4c2aeec893157e8a16a5a41af4b359a52e4`. A source-equivalent Swift 6.2.1 Linux harness passed valid version, wrong version and timeout cases. Actual Worker/Runner target type-check, XCTest and macOS/Xcode sandbox launch validation remain pending. This is readiness-only; package execution, output transfer and Registry publication remain disabled; Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — Managed CPython ARM64 Mach-O readiness check (SOURCE + REGRESSION; MACOS VALIDATION PENDING)

The Worker readiness preflight now checks the actual Mach-O header of both the bundled `python3.14` executable and `libpython3.14.dylib`, requiring 64-bit little-endian `MH_MAGIC_64` with `CPU_TYPE_ARM64`. Header reads use a no-follow file descriptor and bounded eight-byte reads; neither binary is executed. Regression fixtures now use valid synthetic ARM64 headers and reject wrong-CPU headers for both files. Commits: `d9a1ca622be1056bb6d660cddf033675202fea34`, `a01d26591932c42160ccb4335fe44f64876feb7a`. A standalone Swift 6.2.1 Linux smoke harness passed valid ARM64, wrong CPU type and symlink rejection. Actual Worker/Runner type-check, XCTest and macOS/Xcode validation remain pending. This is still readiness-only; package execution, output transfer and Registry publication remain disabled; Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — Worker readiness now requires the pinned managed CPython bundle (SOURCE + REGRESSION COMMITTED; MACOS VALIDATION PENDING)

The embedded Worker probe now verifies the fixed app-bundle layout for `Contents/Resources/managed-cpython`, requires real non-symlink directories and regular executable/runtime files, and reads `PROVENANCE.json` through a bounded no-follow file descriptor. The provenance schema and all pinned Python Build Standalone 20261124 fields (asset ID, size, SHA-256, CPython 3.14.10, macOS arm64, GIL-enabled) must match exactly. `worker_ready` is false unless App Sandbox, sandbox inheritance, no network-client entitlement, and this managed CPython check all pass. This remains a readiness preflight only; the Worker still accepts only `--protocol-version` and executes no package code.

Source commits: protocol `0eb47585511d12ae369bca809700f49bba19133d`, Worker integration `edbb010ed84e077388a1d18137fde2fc5ee57475`, bounded provenance size correction `516c7f63859ac473c2ad844111527d5241f21249`, and app-bundle symlink-root rejection `c7d0539d6f12718e6c3a94407276247a80d07bb9`. Runner regression commits: `a920ca4fb9645804b169a277de620a6f2740daf4`, `0753b13c5882fd34e24d887394bd07a26daff8b2`. A standalone Swift 6.2.1 Linux harness passed valid pinned provenance, digest drift rejection, and interpreter symlink rejection. Full Worker/Runner module type-check, XCTest, Xcode/macOS build, live XPC and effective sandbox validation were not run. Package execution, output transfer and Registry publication remain disabled; Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — Reject unknown nested Worker wheel fields (SOURCE + REGRESSION COMMITTED; XCODE VALIDATION PENDING)

Hardened the v1 Worker request decoder so every wheel descriptor must contain exactly `filename`, `size_bytes`, and `sha256`. Previously, top-level request keys were exact but Swift's Codable decoder could ignore additional nested wheel keys. The decoder now rejects unknown/missing nested fields and non-object wheel entries before model decoding. Added Runner XCTest regressions for all three cases.

Source commit: `ca92226fd5d89cd0250df4390faf8370715f55ec`; test commit: `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`. A standalone Swift 6.2.1 Linux smoke harness for valid, extra-field, missing-field and malformed-entry cases passed. Full Runner XCTest, Xcode/macOS build, full protocol type-check, and target-host XPC/confinement validation were not run. This does not enable Worker dispatch or execution. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and Registry publication remain gated.

---

## 2026-12-03 — XPC wheel-transfer adapter deadline and wheel-name hardening (SOURCE + REGRESSION COMMITTED; FULL VALIDATION PENDING)

Corrected the wheel basename expression to match a literal `.whl` suffix and made the helper subprocess deadline use the same per-request `timeout_seconds` value serialized in the Worker request. Strengthened cancellation regression coverage so cancellation occurs after at least one 1 MiB source chunk has been copied, and added a regression for the per-request helper deadline.

Source commit: `162d05f69582e4d5779c03c9df2bdf0dcf2813ca`. Regression commit: `73d473e0dda277e6e8fb0069269948d61d1a2e32`. A standalone Python regex smoke check passed. Module compile, focused unittest and Ruff have NOT been run locally. Adapter remains unconnected to the managed Installer transaction; Worker package execution, output transfer, confinement validation and Registry publication remain disabled. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-03 — Backend XPC wheel-transfer cancellation lifecycle (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Extended `DiffusersOfflineXPCStageClient.transfer_wheelhouse()` with an optional cancellation callback. The adapter polls cancellation during wheel-source hashing and copying, and while awaiting helper completion. The signed helper runs in a dedicated process group and is terminated with SIGTERM followed by SIGKILL escalation. Cancellation is mapped to a stable error, then the adapter attempts remote owned-stage discard and bounded local transfer-source cleanup. Added regressions for cancellation during wheel copying and a long-running helper invocation, including cleanup.

Source commits: `fab6124a9f40132147ffb01440e23ff10659a666`, `a21a8fce4dff1bb32911a6105d25c236eff0f0f4`, `df918ef52b96ddd9a14b9b99effe47f91ea93cf7`. Regression commits: `a5c9fd9da184dc9a725fa1c9c3552a5bbb07e425`, `a20d7da05f4be4b40c1e868a34b452f72c29b892`, `bb5ce97e4cc0fddb880359fba7ef736593b2133b`, `6699af8716a27842eae0361d38f11b9451a249bf`.

Local compile, focused unittest and Ruff validation were NOT RUN in this environment. This adapter remains unconnected to the managed installer transaction; Worker package execution, output transfer, confinement validation and Registry publication remain disabled. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-02 — Frozen app resolver fixture layout correction (USER TEST REPORT; RE-RUN PENDING)

**User-run validation before this correction:** `compileall` succeeded for the installer and its test module; Ruff reported `All checks passed!`; unittest ran 8 tests with 1 failure and 1 error. Both failures traced to the frozen-app fixture building `Resources/backend/_internal` without the required `.app` bundle parent `Contents/Resources`. Consequently the resolver correctly returned `diffusers_offline_managed_cpython_unavailable`, including before the provenance-drift assertion could be reached.

**Correction:** Updated `_runtime()` in `backend/tests/test_diffusers_offline_runtime_installer.py` to create `Contents/Resources/backend/_internal` and `Contents/Resources/managed-cpython`, matching the resolver's expected app bundle layout. Commit: `72fb499dd1f6fb73d2359879d2f9879f884e6708`.

**Validation:** User must rerun compileall, unittest and Ruff against this commit. No post-fix test result is claimed yet. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

---

## 2026-12-02 — Managed CPython resolver test fixture syntax correction (SOURCE FIX; VALIDATION PENDING)

Corrected a malformed test fixture in `backend/tests/test_diffusers_offline_runtime_installer.py`: literal escaped newline sequences inside the `asset` string expression were replaced with actual Python line breaks. Commit: `c9865b97723436e91213297ca84171035712e2de`.

This is a regression-source correction only. Local compile/unittest/Ruff and target macOS Xcode/XPC validation were not run; Batch 3 remains PARTIAL/BLOCKED, Worker execution remains disabled, and Registry activation remains closed.

---

## 2026-12-02 — Frozen Backend managed CPython selection (SOURCE; VALIDATION PENDING)

The managed Diffusers installer now uses the pinned `Contents/Resources/managed-cpython/python/bin/python3.14` runtime when the Backend is frozen by PyInstaller. The resolver locates the app `Contents/Resources` ancestor from `sys._MEIPASS` using a bounded walk, validates the exact provenance document generated by the packaging script, and rejects symlink, file-type, executable-mode and path-escape failures. Source checkout mode remains compatible and uses `sys.executable`. Regression source covers both modes and invalid frozen runtime cases.

This closes the packaged Backend interpreter-identity gap only. The existing Seatbelt preflight still fails closed on the reported target-host `SIGABRT`; Worker dispatch, output transfer, XPC integration, local validation, security approval and Registry activation remain blocked.

---

## 2026-12-02 — Batch 3 App Group wheel transfer/verification source (LINUX HARNESS PASS; MACOS VALIDATION PENDING)

The signed XPC service now exposes getCapabilities, prepareStage, writeWheelChunk, verifyStage and discardStage. The exact seven-field Worker request binds a 64-hex bundle fingerprint and up to 128 sorted wheel descriptors (filename, size_bytes, sha256), each capped at 2 GiB. Wheel transfer uses sequential 256 KiB chunks, exclusive no-follow file creation, exact 0600 file modes, per-wheel SHA-256 verification and exact stage inventory checks. The App Group root, stage ownership marker, active-stage limit and bounded symlink-safe cleanup are validated. The Runner XPC client provides bounded operations with per-operation timeouts. A separately signed, sandbox-inheriting OfflineRuntimeClient helper is embedded in Contents/MacOS; its fixed transfer-wheelhouse/discard-stage commands validate App Group source files and stream them through the XPC client. AppDelegate passes only the signed helper path, App Group path and Team ID to the Backend. A Python staging adapter now prepares the exact wheel inventory and invokes that helper; it is not yet wired into the installer transaction.

The Worker still accepts only its read-only protocol probe. No Python, pip or package-controlled code is executed; execution_enabled=false and Registry activation remain blocked.

Linux validation: 14 StageStore XCTest cases plus 3 protocol descriptor cases passed (17 total); RunnerTests contains 55 uniquely named test methods. Source-equivalent Runner client type-check with NSXPC stubs and Swift parser checks passed. Actual macOS Xcode/XCTest, CryptoKit, Security.framework, NSXPC, App Group provisioning, signing, effective sandbox, network denial and filesystem confinement remain unvalidated.

**Remaining Batch 3 work:** validate the Team-prefixed macOS App Group and effective signed entitlements on the target host; implement fixed CPython/pip command dispatch and the bounded Worker execution lifecycle; transfer validated Runtime output back to managed Runtime staging with atomic publication; add cancellation/resource management; wire the Backend staging adapter into the installer transaction and implement Worker execution/output transfer; and complete macOS signing, network-denial, filesystem-confinement and wheelhouse integration tests. Do not open the installation or Registry activation gate.

---

## 2026-12-02 — Batch 3 Worker probe path/output hardening (SOURCE; MACOS VALIDATION PENDING)

Hardened the static verifier to reject symlinked Contents or Executables directories and hardened the child probe to read no more than 513 bytes of stdout, rejecting empty or over-limit output. Added capability regression coverage for a verified worker that remains execution-disabled. Source inspection confirms 41 uniquely named RunnerTests methods.

Linux parser/type-check and direct protocol/signing/probe harnesses passed on source-equivalent files. Actual macOS Security.framework, Process and XPC behavior remain unvalidated. Worker command execution, wheel transfer, output transfer and Backend adapter remain pending; do not open installation or Registry activation.

---

## 2026-12-02 — Batch 3 bounded Worker runtime entitlement probe (SOURCE; MACOS VALIDATION PENDING)

The service now launches only the fixed embedded Worker executable after strict static signature and entitlement validation. The probe passes only the fixed --protocol-version argument, a minimal environment and null standard input/error. It is bounded to two seconds and escalates termination to SIGKILL if needed. The Worker reports its own App Sandbox, inheritance and network-client entitlement values through Security.framework; the service accepts only the exact bounded response schema and keeps execution_enabled=false. Capability worker_ready is true only after App Group availability, static signature validation and successful runtime entitlement probe.

Linux Swift parser/type-check and a direct probe harness passed for source-equivalent copies. The actual Security.framework calls, Process launch inside the signed XPC service, timeout behavior, inherited sandbox enforcement and XCTest have not been run on macOS. The probe checks runtime entitlement values but does not prove network denial or filesystem confinement. The service still exposes only getCapabilities; bounded install dispatch, App Group stage ownership/transfer, cancellation/resource lifecycle for install work, Backend adapter and wheel installation remain pending. Do not open installation or Registry activation.

---

## 2026-12-02 — Batch 3 Worker static signature preflight (SOURCE; RUNTIME VALIDATION PENDING)

The XPC service now validates the embedded Worker at one fixed bundle-relative path. It rejects symlink/non-regular/non-executable candidates, performs strict Security.framework code-signature validation against the exact Worker bundle identifier and expected Team ID, and validates the extracted entitlement dictionary through the shared policy helper. The allowlist requires App Sandbox plus sandbox inheritance and rejects network, user-selected-file, automation, temporary-exception and other extra entitlements; get-task-allow must be absent or false. The shared helper is now part of the XPC service target and has RunnerTests regression source.

Linux Swift syntax/type-check and a direct signing-policy harness passed for source-equivalent files. The Security.framework implementation has not been type-checked or run on macOS. Static signature validation is not effective-sandbox validation: worker launch/probe, runtime sandbox confirmation, bounded request dispatch, App Group stage ownership/transfer, process lifecycle, Backend adapter and target-host tests remain pending. Capability flags remain false and installation/Registry activation remain blocked.

---

## 2026-12-02 — Batch 3 bounded worker protocol v1 source (LINUX STATIC/HARNESS CHECKS PASS; XPC DISPATCH PENDING)

Implemented the shared typed Worker request/response schema in `OfflineRuntimeWorkerProtocol.swift`. The request decoder enforces a 64 KiB bound, exact six-key schema, closed command enum, 32-character lowercase hexadecimal request/stage IDs, a 1–1800 second timeout, and at most 256 sorted unique wheel basenames. Wheel paths, arbitrary executables, shell commands, unknown fields and unknown commands are rejected. The response encoder enforces the fixed worker identity, bounded elapsed time, and stable path-free error-code syntax.

Added RunnerTests regression source for valid install requests and malformed/unsafe request and response cases. Linux Swift syntax/type-check and a compiled protocol harness passed. XCTest and macOS/Xcode validation were not run.

**Boundary:** The executable remains identity-probe-only; the service has not yet connected request dispatch, worker signature/effective-entitlement verification, stage ownership/transfer, cancellation or Backend integration. No execution readiness is advertised and the install/Registry gate remains closed.

---

## 2026-12-02 — Batch 3 inherited worker executable scaffold (SOURCE + REGRESSION SOURCE; STATIC CHECKS PASS; XCODE/XCTEST PENDING)

Added a dedicated `OfflineRuntimeWorker` command-line target to the macOS Xcode project and made it a build dependency of `OfflineRuntimeService`. The XPC service embeds the worker executable in its Executables directory with code-sign-on-copy. The worker has a separate entitlement file containing App Sandbox and `com.apple.security.inherit` only; no network or user-selected-file capability is declared.

The invocation contract is factored into `OfflineRuntimeWorkerProtocol`, compiled into both the worker and RunnerTests. It accepts exactly `--protocol-version`, emits a fixed JSON protocol-v1 identity response bounded to 512 bytes with `execution_enabled:false`, and rejects all other invocations. Regression source covers the accepted response and malformed/install/path/extra-argument rejection. XCTest has not been run.

The XPC service now performs strict static Worker signature/entitlement validation and launches the fixed embedded executable for a bounded runtime entitlement probe. `worker_ready` reflects App Group availability plus successful static and runtime entitlement checks; `execution_enabled=false` remains invariant because install-command dispatch and stage ownership/transfer are not implemented.

**Remaining:** verify the nested worker signature and effective inherited sandbox at runtime; launch only the fixed embedded executable from the service; implement bounded request/response, cancellation and resource controls; implement App Group stage ownership/transfer; connect the Backend adapter; complete local macOS build/signing/XPC/network/filesystem tests. Team-prefixed App Group resolution and effective entitlement validation, plus CPython license/SBOM/dependency review, remain external gates. Do not open installation or Registry activation.


## 2026-12-02 — Batch 3 native XPC service foundation (SOURCE COMMITTED; EXECUTION DISABLED)

Implemented the first native isolation slice:
- Added the `OfflineRuntimeService` Xcode XPC-service target and embedded it under Runner's XPC Services bundle phase.
- Added a dedicated service entitlement file containing App Sandbox plus `group.dev.miladshz.myagent.offline-runtime`; no network-client/server or user-selected-file capability is granted. Runner Debug/Profile/Release carry the same App Group entitlement.
- Added a Runner-side XPC capability client with a five-second timeout and typed, bounded v1 response decoder.
- Bound both peers with reciprocal Apple-rooted code-signing requirements and the exact Runner/service bundle identifiers plus build Team ID. Missing or malformed Team ID fails closed; ad-hoc builds cannot use the service.
- The service exposes `getCapabilities`, `prepareStage` and `discardStage`. It validates the fixed nested Worker signature/entitlements and bounded runtime entitlement probe; `worker_ready` is conditional on those checks. `prepareStage` creates a private stage with an exact owner marker using descriptor-relative no-follow filesystem operations, caps active stages at eight, and binds ownership to the request ID, stage ID and bundle fingerprint. `writeWheelChunk` transfers sequential chunks capped at 256 KiB, verifies declared wheel size and SHA-256, and rejects symlinks, path substitution, offset gaps and oversized chunks. `verifyStage` requires the exact wheel inventory, file ownership/mode/link count, size and SHA-256 for every wheel, plus a fresh Worker readiness check. `discardStage` verifies ownership and recursively removes stage contents without following symlinks. Wheel transfer/verification is implemented; package execution remains disabled and `execution_enabled=false` remains invariant.

**Remaining Batch 3 work:** validate the Team-prefixed macOS App Group and effective signed entitlements on the target host; implement fixed CPython/pip command dispatch and the bounded Worker execution lifecycle; transfer validated Runtime output back to managed Runtime staging with atomic publication; add cancellation/resource management; implement the bundled signed XPC client/Backend adapter; and complete macOS signing, network-denial, filesystem-confinement and wheelhouse integration tests. The managed installer is not connected to the capability probe. Do not open the installation gate.

Detailed native contract: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-02 — ADR-130 prerequisite: ship a relocatable CPython runtime (IMPLEMENTATION BLOCKED)

### Runtime artifact selection update (2026-12-02)

The full archive previously listed above is superseded as the acquisition choice by the smaller immutable release `20261124` `install_only` asset: `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, 27,090,882 bytes, publisher SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`. Developer-local checks reported a matching SHA-256, safe symlink targets, arm64/macOS 11.0 Mach-O, successful standard/native imports, venv/pip and relocated execution.

Revised first implementation gate: independently pin and verify the exact install-only asset; validate archive extraction and runtime layout; preserve applicable license/notice files and record immutable upstream provenance because `PYTHON.json` is absent; finish license/SBOM and dependency closure review. The runtime candidate is validated at a basic local level, but packaging, XPC service/worker, signing, Backend bridge and integration remain blocked/pending. Keep the installation gate closed.

Repository inspection found that the packaged Backend is a PyInstaller `--onedir` executable. In a frozen app, `sys.executable` is the PyInstaller bootloader, not a Python interpreter. The current offline installer calls `sys.executable -m venv`, so its source-checkout assumptions do not hold for the packaged Backend. The XPC service must also not depend on the developer's Homebrew Python.

**Required prerequisite:** bundle the dedicated GIL-enabled CPython 3.14.10 arm64 runtime inside the signed app. The selected Python Build Standalone artifact is immutable release `20261124`, release commit `48d61fcd7d85d7013b95576f62f779008c316a63`, `install_only` asset `cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz`, asset ID `788331023`, size `27090882` bytes and publisher-declared SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`. Canonical release: `https://github.com/astral-sh/python-build-standalone/releases/tag/20261124`. The selected archive omits `PYTHON.json` and build metadata; provenance is pinned by immutable release/asset identity and digest. The packager must verify the digest before extraction, safely validate paths/types/symlinks, preserve required CPython/pip/dependency notices, and stage only the runtime tree. The full `pgo+lto-full.tar.zst` asset is not selected. Developer-supplied local evidence reports basic arm64/macOS 11.0 Mach-O, core import, venv/pip and relocation checks; complete license/SBOM and dependency-closure review remain outstanding.

**Revised implementation order:**
1. Reconcile and retain the exact install-only artifact pin; verify archive SHA-256 before extraction, validate archive members and symlink targets, preserve applicable license notices and record immutable provenance. Complete license/SBOM and native dependency-closure review.
2. Complete deterministic packaging and Xcode staging of the runtime in the app bundle; verify version, architecture, standard library, pip/venv, executable identity and relocation on supported macOS.
3. Add XPC service target and no-network App Sandbox entitlements; add a dedicated App Group to Runner and service; add a worker with exactly the sandbox inheritance entitlements required for a child process.
4. Implement a versioned bounded XPC request protocol. The service validates caller identity, fixed interpreter identity, stage ownership, command kind, arguments, environment allowlist, timeout and cancellation.
5. Copy only the exact verified wheel files from the Managed Installer stage into the App Group stage; run venv/pip/probes only there; copy the resulting validated environment back into the existing managed stage.
6. Add a Backend client adapter that invokes only the bundled signed XPC client and preserves progress/cancellation/error mapping. Never fall back to Seatbelt broad-read or unsandboxed execution.
7. Add native and Backend regressions; validate Xcode build, nested signatures/effective entitlements, XPC lifecycle, network denial, filesystem confinement and real wheelhouse installation locally.

The existing Seatbelt runner remains fail-closed and the installation gate remains closed. The XPC service/worker/backend bridge must not be added as a nonfunctional shell around an unavailable interpreter. No source code, archive download or local validation was performed in this pinning review; license/SBOM and runtime compatibility review remain pending. Batch 3 remains PARTIAL/BLOCKED.
## 2026-12-02 — Batch 3 isolation redesign: native App Sandbox XPC worker (IMPLEMENTATION PENDING)

The latest macOS 27.2.1 diagnostics confirm that the narrow Seatbelt read profile aborts, while diagnostic-only root-wide read policies succeed. Root-wide reads are not acceptable in production. Keep the existing runner fail-closed and keep the installation/Consent gate closed.

**Selected direction (ADR-129):** implement a dedicated XPC service with App Sandbox enabled and no network-client entitlement, a dedicated App Group used only for private offline-install staging, and a separately signed worker executable that inherits the XPC service sandbox. The service must accept a strict command protocol and launch only the fixed bundled CPython worker; no arbitrary executable, shell, environment, stage path or output path is accepted. The existing managed installer remains responsible for bundle verification, staging, publication and Registry lifecycle.

**Implementation sequence:**
1. Add the XPC service target, no-network entitlements, dedicated staging App Group and signed worker target with the required sandbox-inheritance entitlements.
2. Implement a versioned, bounded XPC request/response contract. Validate caller identity, command kind, worker identity, staging ownership, environment allowlist, timeout and cancellation.
3. Package a dedicated CPython worker and route venv creation, offline pip install, pip check and package probes through the XPC service. Ensure the worker and all package-controlled execution remain inside the service sandbox.
4. Integrate the Backend runner behind a capability/signature/entitlement preflight. Keep source-checkout Debug blocked unless it uses the same signed service.
5. Copy only validated staged output into the existing managed Runtime staging directory; retain atomic inactive Registry publication and recovery.
6. Add native and Backend regressions for network denial, filesystem confinement, executable/argument rejection, cancellation, timeout, helper absence, signature mismatch and cleanup.
7. Run local macOS integration against the actual signed app bundle and effective entitlements before reopening the install gate.

**Explicit exclusions:** no root-wide read policy, no unrestricted file-read policy, no unsandboxed fallback, no Linux container for macOS wheels, and no MPS/Metal capability claim from a VM without host-specific evidence. Native implementation and local validation have not started; Batch 3 remains PARTIAL/BLOCKED.
### 2026-12-02 — Symlink regression test correction (INTEGRATION STILL BLOCKED)

The developer's latest run reported 2 failures / 11 passes. One failure is the unchanged Seatbelt denial for Homebrew's configured BINDIR executable. The other was a test expectation that omitted macOS `/var` symlink traversal; the expectation has been corrected to include it when present. This correction does not change sandbox permissions and does not resolve the integration failure. Local revalidation is pending; Batch 3 remains PARTIAL/BLOCKED.

### 2026-12-02 — Homebrew BINDIR symlink metadata follow-up (LOCAL VALIDATION PENDING)

The developer-reported integration failure now identifies the configured `/opt/homebrew/opt/python@3.14/bin/python3.14` path. Its path traversal includes symlink vnodes, which are not covered by the existing directory-vnode-only metadata rule. The sandbox profile follow-up grants metadata on only the exact symlink components found via `lstat` on verified Python executable paths and adds a focused regression. This change is committed to `main`; local macOS pytest validation is pending. No broader Homebrew read rule or unsandboxed fallback is introduced. Batch 3 remains PARTIAL/BLOCKED.



### Batch 3 sandbox executable allowlist — focused regression validation result (2026-12-01)

Developer-reported local validation now passes for the ten-module focused regression suite: **181 passed, 2 warnings, 19 subtests passed**. Targeted Ruff passed; targeted compileall and `git diff --check` completed without diagnostics. The warnings are the AnyIO/pytest CallSpec2 deprecation and the intentional duplicate ZIP-member warning from the archive verifier regression.

This supersedes the earlier “local validation pending” note for the sandbox executable allowlist source/test slice only. It does not change the installation gate: target-host Seatbelt preflight remains blocked with SIGABRT (-6), no unsandboxed fallback is permitted, and human wheel security review/publisher identity approval remain outstanding. No real installation, Registry activation or MPS inference is claimed. Batch 3 remains PARTIAL/BLOCKED; Desktop bundle-selection remains Batch 4.
# Diffusers macOS Offline Installation — Implementation Contract

**Status:** BATCH 1 CONTRACT + FOCUSED LOCAL VALIDATION PASS / BATCH 2 FOCUSED SOURCE VALIDATION PASS / BATCH 3 MANAGED INSTALLER + OFFLINE CONSENT SOURCE/REGRESSION COMMITTED; LOCAL VALIDATION PENDING / MACOS ISOLATION BLOCKED  
**Target:** macOS Apple Silicon (arm64), initial bundle target CPython 3.14  
**Branch:** `main`

## 1. Goal and boundaries

Deliver a transferable, self-contained Diffusers dependency bundle installable on a supported macOS Apple Silicon machine without contacting PyPI or another package index. Installation must use the existing managed Runtime lifecycle; no parallel installer or Registry is to be introduced.

Bundle creation is not installation proof. Package installation is not proof of MPS inference, CogVideoX support, publisher identity, or security approval. Model weights are outside the wheel bundle and inference is a separate follow-on.

## 2. Existing implementation to reuse and inspect

The repository already has Diffusers host policy, PyPI resolution/acquisition, wheelhouse contract/acquisition, Runtime candidate/fingerprint, consent, managed Runtime installer, bundle preparation, a disposable validation-only installer, and provenance/structural-review tooling.

Before implementation, inspect current source, direct dependencies, tests and contracts for:
- `backend/agent/inference/diffusers_install_host_policy.py`
- `backend/agent/inference/diffusers_pypi_acquisition.py`
- `backend/agent/inference/diffusers_wheelhouse_contract.py`
- `backend/agent/inference/diffusers_wheelhouse_acquisition.py`
- `backend/agent/inference/diffusers_runtime_candidate.py`
- `backend/agent/inference/runtime_consent_provider.py`
- `backend/agent/inference/runtime_manifest_v2_installer.py`
- `backend/agent/inference/diffusers_offline_install_validation.py`
- `backend/scripts/prepare_diffusers_macos_wheelhouse.py`
- `backend/scripts/validate_diffusers_offline_install.py`
- directly related tests and `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.

This is an inspection baseline, not a claim that every listed file must change. Reuse existing resolver, acquisition, candidate, consent, staging, publication, recovery and Registry contracts. Verify APIs on the batch's starting HEAD; do not assume methods exist based on prior discussion.

## 3. Global invariants

1. Initial supported target is macOS arm64 + CPython 3.14, matching the current prepared wheelhouse. Do not silently broaden the matrix.
2. Offline installation must not invoke a resolver, PyPI, package index, or network fallback.
3. Verify manifest/schema, target compatibility, exact wheel inventory, package identity/version, archive members, sizes and SHA-256 before installation.
4. Install only the verified wheel set with pip index access disabled and dependency resolution disabled; the manifest/lock defines the complete dependency closure.
5. Preserve existing managed Runtime staging, atomic publication, Registry, activation and recovery semantics. A failed install must not publish a partial Runtime or disturb the active Runtime.
6. Installation/import executes package-controlled code. Do not bypass a failed security boundary by silently executing untrusted wheels unsandboxed. Select and document a macOS-supported isolation design before enabling production installation; fail closed while the required boundary is unavailable.
7. Report provenance, publisher identity, signatures, human review and structural review as distinct evidence. Hash consistency is not publisher authentication. Never imply an unreviewed bundle is safe.
8. Consent is bound to the exact verified bundle fingerprint and target. Cancellation/failure must clean staging safely.
9. No model weights in the wheel bundle. No MPS inference, CogVideoX macOS support or video-generation claim from package-install evidence.
10. No PASS without developer-local command output and evidence in the Validation Log. GitHub Actions is not acceptance evidence.

## 4. Batch contracts

### Batch 1 — Offline Release Bundle Contract

**Purpose:** define a deterministic, versioned, self-contained bundle and candidate derived from local metadata.

**Tasks:**
- Specify manifest schema/version and required target fields: OS/platform, architecture, Python implementation/version/ABI, macOS minimum where evidence supports it, backend intent, root packages and exact versions.
- Bind each wheel by canonical filename, normalized distribution name, version, size, SHA-256 and compatible tags; reject duplicate identities and incomplete/extra inventory.
- Define archive layout, lock semantics, bundle fingerprint, compatibility policy and deterministic failure codes.
- Define conversion from verified local manifest to the existing Runtime candidate without online resolver calls.
- Specify schema evolution and compatibility behavior.

**Implementation recorded:** `backend/agent/inference/diffusers_offline_bundle_contract.py` defines the v1 manifest parser, strict schema/target/ABI checks, wheel identity/tag validation, dependency-closure checks, lock and inventory binding, deterministic bundle fingerprint, and local candidate identity. `backend/tests/test_diffusers_offline_bundle_contract.py` adds focused regression coverage. The canonical field-level contract is `docs/protocols/DIFFUSERS_OFFLINE_RELEASE_BUNDLE_CONTRACT.md`.

**Acceptance:** tests cover valid bundle, duplicate JSON keys, unknown schema, missing/extra fields, target/ABI mismatch, duplicate distributions, missing/wrong roots, missing/unreferenced inventory entries, dependency errors, incompatible tags/Python requirements, lock/hash/size/fingerprint drift, and deterministic fingerprint. Developer-reported local validation: 13 passed, 1 AnyIO/Pytest deprecation warning, 4 subtests passed; targeted Ruff passed; targeted compileall and git diff-check completed without diagnostics. No package installation occurs in this batch.

### Batch 2 — macOS Offline Bundle Builder

**Purpose:** produce the contract-compliant bundle on an online build host.

**Tasks:**
- Reuse the existing resolver, acquirer and lock generation.
- Emit a self-contained release archive containing manifest, lock and exact wheel inventory; emit checksum and audit/provenance reports as specified.
- Reopen the archive and verify exact members and digests before declaring build success.
- Fail on incomplete dependency closure or incompatible wheels; make outputs deterministic where practical.
- Separate build success, provenance, structural review and installation validation. Rename/remove any smoke option that could misleadingly imply sandbox/security validation when it does not provide that guarantee.

**Implementation recorded:** Added `backend/agent/inference/diffusers_offline_bundle_builder.py` as the archive/manifest assembly boundary and integrated it into `backend/scripts/prepare_diffusers_macos_wheelhouse.py`. The builder reuses the existing resolver, report, lock and wheel acquisition; emits a v1 ZIP with the exact `manifest.json`, `requirements.lock.txt`, and `wheels/<filename>` members; writes an archive SHA-256 sidecar; and reopens the ZIP to verify unique/exact members, manifest contract/fingerprint, lock bytes and every wheel digest. The legacy wheelhouse ZIP and audit sidecars remain for existing review tooling. Package execution/install smoke was removed from this build path.

**Tests added:** `backend/tests/test_diffusers_offline_bundle_builder.py` covers archive round-trip, exact members, deterministic archive bytes, extra/missing/corrupt wheel, lock drift, incomplete dependency closure and archive-member rejection. Existing wheelhouse builder tests no longer invoke the removed package-execution smoke helper.

**Acceptance:** Focused local validation and a developer-local target-host build are pending. No bundle build has been executed by this implementation change. Build does not claim installability, publisher identity, signature or security approval.

Source commit: `9b51171c4a78f36145a608f362eba4a842f95489`; archive-validation follow-up commit: `912a59dfd822e71f5d4cdcbf925ebd372c91399b`.

### Batch 3 — Managed Offline Runtime Installer

**Current bounded slice:** Added an offline-only candidate identity derived from a verified transferred archive. Candidate creation re-verifies the archive checksum, manifest identity and member bytes before deriving a deterministic fingerprint from the exact archive and wheel inventory. It is separate from the PyPI-bound `DiffusersDirectUpstreamCandidate`. This slice does not connect to installation, execute package code, publish Registry records or enable Runtime activation. Local validation is pending.

**Purpose:** install a transferred bundle through the existing managed Runtime lifecycle without PyPI.

**Tasks:**
- Add an offline entry path accepting a bundle path; derive the candidate solely from verified local metadata.
- Validate archive and all wheel evidence before extraction or package execution.
- Reuse existing consent, staging, venv, install orchestration, publication, Registry and recovery boundaries; do not create a second installer.
- Install the explicit verified wheel set with index access and dependency resolution disabled.
- Run consistency, exact-version and core-import checks required by the install contract.
- Preserve inactive-by-default behavior unless the existing Runtime contract explicitly says otherwise.
- Define and implement a supported macOS isolation boundary for package-controlled installation/import. The current `sandbox-exec` failure is an unresolved blocker, not permission to remove network denial or run without isolation.
- Ensure failure/cancellation cannot leave a partial Registry record, mutate the active pointer, or leak staging.

**Acceptance:** tests prove no resolver/PyPI/network fallback; consent binds the exact bundle fingerprint; invalid bundles fail before package execution; failure/cancellation cleans staging; publication/recovery invariants hold. Real macOS installation acceptance belongs to Batch 5.

### Batch 4 — Consent, API and Desktop Integration

**Purpose:** expose offline installation as a first-class workflow while retaining the existing installation operation lifecycle.

**Tasks:**
- Trace existing API, operation/progress, consent and Flutter/Desktop flow before editing.
- Add bundle selection/review and pass exact bundle identity to backend; backend verifies it rather than trusting client inventory/fingerprint.
- Present target, Python, package roots, size, wheel count, integrity and provenance distinctly.
- Expose stable progress, failure and cancellation using existing operation contracts.
- Preserve online installation and llama.cpp/OpenVINO behavior.

**Acceptance:** API/contract tests cover review, consent binding, stale/replaced bundle, cancellation, progress and failure; focused Desktop tests cover the flow; no regression in existing engines.

### Batch 5 — Real macOS Offline Acceptance

**Purpose:** prove installation on the actual supported Mac.

**Tasks:**
- Run focused backend tests, Ruff, compileall and diff-check locally.
- Use the exact release bundle in the offline installation path.
- Verify installation with network unavailable at the system boundary, not merely pip's `--no-index`.
- Verify exact versions, `pip check`, core imports, managed Runtime integrity, Registry state and failure cleanup.
- Record macOS build, architecture, Python executable/version, bundle fingerprint, commands, exit codes and bounded output.
- Verify failed attempts preserve the active Runtime.

**Acceptance:** all required local commands and real macOS installation succeed with evidence. If the supported OS isolation boundary remains unavailable, status is BLOCKED; do not weaken it to obtain PASS. MPS built/available is a separate capability probe, not inference proof.

### Batch 6 — macOS/MPS Model Inference (separate follow-on)

**Purpose:** assess and, if feasible, implement actual local model inference on macOS/MPS.

**Tasks:** inspect adapter/pipeline support; define model-weight acquisition and offline layout separately from Python wheels; implement explicit local-only model loading; measure memory/performance; run a real minimal inference. CogVideoX support is not inferred from successful Diffusers imports.

**Acceptance:** a real model and pipeline execute on the target Mac with weights already local and network disabled, with measured resource use and reproducible output. This batch is not required to declare the package installer complete.

## 5. Batch execution and change control

- Execute one bounded batch at a time on `main`; do not create branches.
- Before writes, resolve latest `main`, fetch exact file contents/blob SHAs and update using current SHAs.
- Inspect source, dependencies, tests and contracts before implementation; keep changes focused.
- Add direct and regression tests with each batch.
- Run validation locally; CI is supplementary, not acceptance evidence.
- After substantive implementation, sync the relevant domain contract, `docs/00_PROJECT_CONTEXT.md`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, `docs/history/VALIDATION_LOG.md` and `docs/history/CHANGELOG.md`.
- Record scope, changed files, commands, results, evidence, commit SHA and PASS/FAIL/BLOCKED. Never claim unrun tests.
- Do not commit wheelhouse archives, user reports, local artifacts, secrets or machine-specific data.

## 6. Explicit non-goals

- No Linux/CUDA adapter conversion in the macOS offline-install scope.
- No model weights inside the Python wheel bundle.
- No inference claim from installation, imports, MPS availability or synthetic video export.
- No blanket security approval from PyPI hashes or PEP 740 digest binding.
- No removal of network denial or unsandboxed execution as a workaround for the current macOS sandbox failure.
- No rewrite of llama.cpp or OpenVINO installation.

## 7. Known baseline and status

- The existing 49-wheel macOS arm64 CPython 3.14 archive passed structural archive inspection, but all 49 wheels remain pending human review; source-code review/malware analysis is not established.
- Publisher identity/signature/security approval and installability remain false in existing evidence.
- The disposable validator has not completed a real install. The macOS `sandbox-exec` path fails during startup/application of the sandbox; exact OS root cause remains unresolved.
- No managed offline installer from a transferred ZIP has been accepted.
- No actual MPS inference or CogVideoX macOS inference is established.

**Overall:** BATCH 1 CONTRACT + FOCUSED LOCAL VALIDATION PASS / BATCH 2 FOCUSED SOURCE VALIDATION PASS. The actual target-host release bundle build has not yet been run. Package installation, sandbox, managed Runtime activation, MPS inference, publisher identity and security approval remain unverified or false.

### Batch 3 implementation checkpoint — archive verification slice

Added `backend/agent/inference/diffusers_offline_bundle_verifier.py` and focused tests in `backend/tests/test_diffusers_offline_bundle_verifier.py`. This first Batch 3 slice verifies the detached archive digest, strict ZIP inventory, member paths/types, manifest contract/fingerprint, lock bytes and all wheel digests without extraction or package execution. It does not yet adapt the offline manifest into the existing Managed Runtime candidate or invoke the managed installer. It intentionally does not reuse the existing direct-PyPI candidate because that identity is explicitly bound to PyPI metadata and cannot honestly represent a transferred offline bundle.

**Security gate:** no pip/venv/import subprocess is enabled by this slice. The existing Diffusers managed installer still executes package-controlled code without the required isolation boundary; do not call it for this bundle until the macOS isolation design is implemented and validated. `sandbox-exec` failure remains a blocker.

**Validation status:** focused verifier pytest PASS (6 passed) and targeted Ruff PASS, based on developer-reported local output. Verifier-source compileall and `git diff --check` also passed before the final test-only lint cleanup; those two checks were not rerun afterward. This closes only the read-only verifier slice, not Batch 3 installation. No installability claim is made.

## Batch 3 — offline candidate identity validation update

The read-only transferred-bundle verifier and dedicated offline candidate identity are source/test implemented. The candidate re-verifies archive digest and bundle identity and remains explicitly non-installable; it does not invoke pip, execute package code, publish a Registry record or activate Runtime.

Developer-local focused evidence: 9 tests passed with 2 warnings; targeted Ruff passed after import-order correction; compileall and `git diff --check` completed without reported diagnostics. This closes focused validation for the verifier/candidate identity slice only. Managed installer integration, safe package execution, Registry publication, Runtime activation and MPS inference remain open. The macOS `sandbox-exec` failure remains a hard blocker; do not bypass network isolation or execute packages unsandboxed.

### Batch 3 implementation checkpoint — macOS execution isolation primitive

Added a dedicated `DiffusersOfflineSandboxRunner` and focused regression tests. The runner constructs a deny-by-default Seatbelt profile with explicit network denial, restricts writes to the private staging directory, limits reads to system roots plus the selected Python runtime roots, and requires a successful sandboxed `/usr/bin/true` preflight before any package-controlled command can start. It uses no shell and provides bounded timeout/cancellation.

**Important boundary:** this is not yet wired into `RuntimeManifestV2Installer`; the transferred bundle still cannot be installed through the managed lifecycle. No unsandboxed fallback is permitted. The known target-host `sandbox-exec` SIGABRT remains a blocker. Next implementation slice must connect verified archive extraction, offline candidate revalidation, sandboxed venv/pip/probe commands, and inactive Registry publication using the existing installer staging/recovery lifecycle. Runtime Registry must preserve a distinct `offline_bundle` provenance identity rather than mislabeling it as PyPI.

### Batch 3 implementation checkpoint — managed offline installer source integration

Added `RuntimeManifestV2Installer.install_diffusers_offline_bundle()` and a distinct Registry `offline_bundle` provenance record. The path revalidates the exact candidate/archive, uses a no-follow descriptor and a second archive digest check before streaming only declared wheel members into owned staging, verifies each extracted wheel again, and performs venv creation, explicit no-index/no-deps pip install, `pip check` and exact-version/import/MPS probes through the dedicated network-denying Seatbelt runner. It reuses the existing install lock, staging ownership/recovery, publication marker, fsync, atomic rename and Registry transaction. Records remain inactive and bind bundle fingerprint, archive digest/size and Python 3.14 identity.

Regression coverage was added for candidate drift, sandbox preflight refusal before payload process launch, and Registry offline-provenance round-trip/validation. **Local validation is pending.** The known macOS host `sandbox-exec` SIGABRT is still expected to block real installation; there is no unsandboxed fallback. Publisher identity, signature, human security review, Runtime activation and MPS inference remain distinct/unverified gates.


### Batch 3 managed installer — local validation and isolation gate result

Developer-reported local validation: 76 focused pytest tests passed (15 subtests; two warnings), targeted Ruff passed, compileall and diff-check completed cleanly. The actual target-host Seatbelt preflight failed with `diffusers_offline_isolation_preflight_failed`. This closes focused source/test validation only; it does not close the installation gate. Do not invoke package-controlled commands outside the deny-network sandbox. Installation and Runtime publication/activation remain blocked pending a working, validated isolation boundary.


## Batch 3 status update — 2026-12-01

**Source/test validation: PASS.** Developer-reported local focused suite: 77 passed, 2 warnings, 15 subtests; targeted Ruff passed; targeted compileall and `git diff --check` passed. The real macOS Seatbelt preflight remains **BLOCKED** with return code `-6` / `SIGABRT`. Consequently, managed offline installation, package execution, Registry publication/activation and MPS inference have not been demonstrated. Continue only with a supported isolation mechanism that preserves deny-by-default and network denial; do not add an unsandboxed fallback.


### Batch 3 regression hardening — cancellation cleanup and active Runtime preservation

Added `test_cancellation_before_preflight_cleans_staging_and_preserves_active_runtime` to `backend/tests/test_diffusers_offline_runtime_installer.py`. The test seeds an existing active `offline_bundle` Diffusers Runtime record, requests cancellation at the first staging checkpoint, and asserts that sandbox preflight and package-controlled subprocess creation are never reached, the existing Registry record remains byte-for-byte equivalent, and installer-owned staging is empty afterward. Source/test commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

**Validation:** NOT RUN locally after this test addition. The previous developer-reported 77-test PASS predates this regression and must not be applied to it. Target-host Seatbelt preflight remains blocked with `SIGABRT (-6)`; no real installation or package execution is claimed.


### Batch 3 regression hardening — cancellation cleanup and active Runtime preservation

Added `test_cancellation_before_preflight_cleans_staging_and_preserves_active_runtime` to `backend/tests/test_diffusers_offline_runtime_installer.py`. The test seeds an existing active `offline_bundle` Diffusers Runtime record, requests cancellation at the first staging checkpoint, and asserts that sandbox preflight and package-controlled subprocess creation are never reached, the existing Registry record remains unchanged, and installer-owned staging is empty afterward. Source/test commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

**Validation:** NOT RUN locally after this test addition. The previous developer-reported 77-test PASS predates this regression and must not be applied to it. Target-host Seatbelt preflight remains blocked with `SIGABRT (-6)`; no real installation or package execution is claimed.


## Batch 3 — offline bundle Consent integration (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The offline bundle is now a first-class, source-specific Runtime Consent candidate without reusing the PyPI candidate identity.

- POST /api/v1/native-inference/runtime-consent/diffusers-offline-bundle-review accepts the locally selected archive path and detached SHA-256. The authenticated local Backend copies the archive into private app-state storage at diffusers-offline-bundles/<archive_sha256>.zip.
- The store validates the source as a regular no-follow file, enforces bounded size and link count, verifies the caller-supplied digest, and publishes the content-addressed file without overwriting an existing digest entry. Stored directory and file symlinks are rejected.
- Consent identity binds source_kind=offline_bundle, bundle fingerprint, archive SHA-256/size, target, CPython 3.14 and candidate fingerprint. Serialization/deserialization is source-specific; other source kinds reject offline provenance fields.
- Review creation verifies the stored archive and manifest. resolve_current re-verifies it at decision time. The approved-install provider re-verifies the same digest-addressed archive and installed-version baseline again immediately before atomically consuming the one-time approval.
- Approval dispatch invokes the existing RuntimeManifestV2Installer.install_diffusers_offline_bundle path. The API validates the resulting inactive Registry record against the approved bundle fingerprint, archive digest/size and Python version.
- Integrity-only trust remains explicit. Publisher identity, signature, malware review and security approval are not inferred. This API reports installable=false and approval_ready=false; approval is rejected until wheel security review is approved and the execution-isolation gate is available. The provider repeats this gate before consuming any persisted approval.
- New regression source covers store import/replacement/symlink handling, durable consent round-trip and single-use consumption, archive replacement invalidation, provider revalidation before installer invocation, and API review/approval operation provenance.

**Validation:** NOT RUN locally after this integration. The previously reported 78-test focused suite predates these changes. The target-host Seatbelt preflight remains blocked with SIGABRT, so no package-controlled command, real installation or Runtime publication is accepted. No unsandboxed fallback is permitted.

**Boundary:** Desktop bundle selection and presentation remain Batch 4. Batch 3 remains PARTIAL/BLOCKED until local validation is performed and a supported macOS isolation boundary passes.

### Batch 3 hardening — sandbox executable allowlist (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The dedicated offline Seatbelt runner now accepts payload commands only when the executable is the exact host Python interpreter used for venv creation or a regular executable resolved inside the private staging root. Relative executables, external executables, symlinked staging interpreters and symlink escapes are rejected before sandbox preflight or process creation. Command arguments containing NUL are rejected at the runner boundary. This narrows the runner API to the actual managed-installer use case; it does not replace Seatbelt or relax deny-network policy.

Regression tests cover external shell rejection, staging-interpreter symlink escape rejection and preservation of the existing preflight-failure behavior.

Source commit: `a6a3344fa05c65b73d1f4d643220b0f511482e1e`. Test commit: `bb67c5b88a6bef6a672e354abcb137d1b6714530`.

**Validation:** NOT RUN locally after this change. The previously reported 5 Provider tests and Ruff/compileall/diff-check results predate this runner hardening. Target-host Seatbelt SIGABRT remains a separate unresolved blocker; no unsandboxed fallback is permitted.


### Batch 3 sandbox loader compatibility follow-up — SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING

The target-host diagnostic established that a Seatbelt profile with narrowly enumerated system read roots and executable-mapping permissions can launch /usr/bin/true (return code 0), while the previous production profile aborted with SIGABRT. The production profile now adds the tested system configuration/metadata read roots, root-vnode existence/read permission, and narrowly scoped file-map-executable access for system frameworks and /usr/lib. It does NOT copy the diagnostic's blanket (allow file-read* (subpath "/")) exception. Deny-by-default, deny-network and staging-only writes remain intact.

A regression asserts the loader permissions and rejects a broad root subpath grant. Source commits: 0cb41e8242103ccffd443849acf505885c7192a1, 2bef3994d62ae12095af64a2322c7dc9670c239c; test commit: 9f466f8be5c4150eb29d00e18bb3fba0bb301aef.

Validation: local pytest/Ruff/compileall/diff-check for this source revision and the actual production preflight have not yet been run. The two successful diagnostic runs execute only /usr/bin/true; they do not prove Python host/staging execution or wheel installation. Batch 3 remains PARTIAL until the updated runner and full focused regression suite pass locally. Human wheel review/publisher identity approval, real installation, Registry activation and MPS inference remain outstanding.

### 2026-12-02 — Exact Python executable metadata follow-up (LOCAL VALIDATION PENDING)

A developer-local macOS rerun reached venv creation but failed with `Operation not permitted` at the exact Homebrew `sys._base_executable` path (1 failed, 11 passed). The Seatbelt profile now adds exact `file-read-metadata` grants for the lexical and resolved host/base Python executable files, while keeping ancestor metadata traversal directory-only and avoiding a broad Homebrew subtree grant. A regression asserts these exact file metadata permissions. The follow-up has not yet been locally validated; sandbox availability and managed installation remain BLOCKED.



### 2026-12-02 — Seatbelt configured Python executable alias (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

CPython's `venv` bootstrap can address the base interpreter through the executable path derived from `sysconfig.BINDIR`, which may be a Homebrew `opt/bin` symlink even though `sys._base_executable` resolves into `Cellar`. The Seatbelt profile now admits that exact configured path only if its strict resolved target equals the already verified base executable. It adds exact-file read/metadata/mapping permissions and metadata-only ancestor traversal; it does not allow a Homebrew subtree. A focused profile regression asserts the exact alias when applicable.

Commits: source `4e27bac85f32f71daa94dd298e9a11a7ed090d0f`; test `e2ecdb1342860006b6037a95c5a4c743925e62cd`. Local validation pending. The previously reported EPERM failure is not considered resolved until the target-host integration test passes.


### 2026-12-02 — Exact Homebrew opt/bin interpreter alias follow-up (VALIDATION PENDING)

Developer diagnostics confirmed that the reported EPERM path `/opt/homebrew/opt/python@3.14/bin/python3.14` is an exact symlink to the already verified Cellar `sys._base_executable`. The profile builder now derives this alias only from the expected CPython framework-prefix layout, requires the candidate to be a symlink and verifies strict target equality before adding exact-file permissions and metadata-only ancestor/symlink traversal. A regression asserts these rules. No Homebrew subtree read permission or unsandboxed fallback is added.

Source commit: `be863e241a462134df68a88c8da4563826ac487d`; test commit: `aef1bb7784745a3ea4ffb81a24fe036978a2c53b`. Local validation is pending. Batch 3 remains PARTIAL/BLOCKED.


### Batch 3 implementation checkpoint — pinned CPython packaging source (2026-12-02)

The macOS backend packaging script now contains a source implementation to acquire and stage the exact PBS `install_only` runtime candidate: release `20261124`, asset ID `788331023`, expected size `27090882`, SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`. It verifies bytes before extraction, validates member paths/types, symlink containment and link target presence, extracts into a clean staging directory, preserves upstream runtime notices, executable modes and release/asset provenance. Source commit: `b5874714e1b3dfc4618864ff1ca23d48954b6fa4; link-target hardening 2494d268aaefeda5de793be9455952ca6f19d493; bounded tar-reader 7eec7b8a8cb5a3459086dae4fb2b47aa35e68366; executable-mode correction a6ed4140c6f2aef01de37acba59d8c1fccbbaea3`.

**Validation:** no local shell syntax, archive extraction, Xcode build, signature or runtime test has been executed for this commit. This does not resolve the Seatbelt preflight blocker and does not implement XPC. Batch 3 remains PARTIAL/BLOCKED; package execution and Registry publication remain gated.

### 2026-12-02 — Managed CPython installer focused local validation PASS

Developer-local rerun after the `.app/Contents/Resources` test fixture correction: compileall passed for the installer and its test module; the focused unittest module passed 8/8; targeted Ruff reported `All checks passed!`. This resolves the prior fixture-related test failure and closes focused Python resolver/installer validation. It does not validate native XPC Worker execution, signing/provisioning, effective macOS sandbox confinement, full wheel installation, Registry activation or MPS inference. Batch 3 remains PARTIAL/BLOCKED and execution/publication gates remain closed.


## Batch 3 follow-up — local development without paid Team provisioning (ADR-131)

The next bounded slice is a local-only, non-executing XPC profile so native build, IPC, stage transfer and protocol tests can be exercised without a paid Apple Developer Team:

1. Add explicit Debug/local profile selection for ad-hoc signing; keep production Team signing settings intact.
2. Replace the local profile's App Group staging dependency with a private XPC-service sandbox-container directory, validated without following symlinks. Keep StageStore ownership markers, descriptor-relative I/O, inventory and digest checks.
3. Add exact-identifier peer requirements for local ad-hoc signed products; reject unsigned peers. Do not treat this local identity as production trust.
4. Retain App Sandbox and Worker sandbox inheritance; keep network and user-file entitlements absent from service/Worker.
5. Keep Worker probe-only and execution_enabled=false. No CPython, pip, wheel execution, Backend install bridge or Registry publication is enabled by this local profile.
6. Run local macOS build, signature/entitlement inspection, live XPC and service-container confinement tests. Report only observed results.

Team-bound signing and effective team-prefixed App Group entitlement/container validation remain acceptance gates. If ad-hoc XPC or inherited sandbox cannot be verified on the target host, the separate ADR-131 local profile remains unavailable; no unsandboxed fallback is allowed.


## 2026-12-03 — XPC StageStore active-stage boundary correction (SOURCE + EXISTING REGRESSION; MACOS VALIDATION PENDING)

Corrected an off-by-one error in `ensureStageCapacity`: the previous `count < maximumActiveStages` check rejected creation when exactly the configured maximum number of existing stages was present, so the existing regression that creates all 8 allowed stages failed on stage 8. The guard now permits counts through the configured maximum and rejects the next stage. No stage limit, ownership, or cleanup policy was relaxed.

Existing RunnerTests regression: `testOfflineRuntimeStageStoreEnforcesMaximumActiveStages` creates exactly `maximumActiveStages` stages and then asserts the next creation fails. This source fix has not been run in macOS XCTest or an equivalent harness in this environment. StageStore/XPC behavior remains unvalidated on the target host; Worker execution and Registry publication remain disabled.


## 2026-12-03 — StageStore capacity review correction (SOURCE RESTORED; MACOS VALIDATION PENDING)

Correction to the preceding active-stage boundary entry: the original `count < maximumActiveStages` guard was correct because `count` is incremented while scanning already-existing stages, before the new stage is created. It allows creation when 7 stages exist (making 8) and rejects creation when 8 already exist (preventing a 9th). The prior commit changed this to `<=`, which would have allowed one stage beyond the configured limit. Restored the original guard. The existing `testOfflineRuntimeStageStoreEnforcesMaximumActiveStages` already verifies creation of exactly 8 stages followed by rejection of the 9th; no test change is needed. This correction was made after source-level control-flow review; XCTest has not been run here. The original StageStore limit behavior is preserved.


## 2026-12-03 — Diffusers offline installer cancellation checkpoints (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The offline managed Installer now checks its cancellation callback during each bounded 1 MiB archive-hash read and each bounded 1 MiB wheel-extraction read. The checkpoint does not emit progress events, so it avoids high-frequency UI/report callbacks while making large local I/O cancellable. Callback exceptions fail closed as `runtime_cancellation_check_failed`; a true result raises `runtime_install_cancelled`. Added focused tests for no callback, requested cancellation and callback failure. This does not change the sandbox boundary, execute package code, activate a Runtime or enable Registry publication.

**Validation:** source/test changes committed directly to `main`. Local compile, unittest and Ruff were not run in this environment; the macOS CPython 3.14 installer suite remains developer-local validation pending. No PASS is claimed. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false` and package execution/Registry publication gates remain closed.
### 2026-12-03 — Worker Darwin Swift API compile correction (REBUILD PENDING)

The developer's Xcode build exposed five compile diagnostics in `OfflineRuntimeWorker.swift`: a `SecCode`/`SecStaticCode` API mismatch, invalid zero-argument initialization of Darwin's opaque `posix_spawn_file_actions_t` and `posix_spawnattr_t` handles, and Swift-unavailable `WIFEXITED`/`WEXITSTATUS` macros. Commit `7ad8e8e62a41d0764cf95a6e678e9f26c4322d0e` corrects these by obtaining the Worker Team ID from its signed task entitlement, retaining strict designated-requirement validation of the parent Service, using nil-initialized opaque spawn handles with the POSIX init/destroy lifecycle, and decoding the Darwin wait status directly. This is a source-level compiler correction only. The target-Mac rebuild and XCTest rerun are pending; no PASS is claimed. Batch 3 remains PARTIAL/BLOCKED and `execution_enabled=false`.

### 2026-12-03 — Worker Swift rebuild and Runner XCTest PASS (DEVELOPER-REPORTED)

The developer reran the macOS Debug `Runner` workspace test using `xcodebuild -workspace macos/Runner.xcworkspace -scheme Runner -configuration Debug -destination 'platform=macOS' -derivedDataPath build/macos test`. Xcode reported `** TEST SUCCEEDED **`; all RunnerTests cases shown in the supplied test output passed, including Worker command-plan, signing metadata, bounded protocol/request, StageStore and XPC capability coverage. The `.xcresult` is at `build/macos/Logs/Test/Test-Runner-2026.12.03_09-06-06--0800.xcresult`.

The recurring Run Script phase notes are informational: the phases run every build because dependency analysis is unchecked. This PASS closes the local macOS compile/XCTest gate for this revision only. It does not close XPC execution dispatch, stage transfer, state-machine sequencing, output transfer, effective sandbox/network confinement or real offline installation. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; Worker package execution and Registry publication remain disabled.

### 2026-12-03 — Verified Worker workspace staging macOS build and XCTest PASS (DEVELOPER-REPORTED)

The developer reran the Debug Runner workspace test on macOS with destination `platform=macOS`; Xcode reported `** TEST SUCCEEDED **` and every RunnerTests case shown passed. The output includes the private Worker workspace copy, symlink rejection, owner-marker mismatch retention, bounded cleanup, StageStore, aggregate wheelhouse, Worker command-plan and XPC capability/signing regressions. Xcode successfully codesigned the test bundle, app dylibs and app bundle and completed app validation.

Result bundle: `desktop/build/macos/Logs/Test/Test-Runner-2026.12.03_09-24-59--0800.xcresult`.

This closes the developer-local macOS build/XCTest gate for the verified StageStore-to-private-Worker-workspace staging slice. It does not validate Worker command dispatch through XPC, Create → Install → Validate sequence enforcement, Runtime output transfer, effective sandbox/network confinement during package execution or a real offline installation. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`, Worker package execution and Registry publication remain disabled.


### Worker temp-root invariant

The fixed Worker process environment explicitly carries the Service-derived sandbox `TMPDIR`, ensuring its internal workspace-path derivation resolves the exact private workspace prepared by StageStore. Package subprocesses continue to receive the separately derived workspace `tmp/` path.

### 2026-12-03 — Service dispatch and durable Worker sequence macOS XCTest PASS (DEVELOPER-REPORTED)

The developer supplied a fresh macOS Runner test-session output for the Service-side fixed Worker dispatch and durable command-sequence source revision. Xcode reported `** TEST SUCCEEDED **`; all **79** listed RunnerTests cases passed, including `testOfflineRuntimeStageStoreEnforcesDurableWorkerCommandSequence`, `testOfflineRuntimeStageStoreMakesFailedWorkerCommandTerminal` and `testOfflineRuntimeWorkerExecutionResponseIsBoundToRequest`. Result bundle: `desktop/build/macos/Logs/Test/Test-Runner-2026.12.03_09-46-59--0800.xcresult`. The invocation line was not included in the pasted output; the run corresponds to the previously requested Debug Runner workspace test on destination `platform=macOS`.

This closes the developer-local macOS build/XCTest gate for the dispatch-contract and durable-sequence source slice only. The Service hard gate remains `workerExecutionEnabled=false`, and the capability remains `execution_enabled=false`; no Worker package command ran. Runtime output transfer, managed Installer integration, effective sandbox/network confinement, real offline installation and Registry lifecycle remain open. Batch 3 remains PARTIAL/BLOCKED.


### 2026-12-03 — Runner XCTest regression PASS (DEVELOPER-REPORTED; 12:55 local)

The developer supplied a fresh macOS RunnerTests session from `My Mac - desktop (50966)`. Xcode reported `** TEST SUCCEEDED **`; every case shown passed. The result bundle is `desktop/macos/build/macos/Logs/Test/Test-Runner-2026.12.03_12-55-11--0800.xcresult`. Coverage shown includes trust/resource fail-closed behavior, cancellation reservation, StageStore ownership/container validation and cleanup, verified wheel staging/chunk digest checks, durable fixed-command sequencing, Worker request/response bounds, signing/sandbox metadata and XPC capability contracts.

This closes the developer-local Runner build/XCTest regression gate for the source represented by that run. It does **not** establish live Worker package execution, effective OS sandbox/network enforcement during execution, Runtime output transfer, managed Installer integration, a real offline installation or Registry publication/activation. Batch 3 remains PARTIAL/BLOCKED; `workerExecutionEnabled=false` and `execution_enabled=false` remain in force.


## 2026-12-03 — Batch 3 Runtime output transfer source slice (VALIDATION PENDING)

Implemented the first native Service/Runner source slice for bounded Runtime output inventory and chunk reads. The Service accepts only the completed validate_environment identity with durable state V; the inventory binds request/stage/fingerprint and enumerates relative file/directory entries with SHA-256. The StageStore uses no-follow descriptor-relative traversal, rejects symlinks/hardlinks/special files and unsafe ownership/modes, checks file identity during hashing/read, and enforces 50,000 entries, 8 GiB output and 8 MiB manifest bounds. XPC chunks are capped at 256 KiB. Runner protocol decoding validates the exact manifest schema and parent-directory relationships. RunnerTests source adds inventory/chunk/digest plus symlink and hardlink regressions.

Not complete: the source has not yet been built or tested on macOS; the signed OfflineRuntimeClient helper and Backend staging adapter do not yet transfer these chunks into Installer-owned staging; no installer integration, publication or Registry mutation is implemented by this slice. workerExecutionEnabled=false, execution_enabled=false; Batch 3 remains PARTIAL/BLOCKED. Next: validate this native slice on the target Mac, then extend the signed helper/Backend adapter with cancellation-aware manifest/chunk streaming and pass the verified output into the existing Installer transaction.



### 2026-12-04 — Runtime output receiver and managed Installer handoff (SOURCE + FOCUSED VALIDATION PASS; END-TO-END PENDING)

The bounded native output manifest/chunk receiver is now implemented through the signed Helper client and Backend staging adapter. The receiver verifies the request/stage/bundle identity, exact manifest schema and inventory, owner marker, file/directory modes, ownership, link counts and SHA-256 digests before exposing a Runtime path in the Team-bound App Group.

The existing `RuntimeManifestV2Installer` now has a managed handoff path that copies the verified Worker Runtime into its existing private staging transaction using descriptor-relative/no-follow traversal, validates source identity and file metadata during copy, and reuses the established publication/Registry transaction rather than introducing a second activation path. Tests cover manifest inventory/mode preservation, unsafe paths and links, partial receiver cleanup, Installer publication guards and rejection of malformed or mismatched Worker output.

Developer-reported validation on 2026-12-04:
- Python compileall succeeded.
- Ruff: all checks passed.
- Focused Backend pytest: 38 passed, 2 non-failing warnings.
- XPC stage adapter unittest: 13 passed.
- Focused output-manifest Runner XCTest: TEST SUCCEEDED.
- Full Runner XCTest: TEST SUCCEEDED; all listed cases passed.

**Still incomplete:** the production orchestration that launches the fixed Worker command, collects output over the live signed XPC connection, passes the result to the Installer and coordinates cancellation/recovery is not yet demonstrated end-to-end. No real offline Diffusers installation or Registry activation test has been completed. Effective OS sandbox/network denial during the package command remains unproven. Keep `workerExecutionEnabled=false` and `execution_enabled=false`; Batch 3 remains PARTIAL/BLOCKED.


### 2026-12-04 — Fixed orchestration source and focused validation update (DEVELOPER-REPORTED PASS; ACCEPTANCE STILL BLOCKED)

The Backend orchestration now validates the verified bundle, transfers only declared wheels, issues the fixed `create_environment → install_wheels → validate_environment` Worker sequence through the signed Helper/XPC client, collects the bounded runtime output, and hands the verified output to the existing managed Installer transaction. Provider wiring and cancellation/cleanup paths are covered by focused tests. No arbitrary executable/command surface is introduced.

Developer-reported validation after the lint correction:
- Ruff: all checks passed.
- Focused Backend pytest: **75 passed, 2 warnings, 4 subtests passed**.
- XPC stage adapter unittest: **14 passed**.
- Full native RunnerTests: **TEST SUCCEEDED**; all listed cases passed.

This closes the focused source, Python regression and native Runner XCTest gates for the current orchestration slice. It does not prove a live signed Worker package run, OS-enforced sandbox/network denial, actual offline Diffusers installation, Runtime transfer through the running XPC service into Installer publication, Registry recovery/activation, or MPS inference. Batch 3 remains PARTIAL/BLOCKED; keep `workerExecutionEnabled=false` and `execution_enabled=false` until those acceptance gates are demonstrated.


### 2026-12-06 — Seatbelt preflight diagnostics and target-host smoke validation

The Seatbelt runner now retains an 8 KiB-bounded stderr excerpt when `sandbox-exec` preflight fails, while preserving the stable failure reason and process/signal metadata. The regression checks both the captured diagnostic and its size bound. Developer-reported Apple Silicon macOS / CPython 3.14 results: `tests/test_diffusers_offline_sandbox.py` **17 passed** (including the host-Python venv bootstrap and staged-Python execution smoke under Seatbelt), and `tests/test_diffusers_offline_runtime_installer.py` **18 passed**. Each run emitted one non-failing AnyIO deprecation warning.

This supersedes the earlier target-host `SIGABRT (-6)` blocker for the narrow Seatbelt runner smoke: the tested host and staging Python commands now execute successfully under the production runner policy. It does NOT prove pip/wheel execution, attempted network denial, Managed CPython 3.14.10 inside the signed XPC Worker, end-to-end Runtime Output handoff, a real Diffusers installation, Registry activation or MPS inference. Installer regression commands use test doubles. Wheel security review and publisher/signature approval remain separate fail-closed gates. Batch 3 remains PARTIAL / NOT ACCEPTED for real installation. See `docs/history/VALIDATION_LOG.md`.

### 2026-12-06 — Backend XPC stage adapter focused unittest PASS (DEVELOPER-REPORTED)

Developer-local Apple Silicon macOS / CPython 3.14 validation from `backend/`: `python -m unittest agent.inference.diffusers_offline_xpc_stage_tests -v` — **21 tests, OK**, 7.594s, no warnings. The selection covers Backend-side wheel streaming and identity checks, fixed create/install/validate sequencing, capability-probe validation, request timeout, cancellation/cleanup, and Runtime Output stream integrity/path rejection.

This closes the focused Backend XPC-stage adapter unittest gate only. It does not prove a live signed Runner→Helper→XPC Service connection, Worker package execution, OS-enforced network denial during pip, a real offline installation, Registry publication/activation or MPS inference. Batch 3 remains PARTIAL / NOT ACCEPTED for real installation; execution and security approval gates remain fail-closed. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-06 — Batch 4 Desktop offline bundle selection source committed (LOCAL VALIDATION PENDING)

Desktop's Diffusers card now routes its primary action to a local ZIP picker instead of the Direct Upstream PyPI acquisition path. It stages a temporary copy for the sandboxed local Backend, computes SHA-256 over those exact bytes, and calls the existing authenticated `diffusers-offline-bundle-review` API. The Desktop client validates the returned offline-bundle identity, archive digest/size, Apple Silicon macOS arm64/Metal target, and fail-closed trust/installability flags. The UI shows the bundle review and explicitly keeps Install disabled while human wheel security review and the macOS deny-network isolation preflight remain outstanding.

Source commit: `3ca8b59cb230687f280453c154ce2c02a0031e2f`.

**Scope:** This implements Desktop file selection and presentation only. It does not approve any wheel, enable package execution, bypass Seatbelt, install packages, publish a Runtime Registry record, activate Diffusers, or prove inference. Local Flutter formatting, focused tests and analyzer validation are pending.

## 2026-12-07 — Direct PyPI install moved from XPC Worker to local Backend (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The primary Diffusers Install route now uses the existing RuntimeManifestV2Installer.install_diffusers_wheelhouse() implementation directly from RuntimeConsentCandidateProvider. It no longer creates an OfflineRuntimeXPCStageClient, probes Worker readiness, transfers wheel files to App Group staging, executes the Worker Create → Install → Validate sequence, collects Worker Runtime Output, or discards an XPC stage.

The installer runs venv and pip with the running Backend's sys.executable, consumes the exact acquired PyPI wheelhouse, verifies every wheel's size/SHA-256, installs with --no-index --no-deps --only-binary=:all:, runs pip check, checks exact distribution versions and performs Diffusers/CogVideoX/MPS import/readiness checks. The existing managed private staging, publication marker, atomic rename and Registry transaction publish the Runtime inactive. One-time consent, candidate re-resolution, download progress, cancellation and update-baseline validation remain.

The consent/API/UI readiness field is now backend_readiness_code; the XPC-specific gate and diagnostic probe were removed from the Direct PyPI path. This intentionally removes the Worker sandbox and network-denial boundary for this route. The offline ZIP-bundle route remains separate.

**Validation NOT RUN here:** Backend focused unittest/pytest, Ruff, compileall, Dart format, focused Flutter tests/analyzer and live macOS Diffusers installation remain pending. No successful installation or MPS inference is claimed.

