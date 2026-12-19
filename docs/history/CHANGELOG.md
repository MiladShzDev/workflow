## 2026-12-19 — Execution Engine context/action contract regression (FOCUSED LOCAL PASS)

- Completed the test-double contract fixes for Execution Engine request identity, action results, partial execution, provider integration and single-provider action execution.
- Developer-reported focused pytest result: **30 passed**, one existing AnyIO `PytestRemovedIn10Warning`.
- The local output did not include the exact Git HEAD; this is a focused regression PASS only, not a full Backend suite PASS. Earlier unrelated Backend failures remain to be triaged.

## 2026-12-19 — Desktop native inference source recovery (VALIDATION PENDING)

- Latest developer output showed parser failures beginning at line 5957 and cascading `static`/identifier errors across `native_inference_service.dart`. The main-branch file had expanded to 17,079 lines and contained duplicated/orphaned source after the class terminator.
- Restored the complete file from known revision `5e02c37c42bb490c97ae14d4d8bacaccd0c20780` (5,956 lines), then added the missing shared 64-character SHA-256 RegExp declaration. The resulting main-branch file is 5,957 lines, ends with the class terminator, and contains the declaration.
- This is source inspection only, not Dart compilation evidence. Developer-local `flutter analyze`, `flutter test`, and `flutter build macos` remain pending; no validation PASS is claimed.

## 2026-12-19 — ComfyUI installed entrypoint integration (VALIDATION PENDING)

- The offline installer now publishes a fixed `main.py` shim at the managed Runtime root, delegating to the bundled `ComfyUI/main.py`. This matches the existing ComfyUI process launch plan, which runs the root `main.py` with the registered `venv/bin/python` executable.
- Added an installer regression that builds a small digest-valid offline bundle, stubs only venv/pip process creation, checks the published layout and compiles the generated launcher source. The test has been committed but not executed in this environment.
- This connects the installed filesystem layout to the existing Trusted Local process-host contract; it does not itself compose the Runtime into the product Driver or establish sandboxing. Full test/static/macOS validation remains pending.

## 2026-12-19 — ComfyUI offline installer integrity binding (VALIDATION PENDING)

- Bound the Desktop install request to the exact SHA-256 returned by acquisition; Backend validates the digest before installation and re-hashes the bundle before publishing the runtime directory.
- Hardened the outer ZIP inventory: rejects duplicate/unsafe/encrypted/symlink members, unlisted files, oversized expansion and invalid wheel inventory; wheel and source payloads are copied in bounded chunks and checked against the manifest.
- Ensured the managed runtime parent exists before staging, and added regression coverage for digest mismatch rejection plus API route/payload checks.
- No local tests, Ruff, compileall or end-to-end macOS install were executed in this environment. This is implementation progress only; dependency closure, license/SBOM and runtime qualification remain unverified and CUI-104 remains BLOCKED.


## 2026-12-18 — CUI-1 packaged trust/replay bootstrap audit

- Confirmed the macOS app-bundled runtime acquisition resource is intentionally `{}` and rejected by the launcher, so packaged signed-catalog candidate review is unavailable.
- Confirmed the consent provider opens only an existing replay checkpoint; no packaged-app first-run provisioning path was found.
- No trust material, endpoint, replay state or network operation was created; CUI-104 remains BLOCKED.

## 2026-12-18 — CUI-1 ComfyUI ABI and inference-target audit finding

- Recorded that the current signed Runtime provider requires a candidate Python minor to match the running Backend (locally CPython 3.14.6), while the ComfyUI target matrix considers 3.13/3.12.
- Recorded that the existing managed ComfyUI adapter is Linux x86_64/CUDA text-to-image only, not the approved macOS ARM64/Metal image/video target.
- No artifact download or runtime validation was performed; CUI-104 remains BLOCKED.

## 2026-12-18 — ComfyUI signed-candidate review wiring on Local AI Setup

- Wired the ComfyUI card on macOS arm64 to the existing signed Manifest v2 review and consent/install operation flow; Backend review avoids unrelated upstream resolvers and no unsigned or direct-PyPI fallback is used.
- UI accepts only one installable candidate for the exact Apple Silicon Metal target. Approval still refetches the manifest and downloads artifacts; it is not a portable offline bundle/import flow.
- Focused widget suite: **25 passed**; isolated Backend provider regression: **1 passed**. No ComfyUI candidate/bundle is configured; CUI-104 dependency closure/trust/ABI gates remain blocked.

## 2026-12-18 — ComfyUI offline wheelhouse license/SBOM audit tool

- Added a bounded, offline wheelhouse auditor that verifies lock/evidence/audit/manifest bindings and re-hashes exact wheel bytes before reading package metadata.
- Emits an SPDX 2.3 package inventory plus raw license metadata and hashes of declared license files. License conclusions remain `NOASSERTION`; legal review, full SBOM status, native binary review, publisher authentication and runtime installability remain false.
- Focused CUI-104 suite: **44 passed, 5 subtests passed**; Ruff, formatting and compileall passed. No real wheelhouse was acquired or audited; CUI-104 remains BLOCKED.

## 2026-12-18 — ComfyUI CUI-104 canonical lock validation

- Ran the focused canonical-lock, wheelhouse-acquisition, resolver and auditor suite on `main`: **35 passed, 5 subtests passed**.
- Ruff check, Ruff format check and targeted compileall passed for the eight related implementation/script/test files.
- This is code/test validation only; real wheel acquisition, artifact-derived lock, SBOM/license, publisher trust, offline installation, startup/API and MPS qualification remain outstanding. CUI-104 remains BLOCKED and CUI-1 PARTIAL.

## 2026-12-18 — ComfyUI CUI-104 canonical lock builder

- Added an offline canonical-lock builder that binds resolver evidence, closure audit and the acquired wheelhouse manifest, then re-hashes every on-disk wheel before producing a deterministic lock.
- Added regression coverage for successful lock generation, modified wheel bytes, unexpected wheel inventory and audit/manifest substitution.
- The lock explicitly preserves non-claims for publisher authentication, license approval, SBOM, offline installation and runtime installability. Local validation is pending; CUI-104 remains BLOCKED.

---


## 2026-12-18 — ComfyUI CUI-104 resumable acquisition validation

- Developer-local validation passed at exact HEAD `be10118b90a47bb416a6d8d5532fc96e6c8e51a4`: Ruff check/format, targeted compileall and repository diff-check all exited 0.
- Focused pytest passed: **31 tests and 5 subtests**, with one existing AnyIO deprecation warning.
- The resumable checkpoint implementation is validated at the focused code/test level. Real full wheel acquisition, offline installation, runtime/MPS qualification and production publisher trust remain open; CUI-104 stays BLOCKED.

---


## 2026-12-18 — ComfyUI dual-ABI metadata closure checkpoint

- Developer validated Ruff check/format and 24 focused tests (one AnyIO deprecation warning).
- Fresh CPython 3.12.16 and 3.13.18 resolver evidence each contain 80 packages; independent metadata graph audit reports complete closure with 94 and 91 edges respectively.
- Three graph edges occur only in CPython 3.12 and await marker-level explanation. This does not complete CUI-104; wheel verification, lock/wheelhouse, offline install, runtime/MPS and trust gates remain blocked.

---

## 2026-12-18 — ComfyUI Core Runtime dependency scope correction

- Fixed resolver scope: pip now receives only the 28 pinned Core Runtime requirements, excluding six upstream non-essential requirements from the Base Runtime profile.
- Added regression assertions for the six excluded optional requirements and corrected auditor formatting.
- Local validation and fresh dual-ABI resolution/audit are pending; CUI-104 remains BLOCKED.

---

## 2026-12-18 — ComfyUI CUI-104 pip report root classification correction

- Corrected the distinction between pip report `requested` (explicit requirement root) and `is_direct` (Direct URL origin).
- Resolver now carries `requested` into target evidence and rejects Direct URL requirements; Auditor uses `requested` for the pinned 28-root equality check and rejects Direct URL artifacts.
- Added resolver/auditor regression coverage. Local validation and fresh dual-ABI evidence regeneration are pending; CUI-104 remains BLOCKED.

---
## 2026-12-18 — ComfyUI CUI-104 resolver input audit

- Established pinned `requirements.txt` as the operational direct-root source because the pinned `pyproject.toml` has no project dependency declarations.
- Distinguished broad `requires-python >=3.10` and Pylint's 3.12 setting from actual Runtime ABI qualification.
- Added explicit resolver environment, pip version, root-file digest and index allowlist requirements; stable/nightly profiles must remain independent.
- No target-host resolution or installation evidence was generated. CUI-104 remains BLOCKED.

---
## 2026-12-18 — ComfyUI CUI-104 target resolver contract audit

- Defined target-host binary-only resolution evidence and separated pip's installation report from the canonical lockfile and offline acquisition phases.
- Distinguished pinned ComfyUI's Apple Silicon nightly recommendation from current Apple stable installation guidance; CUDA/ROCm nightly URLs are explicitly not macOS candidates.
- Kept stable/nightly, CPython 3.13/3.12, exact wheel closure, and physical MPS qualification unresolved.
- No resolver, wheelhouse, lock, SBOM, offline install or MPS test was run. CUI-104 remains BLOCKED.

---
## 2026-12-18 — ComfyUI CUI-104 direct dependency scope audit

- Recorded the 28 pinned-source direct Core Runtime requirements and separated the six upstream non-essential requirements from the default bundle.
- Kept Manager, user models/workflows/Custom Nodes and their dependencies outside the Base Runtime.
- Reaffirmed that unpinned Torch/TorchVision and the pinned Apple Silicon nightly guidance leave stable/nightly build selection open.
- No dependency closure, lock, wheelhouse, SBOM, offline installation or MPS qualification was produced. CUI-104 remains BLOCKED.

---
## 2026-12-18 — ComfyUI CUI-104 pinned-source PyTorch/MPS audit

- Confirmed the pinned ComfyUI 0.46.4 README's Apple Silicon instructions recommend PyTorch nightly; stable `torch==2.15.0` wheel availability is not proof of ComfyUI qualification.
- Preserved CPython 3.13 as first ABI candidate and 3.12 as comparison/fallback based on the pinned README, while recording conflicting current System Requirements guidance and keeping user-owned Custom Node compatibility separate.
- Added a physical Apple Silicon requirement for MPS qualification; virtualized macOS runners are not sufficient evidence.
- CUI-104 remains BLOCKED. No ComfyUI resolver, wheelhouse, lockfile, SBOM, offline install or MPS test was produced. See audit report section 13 and Validation Log.

---
## 2026-12-18 — ComfyUI CUI-104 Diffusers reuse boundary and context synchronization

- Confirmed that the Diffusers wheelhouse builder, contract and supply-chain audit tool are not directly reusable for ComfyUI because they encode Diffusers root dependencies and CPython 3.14.6+/cp314 assumptions.
- Confirmed the Runtime Manifest v2 dependency-closure helper is a trusted-manifest planner, not a package-index resolver or wheelhouse builder.
- Synchronized the project context index and high-level project context: ComfyUI target remains macOS 15+ / Apple Silicon; CPython 3.13 is the first ABI candidate and 3.12 the comparison/fallback candidate.
- CUI-104 remains BLOCKED. No ComfyUI resolver, wheelhouse, lockfile, SBOM, offline install or local validation was performed. See the CUI-104 audit report and Validation Log.

---

## 2026-12-18 — ComfyUI CUI-104 dependency audit refinement (still BLOCKED)

- Corrected Python guidance: current ComfyUI docs describe CPython 3.13 as very well supported and 3.12 as fallback. CPython 3.13 is now the first ABI candidate; 3.12 remains comparison/fallback only.
- Recorded preliminary macOS ARM64 wheel evidence for selected key dependencies (PyTorch, TorchVision, PyAV, tokenizers, NumPy, comfy-kitchen and comfy-aimdo) and provenance gaps.
- These public metadata checks do not prove full dependency closure, exact runtime compatibility, MPS operator behavior, offline installability, publisher trust or license approval.
- CUI-104 remains BLOCKED pending target-host resolver/build, complete hashed lock/wheelhouse, SBOM/license review, network-disabled installation and bounded MPS/runtime probes.
- Documentation-only. No runtime source/tests, wheelhouse, lockfile or SBOM created; no local validation PASS claimed. Details: `docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md` section 11.

---

## 2026-12-18 — ComfyUI initial bundled-runtime target selected (CUI-104 remains BLOCKED)

- Product decision fixed the first Managed Bundled ComfyUI Runtime target to macOS 15+ on Apple Silicon (ARM64).
- CPython 3.12 is the first ABI candidate based on current ComfyUI guidance and published PyTorch 2.16.0 / TorchVision 0.29.2 macOS ARM64 wheel metadata; it is not a final lock and still requires complete dependency-closure validation.
- Target selection does not establish upstream support, minimum Apple Silicon hardware, MPS qualification for the final pinned stack, or offline installability.
- CUI-104 remains BLOCKED pending a reproducible macOS build, complete transitive wheelhouse and hashes, MPS probe, SBOM/license review, and network-disabled install/probe.
- Documentation-only decision record. No wheelhouse, lockfile, SBOM or runtime code/tests were created or validated. No local PASS is claimed. Details: docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md section 10.

---

## 2026-12-18 — ComfyUI Bundled Runtime CUI-1 audit (PARTIAL; CUI-104 BLOCKED)

- Added docs/roadmap/COMFYUI_BUNDLED_RUNTIME_AUDIT.md with repository evidence for the pinned ComfyUI source, upstream Python requirements/license, existing ComfyUI API and Custom Node boundaries, Managed Runtime installer/Registry/Consent/operation lifecycle, Desktop catalogs, and comparison with Diffusers and stable-diffusion.cpp.
- Confirmed no ComfyUI base Runtime installer or installable Desktop candidate exists. The ComfyUI catalog entry remains install_supported=false; the native bundled-engine manifest targets macOS arm64/macOS 15 but does not include ComfyUI.
- No ComfyUI target or CPython ABI is established. Upstream requirements are not a complete pinned wheel closure; CUI-104 remains BLOCKED pending target selection and reproducible target-specific dependency audit.
- Reuse Runtime Manifest v2 / Ed25519 trust architecture, but production signing material, public trust configuration and approved artifact endpoint are absent. No installable candidate is enabled.
- CUI-101, CUI-102, CUI-103 and CUI-105 audit outcomes are recorded in the contract; CUI-104 remains open. Documentation-only batch; no code or tests changed and no new local PASS is claimed.
- Audit report commit: 0dfcf7b946f9b155d51af37700ee042275f4a182; contract status commit: 60b8038c8925f06bf0013aa134a862a5501678b3.

---

## 2026-12-18 — Register ComfyUI Bundled Offline Runtime implementation contract

- Added `docs/protocols/COMFYUI_BUNDLED_RUNTIME_INSTALLATION_CONTRACT.md` with the offline bundle, security, Managed Runtime, Backend/Desktop integration and acceptance requirements.
- Registered implementation tasks CUI-1 through CUI-5 and the explicit collaboration rule: assistant implements and commits directly on `main`; developer performs local validation and returns exact evidence.
- Documentation-only registration. ComfyUI installation code has not been implemented; no tests or local validation are claimed.

---

## 2026-12-18 — ComfyUI managed install: pinned source inventory and verified acquisition (SOURCE COMMITTED; LOCAL VALIDATION PARTIAL)

First layer of in-app ComfyUI installation (Direct Upstream + offline install, macOS arm64/Metal). ComfyUI is not a PyPI wheel, so the application now pins ComfyUI `0.46.4` at commit `4fcb66254e833ef1f22a81f8bcdd033b57579618` with an application-owned per-file inventory (`backend/agent/inference/comfyui_source_inventory.json`: 1032 files, path/size/SHA-256, `.github/`, `tests/` and `tests-unit/` excluded). `comfyui_runtime_source.py` validates the inventory (fixed schema/commit, unique ordered safe paths, bounded counts/sizes, recomputed fingerprint) and downloads each file from the immutable commit URL with no redirects, size/SHA-256 verification, no-follow private writes, cancellation and progress; `verify_comfyui_source_tree` re-verifies an installed tree byte for byte. Regenerate the inventory with `backend/scripts/generate_comfyui_source_inventory.py`.

Focused tests (`tests/test_comfyui_runtime_source.py`): 11 passed on Linux. This layer is inert: it installs nothing, registers no Runtime and adds no UI. Remaining for the feature: PyPI wheelhouse roots for ComfyUI requirements, candidate/consent identity, Registry `source_kind`, installer, API/Provider wiring and the Desktop card. ComfyUI therefore remains **not installable** in the application.


## 2026-12-18 — Batch H Wan terminal-state correction validated locally

Developer-local macOS validation at `e0eee20fe7c1fff629544ce1333173a366ca364a`: 625 passed, 259 subtests; scoped Ruff, compileall and diff-check clean. Real-model cancellation evidence is still outstanding; Batch H remains PARTIAL.


## 2026-12-18 — Batch H Wan Product lifecycle terminal progress state

Unexpected asset-publication failures and non-499/499 Product errors now move the Wan progress record to a terminal state (`failed/internal_error`, `failed/request_rejected` or `cancelled`), consistent with CogVideoX and ComfyUI, so bounded progress capacity and the Request ID are released. Commit `5b2ae1f47267534e6a5f14064cb29a040d62b0e6`. Batch H remains PARTIAL.


## 2026-12-17 — Batch H strict Driver progress telemetry schema validated

- Tightened `driver_progress` admission to require the exact registered Driver identity, Driver component, progress outcome, no reason code/duration and exactly the bounded percentage/stage attributes.
- Percentages must be exact integers in the inclusive 0–100 range; stage values must use the normalized allowlist. The original Driver callback remains unchanged.
- Added accepted/rejected regression coverage for missing identity, extra/missing fields, contradictory fields and invalid percentage values.
- Source/test commits: `134c17c0e5d363fa266b9dcdb5f62eede67d3bc6`, `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`.
- Developer-local validation at exact HEAD `a99f0b6d6ef4a25dd55c821416df1b36e143ab7f`: **65 passed, 23 subtests passed**; Ruff lint/format, targeted compileall and repository-root diff-check passed. One non-failing AnyIO `CallSpec2` deprecation warning remains.
- Focused telemetry-schema validation only; Batch H / ADR-144 remains PARTIAL.

---

## 2026-12-17 — Batch H Driver readiness event contract alignment

Synchronized `VIDEO_RUNTIME_OBSERVABILITY_CONTRACT.md` and ADR-144 with the existing strict `driver_readiness_resolved` event. Documented the exact Driver/model/Runtime correlation, synthetic model-scoped request key, measured duration, ready/blocked semantics, stable reason requirements and privacy boundary. Documentation-only; no production code changed. The underlying implementation/regressions were locally validated at `de140cc` (65 passed, 17 subtests; Ruff, format, targeted compileall and diff-check passed). The formatter-only commit `dd6d418` was subsequently pushed and was not fully rerun at that exact SHA. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Driver readiness telemetry

Added strict `driver_readiness_resolved` telemetry to the registered Driver readiness boundary. Events carry Driver/model/runtime correlation, measured duration and a bounded ready/blocked projection with stable reason classification; readiness inspection does not dispatch inference and does not expose private exception details. Regression coverage includes ready, blocked/no-hook and resolver-failure paths. Developer-local focused validation after formatting: **65 passed, 17 subtests passed**; Ruff format/lint, targeted compileall and `git diff --check HEAD~2..HEAD` passed. The validation run was at `de140cc4f13f634d80a4bc1e73b58e453e0facd1`; formatting-only commit `dd6d418370be25771295bab8ed0f6d6418259cd4` was subsequently pushed without a full rerun at that SHA. One non-failing AnyIO deprecation warning remains. Batch H / ADR-144 remains PARTIAL; no real inference, external process/accelerator termination or universal model-family qualification is claimed.

---

## 2026-12-17 — Batch H Observer failure isolation

Added integration regressions proving telemetry Observer exceptions cannot change successful Driver execution or mask the Driver's typed execution failure. Developer-local validation: 62 passed, 17 subtests; scoped Ruff and format checks passed; targeted compileall and repository-root diff-check clean. Exact local HEAD: `3ec3fe4d54a19e69bdd026b6bee946ef8e983a5d`. A non-failing AnyIO pytest deprecation warning remains. Synchronous Observer blocking/latency is not addressed; Batch H / ADR-144 remains PARTIAL.
## 2026-12-17 — Batch H cancellation/timeout terminal telemetry regression validation PASS

The execution-contract regressions now assert that timeout emits exactly the dispatch/failure terminal sequence with `DEADLINE_EXCEEDED`, and external task cancellation emits exactly dispatch/cancelled with the registered Driver ID, cancelled outcome and no retry. Developer-local macOS validation: **60 passed, 17 subtests passed**; scoped Ruff lint passed; both target files were already formatted; targeted compileall completed without diagnostics. One non-failing AnyIO `CallSpec2` deprecation warning remains. The supplied terminal output did not include `git rev-parse HEAD` or repository-root `git diff --check`, so neither is claimed. Source/test commit: `fa3fc7db0f6e7fabfd4e3c3fbaf8c7c8be1c504d`. This validates Python task terminal classification and telemetry only, not remote Runtime/process/accelerator termination or universal model-family support. Batch H / ADR-144 remains PARTIAL.

---

## 2026-12-17 — Batch H Driver output-inspection identity propagation validation PASS

The registry now relies on the Driver identity already present in the request-correlated event context when emitting driver_output_inspected; a redundant explicit keyword that caused a duplicate-argument TypeError was removed. The integration regression verifies that the event retains engine-a-driver.

Source correction commit: 27f2a02cc1882602041da5be186e7404919537ee. Developer-local macOS validation after fast-forward: focused pytest **59 passed, 17 subtests passed**; scoped Ruff passed; both files were already formatted; targeted compileall and repository-root git diff --check completed without diagnostics. One non-failing AnyIO CallSpec2 deprecation warning remains. The terminal output omitted git rev-parse HEAD, so no exact local checkout SHA is asserted.

This validates telemetry identity propagation only; it does not prove perceptual quality, MP4 pixel decoding, real model inference or universal family qualification. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Driver output-inspection identity propagation (LOCALLY VALIDATED PASS)

The execution registry now supplies the exact registered `descriptor.driver_id` when emitting `driver_output_inspected`. The previous call omitted this mandatory field, causing the strict event schema to reject and silently drop inspection telemetry. The Product-generation integration regression now asserts that the recorded inspection event retains `engine-a-driver`.

Source/test commit: `00afcd050107b0522fcd20d5e5ad61064f443093`; duplicate-keyword correction: `27f2a02cc1882602041da5be186e7404919537ee`. The corrected increment passed developer-local focused validation: 59 passed, 17 subtests passed; scoped Ruff passed; two files already formatted; targeted compileall and repository-root `git diff --check` completed without diagnostics. One non-failing AnyIO deprecation warning remains. Exact local checkout SHA was not printed. This repairs event identity propagation only; it does not prove perceptual quality, MP4 frame decoding, real model inference or universal family qualification. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H strict Driver model/Runtime resolution event schema (LOCALLY VALIDATED PASS)

- [x] Require the Driver identity field supplied by the exact registered Driver boundary and measured finite resolver duration.
- [x] Require exactly the bounded `resolution_status` attribute.
- [x] Enforce ready/no-reason and blocked/stable-reason consistency for both model and Runtime resolution events.
- [x] Add accepted and rejected regression cases for both resolution event types.
- [x] Developer-local focused pytest: **23 passed, 17 subtests passed**; one non-failing AnyIO `CallSpec2` deprecation warning.
- [x] Scoped Ruff check and two-file Ruff format check passed.
- [x] Targeted compileall and repository-root `git diff --check` completed without diagnostics.
- [x] Formatter correction was applied to the test file in style-only commit `4594c7a0fb4e93000844cfaf6aa9baa8756c8d84`; the complete validation sequence was rerun.

The exact local checkout SHA was not included in the supplied terminal output and is therefore not asserted. Source/test commit: `1fdef0b8daa325d99b068b458a8a778b5f77ac0e`. This validates only strict telemetry projection admission; it does not prove Runtime readiness, model inference, external process cancellation or universal family compatibility. Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H Product request-task repeated-cancellation cleanup validation

- Developer-local checkout: `d321d2baa6826b3e55715684a52a5bdce22bc824`.
- Focused suite `python -m pytest -q tests/test_video_generation_product_service.py`: **32 passed, 19 subtests passed**, one non-failing AnyIO `PytestRemovedIn10Warning` concerning the `CallSpec2` alias.
- Scoped `ruff check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **All checks passed**.
- Scoped `ruff format --check agent/inference/video_generation_product_service.py tests/test_video_generation_product_service.py`: **2 files already formatted**.
- `python -m compileall -q agent/inference/video_generation_product_service.py`: completed without diagnostics.
- Repository-root `git diff --check`: completed without diagnostics.
- The shell was already in `backend/`; the attempted nested `cd backend` therefore returned “No such file or directory”. The pytest and scoped Python/Ruff commands nevertheless ran from the correct `backend/` directory, and the final `cd ..` returned to repository root for `git diff --check`.
- Acceptance: request-task cleanup regression, including repeated cancellation of the waiter while the child task is handling cancellation, is **locally validated PASS**. Cancellation still only guarantees cancellation/reaping of the awaited Python task; it does not prove remote Runtime, external process, or accelerator-kernel termination. Batch H / ADR-144 remains **PARTIAL**.


## 2026-12-17 — Batch H strict output-inspection schema validation

- Local checkout fast-forwarded to `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **All checks passed** at `2d7072317f66eef95cf1eb7fe3941dd8a158192c`.
- `ruff format --check agent/inference/video_runtime_observability.py tests/test_video_runtime_observability.py`: **2 files already formatted** at the same HEAD.
- Focused pytest was run immediately before the formatter-only test-layout commits: **23 passed, 5 subtests passed**, with one non-failing AnyIO deprecation warning, at parent `a81edc7400598f62196bfd537455aec2642f9f60`. The subsequent commits `891adb1da83dd385b980d343d8c271a2cfba61c8` and `2d7072317f66eef95cf1eb7fe3941dd8a158192c` only adjusted test formatting; pytest was not rerun at the final HEAD.
- Earlier at `a81edc7400598f62196bfd537455aec2642f9f60`, targeted compileall and repository-root `git diff --check` completed without diagnostics; the later commits only changed test formatting.
- Acceptance: strict `driver_output_inspected` projection and its focused regression tests are accepted for this validation slice. Batch H / ADR-144 remains **PARTIAL**; this does not establish real model inference, output quality, or universal model-family qualification.


## 2026-12-17 — Batch H strict Driver output-inspection event projection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The driver_output_inspected event now fails closed unless it carries the exact Driver identity, driver component, succeeded outcome, no reason code and no unmeasured duration. Decoded-frame inspection requires exactly inspection_level, frame_decode_status and a positive exact-integer decoded_frame_count; metadata-only inspection requires exactly the first two fields and explicitly reports unavailable_no_approved_video_decoder. Extra attributes, boolean frame counts, missing Driver identity, contradictory reason/duration fields and decoded-frame claims in metadata-only events are rejected. Event delivery remains best-effort.

Implementation commit: 2efb12b9d3c68d53b0d74aa19b23d28578850fce; regression correction commit: d5d78c50cc4611f0d03512b643f00b29e11eb321. Developer-local focused pytest, Ruff, Ruff format check, targeted compileall and repository-root git diff --check are pending. This accepts neither perceptual quality nor MP4 pixel decoding; Batch H remains PARTIAL.

---

## 2026-12-17 — Batch H ComfyUI process-host formatting correction (DEVELOPER-LOCAL STATIC CHECK PASS)

- Added the missing module-docstring separator line in `comfyui_local_process_host.py` (format-only commit `8c2fab762bee915285440b2d993acdfc709783eb`).
- Developer-local scoped validation: Ruff format reports both process-host files already formatted; scoped Ruff reports all checks passed; `git diff --check` is clean.
- This is not a pytest or compileall result and does not close Batch H.

## 2026-12-17 — Batch H execution lifecycle event-schema reliability (LOCALLY VALIDATED)

Hardened the four execution-registry lifecycle event projections for dispatch, completion, failure and cancellation, including exact attributes, event-specific outcomes/reasons, Driver identity constraints and bounded typed values. Added accepted/rejected regression coverage. Developer-local validation at `a76fb457b6cbd56be0b463468c7bd14c95a91363`: 105 focused tests and 19 subtests passed; one non-failing AnyIO deprecation warning; scoped Ruff, two-file format check, targeted compileall and diff-check passed. Batch H remains PARTIAL.

## 2026-12-17 — Batch H strict asset lifecycle event-schema reliability (LOCALLY VALIDATED)

Hardened all three transient asset lifecycle event projections: asset-manager component, mandatory Driver identity, exactly one bounded output-bytes attribute, and event-specific outcome/reason-code invariants. Added valid/invalid lifecycle regressions and preserved the dedicated publication-failure schema error classification. Developer-local validation at `0c33502a6cfd78642b5f4f932f02fcd6cba2efa8`: 101 focused tests and 19 subtests passed; scoped Ruff, two-file format check, targeted compileall and diff-check passed. One non-failing AnyIO deprecation warning remains. Batch H remains PARTIAL.

## 2026-12-17 — Batch H strict Runtime observability event contracts

Hardened event admission for Driver Product finalization and failed transient asset publication. Successful finalization events require complete bounded output metadata; failed finalization events require a stable reason code and no attributes. Failed asset publication requires stable failure classification and output size. Added valid/invalid schema regressions. Developer-local focused validation: 100 passed, 19 subtests; Ruff, compileall and final formatting checks passed. This is a focused increment; Batch H remains PARTIAL.

## 2026-12-17 — Batch H output inspection and transient asset lifecycle observability

Added bounded Driver output-inspection events that preserve decoded AVI/MJPEG versus metadata-only MP4 semantics. Added Product transient asset publication, rollback and failure events with measured duration, bounded output byte count and exact Request/Runtime/model/Driver correlation. Registration and rollback failures use stable reason codes; no asset IDs, conversation IDs, paths or media bytes are retained. Local validation is pending.

## 2026-12-17 — Batch H Driver model and Runtime resolution observability

Added best-effort `driver_model_resolved` and `driver_runtime_resolved` events after the registered Driver resolution hooks return valid projections. Events capture measured resolver duration, exact Driver/model/Runtime correlation and bounded ready/blocked status. Added event-contract and registry success-path regressions. Local validation is pending; blocked resolution is not reported as readiness success.

## 2026-12-17 — Batch H Driver Product-finalization observability

Added best-effort `driver_output_finalized` telemetry around the registered Driver's Product finalizer. Events correlate validated request/Runtime/model/Driver identities, record measured duration and bounded output metadata on success, and stable failure categories on failure. Added success and fail-closed regressions. Local validation is pending; this does not replace decoded-frame quality inspection.

## 2026-12-17 — Batch H measured Driver progress observability

The execution registry now records bounded progress events from the exact registered Driver callback while preserving the original callback invocation and values. Only Driver-supplied integer percentages from 0 through 100 are recorded; stage labels are allowlisted and unknown labels are reduced to `other`. Regression coverage is committed; developer-local validation remains pending. Resolve/readiness, output-inspection and transient-asset event coverage are not included.

## 2026-12-17 — Batch H focused local validation checkpoint

Developer-reported macOS focused pytest: **59 passed**; scoped Ruff lint: **All checks passed!** One non-failing AnyIO `CallSpec2` deprecation warning was emitted. Earlier supplied targeted compileall and repository-root diff-check completed without diagnostics. The previous `ruff format --check` reported six files requiring formatting and has not yet been shown passing. Exact local HEAD was not supplied. Batch H remains PARTIAL; this checkpoint does not claim full ADR-144 acceptance.

## 2026-12-17 — Batch H ComfyUI Product binding test isolation

- Aligned the composition test with its mocked registry-registration boundary: callbacks are bound to the fixture Driver and registry membership/executor registration are isolated explicitly. Production validation behavior is unchanged; local rerun pending.

## 2026-12-17 — Batch H ComfyUI composition regression fixture alignment

- Updated the ComfyUI composition test double to satisfy the current Product Driver interface, including payload construction and Product execution callbacks. No production behavior was changed.
- Developer-local rerun is pending; Batch H remains PARTIAL.

## 2026-12-17 — Batch H Reliability: wire bounded Runtime event recorder into app composition

The FastAPI application now creates one BoundedVideoRuntimeEventRecorder and injects that exact instance into the sole Video Driver execution composition. The recorder is available through trusted app.state.video_runtime_event_recorder; no public telemetry endpoint or persistence was added. Added composition-root, registry-wiring and invalid-event-payload regressions. Invalid telemetry payloads are dropped before they can affect generation. Local pytest, Ruff, compileall and repository-root diff-check are pending; no validation PASS is claimed.
## 2026-12-17 — Batch G coding closure: macOS Desktop validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `69cf3cf`: `flutter analyze` reported no errors (179 issues in total, the same count as before, including one `unused_local_variable` warning); the full `flutter test` run passed (**942 tests, All tests passed**). This supersedes the earlier "Desktop validation pending" status. Batch G source work is complete and its automated validation passed. Desktop Chat acceptance, real Runtime/accelerator cancellation and model-backed qualification remain open, so Batch G acceptance stays **PARTIAL**.

---

## 2026-12-17 — Batch G coding closure: Provider verification binding and Driver-owned rules (BACKEND VALIDATED; DESKTOP VALIDATION PENDING)

Provider records now bind the exact model and Runtime fingerprints of a completed generation (registry schema v3, written only once a record has them; v1/v2 records still load). Provider listing and readiness expose `generation_verified`. The CogVideoX frame rule is owned by its request model, ComfyUI readiness validation moved out of the common API, Driver candidacy no longer lists families, preflight descriptors declare output formats, and Desktop restores the video Provider per conversation (in memory only).

Retained by design: the Wan preflight panel is selected by its `profile_schema` value, not by family name; the legacy family endpoints remain for compatibility.

Claude ran the video/ComfyUI Backend slice on Linux (Python 3.13): **593 passed, 1 skipped, 233 subtests passed**; scoped Ruff, compileall and `git diff --check` passed. No Dart toolchain was available, so `flutter analyze` and `flutter test` are pending. Batch G source work is complete; Batch G acceptance stays **PARTIAL** until Desktop validation, Desktop Chat acceptance, real Runtime cancellation and model-backed qualification are evidenced.

---

## 2026-12-17 — Batch G Provider registration: macOS Desktop validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `301102c`: `flutter analyze` reported no errors, with the same total of 179 issues as the previous run (including the `unused_local_variable` warning in `lib/screens/native_inference_screen.dart:5211`); the Provider panel, Chat model router, native inference service, Driver policy and preflight dialog test files passed (**184 tests, All tests passed**). This supersedes the earlier "Desktop validation pending" status. It is not an end-to-end Chat generation run. Desktop Chat acceptance, cancellation in the real Runtime/accelerator and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Provider registration follows Backend Driver selection (BACKEND VALIDATED; DESKTOP VALIDATION PENDING)

Desktop Provider registration no longer treats GGUF video as Wan-only: every downloaded video model can be registered and the Backend selects the Driver or records a blocked Provider. Registration no longer requires a component download first; the Backend returns `setup_action: "video_components"` and Desktop then offers the download. A model that ComfyUI does not admit falls back to generic registration. Stale Wan-only Chat and Provider texts were removed.

Claude ran the video/ComfyUI Backend slice on Linux (Python 3.13): **592 passed, 1 skipped, 233 subtests passed**; scoped Ruff, targeted compileall and `git diff --check` passed. No Dart toolchain was available, so `flutter analyze` and `flutter test` are pending. Desktop Chat acceptance, cancellation in the real Runtime/accelerator and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Desktop Provider panel source repair: macOS validation PASS

Developer-reported macOS validation after fast-forwarding `main` to `b453740` (source repair `cbbacf7`): `flutter analyze` reported **no errors**, 179 issues in total including one `unused_local_variable` warning (`lib/screens/native_inference_screen.dart:5211`), so the analyzer is not clean. The Provider panel, Driver policy, native inference service, preflight dialog and Conversation Timeline test files passed (**211 tests, All tests passed**). This supersedes the earlier "local validation pending" status. It is not an end-to-end Chat generation run; Desktop Chat acceptance and real model-backed qualification remain open. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G Desktop Provider panel source repair (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`desktop/lib/screens/provider_panel.dart` had not parsed since `a8271d0e0` (2026-12-13): a patch step expanded `$'` inside a regular expression and pasted a second copy of the file tail there. Developer-reported `flutter analyze` showed the resulting errors. Commit `cbbacf736783a620c6d22c79a37268afdfef129c` removes the duplicate and restores the two hunks (ComfyUI video Provider registration, Active Provider `driver_id`) that had landed only inside it. No Dart toolchain was available to Claude, so `flutter analyze` and `flutter test` are pending. Earlier Desktop PASS entries covered other files and did not show that the application compiled. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G process-group termination: macOS focused validation PASS

Developer-reported macOS validation (Python 3.14.6, pytest 9.2.0) after fast-forwarding `main` to `f17bd63`: the process-group, Diffusers adapter, stable-diffusion.cpp adapter and transcoder test modules passed **29/29**, with one non-failing AnyIO `CallSpec2` deprecation warning. Source commit `fb9dfb7`. This supersedes the earlier "macOS pending" status. Accelerator-kernel release, descendants that create their own session, Desktop Chat acceptance and real model-backed qualification remain unproven. Batch G remains **PARTIAL**.

---

## 2026-12-17 — Batch G managed Wan/CogVideoX process-group termination

- Cancellation or timeout of Wan (stable-diffusion.cpp), CogVideoX (Diffusers) and output transcoding now terminates the whole request-owned POSIX process group through `agent/inference/video_process_group.py`: SIGTERM, a bounded wait for every member (not only the leader), SIGKILL escalation, and leader reaping that a repeated cancellation cannot interrupt.
- Added regressions for a SIGTERM-ignoring child, repeated cancellation and CogVideoX cancellation.
- Source commit `fb9dfb7a0ccdfa3b8d8629857db9cc7772560932`. Focused tests passed on Linux; macOS validation is pending. A descendant that creates its own session escapes the group. Release of accelerator kernels, ComfyUI-side execution, Desktop Chat acceptance and real model-backed qualification are not established. Batch G remains **PARTIAL**.

---

## 2026-12-16 — Batch G ComfyUI request-scoped cancellation and quarantine locally validated

- Developer-reported macOS validation at source HEAD `6855299c65b84750eea1266edfa14ef24df3ec56`: six focused ComfyUI execution/API/Product modules passed **88 tests and 16 subtests**.
- Scoped Ruff passed; targeted compileall and repository-root `git diff --check HEAD~3..HEAD` emitted no diagnostics; local HEAD matched the expected revision.
- One non-failing AnyIO `CallSpec2` deprecation warning remains.
- Evidence is limited to the named tests and static checks. It does not prove external child-process/GPU-kernel termination or qualify real inference/production hardware. Batch G remains **PARTIAL**.

---

## 2026-12-16 — Batch G ComfyUI cancellation quarantine

- If request cancellation or error cleanup cannot confirm queue removal for a submitted prompt, quarantine the bound execution client and reject later submissions through it.
- Explicit cancellation reports `COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED`; no success is claimed when the remote job state is unknown.
- Added a regression proving that the same client cannot be reused after unconfirmed cancellation. Local validation pending.

---

## 2026-12-16 — Batch G request-scoped ComfyUI cancellation

- Replaced global ComfyUI interrupt with exact prompt-ID cancellation: pending queue deletion, targeted interruption, and bounded queue-state confirmation.
- Added a command transport for ComfyUI's empty HTTP 200 responses and allowed bounded queue reads through the existing process-bound client.
- Added regressions for exact job targeting, malformed/unconfirmed queue state, task cancellation propagation and empty command responses.
- No claim is made for Custom Node child-process or accelerator-kernel termination. Local validation is pending; Batch G remains PARTIAL.

---

## 2026-12-16 — Batch G managed Product lifecycle integration

- Split managed Wan, CogVideoX and ComfyUI Product lifecycle implementations into family-specific integration modules; the shared orchestration module now contains only family-neutral request/dependency/error contracts and shared helpers.
- Centralized bounded Product progress admission, registered Product dispatch/task waiting, and transient Chat asset publication with rollback on disconnect/delivery failure in the application-scoped `VideoGenerationProductService`.
- Kept Native ComfyUI as a separate user-owned workflow path.
- Developer-reported macOS validation at source commit `d54110a`: **561 passed, 216 subtests passed**, one non-failing AnyIO warning. This is scoped Backend test evidence, not real inference or production Runtime qualification.
- Batch G remains **PARTIAL** pending external process cancellation qualification, Desktop Chat acceptance and real model-backed Runtime/hardware evidence.

---

## 2026-12-16 — Batch G ComfyUI finalization exception import correction

- Imported the existing RuntimeInferenceError type in the ComfyUI Driver finalization test module so the two regression tests can inspect the stable exception reason_code instead of failing with NameError.
- Test-only correction; production behavior is unchanged.
- Developer-local validation subsequently passed on main HEAD `65c5e2954abeca03fbb524c81d884912b135bfdf`: focused seven-module pytest 153 passed (1 non-failing AnyIO deprecation warning; 51 subtests passed), scoped Ruff passed, targeted compileall and repository-root git diff --check completed without diagnostics. Batch G remains PARTIAL.

---

## 2026-12-16 — Batch G Product progress admission ownership (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The application-scoped VideoGenerationProductService now owns the bounded progress-record admission policy, including its synchronization lock, 64-record capacity, terminal-only retention/eviction, duplicate Request ID protection and malformed-state fail-closed behavior. It reports a transport-neutral VideoGenerationProgressReservationError; the family orchestration adapter maps that domain failure to VideoGenerationProductError without introducing FastAPI dependencies. Wan and CogVideoX use the same service-owned admission path. Native ComfyUI's independent progress lifecycle is unchanged.

Added service-level regressions for invalid reservation bindings and retained active/unknown records, plus a mapping regression proving the typed service failure is translated without mutating the prior record. Existing capacity and terminal-eviction cases now exercise the application service directly.

Implementation commit: `bbdcf5847f1160191cdc82057c8241d26acb9dc7`. This is an ownership/lifecycle boundary increment, not a claim that the full family orchestration has moved into Driver implementations. Local pytest, Ruff, targeted compileall and repository-root git diff --check have not been run in this GitHub-connected environment. No validation PASS is claimed; Batch G remains PARTIAL.

## 2026-12-16 — Batch G bounded Product progress reservation

- Prevented the 64-record progress cap from evicting active Wan/CogVideoX requests.
- Active duplicate IDs are rejected before registry mutation; only terminal records can be pruned or evicted.
- Full capacity without a terminal eviction candidate now returns stable VIDEO_PROGRESS_CAPACITY_REACHED (429).
- Added regressions for active-capacity exhaustion, terminal-only eviction and duplicate preservation.
- Source commits: 11d26c802f64c9dffea2411c238cad1ad32e34fa, 11965961517e3c3a0fd5cb082e36b5d2b3a762c6, 0df018420192d6c92596d38c775d729deb732e32; test commit: 5588a086ad026ba5aec61141b3f00ca4b865a8e8.
- Local pytest/Ruff/compileall/diff-check are pending; no validation PASS is claimed.
## 2026-12-16 — Video Product transport boundary

Managed Wan/CogVideoX orchestration now uses a transport-neutral Product request context and domain error. FastAPI request construction, disconnect probing, HTTP status translation, and infrastructure adapter binding remain in the API layer. Generic registered Driver Product execution receives the same context. Source is committed; local validation is pending. No model-backed inference qualification is claimed.

## 2026-12-16 — CU-J.4 operation target-binding reference hardening

- `operation_binding_v1` now requires an exact semantic/visual reference prefix and 64 lowercase hexadecimal digest characters.
- Reference family must match `target_kind`; `application_id` must match the bounded bundle-style identifier grammar.
- Added regression cases for malformed digest shape/case, mismatched target kinds and invalid application identifiers.
- Commits: source `ae5123b01cf1f154d7e63149c696af29cce4a47c`; tests `d2abee5ab4f398783d46014fa8777d82813e75b0`.
- Local validation pending; production catalogue remains Launch/Focus only and CU-J.4 remains PARTIAL.

---
## 2026-12-16 — CU-J.4 trusted descriptor registration hardening

- Hardened ActionDescriptorSpec registration: risk classes are restricted to the reviewed enum; target parameters must exist in the declared schema unless `$self` is explicit; empty parameter schemas are rejected.
- Malformed/unhashable tuple members in preconditions, prerequisites and capabilities now fail closed with `ValueError` before duplicate detection.
- Added catalogue regression coverage. Production Action allowlist remains Launch/Focus only; semantic input descriptors remain candidate-only.
- Source/test commits: `c315133b3c9dbf771cf61ef61e5e58a41d432914`, `a08e760bde8255494109911d03f883938400b221`, `95dceab7f5d14dd838d9964fb67f64250eef08b4`, `1990f7c85c15ea1fcff2972cf6f1db3181e7793a`.
- Local validation pending; CU-J.4 remains PARTIAL.
## 2026-12-16 — CU-J.4 validation checkpoint at `2f5092879f221b7c05a71e43184bd99f3171eadf`

Developer-reported local validation:
- Ruff: one remaining `TRY004` finding at the approved-text resolver guard (`ValueError`).
- Pytest across descriptor builder, Operation action admission, Operation action execution and macOS native input: **99 passed, 1 warning, 7 subtests passed** in 0.34s.
- `compileall`: no diagnostics.
- `git diff --check`: no diagnostics.

The resolver's unavailable state is a trusted dependency/configuration failure, not invalid caller input. Preserved the established `ValueError("approved_operation_text_resolver_unavailable")` contract and added a narrowly scoped `noqa: TRY004` rationale. Source commit: `d1c63fa37c3445b30e8e7405f571de12cede105d`. The updated Ruff result and current-checkout validation are pending; the 99-test result applies to the preceding checkout. CU-J.4 remains PARTIAL pending clean revalidation and live macOS/TCC plus full Desktop↔Backend E2E.

---

## 2026-12-16 — CU-J.4 validation regression and targeted correction (LOCAL RE-RUN REQUIRED)

Developer-reported validation at local HEAD `dcba5d2fc5a6399458add19e1b14fb91013a5dfb` found four Ruff F821/F841 findings in the execution test and two pytest failures: the semantic verifier test had lost its local `locator` fixture, and the approved-text resolver guard raised `TypeError` where the established test/API contract requires `ValueError`. The run otherwise reported **97 passed, 2 failed, 1 warning, 7 subtests passed**. `compileall` and `git diff --check` emitted no diagnostics; the supplied output ended at the expected checkout SHA.

Corrected the test fixture placement (restore the locator in the semantic verifier test; remove only the genuinely unused duplicate from the pre-dispatch test) and restored the resolver guard's `ValueError` contract. Source commits: `2d9c686379253612741c458c3fbda97ca3d97d52`, `912a4aee8ddc98d4ba395b4e8c0ee371bcfed6b9`, `6a3f849db16b4c6d2441761f4eeb600cc826e499`. Corrected-checkout Ruff and pytest have not yet been rerun. CU-J.4 remains **PARTIAL**.

---

## 2026-12-16 — CU-J.4 broader lint cleanup (local revalidation pending)

Developer-reported Ruff at local HEAD `70a376841621e690ddf64c819a1208c8ee182f32` found 41 findings in the builder, admission, execution and execution-test files. Applied focused import/type modernization, UTC alias updates, removal of unused test code and documented fail-closed exception-boundary suppressions. Source commits: `652aa080454222f06c9b9213abe8e423ce2812f3`, `568042141320bc392d1743ce08e63b3a9330c925`, `b668baabd4c7df02d140025b2d51c6ee24c03450`, `c4e8c12f3920bfa301f46d6b3cff4bb645ce4bf1`, `58fbdbcd09f45056aecc7d820693898999ac713c`, followed by admission reason compatibility correction `e93c5b2636e0088b5c7e6516df13f956a558d29f`. Corrected local Ruff/pytest/compileall/diff-check have not yet been reported. Earlier 99-test result applies to the pre-cleanup checkout only. CU-J.4 remains PARTIAL.

## 2026-12-16 — CU-J.4 broader integration suites

Developer-reported local pytest for the descriptor builder, Operation action admission, Operation action execution and macOS native input suites: **99 passed, 1 non-failing AnyIO deprecation warning, 7 subtests passed** (0.31s). The local checkout SHA was not supplied. This expands test evidence for the integration slice; it does not claim Ruff/compileall/diff-check or live macOS/TCC and full Desktop↔Backend acceptance. CU-J.4 remains PARTIAL.

## 2026-12-16 — CU-J.4 focused descriptor catalogue validation

Developer-reported local validation at `508bdd04bfdb4ee14bbc23e0dfcb4af7055cc444`: Ruff passed on four targeted source/test files; focused pytest **28 passed, 1 warning, 36 subtests passed**; targeted compileall and `git diff --check` clean. The warning is an AnyIO plugin deprecation notice for `CallSpec2`, not a test failure. Full CU-J.4 acceptance remains open.

## 2026-12-16 — CU-J.4 exact Ruff whitespace correction

Removed the single excess blank line identified by the developer's `ruff check --diff` output in `action_descriptor_catalogue.py`. No import order or runtime behavior changed. Source commit: `02259ab9a8b8f43f32a5ecf9c3928c72d3166398`. Local revalidation is pending.

## 2026-12-16 — CU-J.4 import-order lint correction

Corrected the two developer-reported Ruff I001 findings in the action descriptor catalogue's stdlib import grouping and the corresponding catalogue test import order. Commits: `8edb4d35f56f6dad3f4798d2e5e1fb1a2d432f05`, `a2b8c3d03312e00f804b86dfededa84e8e464c12`. Local revalidation is pending.

## 2026-12-16 — CU-J.4 validation follow-up correction (LOCAL RE-RUN REQUIRED)

User reran Ruff after pulling `8939a7e`. It exposed two remaining import-order findings and a syntax regression in `test_computer_use_operation_action_runtime.py`: a prior automated formatting edit converted keyword arguments in a `_spec(...)` call into dictionary-style string keys. Corrected by restoring ordinary keyword argument syntax and fixing import grouping/order. Correction commit: `2e8c6558499ae032cbcb88933a298bdb40f6c3dc`. Previous 78 pytest passes remain valid for the pre-style-fix source only; the corrected checkout must rerun pytest, Ruff, and compileall before a pass can be recorded. CU-J.4 remains PARTIAL; interactive production actions remain gated.

---

## 2026-12-16 — CU-J.4 local validation feedback and Ruff follow-up (PARTIAL)

User-reported validation at local checkout of the preceding CU-J.4 descriptor-hardening commit: focused pytest suite completed with **78 passed, 1 warning, 42 subtests passed**; `compileall` completed without diagnostics. Ruff reported 11 findings across import ordering, a deprecated `typing.Mapping` import, two broad callback exception handlers, nested context managers, and fixture dictionary construction. The callback handlers intentionally remain fail-closed for backend-owned but potentially failing strategy callbacks; they now carry narrow BLE001 rationale suppressions rather than allowing callback exceptions to escape. Style fixes were committed in `2c4b4f11d9effbac0b013d50ac2753bbe8a4f843`, followed by a fixture syntax/format correction in `0909a1e8da4a5bf79f2c7004b03fdcae1ca3cf2c` and `c8b9a972876fa2f1d7f2d26fee0691b55747c0fb`. These follow-up changes have **not yet been locally revalidated**; do not record Ruff or post-fix pytest as passing. CU-J.4 remains PARTIAL and interactive production actions remain gated.

---

## 2026-12-16 — CU-J.4 reviewed semantic input descriptor hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The candidate semantic-input catalogue now declares fixed parameter values and enforces them during descriptor resolution. `PRESS_KEY` is constrained to the only implemented key, `tab`; unsupported keys fail before durable Action admission. The Operation proposal validator now limits semantic `CLICK` targets to `AXCheckBox`, matching the current native dispatcher and independent verifier rather than admitting `AXButton` targets that cannot be verified. The catalogue contract version is now v3. Production authorization remains launch/focus only; semantic click/key/text and visual click remain disabled pending the complete local and live macOS/TCC acceptance gates. Source commit: `a00634bcf8f6552c67f23d55eb6d52ff964c7b3f`. Local pytest/Ruff/compile validation is pending; no PASS is claimed.

---

## 2026-12-16 — CU-J.3 visual target geometry revalidation hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Hardened target revalidation against malformed nested capture geometry, invalid image dimensions and out-of-bounds pixels before coordinate arithmetic.
- Added four malformed-frame regressions; live-window callback must not run for rejected targets.
- Source/test commits: `22c30438daae9621179b322f276afc5e7f517aeb`, `4d4d50801d2b6bfa3fded2a8398202ac1ff879eb`.
- Local validation pending; no PASS claimed. CU-J.3 remains PARTIAL.

---

## 2026-12-16 — CU-J.3 focused local validation PASS (HOST ACCEPTANCE OPEN)

- Developer-reported local validation at source HEAD `1bcd74e9ec1804b1eca3a5e160ad7b332cc5d59e`.
- Focused Computer Use tests: **47 passed**, **7 subtests passed**, one non-failing AnyIO deprecation warning.
- Scoped Ruff passed; targeted Python compileall, Swift type-check and repository-root diff-check completed without diagnostics.
- This validates the focused source/regression slice only. Live Retina/multi-display and Desktop↔Backend acceptance remain open; CU-J.3 remains **PARTIAL**.

---

## 2026-12-16 — CU-J.3 focused local validation update (pytest/compile PASS; Ruff FAIL; cleanup committed, rerun pending)

**Developer-reported local source HEAD:** `b68b8c0bfde5ed3f781ad31af7e8f708c7ffd72c`.

- Focused pytest for `test_computer_use_operation_target_resolution.py` and `test_computer_use_macos_native_input.py`: **47 passed, 1 non-failing AnyIO deprecation warning, 7 subtests passed**.
- Targeted `python -m compileall -q` for `operation_target_resolution.py` and `macos_native_input.py`: completed without diagnostics.
- Repository `git diff --check`: completed without diagnostics.
- Scoped Ruff on the two implementation files and two test files: **FAIL**, 45 findings (import ordering, legacy nested context-manager style, broad callback exception handling, datetime compatibility rules and one loop-closure capture).

Follow-up lint cleanup was committed on `main` through `b60caef56a3d2a505bc6d9b4c78a886e777a181a`: imports were normalized, callback failures remain fail-closed with explicit BLE001 rationale, the loop callback now binds its iteration value, and narrow style suppressions were added where the existing nested test contexts were intentionally retained. Python 3.10 compatibility was preserved: `timezone.utc` and ISO-Z parsing were retained with documented UP017/FURB162 suppressions rather than adopting Python 3.11-only `datetime.UTC` or changing parsing behavior.

**Important:** the pytest/compile/diff evidence above is for `b68b8c0...`, not the later cleanup commits. Ruff has **not** been rerun after cleanup. Pull current `main` and rerun the focused pytest, scoped Ruff, compileall and Swift type-check before recording a post-cleanup PASS. Live macOS Retina/multi-display acceptance also remains open; CU-J.3 is still partial.

---

## 2026-12-16 — Batch G exact Product payload-builder ownership

- Added a registry check that confirms a Product payload builder is a bound method of the exact Driver instance registered for the requested Driver ID.
- Composition now fails closed for builders borrowed from another Driver instance or supplied as a free-standing callable.
- Added regression coverage for both invalid bindings.
- Developer-reported local validation at `b68b8c0bfde5ed3f781ad31af7e8f708c7ffd72c`: **131 tests passed**, scoped Ruff passed, targeted compileall and root `git diff --check` completed without diagnostics.
- The same pulled HEAD contains CU-J changes not covered by this focused Video validation. This is ownership-boundary evidence only; real model inference, production Runtime qualification and universal compatibility remain unqualified.

## 2026-12-16 — CU-J.3 local test feedback correction (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

Developer-local focused pytest on the previous CU-J.3 commit reported 7 failures and 40 passes. Six failures were test-fixture contract drift: the tests uploaded visual evidence without first claiming the required one-shot capture attempt, despite the production VisualEvidenceStore correctly rejecting uploads without that owner-bound claim. The resolver test fixture now performs the exact claim before each intended successful upload. The remaining failure was a stale native-helper payload assertion; it now expects the coordinate-space version, display origin, per-axis backing scales and normalized pixel-center coordinates emitted by the adapter. No production authorization or evidence-store guard was weakened.

The failed run is recorded as **FAIL (developer-local)**. The corrected focused tests have not yet been rerun. Ruff, compileall, Swift type-check and live Retina/multi-display acceptance remain pending; no PASS is claimed.

---

## 2026-12-16 — Batch G composed managed Product adapter boundary

- Composed the Wan/CogVideoX strict Driver-owned Product payload builders with trusted API lifecycle callbacks through `VideoGenerationExecutionComposition`.
- Kept the common managed `POST /generate/driver` route registry-dispatched and Native ComfyUI on its separate Product path.
- Developer-reported local validation at source HEAD `eadddd63d6976cd1ce42c8cafc4d7441fb641afa`: **137 tests passed**, scoped Ruff passed, targeted compileall and root `git diff --check` completed without diagnostics. The composition test module was listed twice in the command.
- This validates the composition seam, not complete Driver-owned lifecycle orchestration, real model inference, production Runtime qualification or universal compatibility. CU-J files in the same pulled HEAD were not covered by this validation.

## 2026-12-16 — CU-J.3 explicit coordinate-space binding (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The existing OperationTargetResolver now derives a versioned macOS Quartz global top-left coordinate transform from the exact capture evidence: display origin, independent per-axis backing scale, and pixel-center normalized coordinates. These fields are included in the visual target digest and revalidated before native dispatch. The existing Swift helper requires the complete transform, checks it against the captured frame/image dimensions, projects the normalized point into global display points, then retains its live window identity/topmost-window and unique AX checkbox checks. Negative display origins and independent X/Y scale are covered by a resolver regression. This does not promote arbitrary coordinate-only clicks or change the production Action catalogue.

Local pytest/Ruff/compile validation and live macOS Retina/multi-display acceptance are pending. No PASS is claimed. CU-J.3 remains partial until developer-local tests and host evidence are supplied.

---

## 2026-12-16 — Registry-owned Product response identity

- Moved the final `driver_id` response binding into `VideoGenerationExecutionRegistry.execute_product`; the API now returns the registry result without mutating it.
- Added a regression proving that the exact registered Driver ID is attached when an executor omits the field. Existing mismatched-identity validation remains fail-closed.
- Developer-reported focused Backend validation at `ee29001dd7f9427c0596f450f0a90e678299dd0c`: **125/125 tests passed**, scoped Ruff passed, targeted compileall completed, and root `git diff --check` completed without diagnostics.
- This is registry response-contract evidence only; real inference, production Runtime qualification and universal compatibility remain unqualified. Batch G remains open.

## 2026-12-16 — Generic managed Driver Product dispatch

- Added registry-bound Product executor registration and generic async dispatch keyed by the registered Driver ID.
- Added immutable adapter inputs, common-envelope shadowing protection, Driver registration revalidation, and fail-closed response validation.
- Composition now binds Product executors before startup/sealing; the common `POST /generate/driver` route no longer hard-codes Wan/CogVideoX dispatch branches.
- Wan and CogVideoX remain strict family adapters; Native ComfyUI remains separate.
- Developer-reported focused Backend validation at source HEAD `f4423ed4c7ae12d529b5b8444914e94360f904b1`: **124/124 tests passed**, scoped Ruff passed, targeted compileall completed, and root `git diff --check` completed without diagnostics.
- A custom future-Driver regression verifies that a newly registered Driver can use the common route without adding an API family branch. This does not establish real inference, production Runtime qualification or universal compatibility; Batch G remains open.

## 2026-12-16 — Batch G Driver-owned Product parameter normalization validation PASS

The Product execution registry now delegates managed Driver parameter normalization through an optional Driver-owned hook and validates the returned mapping. Wan and CogVideoX implement strict family schemas; CogVideoX additionally enforces its frame-count constraint. The common `POST /generate/driver` facade consumes the normalized parameters before constructing the strict family adapter payload. Missing hooks and malformed/non-mapping normalization results fail closed. Native ComfyUI remains outside this managed Driver path.

Implementation/fix commits: CogVideoX input-type correction `f821d533a28aa8adc7ae1a7fc474748ff1d54791`; registry missing-hook contract correction `e5631babe46c5679842639a0e63eb2a6945485cd`; Wan input-type correction `f0eb2659e46efa83a88688373def877d7f076a53`; API import cleanup `957ad3df35bc4526378c9088371b327ccfdeaebc`; regression expectation aligned with fail-closed TypeError contract `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`.

Developer-reported local validation at source HEAD `6a923270bbd32f02660ed1d80e4a73f8d5cf63d2`: focused Backend suite **113/113 tests passed** across execution contract, Product API, Wan, CogVideoX and Runtime resolution; scoped Ruff reported **All checks passed**; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. Negative-path tests intentionally emitted logged ValueError/ValidationError traces and the suite completed with `OK`.

This validates Driver-owned parameter normalization and its current Wan/CogVideoX integrations only. The common facade still performs family-specific payload model construction and dispatches to legacy family orchestration; generic Driver-owned adapter dispatch remains the next Batch G gap. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Batch G Driver-owned Product request/result contract validation PASS

The managed Wan and CogVideoX Drivers now construct their engine-neutral execution requests from the trusted Product build context and finalize execution output into the common Product result projection. The API consumes the finalized result while retaining API-owned Chat asset registration and Wan output transcoding. The execution registry validates Driver/request/result binding and provenance. Source commits: contract `d0c9bae5dbe554dd6ca81d5ef1870928c0fb294f`, Wan `64776026426d6131cff2ff450fc8ac32161009e5`, CogVideoX `b05db0028596670a3b1b85ae9da29822dadb6ad9`, API `8d04ebae`, contract regression `5fbf2c15`; lint/import corrections `5b1b09e79fac88c79fc5b6e9643d1e8977f6e072` and `13295650224a25e394c1f906c9aa658b393d1214`.

Developer-reported local validation at `13295650224a25e394c1f906c9aa658b393d1214`: focused Backend suite **109/109 passed**; scoped Ruff reported `All checks passed!`; targeted `compileall` completed without diagnostics; repository-root `git diff --check` completed without diagnostics. This validates the request-build/finalization contract and its current Wan/CogVideoX integrations only. The common `/generate/driver` facade still contains family-specific payload validation and dispatch to legacy family orchestration; this is the next bounded Batch G integration gap. Native ComfyUI remains outside this managed Driver path. No real model-backed inference, production Runtime qualification or universal compatibility is claimed.

## 2026-12-16 — Batch G managed video Product integration focused validation

- Backend managed-video Provider/Driver integration and execution-contract suites passed **108/108** tests; scoped Ruff and targeted compileall passed.
- Desktop native inference service suite passed **152/152** tests.
- Dart formatter applied to `main.dart`, `native_inference_service.dart` and `native_inference_service_test.dart`.
- Targeted Flutter analysis reported **102 info-level lints**, with no warning/error diagnostics shown; this is not a clean analyzer result.
- Repository-root `git diff --check` completed without diagnostics.
- The formatter changes remain local. Runtime/model/test artifacts shown as untracked remain user data and were not staged or removed.
- This validates focused integration contracts only; real model-backed inference, production Runtime qualification and universal compatibility remain unqualified. Batch G remains open pending the Driver-owned request-construction/finalization contract and closure criteria.
- Detailed command and evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-12-15 — Batch G Driver-owned Wan and CogVideoX readiness integration

- Added a shared fail-closed readiness resolver and moved Wan/CogVideoX package plus signed-Runtime readiness behind their registered Drivers.
- Backend composition injects the trusted model-package resolvers and runtime-compatibility resolver; Provider readiness uses the execution registry for registered managed Drivers.
- Kept native user-owned ComfyUI separate and preserved the dedicated managed ComfyUI readiness path.
- Developer-reported local validation: **105/105** focused Backend tests passed; scoped Ruff passed; targeted compileall completed; repository-root `git diff --check` completed without diagnostics.
- Source commits include `8aa49eb4472b98070e2b8f5903c96518eea66af3`, `9ec97aea6c711c1f85a0bbb3f3c3ae1a01cf25fc`, `89c4b88d13fd5e219e03cb435723927a6e0b23e3`, `becaa5ad8eabaa4fbe6b28bb2357b9af99457deb`, and final import cleanup/validated HEAD `5b36909c93d72589ae799344b7e0f25eae1fcfdc`.
- This validates readiness only; UVG-10 unified generation API/Chat dispatch and real model-backed qualification remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — Batch G Desktop video Driver admission guard

- Replaced the null-Driver-to-Wan fallback with explicit fail-closed Chat admission for Wan, CogVideoX and managed ComfyUI.
- Added a dedicated policy service and regression tests for admitted, missing and unknown Driver IDs.
- Local validation: 3/3 focused Flutter tests passed; targeted Flutter analysis reported no issues; repository-root `git diff --check` completed without diagnostics.
- Validation evidence: `docs/history/VALIDATION_LOG.md`. Batch G remains open.

---

## 2026-12-15 — Generic Driver-owned Provider readiness dispatch

Corrected Provider readiness routing so registered non-CogVideoX Drivers use the execution registry's generic Driver-owned readiness resolver. Dedicated Wan/ComfyUI paths and CogVideoX-specific package/runtime resolution remain distinct. The registry validates sync/async readiness responses against the registered Driver descriptor. Source commit: `3376bad32437609ae6315f50b3e34d8e085c7220`.

Developer-reported local validation: **85/85** focused Backend tests passed; scoped Ruff and targeted compileall passed; repository-root `git diff --check` completed without diagnostics. No live model/runtime or universal compatibility qualification is implied. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — UVG-09 Driver-owned Provider candidate registration

Added a read-only inventory-candidate projection to the sole video execution registry. The CogVideoX Driver identifies pinned Safetensors T2V candidates from exact architecture/task/revision metadata; Provider registration records that candidate without resolving package readiness. Unrecognized Safetensors video models remain blocked with no Driver, and ambiguous candidate sets fail closed. Developer-reported local Backend validation passed: 67 focused unittests, scoped Ruff, compileall and repository-root git diff-check; exact local HEAD SHA was not supplied. No Runtime or inference qualification is implied. See `docs/history/VALIDATION_LOG.md`.

Source commits: `a054067cda23b7bdeee26e3b384b0f9f9810d41e`, `c08e740745f8c521d64d559374f640be6f6bc399`, `4d8a3cbc097208514da8d9b7e9319fbc4394f482`, `d1ba855d25996f6edfeb064e67cb7e0ef47e1d46`, `685267ba1b1ec8dc2efcd416276db5e9329c6578`, `ae204f556e92487d90cf0d17df47bcee21b87dbf`, `f4579632a92e0d74976049762040559097e43abb`, `9a19256a5ad0bf28d10e76fc3234d9cff535dde9`, `c4510d6b9f9e0163f12f0214e0c9ffc650352ad5`, `1d5ac5f6c4cde433bb178d248fedd0952a73a788`.

---

## 2026-12-15 — Desktop native ComfyUI ambiguous-response recovery

Added a typed retryable execution outcome for transport timeouts/client/socket failures and duplicate in-flight Backend requests. Desktop retains the immutable request envelope and retries with the original Request ID and Conversation ID, enabling the Backend's existing idempotency replay for completed executions. Added service and widget regressions. Local Flutter validation remains pending; no runtime inference or universal model-family qualification is claimed.

Commits: `4e11812ea49a580c04846bfc6cf0534813777281`, `dcb58abbfede3ccb4cbed9937bcf112fc296e651`, `b99e3cdce902d380199e1f77203aeb4069941696`, `09101ebd3b1eca85a11384cb221f991d8a36b1ef`, `251e83345b040e24d0d9a3422a5781b9cabcc92d`.

---

## 2026-12-15 — Validate inline video controller initialization-error fallback

- Detect `VideoPlayerValue.hasError` after native video-controller initialization completes, including failures reported through controller state rather than a thrown exception.
- Route the failure through the existing unavailable-preview fallback, preserving explicit Save / Open and cleaning the controller and staged temporary directory.
- Developer-local validation: Conversation Timeline widget tests **36/36 passed**; targeted Flutter analysis **No issues found**; `git diff --check` emitted no diagnostics. No formatter run is claimed.
- Commits: source `13ebdde9ce87a4298470ba152c5ba14261fda7ed`; regression test `eb009a10a6a213a4e4fc7df17f78d0ca4dce455a`.
- This is widget-level failure-path evidence, not native codec playback or universal model-family qualification. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-12-15 — Fix Desktop ComfyUI progress polling timer lifecycle

The screen now cancels its owned progress-poll delay on disposal, cancellation and execution completion, and does not schedule a new delay after the widget/execution becomes inactive. Developer-local validation passed: focused Desktop service/screen tests **40/40**, targeted Flutter analysis reported no issues, and repository diff-check emitted no diagnostics. Backend progress API tests passed **33/33** with targeted Ruff lint and format checks passing. Dart formatter ran and changed three of the four Desktop targets; no subsequent formatter-stability check is claimed. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-15 — Native ComfyUI execution phase visibility

- Added authenticated GET /api/v1/comfyui-workflows/progress/{request_id}, requiring the exact conversation ID and returning only task, lifecycle status and phase.
- Unknown request IDs and conversation-owner mismatches return the same not-found response; internal graph/fingerprint/cached response data is not projected.
- Desktop polls through its screen-owned HTTP client and displays the coarse execution phase. Polling errors are observational and do not fail execution.
- This is phase visibility only; no percentage or ComfyUI node-level progress is claimed.
- Developer-local validation passed: Backend focused API tests **33/33**, targeted Ruff lint and format check; Desktop focused service/screen tests **40/40**, targeted Flutter analysis and repository diff-check. Dart formatter changed three of four Desktop targets; no stability rerun is claimed. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — Native ComfyUI workflow API exception and Ruff cleanup

- Narrowed the process-binding exception handler to the expected `ComfyUIUserProcessBindingError`, avoiding suppression of unexpected exceptions while preserving the binding's fail-closed handling for known operational failures.
- Synchronized Ruff formatting in the native Product API implementation and its focused test.
- Developer-local validation: focused API pytest **31/31 passed**; targeted six-file Ruff lint passed; six-file `ruff format --check` reported all files already formatted. Pytest emitted one non-failing AnyIO deprecation warning for `CallSpec2`.
- Commits: exception handling `4d31775ce42d2505b8119c51b81691354eaeb4a6`; API formatting `e6c7234ade5f39be2f294bb39af0d1c47789899a`; test formatting `1c6c2e81eaba5852ec064d041c91ed0c0dbc21f9`; final API formatting correction `235a7c534a0d5935c018a234abee92884a3be12d`.
- This evidence does not establish live ComfyUI inference or universal model-family compatibility. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-15 — Batch G Desktop ComfyUI stale-binding recovery

Desktop now distinguishes a lost Trusted Local process binding from an unconfigured Product. A verified-to-lost status transition clears the previous Trusted Local acknowledgement, and the reattach action remains disabled until the user acknowledges again. The Service validates the Backend binding_state enum. Commits: Service `5c6e7b04c835f40a7ca5dd7ce70fb0cbad54a265`, Screen `f1a9bbe113d6306b30b7ac3514c0bdc8e178b9d2`, tests `d5ddc52764e7dda7b578ecbf1d05cdb0a6b5ff3b` and `8165e8782f2480e351165696774170cc12916e39`. Developer-local Flutter validation remains pending.

---

## 2026-12-15 — Batch G Trusted Local ComfyUI stale-binding recovery

Native Product status now reports a user-owned ComfyUI attachment unavailable when its PID incarnation or exact loopback listener no longer verifies. Explicit reattachment can replace a stale binding only after confirming no workflow is running; it closes only MYAGENT's prior HTTP client and never terminates the user's process. Added regressions for verified/lost status, stale reattachment and the active-execution guard. Source commit: 2172793cb3f184e1c051f3432a83d0170e0cbbb4; test commits: 188f0253d2418f9fb902e78a6124cbea52afee64, 10111aa724bd6640de409ddc1a50b59b62af8479. Developer-local validation remains pending.

---

## 2026-12-15 — Inline Conversation video playback controls validated

The Conversation Timeline inline-video control regression now passes the focused 35-test suite. Coverage includes Play/Pause, Slider-driven seek and elapsed-time update, HH:MM:SS formatting for long videos, controller disposal and temporary-directory cleanup. Targeted analyzer reported no issues; formatter dry-run reported zero changes after formatting. This is callback-level widget validation, not physical pointer dispatch, native codec playback or live ComfyUI inference. The two targeted Dart files were formatted locally and their final commit status remains unconfirmed.

---

## 2026-12-15 — Inline Conversation video seek control correction

Replaced the built-in VideoProgressIndicator scrubber with a Material Slider keyed for stable test/accessibility targeting. Slider changes seek the active controller and the elapsed/total label updates from controller state. Added a callback-level regression for the 75% seek and resulting time label. The prior local run had 34/35 tests pass; corrected local validation is pending. Source/test commits: 5bbe0402eb6e59f3417e771b70ab891ed1ff5349, be196609714543592723a20998d7ac5f967035b8. This does not establish native codec playback.

---

## 2026-12-15 — Refine inline video playback widget regression

- Invoke the Play/Pause `IconButton.onPressed` callback directly in the widget test because pointer hit testing is intercepted by the test overlay.
- Dispose the fake controller's notifier superclass correctly with `super.dispose()`.
- Test correction commit: `c12023d3a759ca6a8be4dd5b7f2bd679ff3112d0`.
- Developer-local focused test and analyzer rerun remain pending.

## 2026-12-15 — Correct inline video playback widget regression harness (REVALIDATION PENDING)

- Replace tooltip-overlay taps with taps on the stable Play/Pause button key.
- Suppress `must_call_super` only on the fake controller's disposal override, which intentionally does not invoke native/plugin disposal.
- Test correction commit: `24f2d8449f3b4dab1b79264711d2b7c75f425d32`.
- Developer-local focused test and analyzer rerun remain pending.

## 2026-12-15 — Conversation Timeline video controls and duration display (SOURCE COMMITTED; VALIDATION PENDING)

- Kept the existing inline Play/Pause and scrub-to-seek interactions and added an explicit elapsed / total duration display.
- Durations of one hour or more use HH:MM:SS formatting.
- Added widget regressions for Play, Pause, seek position, duration formatting and player/temp-directory cleanup.
- Commits: source `30b982a0ae34cf6486779d74803689b65d9451f1`; tests `5552fa8845d070dbf6458d660e71abbe8b503381`.
- Developer-local Flutter validation has not yet been reported. No native codec or model-family compatibility claim is made.

## 2026-12-15 — Validate inline video staging writer dependency propagation

- Confirmed the corrected dependency path from `ConversationTimeline` through `_ConversationVideoAssetCard` to `_InlineConversationVideoPlayer`.
- Developer-reported focused widget suite: **33/33 passed**.
- Targeted `flutter analyze`: **No issues found**.
- Dart formatter ran and changed both targeted files; this is not recorded as a clean format dry-run.
- Root `git diff --check` emitted no diagnostics in the supplied output.
- Source correction: `25a9dc310ca84367aa87c5b6c16dbb845e5fb81e`. Local formatter changes' final commit status remains unconfirmed.

---

## 2026-12-15 — Fix inline video file-writer dependency propagation

- Forward the optional `videoFileWriter` test seam from `ConversationTimeline` through `_ConversationVideoAssetCard` to `_InlineConversationVideoPlayer`.
- Preserve the production default of writing staged video bytes with `File.writeAsBytes(..., flush: true)`.
- The first developer-local compile/test run exposed the missing intermediate property; corrected in source commit `25a9dc310ca84367aa87c5b6c16dbb845e5fb81e`.
- Focused Flutter test/analyze and formatting validation on the corrected revision remain pending.

---

## 2026-12-14 — Batch G native ComfyUI partial output registration rollback

Native ComfyUI Image/Video output registration now rolls back transient assets created earlier in the same request if a later output registration fails. Cleanup is performed in reverse order and uses exact request/conversation ownership; unrelated assets are preserved. Added image/video manager request-scoped release methods and regression coverage for ownership, single-asset deletion and idempotency.

Source commits: `ec33fb59f0a29c82aa74cef36c9c67bedfc52806`, `ea01683a041f1fb77fc672674dd4ec2fd62ad1d7`, `4f95628af50d13ef977b50d8f842103cf55ffdd4`, `62e0f08fa200b2121b758c17856cc98bfc4dfec6`, `a230424bb07a626f0e9b862fcbac4cdd51c71e1a`, `ead8dde3a28267e8dc63aa546b5ca0e013db59a8`. Developer-reported local validation passed 28 focused API tests, 24 image manager tests, 13 video manager tests, 251 wildcard ComfyUI tests, Ruff, compileall, formatter check and diff-check. Focused counts overlap the wildcard suite. See Validation Log.

## 2026-12-14 — Bound native ComfyUI workflow HTTP request bodies

- Enforce a fixed request-body byte ceiling before JSON/Pydantic parsing, including chunked/streamed bodies without `Content-Length`.
- Validate JSON content type and malformed length headers; reject duplicate object keys and non-standard JSON constants.
- Preserve the user-owned native graph and model/node ownership boundary; this is transport/input hardening, not a workflow allowlist.
- Add API regressions for declared and streamed oversized bodies, duplicate keys and non-JSON content types.
- Developer-reported local validation: 26 focused API tests and 249 wildcard ComfyUI tests passed; targeted Ruff, compileall and repository diff-check passed.
- Implementation and regression commits: `70a0f6738e06224413385792a714732fa0655d94`, `d437a02c481171f6e988a3511ce3f8d6ea39829e`, `1f2873d4be31e55a2dc8fcca2093bf34f56a80bd`, `64767f9e3589fc0866f78588113450ab2971b888`, `cbdf9cd5fab47acab545cc1c042ee1c1c15a23d5`.

---

## 2026-12-14 — ComfyUI video output lazy retrieval

- Defer video asset-byte download until explicit Export, avoiding eager transfer of potentially large video outputs.
- Preserve eager image retrieval for image preview.
- Add a widget regression for no pre-export GET, export-triggered retrieval, and HTTP-client closure on screen disposal.
- Developer-reported local validation: 15 focused widget tests passed; formatter and diff-check clean; three analyzer info-level control-flow-brace lints remain, with no errors or warnings.

## 2026-12-14 — Harden ComfyUI transcript publication and refresh recovery

- Separate transcript append failure from active Conversation refresh failure after native ComfyUI execution.
- Catch thrown publication failures and preserve the completed execution for retry.
- Reuse the original Request ID for retry; Conversation Store's request/role deduplication prevents duplicate assistant markers after an ambiguous append.
- Guard against concurrent publication attempts.
- Add a refresh-only retry after publication has succeeded; do not republish or re-execute the workflow.
- Add two Desktop widget regressions. Developer-reported focused Flutter validation passed 15/15; targeted analysis had zero errors/warnings and five info-level lints; formatter dry-run and root diff-check were clean. The formatter's local source delta still needs a dedicated commit.

Initial implementation commit: `39baee84b23a2f4e4c47d82ceb727113b408c1f4`.
Clean source correction commit: `17acbfcae30381e7d8be49df3c789e2501c30513`.
Dart control-flow style follow-up: `7b7647ab613ef8df0fccbb255fdd410828a067bb`.
Test commit: `6f1b22bfda3ab5748d65ef30a048a1fd7ff5a4a6`.

---

## 2026-12-14 — Add safe detach for user-owned ComfyUI process

- Add authenticated `POST /api/v1/comfyui-workflows/detach` to release only MYAGENT's binding.
- Reject detach while workflow execution is active; never detach an injected/non-user-owned Product service.
- Close MYAGENT's execution client and clear binding state without stopping or restarting the user-owned ComfyUI process.
- Add a Desktop detach action for `user_owned_trusted_local`, reset the prior Trusted Local acknowledgement and return to the attach flow after status refresh.
- Add Backend API, Desktop transport and widget regression coverage.
- Source is committed; developer-local validation and Dart formatting remain pending.

---

## 2026-12-14 — Format Desktop ComfyUI workflow cancellation implementation

- Applied `dart format` to the cancellation screen and widget-test files.
- Developer-reported post-format validation: 12 focused widget tests passed; targeted analysis had no errors or warnings and retained five info-level `curly_braces_in_flow_control_structures` lints; formatter verification reported no remaining changes.
- Formatting commit pushed to `main`: `ee12999d1`.
- This is Desktop widget/client-lifecycle validation, not proof of cancellation of a live ComfyUI inference.

---

## 2026-12-14 — Correct Desktop ComfyUI cancellation widget regression Finder assertion

- Fix the cancellation widget test to pass its existing `Finder` directly to `expect`, rather than passing it to `find.byKey` (which requires a `Key`).
- No production behavior changed.
- The developer-reported initial test and analyzer run failed at compile time on this test assertion; the failure remains recorded in `docs/history/VALIDATION_LOG.md`.
- Actual Dart formatting and post-fix local Flutter validation remain pending.

---

## 2026-12-14 — Add Desktop cancellation control for native ComfyUI workflows

- Expose a Cancel workflow action while the native workflow request is in flight.
- Cancel by closing the request-scoped HTTP client, relying on the Backend's existing disconnect-to-cancellation path.
- Replace the closed client for subsequent requests and asset downloads.
- Do not terminate or otherwise manage the user-owned ComfyUI process.
- Suppress late results after cancellation so they are not published to Chat.
- Add a widget regression for request-client closure, late-result suppression and replacement-client lifecycle.
- Local Flutter test/analyze/format validation pending.

---

## 2026-12-14 — Complete Desktop ComfyUI task-bound media validation formatting

- Applied `dart format` to `desktop/lib/services/comfyui_workflow_service.dart` and `desktop/test/comfyui_workflow_service_test.dart`.
- Developer-reported post-format validation: 15 focused Flutter tests passed and targeted Flutter analysis reported no issues.
- Commit: `5b71398c3489602a9a2c0e5e2e0891394f7460d6`.
- No post-format repository diff-check result was supplied; no claim is made for that check.
- This is formatting and focused Desktop contract validation only; live ComfyUI inference and model-family compatibility remain unqualified.

---

## 2026-12-14 — Bind Desktop ComfyUI output media types to task

- Desktop accepts only PNG/JPEG/WebP media types for image workflows and MP4/AVI media types for video workflows.
- A task/media mismatch is rejected before output metadata reaches the screen or Chat transcript publication.
- Added regression coverage for image-with-video-media and video-with-image-media responses.
- Source: `5ca7f976af702601e6fca840d182b18ec5c85997`; tests: `c7b022c829018de1bddc3c36100308d24b0eaf92`.
- Developer-reported validation: 15 focused Flutter tests passed; targeted analyzer reported no issues; diff-check emitted no diagnostics. Formatter check reports two files need formatting; formatting is not yet applied.

---

## 2026-12-14 — Correct native workflow test import grouping

- Developer rerun passed the focused API suite (**18 tests**) and ComfyUI wildcard suite (**241 tests**); compileall and root diff-check emitted no diagnostics.
- The same run reported one Ruff I001 import-order finding. Corrected the standard-library/third-party import separation in the TCP disconnect regression test.
- Source commit: `2cf048c697556244a03b83821f77cfe80cacc357`.
- Ruff rerun after this correction remains pending; no clean Ruff result is claimed.

## 2026-12-14 — Correct TCP disconnect regression synchronization (VALIDATION PENDING)

- Recorded the first developer-local run: focused suite 18 tests with one failure; ComfyUI wildcard 241 tests with the same failure; Ruff I001; compileall and diff-check clean.
- Root cause was an assertion race between the fake child cancellation signal and the parent route's subsequent terminal progress update.
- Updated the test to wait with a bounded monotonic deadline for terminal progress; corrected third-party import grouping.
- Production API behavior unchanged. Corrected local validation remains pending.

## 2026-12-14 — Add Uvicorn loopback TCP disconnect regression (VALIDATION PENDING)

- Added a real loopback TCP integration test for the native ComfyUI workflow endpoint using the pinned Uvicorn server.
- The test sends an HTTP/1.1 request, closes the client socket after fake execution starts, and asserts child execution cancellation and terminal `client_disconnected` progress.
- Source commit: `0ee7730f89f36c7d74f465337c7dbcdc1186ea75`.
- Local Backend focused/wildcard tests, Ruff, compileall and root diff-check remain pending. No PASS is claimed.
- Scope is transport integration with a fake execution client; it is not live ComfyUI inference or model-family qualification.

## 2026-12-14 — Validate ASGI disconnect-event propagation regression

- Developer-reported focused native workflow API suite passed **17 tests**.
- Full ComfyUI Python regression suite passed **240 tests**.
- Targeted Ruff passed; compileall and repository diff-check emitted no diagnostics.
- ASGI harness delivers `http.disconnect` during blocked execution and verifies HTTP 499, execution child-task cancellation and terminal `client_disconnected` progress.
- Source commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`.
- Live TCP disconnect from Flutter and actual ComfyUI inference cancellation remain unverified.

## 2026-12-14 — Add ASGI disconnect-event propagation regression (VALIDATION PENDING)

- Added an in-process ASGI 3 harness test that emits `http.disconnect` during blocked ComfyUI execution.
- The test asserts HTTP 499, execution child-task cancellation and terminal `client_disconnected` progress state.
- Commits: `d7c71d8126291e1786b55bc33bda230be4f45ca6`, `962a8927536cd3bae0e466b3503a1e7e66bbd3b0`.
- Focused/regression Python tests and targeted static checks remain pending.

## 2026-12-14 — Validate Backend disconnected-client cancellation branch

- Developer-reported focused native workflow API suite passed **16 tests**.
- Full ComfyUI Python regression suite passed **239 tests**.
- Targeted Ruff passed; compileall and repository diff-check emitted no diagnostics.
- The new route-level test covers `Request.is_disconnected()`, child execution task cancellation, HTTP 499 and `client_disconnected` terminal progress state.
- Test commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`.
- This does not yet prove a live Desktop TCP disconnect reaches ASGI or cancels an actual ComfyUI inference.

## 2026-12-14 — Add Backend disconnected-client cancellation regression (VALIDATED PASS BELOW)

- Added a route-level test for the `Request.is_disconnected()` branch, distinct from direct API task cancellation.
- The regression signals disconnect during blocked execution and asserts child-task cancellation, HTTP 499 and terminal `client_disconnected` progress state.
- Commit: `813cdf6ad1441cc578dd190fdc8f56a72650caf9`.
- Python focused/regression tests and targeted static checks remain pending; no PASS is claimed.

## 2026-12-14 — Validate ComfyUI video asset download disposal

- Developer-reported focused Desktop ComfyUI workflow screen suite passed **11/11**.
- Coverage includes active image asset GET, video asset GET and workflow POST client closure on screen disposal.
- Targeted `flutter analyze` reported no issues.
- Repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` completed without diagnostics.
- Video disposal regression: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`. Exact local HEAD SHA was not supplied.
- This validates Desktop widget-level HTTP-client lifecycle only; live Backend disconnect cancellation and ComfyUI runtime behavior remain unverified.

## 2026-12-14 — Add video asset download disposal regression (VALIDATED PASS BELOW)

- Added a Desktop widget regression for a pending native video asset GET during ComfyUI screen disposal.
- The test selects the Video task, checks the video asset endpoint and verifies that the shared screen-owned HTTP client closes on disposal.
- Test commit: `4f111eff33e5ef232a9b4c43ead2cf8bac1ae5cf`.
- Focused Flutter test, targeted analyze and root diff-check remain pending; no PASS is claimed.

## 2026-12-14 — Validate ComfyUI screen-owned execution and asset transport lifecycle

- Developer-reported focused Desktop ComfyUI workflow screen suite passed **10/10**.
- The passing suite includes closure of the active workflow HTTP client and the active output-asset download HTTP client when the screen is disposed.
- Targeted `flutter analyze` reported no issues.
- Repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` completed without diagnostics.
- The asset transport source and regression are in `42bf4f79186cc05d6d072cdd20f0050c49beff0f` and `cea72f5f0756b193975e5dec3f5f14d647650936`. Exact local HEAD SHA was not provided.
- This validates the Flutter screen's HTTP-client ownership/disposal behavior only; live Backend disconnect cancellation, ComfyUI runtime execution and model-family qualification remain unverified.

## 2026-12-14 — Bind ComfyUI asset downloads to screen lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Default output image/video asset retrieval now uses the screen-owned HTTP client, so screen disposal closes in-flight asset GET transport as well as workflow execution transport.
- Preserved injectable asset-loader support.
- Added a widget regression for disposing the screen while an asset response is pending.
- Commits: source `42bf4f79186cc05d6d072cdd20f0050c49beff0f`; test `cea72f5f0756b193975e5dec3f5f14d647650936`.
- Local Flutter test/analyzer/diff-check are pending; no validation PASS is claimed for this increment.

## 2026-12-14 — Validate ComfyUI screen-disposal lifecycle regression

- Focused Desktop ComfyUI workflow widget suite passed 9/9, including closure of the active execution HTTP client on screen disposal.
- Targeted `flutter analyze` reported no issues after removal of the redundant test import.
- Repository-root `git diff --check e34d55665d3bfa69d83e066f1f5333d66c104d09..HEAD` completed without diagnostics.
- This closes focused widget/static validation only; live Backend-to-ComfyUI cancellation and model-backed inference are not claimed.

## 2026-12-14 — ComfyUI screen-disposal widget regression passes locally (POST-CLEANUP ANALYZE PENDING)

- Developer-reported focused Flutter test passed all 9 tests, including closing the active workflow HTTP client on screen disposal.
- Targeted analyze reported one info-level redundant `dart:typed_data` import; removed it in `e2a059d66ffadff4cb53d339f8a1eae8255ed45e`.
- The focused test, analyzer and diff-check have not yet been rerun on the post-cleanup revision; no clean-analyzer claim is made.

## 2026-12-14 — Initialize local auth in ComfyUI disposal regression (FLUTTER REVALIDATION PENDING)

- Fourth local run failed at the five-second request-start wait; analyzer and root diff-check passed.
- The conversation callback was already present. The request instead failed before MockClient dispatch because `LocalBackendAuth.headers()` requires a token initialized by the native-host MethodChannel.
- The test now mocks `getLocalClientToken` and initializes `LocalBackendAuth` before execution.
- Test commit: `2c7b955e107ac761905fd6f2327201d4f0492d4b`. Flutter rerun is pending; no PASS is claimed.

## 2026-12-14 — Correct ComfyUI disposal regression real-time wait (FLUTTER REVALIDATION PENDING)

- Third local rerun again reached the ten-minute widget-test watchdog; analyzer reported no issues.
- The previous five-second `Future.timeout` ran under Flutter fake async and could not fire while the test awaited without advancing fake time.
- The request-start wait now runs through `tester.runAsync`, making the five-second bound real-time.
- Test commit: `de58577f482512c4b41d437eb629a000cb5c447d`. The request-start event and disposal assertion still require local rerun; no PASS is claimed.

## 2026-12-14 — ComfyUI disposal regression: ensure Execute target is visible (FLUTTER REVALIDATION PENDING)

- A second local run timed out while waiting for the request-start completer. Inspection found the test tapped Execute after scrolling the output-node field into view without ensuring the button itself was visible.
- The regression now scrolls the Execute button into view, settles that scroll, asserts the action is enabled, and applies a five-second timeout to request-start synchronization.
- Test commit: `6eccc34047b33b835f653a94662a1ec5cf29a0e7`. Local rerun remains pending.

## 2026-12-14 — Correct ComfyUI disposal regression test synchronization (FLUTTER REVALIDATION PENDING)

- The disposal test timed out because its shared tap helper called `pumpAndSettle()` while the intentionally pending execution showed an indeterminate progress animation.
- Changed the test to pump one frame, wait for the HTTP request-start signal, dispose the screen, assert client closure, and then release the held mock response.
- Test commit: `5b390f0eea7ece2961157e74e26a943667c8308c`. Local Flutter rerun remains pending.

## 2026-12-14 — Correct malformed annotation in Desktop ComfyUI screen (REVALIDATION PENDING)

- Corrected a source-generation artifact, literal `undefined  @override`, that prevented Dart compilation of the ComfyUI Workflows screen.
- The developer's Flutter test and analyzer output exposed the syntax error; `git diff --check` was clean but does not check Dart compilation.
- Fix commit: `9b0f90ead9c5e7d55eae39982a29cb156356d2af`. Flutter test and analyzer rerun remain pending.

## 2026-12-14 — Batch G Desktop ComfyUI request lifecycle on screen disposal (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

- The ComfyUI Workflows screen now owns the HTTP client used by its default native workflow execution request and closes it during widget disposal. This lets the in-flight local HTTP request terminate when the user leaves the screen, allowing Backend disconnect handling to cancel the child ComfyUI execution.
- Added an injectable client factory and a widget regression that verifies the active execution client is closed on disposal.
- Source commit: `88bc8b2458998ab25a9a4f40e6862366856641f0`; regression commit: `c2162c8a19275ecc258692e8db844c7cd2d87b42`.
- Focused Flutter tests and analyzer are pending; no Flutter PASS is claimed.

## 2026-12-14 — Batch G native ComfyUI API task cancellation (LOCAL VALIDATION PASS)

- API request-task cancellation now cancels and awaits its child ComfyUI execution, records terminal `cancelled/api_task_cancelled`, and re-raises cancellation.
- Developer-local validation: focused API suite 15/15; ComfyUI wildcard suite 238/238; targeted Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics.
- The earlier test-fixture syntax error is retained as historical failure evidence and was corrected in `6bb5691db92a2e4a9efdcc693b09ba83bff05ecd`.
- Acceptance is limited to API cancellation lifecycle and Python regression/static checks; no live ComfyUI or model-family inference qualification is claimed.

## 2026-12-14 — Batch G cancellation regression fixture correction (VALIDATION PENDING)

- Developer validation exposed `await outside async function` in the synchronous unittest method; focused discovery and wildcard discovery failed to import that test module, while the other 224 discovered tests ran.
- Reworked the regression to execute its async scenario with `asyncio.run()` and keep its asyncio objects on the same loop (`6bb5691db92a2e4a9efdcc693b09ba83bff05ecd`).
- Ruff and compileall findings from the prior revision were syntax-error consequences. Corrected-revision validation is still pending.

## 2026-12-14 — Batch G native ComfyUI API task cancellation cleanup (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Native workflow API task cancellation now cancels and awaits its child ComfyUI execution before recording a terminal `cancelled` state; the execution client's existing cancellation handler sends `/interrupt` after submission.
- Added a regression for ASGI/API task cancellation. Developer-local validation is pending; no inference or model-family qualification is claimed.

## 2026-12-13 — Trusted Local Host test fixture follow-up

- The developer rerun demonstrated that the previous attempted fixture/lint fix had not changed the test file; the same two launch-spec construction errors and two Ruff findings remained.
- Follow-up commit f5a6befe5edf94ce02a99c8cab18695e3249160b explicitly resolves both executable fixture paths, reorders imports and combines nested context managers.
- Local validation is pending. No successful ComfyUI process launch or video inference is claimed.

## 2026-12-13 — ADR-144 Driver composition validation accepted

- Recorded developer-reported PASS for 187 ComfyUI tests, including focused Driver-composition and supervisor coverage.
- Targeted Ruff passed after correcting the import ordering; targeted compileall and repository-root diff-check reported no errors.
- The Backend Driver composition remains opt-in. Native XPC process launch, populated production catalogs and model-backed ComfyUI inference are not enabled.

## 2026-12-13 — ADR-144 ComfyUI video Driver production composition seam (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `ComfyUIVideoDriverComposition` to bind the universal Driver to the exact ComfyUI process supervisor and workflow execution service.
- Require the workflow execution API's process-ownership predicate to be bound to the same supervisor; discovery and execution clients must share the same loopback endpoint.
- Bind process launch plans to the request's exact Runtime version/candidate fingerprint and verify the attested endpoint after launch.
- Add an opt-in Backend composition hook requiring the release-owned node-admission catalog and explicit Host capability; the Driver is not registered by default.
- Close the ComfyUI process supervisor during Backend shutdown.
- No native Host launch, production templates/packages, Custom Node execution or model-backed inference is enabled by this increment.

## 2026-12-13 — Batch F bind managed ComfyUI data root into process scope (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added required `comfyui_data_root` to the immutable ComfyUI process launch specification.
- Require an existing root with non-symlink `models/`, `input/`, and `output/` directories matching the managed artifact resolver namespaces.
- Include the root in the filesystem-scope fingerprint and add regressions for missing namespaces and fingerprint drift.
- This is launch-contract/path-identity work only; no native process host or ComfyUI launch capability is enabled.

## 2026-12-13 — Batch F preserve managed-model error classification (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Restored COMFYUI_MODEL_CATEGORY_UNSUPPORTED for absent/unsupported model_category values.
- Kept COMFYUI_MODEL_CAPABILITY_INVALID isolated to malformed or incomplete model_architecture/artifact_format declarations.
- Added malformed architecture/format and incomplete-pair regression cases.
- This is a validation-contract correction only; no Runtime host, production catalog, API/Driver integration or model-backed inference is added.

## 2026-12-13 — Batch F model-inventory-backed workflow dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added paired model architecture and artifact-format metadata to managed model inventory records; both are required together for automatic selection and participate in the resolved reference fingerprint.
- Added ComfyUIWorkflowExecutionService.execute_compatible(), which resolves a single template from managed model metadata, task and mode and requires the primary model reference to be present in the application-owned template graph.
- Added regressions for successful capability resolution, incomplete metadata, unbound model references and non-model metadata rejection.
- Existing package closure, live node schema, exact managed artifact digest, compiler, bounded execution and output inspection remain in the execution path. No production catalog population, Runtime host, API/Driver registration or model-backed inference is claimed.

## 2026-12-13 — Batch F explicit Trusted Local supervisor mode (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a separate opt-in `trusted_local` execution mode to the ComfyUI process launch specification and supervisor.
- Preserved strict sandboxed mode as the default. Trusted Local requires a distinct host capability and attestations explicitly report no network-egress denial and no filesystem confinement.
- Added regression coverage for explicit opt-in and fail-closed behavior when the host does not advertise Trusted Local support.
- No production process host, app bootstrap wiring, model-family catalog or image/video Driver is enabled by this source increment.

## 2026-12-13 — Batch F universal ComfyUI template capability resolver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added exact model-architecture, artifact-format and execution-mode declarations to immutable ComfyUI workflow templates.
- Added deterministic catalog resolution across task + architecture + artifact format + mode; zero matches and ambiguous matches fail closed.
- Included compatibility declarations in the template fingerprint. Architecture identifiers are inventory-provided; no hard-coded family allowlist or model-name regex is introduced.
- Added focused selector, ambiguity and fingerprint regression tests. This source increment does not populate production templates or enable ComfyUI Runtime/API/Driver execution.

## 2026-12-13 — ComfyUI XPC peer PID cross-check (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Captures the public `NSXPCConnection.processIdentifier` from the same XPC connection that returned probe evidence.
- Requires the peer PID to match the service-reported PID before Security.framework independently resolves and validates the process code identity.
- This is not an audit-token binding and does not eliminate PID-reuse races. No private API is used.
- Local Release XPC orchestration rerun required. Production capabilities remain fail-closed.

## 2026-12-13 — Batch F independent ComfyUI XPC process identity check (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Extended the dedicated Release-only XPC smoke test to resolve the service-reported PID independently through Security.framework using `SecCodeCopyGuestWithAttributes` and `kSecGuestAttributePid`.
- The test dynamically validates the resolved running code against the exact ComfyUIHostService bundle identifier and expected Team ID, then compares its signed identity with the service response.
- This is PID-based live-process identity verification, not an XPC-message audit-token binding. It does not prove any sandbox policy or isolation property.
- Developer-local XCTest and the signed Release orchestration must be rerun on this source revision. Production capabilities remain fail-closed and `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## 2026-12-13 — Release Xcode build and bounded ComfyUI XCTest PASS

- Developer-reported `ComfyUIIsolationTests` Release scheme run completed with **TEST SUCCEEDED**. Candidate staging and `Package Python Backend` build phases completed; all seven `ComfyUIIsolationEvidenceTests` and all reported `RunnerTests` cases passed.
- The invocation used `ENABLE_TESTABILITY=YES` but did not define `COMFYUI_ISOLATION_PROBE`. Consequently, the conditional live-XPC probe test was not compiled or executed. The dedicated isolation orchestration script, production Release Archive comparison and OS-level network/filesystem/child probes remain pending.
- This validates the current Release build/package path and existing fail-closed XCTest contracts only. ComfyUI host capabilities remain false; Custom Node execution remains disabled; `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged.

## 2026-12-12 — ADR-146 ComfyUI UMRP Runtime/node-set binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `ComfyUIRuntimeNodeSetBinding`, a deterministic identity join between one trust-verified signed Runtime candidate and an exact reviewed/measured ComfyUI node-package dependency closure.
- Binding identity includes the Runtime candidate and Manifest identity, node admission catalog revision, and sorted exact package IDs/versions/fingerprints. Runtime Registry identity remains separate from node package identity.
- Added 11 focused regressions for exact recursive closure, wrong Runtime identity, unapproved/missing/drifted dependencies, cycles, extra/mismatched measured identities and fingerprint invalidation.
- This is not a consent session, installer, package publisher, Runtime activation path or process sandbox. No package is acquired/installed and no Custom Node is imported/executed. Developer-local validation is pending; no PASS is claimed.

## 2026-12-12 — ADR-146 ComfyUI UMRP and host-isolation audit

- Audited the existing candidate-bound Runtime consent, durable operation manager, Manifest v2 installer, Registry and activation/rollback ownership; the current installer is not a generic arbitrary Python package installer.
- Confirmed the Runtime Extension Host's concrete Wasmtime sandbox is WebAssembly-specific and does not isolate Python Custom Nodes.
- Upstream ComfyUI's local-server threat model trusts anyone with the URL; loopback and origin checks do not provide MYAGENT process authentication. The `--offline` flag is not a server-side Python network sandbox, and whitelisted Custom Nodes may execute `prestartup_script.py`.
- macOS child processes inherit the parent's App Sandbox; a distinct entitlement boundary requires a helper/XPC design. ADR-104 Darwin hard per-process memory isolation remains open.
- No package installation, Custom Node execution, process launch or Driver registration was added. The next code batch is gated on an explicit UMRP package-set lifecycle mapping and accepted macOS helper/XPC isolation design.
- Detailed audit and upstream references: `docs/protocols/COMFYUI_MANAGED_WORKFLOW_AND_NODE_CONTRACT.md` §11.1 and UVG-01 increment 7.

## 2026-12-12 — ADR-146 ComfyUI verified node-package inventory focused validation PASS

- Developer-reported macOS focused ComfyUI suite passed **80/80 tests**; scoped Ruff reported **All checks passed!**; targeted compileall and repository-root `git diff --check 9d6c554db8f7527e21ea4991b305fce3e13277cf..HEAD` completed without diagnostics.
- The package verifier checks exact approved package/dependency closures and measured file inventories/digests beneath the configured MYAGENT-owned store. Regressions cover nested inventory, tampering, missing/extra files, symlinks, hard links, dependency closure and catalog integration.
- This accepts the focused source-validation gate only. It does not validate package acquisition/installation, Custom Node import/execution, process isolation, ComfyUI process/API execution, Driver registration or model-backed inference. Production package/template records remain empty; ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.
- The local command transcript did not include `git rev-parse HEAD`; GitHub `main` at documentation time was `0a862006f0a68f03d477e037b3251d91cd9cfbc2`. Exact local checkout SHA was therefore not independently echoed. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-12-12 — ADR-146 immutable node/workflow catalog foundations (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `backend/agent/inference/comfyui_catalog.py` with immutable node-package records, exact source revision/license/provenance, file inventory and dependency fingerprints, declared capabilities, reviewed node schemas, revocation state and prestartup-script policy.
- Added exact template-required package/dependency fingerprint resolution and live schema comparison; raw discovery is not authorization.
- Added versioned application-owned workflow templates with exact parameter binding and deterministic template fingerprints; the compiler includes the template fingerprint in the canonical workflow fingerprint.
- Added a composed workflow catalog that resolves node admissions and templates together, requires exact installed package IDs/versions/fingerprints across the dependency closure, and binds combined catalog/review-policy identity into the compiled graph fingerprint.
- Added 19 regressions in `backend/tests/test_comfyui_catalog.py` for package/schema binding, dependency closure, policy/revocation, prestartup scripts, path traversal, template version/parameter handling and graph fingerprint binding.
- Source commits include `64d1ab6acd93678830f3e822d874ec34457eab9e`, `55d3f14796bceecb7dc8bfec503f56030fce4cf5`, `0bacabd7a37b60b6d0cfa42cdf9d6cc6614538cd`, `0c3feccc6e7073a607317f6124881a96da3d00a7`, `8c488b656a4e7dcad51cf5ad95e37d629dde154a`, `4f1a6c6a2d5f46dcfd3d0a0321cdb229e2f87342`, `eb6267bca2c5cf1567feb2a300d938b2c976c8b6`, `00f9dd8fa518af54842a0fd19040bf4b2b261b54`, `ea6cf8f15b3aa18f58f80f050ade2eb37e273f32`, `e6d8d602ae794a7d5fcec1b125aa3c094ce6c042` and `f81d189b4dbfd2826c1c590bd9ad8019c1b10be2`, `cfac84af96737621b1713c17393430cd8473b63b`, `ef05c7f4f20345f1aa37f8d919089376a6173b8e`, `dbf2615806a88f92d17e686aa49cf688c16bbc49`, `a25a4f3171954c27cfdf8fe6c8d2bc4d36cb1503`, `8e1d8572d1656d26fdc27fcd9c33217e3216ae38`, `e30a972a192bf1c2434c7ef4fb8f3f41f389c2cf` and `eb6eaa650ceb77c5102b175ac918c352868c3125`, `72f60ae209e2b271d09b5766ec2a4c7918bf7cb8`, `fad6dcdd7c4984e7b10609e7105260f23905ce06`, `41df1c30e69a59b8d3aebd22d8a891042858f859`, `c7cdf4c6c477951a4915fb84a4b55be63bcf05b9`, `d3efbbc86e8e58fa26a237d2de940ee9f7451290`, `ffd351748b5c165c92633872a54d0b75b6544387`, `ab0013f9f89d142d31ff3f76ce635f8f146aa51e`, `f4655650d321cb4b8c148b2693d5cd75b70255ca` and `1d9933ab34f8a916d41e4241f61d172c2aedee01` and `a4a7e14eaeb8a17aa5113afc730716fb5e2d8a09`.
- No production node-package/template entries are populated. No package verifier, installer, process sandbox, Custom Node execution or Driver registration is enabled. ComfyUI video remains unavailable.
- The new source/tests have not been run locally. No PASS is claimed for this increment.

## 2026-12-12 — ADR-146 managed COMBO model-path support (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Extended explicitly admitted path-bearing sockets to support both STRING and COMBO declarations.
- Managed COMBO model-loader inputs still require resolver-issued references; the resolved namespace-relative filename must exactly match the admitted live option list.
- Added regression coverage for a verified model artifact flowing through a COMBO loader and for rejection when its filename is absent from the admitted options.
- Source commit: `7bb10d588d6d84758d4b85b02d548eee5dadb385`; regression commit: `159d2c2d4f505d2cec5d1277adad8dad652ecb1f`.
- Local validation is pending; no ComfyUI image/video Driver or support claim is introduced.

## 2026-12-12 — ADR-146 ComfyUI socket-schema hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Extended read-only `/object_info` discovery to retain bounded canonical required/optional input schema metadata, ordered COMBO options and numeric defaults/bounds/steps.
- Rejected malformed/non-finite metadata, invalid numeric ranges/steps, misaligned defaults, duplicate COMBO options and COMBO defaults outside the declared option set.
- Extended application-owned node admissions and workflow compilation to require exact full-schema equality, enforce numeric min/max/step and COMBO membership, and bind per-node schema fingerprints into the canonical workflow fingerprint.
- Added API/compiler regressions for metadata parsing, malformed schemas, bounds/step enforcement, COMBO membership and schema drift.
- Source and regression commits are recorded in `docs/history/VALIDATION_LOG.md`.
- The subsequent ADR-146 socket-schema hardening source increment is committed but not yet locally validated. It preserves bounded per-socket configuration/COMBO metadata, enforces numeric min/max/step and exact COMBO values, compares full admitted schemas and binds node-schema fingerprints into the canonical workflow fingerprint. No ComfyUI image/video Driver is registered; video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`.
- No Driver registration or production image/video support is claimed.

## 2026-12-12 — ComfyUI resolver lint correction (FOCUSED VALIDATION PASS)

Removed a redundant catch-and-immediately-reraise block flagged by Ruff TRY203 in the managed artifact resolver. The symlink metadata check still runs after an open failure and its typed rejection continues to propagate. Source commit: `10dbb67039a2e51fd005042efd9e75f718fd53b0`. Developer-reported local validation on `ca98a79704f3fc46f6535d409bbd10b9514386ea`: 46 focused ComfyUI tests passed; scoped Ruff reported `All checks passed!`; targeted compileall and root `git diff --check` completed without diagnostics. The later socket-schema increment remains pending.

## 2026-12-12 — ADR-146 ComfyUI Batch F managed artifact resolver correction

- Corrected missing-reference classification and rejected unrelated extra inventory records separately from malformed/duplicate reference sets.
- Added portable symlink classification before descriptor-relative no-follow opens; retained `O_NOFOLLOW`, file-descriptor hashing and identity checks.
- Added regression coverage for extraneous inventory records.
- Corrected the ComfyUI contract wording and removed reported trailing whitespace from the Batch F validation record.
- Developer-local rerun is pending; no corrected-source validation PASS is claimed.

## 2026-12-12 — ADR-144 Batch F / UVG-08 ComfyUI video blocked decision

- Added `docs/roadmap/UVG-08_COMFYUI_VIDEO_DRIVER_BLOCKED_DECISION.md` as the explicit UVG-08 alternative deliverable.
- ComfyUI video remains unavailable with `VIDEO_DRIVER_NOT_REGISTERED`; no ComfyUI video Driver or production code was added.
- Recorded exact missing prerequisites: pinned video API/workflow, MYAGENT-owned node allowlist, model artifact manifest, signed Runtime closure/probes, restricted local execution boundary, video output/provenance contract and adversarial acceptance.
- Preserved the existing Linux x86_64 CUDA Safetensors T2I adapter and Wan/CogVideoX paths unchanged.
- Documentation-only batch; no local test PASS or production video qualification is claimed.

## 2026-12-12 — ADR-144 Batch E CogVideoX API lifecycle regression

Added a positive API regression covering exact preflight fingerprints, application-owned Driver dispatch, request/conversation-owned transient MP4 asset creation and retrieval, terminal progress completion, and bounded adapter arguments. Uses a deterministic adapter fixture only; real Diffusers/CUDA inference remains unvalidated. Local validation pending. Source commit: `8986d1253a86b02e5aa7d9382be46367f805d009`.

## 2026-12-12 — ADR-144 Batch E Provider inventory fallback exception-boundary correction

- Replaced the broad Provider-list inventory except Exception with a narrow HTTP 503 fallback.
- Non-503 HTTP failures and unexpected runtime/programming exceptions now propagate rather than being hidden by a successful degraded Provider-list response.
- Added API regressions for expected 503 fallback, non-503 HTTP propagation and unexpected exception propagation.
- Implementation commit: 403afc531003bfbb1e5a1613c68edb30ceebfe8b; regression-test commit: 2acf680cf19f390eb644223bc0b0edc6b6f4cf78.
- Local Backend validation is pending; see docs/history/VALIDATION_LOG.md. No validation PASS or production qualification is claimed.

## 2026-12-12 — ADR-144 Batch E CogVideoX Provider/readiness/Chat bridge source implementation

- Provider-store schema v2 persists application-owned Driver identity and retains v1 legacy compatibility.
- Backend Provider projection and read-only readiness expose the CogVideoX package/Runtime state, generic preflight descriptor and exact model/Runtime fingerprints.
- Flutter Chat can select the CogVideoX Driver candidate, render the shared descriptor-driven preflight and dispatch through the dedicated CogVideoX endpoint.
- Dispatch revalidates the exact model and signed Runtime fingerprints; drift blocks execution and requires renewed user confirmation.
- Wan routing and its existing profile remain unchanged. No Runtime provisioning/activation or production CogVideoX qualification is introduced.
- Source commit: `0615a77fe914db91c35a55df4c820d3d5d5ef533`. Local Backend/Flutter validation is pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-12-12 — ADR-144 Batch E CogVideoX API integration validated

- Developer-reported focused Backend selection passed **86/86 tests** (2.606s; `OK`) on API integration revision `c74547b5d345263af34e29c576f25bca64983a33`.
- Targeted compileall and `git diff --check` completed without diagnostics.
- Scoped Ruff initially caught one import-order issue; commit `67ece9542098eef5ca0e138dc4bfe0804356646d` fixes it, and the rerun reported **All checks passed!**
- The separate CogVideoX Backend generation endpoint and Provider package-validation path are now focused-source validated. Chat frontend/UI invocation remains unimplemented.
- Batch E remains PARTIAL: signed CUDA Runtime/model qualification, real inference, decoded-frame visual review and provenance acceptance remain open.
- Evidence: `docs/history/VALIDATION_LOG.md`.


## 2026-12-12 — ADR-144 Batch E CogVideoX canonical identity correction validated

- Developer-reported focused resolver suite passed **8/8** and the seven-module Backend selection passed **82/82** (2.570s; `OK`) on updated `main` HEAD `29cd99615dd1958ebca52c7a0dfc7a2365244829`.
- Scoped Ruff passed; targeted compileall completed without diagnostics.
- Accepted the canonical identity correction without relaxing the exact composite source/revision inventory pin.
- Batch E remains PARTIAL: API/Chat dispatch integration, signed CUDA Runtime/model qualification, real inference and decoded-frame visual acceptance remain open.
- Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-12-12 — ADR-144 Batch E CogVideoX canonical identity correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected the CogVideoX resolver to use the repository ID as canonical `VideoModelIdentity.model_id`; the immutable revision remains independently bound in `VideoModelIdentity.revision`.
- Retained strict inventory equality against the composite `repo_id@revision` string, so source pinning is unchanged.
- Updated the positive resolution regression to assert the canonical repository ID.
- Local rerun pending; no validation PASS claimed. API dispatch and production Runtime/model qualification remain open.

## 2026-12-11 — ADR-144 Batch E CogVideoX package resolver source slice

- Added a strict resolver for completed generic model packages that independently verifies pinned source metadata, CogVideoX T2V architecture/pipeline identity, exact package file set, SHA-256 records and a single Safetensors primary artifact.
- Added regression coverage for exact resolution, revision/architecture mismatch, ambiguous weights, digest drift, unlisted files and wrong Diffusers pipeline class.
- Local validation pending; API dispatch and Runtime/real-model qualification remain open.
- Source commits are recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-12-11 — ADR-144 Batch E CogVideoX diagnostics normalization validated

- Developer-local focused Backend unittest selection passed **74/74 tests** (2.673s; `OK`) on `8d15c00bd86de46279577b06e0cd7b934e4468b7`.
- Scoped Ruff passed; targeted compileall and root diff-check completed without diagnostics.
- The accepted scope includes CogVideoX Driver diagnostics normalization and the existing API/Chat asset response compatibility tests. API CogVideoX dispatch, exact package/Runtime qualification, real CUDA inference and visual acceptance remain open.
- Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-12-11 — ADR-144 Batch E CogVideoX diagnostics interoperability

- Normalized CogVideoX Driver diagnostics to expose the shared `output_inspection`, `duration_seconds` and `effective_settings` fields while retaining exact Driver/model/Runtime/artifact provenance.
- Added a focused regression for the diagnostics projection.
- Source commits: `87c98cf1a9cb0c7e177f256500dc4996f986b86e`, `f7e328bd942017499aa88ce7befc0f8e268d9c97`.
- Local validation pending. This does not activate CogVideoX API dispatch or qualify a production model/Runtime.

## 2026-12-11 — ADR-144 Batch E API/Chat asset response validation PASS

- Corrected `GET /api/v1/video-generation/assets/{asset_id}` to return a filename extension consistent with the retained container: MP4 uses `.mp4`, AVI uses `.avi`; unsupported media types fail closed.
- Added API regressions covering the MP4 and AVI download response, media type, body and extension.
- Developer-local focused Backend suite passed **74/74 tests** (2.627s; `OK`); scoped Ruff passed; targeted compileall and root diff-check completed without diagnostics.
- Tested source HEAD: `95b392c6303f93d1298df6ac5f56c9197044d65e`.
- This accepts the focused API/Chat asset-delivery source-validation slice only. CogVideoX request mapping/route activation, exact model/package and signed CUDA Runtime qualification, real inference and visual acceptance remain open.

## 2026-12-11 — ADR-144 Batch E CogVideoX artifact-format guard local validation PASS

- Developer-local focused suite passed **43/43 tests** (1.089s), including the non-Safetensors primary-artifact rejection regression.
- Scoped Ruff reported **All checks passed!** for the CogVideoX Driver, its tests and `backend/main.py`.
- Targeted compileall and root `git diff --check` completed without diagnostics.
- This accepts the focused Driver/composition source-validation gate for the follow-up guard; API/Chat integration, full package/Runtime qualification and real CUDA inference remain open.

## 2026-12-11 — ADR-144 Batch E CogVideoX Driver focused local validation PASS

- Developer-local focused Backend suite passed **42/42 tests** at source HEAD `9f16bf3837c9a0a5f2dfb191705da776bf5db262` (1.059s).
- Scoped Ruff reported **All checks passed!** for the CogVideoX Driver, its tests and `backend/main.py`.
- Targeted compileall completed without diagnostics.
- This accepts the baseline Driver/composition source-validation gate only. API/Chat integration, complete model package evidence, signed CUDA Runtime qualification and real inference remain open.
- A later primary-artifact `.safetensors` extension guard has its own pending local validation entry.

## 2026-12-11 — ADR-144 Batch E CogVideoX artifact-format guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- CogVideoX Driver rejects a primary artifact whose path does not end in `.safetensors`, before support matching/adapter invocation.
- Added a regression for a correctly hashed non-Safetensors primary artifact; it must fail closed without calling Diffusers.
- This validates only the extension-to-declared-format guard, not full package dependency completeness or production qualification.
- CogVideoX API/Chat integration, exact trusted model/package evidence, signed CUDA Runtime closure/probe and real inference remain open.

## 2026-12-11 — ADR-144 Batch E / UVG-07 CogVideoX Driver source slice (PARTIAL)

- Added `backend/agent/inference/cogvideox_video_driver.py`: application-owned CogVideoX Diffusers Driver with a narrow T2V/Linux x86_64 CUDA descriptor, exact Runtime identity revalidation and typed result provenance.
- Added focused Driver contract tests in `backend/tests/test_cogvideox_video_driver.py`.
- Registered the Driver in the existing single `VideoGenerationExecutionComposition`; no parallel registry or Runtime lifecycle was introduced.
- Existing offline Diffusers adapter remains the only model invocation boundary.
- Local tests, Ruff, compileall and diff-check are pending. API/Chat asset/progress integration, exact model/package and signed Runtime qualification, and real CUDA inference/decoded-frame acceptance remain open. No production support claim.

## 2026-12-11 — ADR-144 Batch D / UVG-06 focused local validation accepted

- Developer-local focused Backend unittest selection passed **115/115 tests** (2.618s; `OK`) across the Wan Driver, video-generation API, Hugging Face download task manager/API, execution contract/composition, model package, model resolution and Runtime resolution suites.
- The scoped 17-file Ruff run had one remaining `I001` in `agent/inference/hugging_face_download_tasks.py`; Ruff's exact diff identified an extra blank line. After the whitespace-only correction, the developer reran the file check and Ruff reported **All checks passed!** The other 16 scoped files had no findings.
- Developer-local `python -m compileall -q .`, `git diff --check` and `git show --check --oneline HEAD` completed without diagnostics (the last two checks were reported on the preceding source revision; the final commit is whitespace-only).
- Validation source revision: `be6bffea8352a93cf55c7de9b16ccd47875a2bf3`; final Ruff-only follow-up: `66ddf0521f36e99121b8e9cc8ff1f986546c4ce0`.
- Batch D / UVG-06 focused Backend source-validation gate is accepted. Production Runtime/Driver qualification, actual device/accelerator qualification, real model inference and full Provider/API/Chat family generalization (UVG-09) remain open. Full command evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-12-11 — ADR-144 Batch D local regression corrections (RERUN PENDING)

- Fixed the undefined UMT5 GGUF filename matcher used by Wan component provenance, discovery and exact dependency resolution.
- Imported VideoRuntimeIdentity in the Runtime compatibility resolver, matching its typed readiness projection and exact signed Runtime identity construction.
- Restored strict request payload schemas for Provider creation, component-download consent and Provider enablement, plus the legacy RUNTIME_ID compatibility alias used by the existing focused API tests.
- Corrections committed directly to main: aa96cf355aac4baa1ef38c901f949e4417cfd092, cf0faf1d47fd0673519633a3c109389cf130006e, ec3e9269633486a0a379fb93e5a2f6bee4256929.
- Initial developer-local regression run: 115 tests, 4 failures, 19 errors. The corrections have not yet been locally rerun; Batch D remains OPEN / VALIDATION PENDING.

## 2026-12-11 — ADR-144 Batch D / UVG-06 Wan Driver migration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `WanStableDiffusionCppVideoDriver` and registered it in the existing application-owned `VideoGenerationExecutionComposition`; the generation API now dispatches through the sole execution registry rather than invoking the adapter directly.
- Bound Wan primary GGUF, exact-revision VAE and pinned UMT5 sidecars to package/source manifests and downloader-written component provenance. Dependency planning checks exact repository, revision, source path, filename, size and SHA-256.
- Preserved the existing stable-diffusion.cpp adapter, serial resource/thermal scheduler, progress/cancellation path, FFmpeg conversion, output inspection and transient asset lifecycle.
- Moved model-family validation into the Wan Driver; Provider persistence now stores opaque model identities and uses generic Provider IDs. The legacy Wan registration endpoint delegates its validation to the Wan Driver pending UVG-09 generalization.
- Added typed Runtime identity to the execution contract and result. The request contains no native executable path; the application-owned Driver revalidates the exact active signed Runtime record and resolves the executable immediately before dispatch.
- The generic capabilities response does not claim CPU route qualification. Only prompt-only `text_to_video` is declared; image-to-video and accelerator backends remain unsupported.
- Source commits: `b671df81326c05bd780e3245d22e4c9a3fb814b5`, `76681461217bf220dc0707c67167bcc5013e1e91` and `9b448145d72d5425e2257632274cae95da8cf3b3`. Developer-local validation is pending. The current UMRMP inventory has no accepted video Runtime identity; no production Driver/Runtime, accelerator or real model inference is qualified.

## 2026-12-11 — UVG Batch C / ADR-144 Runtime, host and compute resolution (FOCUSED BACKEND VALIDATION PASS; PRODUCTION QUALIFICATION OPEN)

- Developer-reported macOS validation passed on exact source HEAD `2965b8e903ebe1063150cc4f74b31d6ae1ebb8e0`.
- The focused Backend unittest selection passed **117/117 tests** (4.059s; `OK`).
- Targeted Ruff reported **All checks passed!**; targeted compileall completed without diagnostics.
- Repository-root `git diff --check` and `git show --check --oneline HEAD` completed without diagnostics.
- Corrected the Metal fixture package-directory collision, narrowed expected exception handling so unexpected programming errors propagate, added regression tests, and fixed Ruff import ordering.
- The reported working tree contains generated/modified runtime data and artifacts; these were not staged or included.
- This accepts UVG-05 focused Backend source validation and, together with the prior UVG-04 PASS, the focused Batch C / ADR-144 Backend validation gate. No production Runtime/Driver, accelerator, actual device, model-family route, or real inference is qualified. Actual device selection remains `unverified`; production qualification and route migration remain open. Full evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-12-11 — UVG Batch C / ADR-144 exact video model resolution (FOCUSED BACKEND VALIDATION PASS; PRODUCTION INTEGRATION OPEN)

- Added the exact, family-neutral `VideoModelPackageResolver` and immutable component/readiness results for UVG-04.
- Binds manifest identity to trusted Backend inventory, gates on known capabilities and selected mode, resolves required/optional component roles and verifies package-root containment, regular-file/symlink status, size and SHA-256.
- Canonically resolved artifact references retain the package root; the existing execution registry revalidates them before Driver selection and blocks dispatch on artifact drift.
- Added adversarial resolution and pre-dispatch drift regression tests; stable blocked outcomes reuse ADR-144 model/component/mode reason codes, typed package-integrity failures plus canonical package-root identity drift are rejected before Driver dispatch, and non-video tasks are rejected at the resolution boundary. Requests cannot mix package-root-bound and legacy unbound artifacts.
- Developer-reported macOS focused validation at `897c0db4ab8469e2430220d6940b697f7ff6f35c`: **61/61 unittests passed**; targeted Ruff reported `All checks passed!`; targeted compileall, `git diff --check` and `git show --check` completed without diagnostics. Exact commands/results: `docs/history/VALIDATION_LOG.md`.
- No production Driver, Runtime/host/accelerator qualification, Provider/API/Chat route migration or additional model-family support is enabled. UVG-05 remains open.
---

## 2026-12-11 — UVG Batch B Backend composition local validation accepted

- Developer-local macOS focused Backend suite passed **28/28** on `a9e41e3c1f094dc77df9419ddc54a504631a59c0`.
- Targeted Ruff reported **All checks passed!**; targeted compileall, `git diff --check` and `git show --check` completed without diagnostics.
- This accepts the focused Backend composition/Driver contract source-validation gate only. No production Driver is registered, no family route is migrated and no real model inference or Runtime/host qualification is claimed.
- Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — UVG Batch B explicit Backend Driver composition

- Added `VideoGenerationExecutionComposition` as the application-owned lifecycle wrapper around the sole `VideoGenerationExecutionRegistry`.
- `backend/main.py` now creates one shared registry, exposes a trusted pre-lifespan `register_video_generation_driver()` hook, and seals Driver registration when FastAPI lifespan starts.
- Added focused composition tests for stable registry identity, duplicate registration rejection and post-startup registration rejection.
- No production Driver was added; no Wan/CogVideoX/ComfyUI route or API/Provider/Chat path was migrated. Local validation remains pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-11 — Universal video ADR numbering correction and Batch B audit

- Applied the project-owner-approved numbering: ADR-144 is Universal Video Model-Family Driver Architecture; the existing resource-aware scheduling decision and stage-planning amendment are preserved as ADR-145.
- Added separate architecture records for ADR-144 and ADR-145 and updated the architecture index, system architecture, Runtime contract, UVG roadmap, project context and source reconciliation references.
- Audited UVG-03 against its own acceptance criteria. The Driver descriptor/registry/provenance/observability source slice is locally validated, but explicit Backend application-composition registration is absent; Batch B remains PARTIAL.
- Validation evidence and the exact boundary are recorded in docs/history/VALIDATION_LOG.md. Documentation changes still require local root diff-check.

## 2026-12-11 — Computer Use bounded observation authorization diagnostics (LOCAL VALIDATION PENDING)

- Added the missing stable TaskPostconditionManifest authorization codes to the trusted Tool handler error allowlist, preserving safe reasons such as `task_target_manifest_not_authorizing` rather than returning the generic `tool_call_rejected`.
- Added a handler regression proving that an unverifiable/empty manifest is rejected before AX observation and retains its bounded error code, plus allowlist coverage for every resolver authorization code.
- Security behavior is unchanged: no target is authorized, no AX observation occurs for an unverifiable task, and no OCR/Action/execution permission is introduced.
- Source/test commit: `022cbdcf340ab39ec5b227c7bcb318b632762f9f`.
- Developer-local pytest, Ruff, compileall and root diff-check are pending; no validation PASS is claimed.

## 2026-12-11 — UVG Batch B Driver identity observability correction (LOCAL VALIDATION PENDING)

- Added `driver_id` as a dedicated optional, validated field on `VideoRuntimeEvent` and `emit_video_runtime_event`, preserving the selected Driver identity without widening the bounded attribute allowlist.
- Added observability regression coverage for Driver ID preservation and invalid identifiers; strengthened the registry lifecycle test to assert the same Driver ID on dispatch and completion events.
- Removed trailing whitespace from the execution contract and documented the event identity field. No production Driver composition or route migration is introduced.
- Source commits: `074a1be6ea3f5c1652dad9c5f7fe8e3aac27ae7b`, `450af2b0b3bc81f51cd1e5bfd0294c10b8a61a35`, `27f0f3c9f532c2414c38f1355bf3ceef3996ab5b`, `7c6cc913762a9cd6881b27d4b721fd91a7214da4`, `88c7610d2056afc513ad197962800b4bad3a570a`.
- Developer-local unittest, Ruff, compileall and root diff-check are not executable from this GitHub edit session; rerun remains required. No validation PASS is claimed.

## 2026-12-11 — UVG Batch B: family-neutral Driver declaration and registry composition (LOCAL VALIDATION PENDING)

- Extended the existing single `VideoGenerationExecutionRegistry`; no parallel registry was introduced.
- Added immutable application-owned `VideoGenerationDriverDescriptor` declarations for unique Driver ID, exact Runtime ID, architecture, task, mode, artifact format/role set, accepted parameter names and exact host targets.
- Changed registry identity from Runtime ID to Driver ID, allowing disjoint Drivers to share a Runtime; duplicate IDs and ambiguous request matches fail closed.
- Added deterministic descriptor matching before the Driver's side-effect-free `supports` check; dispatch remains one-shot with no retry or fallback.
- Bound result acceptance to exact Driver ID, Runtime/model identity, host target and deterministic artifact role/size/digest fingerprint.
- Added regressions for duplicate registration, multiple disjoint Drivers sharing one Runtime, ambiguous matches, registration-time descriptor snapshots, host/parameter mismatch and result-provenance drift; updated cross-model fixture Drivers to declare descriptors.
- No production Driver composition, Wan/CogVideoX route migration, Provider/API/Chat behavior or new family support is enabled. Developer-local validation is pending; no PASS is claimed.

## 2026-12-11 — UVG Batch A: canonical video package/capability foundation (LOCAL VALIDATION PENDING)

- Reconciled the active video registration, API, execution contract, Wan adapter, CogVideoX adapter, ComfyUI adapter, cross-family fixtures and Desktop selection/preflight sources in `docs/roadmap/UVG-01_SOURCE_RECONCILIATION.md`.
- Added the immutable v1 video model-package manifest, strict parser, exact package-relative artifact verification, explicit capability states, bounded parameter/range descriptors and deterministic manifest fingerprint.
- Added the v1 JSON Schema and focused Backend unittest coverage for schema/version rejection, unknown/duplicate fields, artifact-role/path/symlink/digest/size checks, optional artifacts and fingerprint determinism.
- Renumbered the universal video model-family Driver architecture decision to ADR-145 because ADR-144 is already used by the resource-aware scheduling decision. Existing ADR-144 scheduling references are preserved.
- No Provider/API/Chat production route, Runtime lifecycle or model-family support claim changed. Local validation remains pending; no PASS is claimed.

## 2026-12-11 — CU-J.2 local OCR integration status reconciliation

- Reconciled the CU-J.2 roadmap with the current implementation: distinct local OCR consent, Operation-bound authenticated route, one-shot evidence claim, bounded/redacted OCR projection, same-local-Ollama Desktop use and prompt-injection isolation are implemented.
- Recorded existing developer-reported Backend evidence (118 tests + 25 subtests, Ruff, targeted compileall and root diff-check) and Desktop evidence (138 focused native-inference tests / 870 full Flutter tests on the reported revision; separate prompt-hardening run: 50 focused and 869 full-suite tests).
- These results are tied to their reported revisions and are not represented as a validation run against current main HEAD.
- Still open: macOS Apple Vision SDK/runtime type-check, non-sensitive OCR smoke and end-to-end Desktop/Backend acceptance. CU-J.2 remains PARTIAL; no runtime PASS is claimed.

See docs/roadmap/CU-J_VISION_AND_INPUT_ORCHESTRATION.md, docs/computer-use/CU-J2_LOCAL_OCR_IMPLEMENTATION.md and docs/history/VALIDATION_LOG.md.

---

## 2026-12-11 — Runtime resolver compile correction

- Replaced an invalid `const RegExp` local with `final` so the Dart library can compile.
- Removed unused downloaded-model ID snapshot and filtering locals.
- Developer-reported focused test failed before test execution; analyzer reported compile errors and 183 total issues. Local rerun remains pending; no PASS is claimed.

## 2026-12-10 — macOS PyInstaller FFmpeg Mach-O preservation (SOURCE COMMITTED; LOCAL BUILD VALIDATION PENDING)

Developer-provided macOS arm64 evidence isolated the packaged FFmpeg digest mismatch to PyInstaller's Mach-O processing: the source wheel executable was 52,070,376 bytes with SHA-256 `591260c945d0eef150e3bf82b0ef988bd36a9cecc18ff05d6679617159f0a95e`; the collected output was 51,767,824 bytes with SHA-256 `680401726d18226a9ec60fb4a664968b8659945903fc96f6d933a7a101d1b324`. The output also had a rewritten Mach-O identifier and CodeDirectory. The packaging script now validates the wheel-provided source executable before PyInstaller, restores that exact executable after collection, and requires byte-for-byte equality plus the existing pinned SHA-256 check. Runtime integrity enforcement is unchanged.

Source commit: `adf04a937269db710f655c43ebdce660f1ce4b33`. Developer-local macOS Debug build, packaged FFmpeg digest verification, runtime encoder smoke and full app launch remain pending. No PASS is claimed.

## 2026-12-10 — Video progress semantics test API correction

- Corrected the Widget regression to read container and excludeSemantics from the Semantics widget instead of SemanticsProperties.
- Production widget behavior is unchanged; the progress label and accessibility configuration assertions remain in place.
- Test commit: 8dd23c5dae13671fa8d5fccfb2bdf02f5c418859.
- Local focused Flutter test rerun is pending; no validation PASS is claimed.

---

## 2026-12-10 — Desktop video progress semantics test teardown correction

Updated the conversation timeline regression to inspect the explicit video-frame `Semantics` widget properties directly, rather than creating a `SemanticsHandle` and querying the generated semantics tree. This verifies the exact progress label and container configuration without leaking a handle at test teardown. Test commit: `3fcada1f35bbf6a6269bfaf82b99e869be2883f7`. Focused local Flutter rerun pending.

---

## 2026-12-10 — H.264 limited-range pixel-format normalization

- Normalized H.264 transcoding output to limited-range TV using the scale filter and explicit output color-range metadata, preventing full-range MJPEG source frames from being reported as yuvj420p in MP4.
- Added a focused target-argument regression; real macOS arm64 FFmpeg smoke and local validation remain pending.

## 2026-12-10 — Responsive video preflight panel layout

- Replaced the fixed 460 px form viewport with a height derived from the panel's available constraints, reserving vertical space for the header and action row.
- Kept the profile form independently scrollable and Cancel/Confirm in the fixed action area.
- Added bounded 760 × 560 viewport regressions for Cancel and Confirm and asserted that layout produces no rendering exception.
- Local Flutter widget tests and analyzer have not been run in this environment; no validation PASS is claimed.

## 2026-12-10 — Managed multi-format video output (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added MP4/H.264 8-bit (default), MP4/H.265 Main10 10-bit and AVI/MJPEG 8-bit output choices.
- Added strict container/codec pairing validation, inline Chat controls, request payload propagation and MP4/AVI Desktop asset retrieval/Save/Open.
- Added shared Backend conversion after adapter-native generation and before asset registration; validates final container, dimensions, frame count, FPS, codec profile and pixel format.
- Pinned imageio-ffmpeg 0.8.1 / FFmpeg 9.0 for macOS arm64, verifies binary digest/version/encoder availability, bundles it in the PyInstaller Backend, and applies timeout, thread budget, cancellation and cleanup.
- Added focused contract tests and macOS real-encoder smoke coverage. No local test/analyzer/packaged-app PASS is claimed.
- Release/legal gate remains open: upstream macOS binary checksum/signature is not published, and FFmpeg build license/source obligations require review.

## 2026-12-10 — Desktop inline video preflight analyzer fix

- Moved inline video preflight panel construction and stateful callbacks out of the AgentHome StatelessWidget and into the owning parent State; passed the optional panel widget into AgentHome for layout placement.
- Corrected the async return type of the video preflight widget-test mount helper.
- Source commit: 39dd778c22a2c6c15c028d0762f945fe7a209caa; test commit: e40faf7e5ac3a2c856f2b07253f74aab43752f7f.
- Local focused widget-test and analyzer rerun pending.



## 2026-12-10 — Video generation live progress and themed Chat animation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added bounded streaming parsing of explicit Wan CLI step counters and request-owned Backend progress records/API.
- Added exact request/conversation ownership checks for progress reads and bounded retention/expiry.
- Added Desktop polling and a video-specific dot-matrix palette that transitions every three seconds; image-generation visuals remain unchanged.
- Added focused regression source for adapter step parsing, progress ownership and Chat video loading/percentage.
- Local Backend/Flutter tests, Ruff, compileall, analyzer and macOS visual QA have not been run; no validation PASS is claimed.
- Branch: `feat/video-generation-live-progress-animation`.
## 2026-12-10 — CU-J.2 private helper source validation accepted

- Developer-local focused Backend pytest: **118 passed, 25 subtests passed** in 3.72s.
- Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics.
- One non-failing AnyIO `CallSpec2` deprecation warning was emitted.
- The checkout was fast-forwarded to abbreviated revision `e0d65cacb`; no full local HEAD SHA was included.
- This accepts the focused Backend source/regression slice, including private OCR helper cwd isolation. macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance remain open; CU-J.2 remains partial.
- Full evidence and commands: `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — CU-J.2 Swift helper working-directory isolation (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The fixed Apple Vision helper now runs with the private per-invocation temporary directory as its working directory instead of inheriting the Backend process's current working directory. The helper script path is converted to an absolute path at service construction so the invocation remains valid after changing cwd. The evidence image remains inside the same private directory with mode 0600 and is removed when the invocation exits.

Added a regression assertion that the managed process receives an absolute helper path and uses the evidence file's private temporary directory as cwd. This narrows ambient working-directory coupling without changing the ProcessManager API, OCR consent, evidence ownership, timeout/cancellation, output limits, untrusted-observation semantics or AX-only locator authority.

Source commit: `f026f8d6de2f10a619e7d2d0013f5079c998e625`; regression commit: `9fe40da8c1a3f97098a389166cec8a1d84b63636`. Local validation is pending. macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend acceptance remain open; CU-J.2 remains **PARTIAL**.

## 2026-12-10 — CU-J.2 ProcessManager output-truncation contract (LOCAL SOURCE VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

The ProcessResult output-truncation contract and LocalOCR fail-closed integration regression passed developer-reported local validation: **118 pytest tests + 25 subtests**; Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics. One non-failing AnyIO/pytest `CallSpec2` deprecation warning was emitted. The supplied output did not include the tested local HEAD SHA. This accepts the focused Backend source/regression slice only; non-sensitive macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance remain open. CU-J.2 remains **PARTIAL**.
## 2026-12-10 — CU-J.2 Backend UTF-8 byte-budget validation accepted

- Developer-local focused Backend pytest: **92 passed, 25 subtests passed**.
- Targeted Ruff passed; targeted compileall and repository-root diff-check completed without diagnostics.
- One non-failing AnyIO/pytest `CallSpec2` deprecation warning was emitted.
- This accepts the UTF-8 byte-budget source/regression validation only. macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance remain open; CU-J.2 remains partial.
- Full evidence and exact commands: `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — CU-J.2 UTF-8 OCR budget parity and Desktop validation

- Backend OCR normalization now enforces the 32 KiB joined-text budget in UTF-8 bytes, including newline separators, matching Desktop behavior.
- Added multibyte over-budget and exact 32 KiB acceptance regression cases.
- Source commits: `72b66847842133a27fd26ce2b301b56cf44e98e7`, `45beb49d01963cde6585b1f457fa1f6aec8e1b7a`; test commit: `c0ad15ed7ddc9f79acebd1b8ae21eb14d30f153c`.
- Developer-reported Desktop validation after pull to `2cf615c22eaf4fd1e2073552fc5f9cfd2b9d12b8`: focused native inference **138 passed**, full Flutter suite **870 passed**, analyzer **176 info-level findings** with no warning/error reported.
- Backend validation for the new byte-budget slice is pending. macOS Apple Vision runtime smoke and Desktop/Backend end-to-end acceptance remain open; CU-J.2 remains partial.


## 2026-12-10 — CU-J.2 UTF-8 byte-budget enforcement (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

- Desktop local OCR input and aggregate prompt budgets now use UTF-8 byte counts, aligning with Backend byte limits for multibyte text.
- Added a regression for over-limit and exact-boundary four-byte Unicode input.
- No changes to consent, evidence ownership, untrusted OCR classification, AX locator authority or Action execution.
- Implementation: `557dc9de8fa61e352293808960283990dfb6edc2`; regression: `76ca5b392ff09cdd45259b05b672e7b6dec58fbf`.
- Local Flutter validation remains pending; macOS runtime and end-to-end integration gates remain open. Formatting is not an acceptance gate.

## 2026-12-10 — CU-J.2 Desktop OCR prompt-injection boundary hardening (FOCUSED TESTS PASS; RUNTIME ACCEPTANCE OPEN)

The Desktop target-resolution prompt no longer appends OCR text as raw free-form prose. `NativeInferenceService.buildComputerUseOperationActionPrompt` accepts bounded OCR text separately, caps it at 32 KiB, JSON-encodes it with explicit `untrusted_observation` / `local_apple_vision` provenance, and places it in a delimited data section. Prompt instructions prohibit treating OCR as instructions or authorization; OCR may only corroborate labels, while actionable locators must be selected exclusively from fresh AX evidence. If the complete prompt would exceed 100,000 bytes, the OCR supplement is omitted and the AX prompt remains intact.

Desktop local validation was developer-reported after fast-forward pull to `b8493d9b4d06e44b0b0baaa7b48d1ce00a184d77`:
- `flutter test test/native_inference_service_test.dart`: **137 tests passed**.
- `flutter test test/computer_use_operation_service_test.dart test/widgets/conversation_timeline_test.dart`: **50 tests passed**.
- `flutter test`: **869 tests passed**.
- `flutter analyze`: completed with **176 info-level issues** and no reported warning/error.
- `dart format --output=none --set-exit-if-changed ...`: reported all three target files as `Changed`; this is a formatting-check failure/pending item, not a formatting PASS. Because `--output=none` was used, this command did not modify those files.

The focused/full Flutter test gate is accepted for the pulled revision. Non-sensitive macOS Apple Vision SDK/runtime smoke and end-to-end Desktop/Backend integration acceptance remain open; CU-J.2 remains **partial**.

## 2026-12-10 — VG-02.E focused local validation accepted

- Developer-reported local Ruff passed: `All checks passed!`.
- All **23 focused unittests** passed (`Ran 23 tests in 1.028s`, `OK`).
- Targeted compileall completed without diagnostics.
- Repository-root `git diff --check b23608f1e6d26adb9ebedf3380be9f7703a12c90..HEAD` completed without diagnostics.
- Validation was run after fast-forward pull to `fe9acd255731cda9df4733cef9462e69245967c9`; the focused contract/fixture validation gate is accepted.
- This does not establish real model-backed inference, visual quality, MP4 frame decode or hardware/resource acceptance; those gates remain open. Full evidence: `docs/history/VALIDATION_LOG.md`; milestone: `docs/roadmap/VG-02E_CROSS_MODEL_ACCEPTANCE.md`.

## 2026-12-10 — VG-02.E fixture constructor correction

- Corrected the remaining cross-model rejection fixture to supply its required model identity and exact artifact manifest after the fixture-driver contract was tightened (commit `6f8408420f92cf1435390535f57a3e19db31a8e2`).
- The subsequent developer-local rerun passed all 23 focused unittests, Ruff, compileall and repository-root diff-check. See the accepted validation record above.

## 2026-12-10 — VG-02.E exact model and artifact manifest enforcement in acceptance fixtures

- Strengthened fixture-driver matching to require the complete canonical model identity, including revision and model fingerprint, and the exact sorted artifact role/SHA-256 manifest.
- Added separate Wan primary-model, VAE and UMT5 fixture artifacts and an independent CogVideoX model fixture.
- Added negative regressions for wrong model revision, wrong fingerprint, a missing Wan sidecar and an incorrect sidecar digest; all must fail before driver execution.
- Follow-up test commit: `523176324e57fec8b8957c9a000fd8b583ca6e97`.
- This is test-contract hardening only. Production Runtime registration, model adapters, Chat routing and accelerator eligibility are unchanged.
- Local Ruff, focused unittests, compileall and repository-root diff-check are pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-10 — VG-02.E focused local validation update

- Developer-reported macOS Ruff check passed for the cross-model regression, execution contract and benchmark framework: `All checks passed!`.
- The focused unittest command passed **22 tests** (`Ran 22 tests in 1.028s`, `OK`).
- Targeted compileall completed without diagnostics.
- Repository-root `git diff --check <BASE_SHA>..HEAD` has not yet been reported; the complete local validation gate remains partial.
- Fixture tests do not establish real model-backed inference, visual quality or hardware/resource acceptance; those gates remain open.
- Full evidence: `docs/history/VALIDATION_LOG.md`; milestone: `docs/roadmap/VG-02E_CROSS_MODEL_ACCEPTANCE.md`.

## 2026-12-10 — VG-02.E cross-model acceptance contract matrix

- Added a fixture-based regression matrix for Wan 2.2 TI2V and CogVideoX T2V through the neutral execution registry and benchmark ledger.
- Verified by test design: exact model/Runtime/artifact-format/host tuple selection, one-shot execution, result provenance, separate subject/host evidence and cross-host comparison rejection. Developer-local execution has not yet been run.
- Added explicit candidate boundaries and separate real-model, output-inspection, human-review and hardware acceptance gates. No production model/host/Chat route was enabled.
- Real model-backed inference and visual/hardware acceptance remain open. Local Ruff, focused unittest, compileall and root diff-check are pending.
- Regression: `backend/tests/test_video_cross_model_acceptance.py`; roadmap: `docs/roadmap/VG-02E_CROSS_MODEL_ACCEPTANCE.md`; contract: `docs/protocols/VIDEO_CROSS_MODEL_ACCEPTANCE_CONTRACT.md`.

## 2026-12-10 — VG-02.D focused local validation accepted

- Developer-local Ruff passed on all 11 targeted implementation/API/test files.
- All 62 focused unittests passed. The Wan one-second deadline message was non-failing; the suite ended with `OK`.
- Targeted compileall and repository-root `git diff --check e521bd0d27c5df237ccba6da251d708c46b7dda7..HEAD` completed without diagnostics.
- Validation was performed after fast-forward pull to local revision `51d6c2335`. VG-02.D's focused source/regression validation is accepted; MP4 frame decoding, visual quality and real model/hardware acceptance remain out of scope.

## 2026-12-10 — VG-02.D second validation follow-up (REVALIDATION PENDING)

- Corrected the remaining escaped-byte FullBox fixture in the Diffusers adapter tests and removed blank separators between first-party imports in the Diffusers and Wan adapters.
- Developer-local second run: Ruff still reported 2 import-order findings and the focused 62-test suite reported 1 MP4 fixture error; compileall and root diff-check completed without diagnostics. These results predate the latest corrections. Local rerun remains pending; no PASS is claimed.
- Correction commits: `fcd5678b7f5944ae5159e99ab3d9086c0ee5db73`, `95752adc18015e86ad7ad251c0ad55aebe81b8f0`, `107f220893e93f4c9f0b93d9fa94bbf78f7fd70d`.

## 2026-12-10 — VG-02.D local validation correction (REVALIDATION PENDING)

- Corrected the MP4 test fixtures to emit actual binary zero bytes, fixing the malformed movie/media time headers and the transient MP4 `ftyp` signature used by the tests.
- Reordered the Diffusers and Wan adapter imports to satisfy Ruff without changing runtime behavior.
- Developer-local first run: Ruff reported 2 import-order findings; focused unittest ran 62 tests with 3 errors and 1 failure; compileall and root diff-check completed without diagnostics. These results predate the corrections. Local rerun remains pending; no PASS is claimed.
- Correction commits: `b2b4237bc8a5e963731fd89aaca8a1a51f1109b5`, `d1a59fd69ca189a9b9a763e6d860e40141521f91`, `f2a20b43fab7b570b352436dd3d07b2ef851652d`, `7a885a2193751aec0d75b8932d83327fe0b299b7`, `9008ab314eaf764a7f5871030cb591e50700ac42`.

## 2026-12-10 — CU-J.2 Desktop local OCR consent test correction

- Updated the explicit Visual Capture decision regression to assert the default-off `visual_local_ocr_consent: false` field now emitted by the Operation service.
- Production consent behavior is unchanged; the test now covers the complete request contract.
- Test correction commit: `3b0d6aa9664aecaba0cca708f9afd03a8ce9c0d6`. Local focused/full Flutter rerun remains pending; the supplied run reported one failure before this correction and 182 analyzer issues.

## 2026-12-10 — VG-02.D multi-format output inspection (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a format-aware output inspector for bounded AVI/MJPEG and MP4/ISO-BMFF payloads.
- Preserved sequential JPEG frame decode and pixel diagnostics for AVI; added MP4 container, video-track, sample-count, dimensions and rational timing inspection with explicit metadata-only decode status.
- Routed the existing Wan AVI adapter through the common inspector and made the Diffusers/CogVideoX adapter validate actual MP4 metadata against requested output settings.
- Extended transient video assets to accept explicit AVI/MP4 signatures and media types without changing request/conversation ownership, TTL or quota rules.
- Extended the API inspection response schema for format and unavailable decode/pixel metrics.
- Added MP4 inspector and asset-lifecycle regression tests.
- Developer-local Ruff, focused unittest, compileall and repository-root diff-check remain pending. No PASS is claimed.
- Roadmap: `docs/roadmap/VG-02D_MULTI_FORMAT_OUTPUT_INSPECTION.md`; contract: `docs/protocols/VIDEO_OUTPUT_INSPECTION_CONTRACT.md`.

## 2026-12-10 — CU-J.2 macOS signing configuration correction

- Restored the expected default `MYAGENT_MACOS_SIGNING_IDENTITY = -` and empty Team setting in Runner's target-level AppInfo configuration.
- Included optional ignored `LocalSigning.xcconfig` at target-config scope, allowing developer-local Apple Development identity and Team values to override the local default. Team-bound App Group/XPC operation still requires a valid local signing configuration.
- Source commit: `4dbd65124430f823bdc207e444cc380cf710c9ae`.
- Developer-local Desktop rerun remains pending; the preceding Flutter test run had 2 failures and analyzer reported 182 issues.

## 2026-12-10 — VG-02.C validation-driven corrections

- Use TypeError when a benchmark metric name has an invalid runtime type.
- Make the comparison regression assert the presence of the shared frame_count metric rather than relying on an undocumented tuple position; add a focused type-validation regression.
- Developer-local Ruff, focused unittest, compileall and root diff-check reruns remain pending.

Correction commits: 617207da953711dc96a07aef8e82c50fc50ee860, 7e6da370ed8c81442c551be5b4076094e9f5b399.

## 2026-12-10 — CU-J.2 follow-up regression repair

- Restored the `first` admission receipt binding in the durable/idempotent admission test; removed the unused assignment only from the separate scope-mismatch test.
- Formatted the Operation model import to satisfy Ruff.
- Source commit: `4d303f2e9858008a22c64440d74d6da7e9a3b31c`.
- Developer-local post-repair pytest, Ruff and compileall are pending.

## 2026-12-10 — CU-J.2 Backend validation-driven correction

- Corrected the multi-application regression to assert the canonical exactly-one-application Operation invariant at construction, while preserving the negative local-capture-consent approval case.
- Resolved approval-store Ruff findings with `datetime.UTC`, `ClassVar`, and type-appropriate `TypeError`; cleaned test context managers and unused assignments.
- Commits: `62d7d270f10638332d6d458c8f71ca0c1a128bad`, `da9efe2713b106c45f3b2c54f32bc74c61cd11b1`, `f0951697093b4872580853a0bb925a097db46d01`.
- Developer-local post-fix pytest, Ruff and compileall are pending; no PASS is claimed.

## VG-02.C — Universal Benchmark Framework (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Implementation: `backend/agent/inference/video_benchmark_framework.py` (source commit `67170ac440f1daeb013fd715a3fcaa2ac1e7b38b`); focused regression suite `backend/tests/test_video_benchmark_framework.py` (latest test commit `0768a81c3b763924ea5eda24cc81fadb28cc43bc`). Contract: `docs/protocols/VIDEO_BENCHMARK_FRAMEWORK_CONTRACT.md`; roadmap: `docs/roadmap/VG-02C_UNIVERSAL_BENCHMARK_FRAMEWORK.md`.

The framework runs fixed repetitions sequentially through a caller-supplied trusted executor, records immutable prompt-hash/scenario/host/subject identity, validates exact Runtime/model result provenance, stores stable failure/cancellation codes, and keeps a bounded in-memory ledger. Typed metrics distinguish unavailable from zero; summaries expose min/median/max; comparisons require identical host, app commit and scenario. It does not persist data, choose models, enable accelerators, migrate Wan Chat or claim real model/hardware quality.

**Validation:** developer-local Ruff, focused unittest, compileall and root diff-check are pending. No PASS is claimed.

### VG-02.B follow-up instrumentation/test refinement

Execution-registry driver-resolution failures now emit the same stable failure event before dispatch; the focused execution-contract test asserts the dispatch/completion event sequence. Test imports were normalized. Follow-up commits: `0184f1e8ac3c04f5aa86064b4b69ce2982cacd54`, `5a092d44940c56bb19156d89d44d2796e2727d1f`, `7abb367d47085e5bc0db1d210af6a0c432e56a9f`. Developer-local Ruff, focused unittests, compileall and root diff-check remain pending.

## 2026-12-10 — VG-02.B unified Runtime observability source slice

- Added an immutable engine-neutral video Runtime event envelope with request/runtime/model correlation, stable lifecycle names, UTC timestamps, optional measured duration and allowlisted scalar attributes.
- Added a thread-safe bounded in-memory recorder with request filtering and explicit eviction accounting. Observer failures are best-effort and cannot change inference outcomes.
- Instrumented the VG-02.A execution registry for dispatch, completion, failure, timeout and cancellation without changing its one-shot/no-fallback semantics.
- Prompts, negative prompts, model paths, command arguments, raw CLI output, secrets and media bytes are excluded by schema.
- Existing Wan Chat execution remains on its current scheduler/adapter route; VG-02.6 output diagnostics remain authoritative for decoded-frame inspection. No production migration or persistent telemetry is claimed.
- Source commits: 834a2639a1aa3ba54284957405bc2584eb256390, bb0f0cb6cb4d62a43361cd92d208cdbaad510172, b23a1e4873ab6221f8eba0d02c15db8ed847405b, 7b23f6b64eb3ba9f5845130b8a408f0b9b82bba3, 56c6b71bb985b840bbb52bf71edfed51b7bef6ac. Developer-local Ruff, focused unittest, compileall and root diff-check remain pending.

## 2026-12-10 — CU-J.2 local OCR consent and Operation route integration

- Added a distinct `visual_local_ocr_consent` decision field and persisted exact `local_ocr_consent` binding; it requires separately approved one-shot Visual Capture consent.
- Added authenticated `POST /api/v1/computer-use/operations/{operation_id}/local-ocr`, with active Request/Operation, exact consent, local Provider, one-application evidence, TTL and Operation-deadline checks.
- Bound the fixed Apple Vision helper to ProcessManager Request cancellation and the Operation deadline.
- Desktop now offers a default-off local OCR consent for the original local Ollama Provider, invokes the exact evidence route, and supplies only bounded untrusted OCR text to that same local model. The image is not sent under OCR consent; local image inference remains separately consented. OCR text is ephemeral and not persisted.
- Added Backend store/API/deadline regressions and Desktop decision, transport and widget regressions.
- Latest focused source/test commit: `074df5aac671bd577da82bfd212406179cf8250b`. Developer-local Backend/Desktop validation, Swift type-check and macOS OCR smoke test are pending; no PASS is claimed.

## 2026-12-10 — CU-J.2 local OCR validation-driven fixes

- Narrowed sensitive-label matching to require end-of-line or a label colon. This prevents values such as `secret-value` from being mistaken for a second label and accidentally redacting subsequent unrelated text.
- Consolidated nested test context managers and corrected test indentation; reordered adapter imports in response to developer-reported Ruff findings.
- Commits: `576165d326fc5c5cfcd9e79c92074aa771dcf221`, `66d3fc51ee9ee6886a83cd8662c1e4bebda7c38f`, `6f947481c149bf292bb88ae62e297d7626a4d76f`, `482c5464d76e63daedb467174bda1ac27c931a91`, `74a8b9101553fe122a373450ee87b51e46752659`.
- Developer must rerun focused pytest, Ruff and compileall; no post-fix PASS is claimed. CU-J.2 remains partial pending end-to-end consent integration and macOS runtime validation.

## 2026-12-10 — VG-02.6 focused local validation accepted

- Developer-local validation on revision `482c5464d76e63daedb467174bda1ac27c931a91`: focused unittest suite **52 passed**; Ruff on all eight VG-02.6 files **passed**; targeted compileall and repository-root diff-check completed without diagnostics.
- The one-second Wan deadline message appeared in the timeout regression output, but the unittest suite completed with `OK`.
- VG-02.6 focused source/regression validation is accepted. Real Wan inference, human visual review, and M-series benchmark/hardware evidence remain open; actual backend/device selection remains unverified.

## 2026-12-10 — VG-02.6 cancellation cleanup lint correction

- Narrowed the worker cleanup exception handler to the adapter's typed StableDiffusionCppVideoError, preserving cancellation precedence and worker reaping without a blind exception catch.
- Source commit: 68af161ec700b23b86e94590b6b54c1891371abd; developer-local validation rerun pending.

## 2026-12-10 — VG-02.6 AVI frame inspection and observability source slice

- Added bounded sequential MJPEG frame decoding off the asyncio event loop; file reads and frame inspection run in a reaped worker thread, and cancellation waits for worker completion. Enforce stream start, per-frame payload size, format, dimensions, frame count and rational timing;
- Record the measured AVI read/inspection elapsed time separately from CLI generation elapsed time. report luma and per-channel RGB statistics plus blank/near-uniform visual signals without treating heuristics as perceptual-quality acceptance.
- Added typed generation diagnostics to the Backend response and transient asset metadata, including effective settings, CPU plan, unverified actual-device status, elapsed CLI time and output inspection.
- Report measured output-inspection elapsed time; explicitly report per-stage timings and peak memory as unavailable on the current monolithic CLI; avoid fabricated values. Stop logging raw CLI output and retain only bounded diagnostic categories.
- Added focused inspector, adapter, API and asset-manager regression coverage plus a fixed M-series benchmark protocol.
- Follow-up hardening distinguishes the planned CPU assignment from the unverified actual backend/device and flags fully black or white decoded frames. Follow-up commits: adapter `5aed28bdf4c93d38644d486962de95cceb83abe1`; API `d50b9840c4e768316a5c9c9e16ef190914f29671`; inspector `e8194cf38d955de0b76578961c813ff785acb4fc`; adapter test `d15b6eb67b39088807ed221680c459c1a26abe8a`; API test `d338dc4d66f6633a3c68a17b9a76cba834a1bc56`.
- Source commits: AVI inspector `5bca87d76bab0c822de3358fc7bdd5a74b0074d4`; adapter `83d8930e6e2d243b4fbbfe8aedf2b404650c2922`; API `e99f9e703a95ff6447104701617c2c03b0cba47b`; asset manager `b6c4981fced532bad3ea292287c27f02dd364e17`.
- Follow-up diagnostics commits: adapter warning `114dccd5bdc83caeb1f1c5930e422eddbf76bc86`; inspector RGB/blank-signal/format hardening `70ed6085aea4c933b5d5178307a4611991cad30c`, `926d3e57a32fb846c435944f37ca5c2110eca333`, `fa8a01b72d204abc80cd814c6f5506cb6d0b1304`, `f778ca8437fec38246374e4a9b82b18101d81cc6`; API RGB schema `8172b8006bb23be2fa529e02d70f633dcf1a4a63`.
- Follow-up regression commits: adapter `2acbfa28c1f2815f36e661506be77a11d33e0851`, `53ffa20740b684579ce87edf930749676dd9fbff`, `4110895e83dec0367cd5de22d2ba18a5f33f9e28`; inspector `3e54c0651611af08c1c792950cb536e79460570b`, `4327d24f44a7f54a3cbdf2bb206e163c56e95a28`.
- Developer-local Ruff, focused unittests, compileall and root diff-check are pending. Real Wan inference, human output review and M-series benchmark evidence remain open.

## 2026-12-10 — CU-J.2 bounded local OCR source slice

- Latest helper/test follow-ups: `503f7f7b2a4f711dadeec199d5ab5d2bf5b2b14d`, `d33ed2df18f5c8fdcb688376ffa77aff1083b3b1`, `c3c92e6c56aedb2d98b8aa44b68ddb2c1c38c113`, `78fa88a4e50b4bbee83df135ffa78702cf4bfa21`, `6edfcc23bd8a380ae497b198f35cedcba5f28ab1`.


- Added a consent-gated, read-only local OCR adapter using Apple's Vision framework through a fixed Swift helper and the existing ProcessManager.
- Reused VisualEvidenceStore PNG/pixel ceilings; bounded output lines/text/geometry; marked all OCR content as untrusted; redacted sensitive labels/adjacent values and common credential-shaped strings.
- Added focused contract/service regressions. No Action, Provider Tool or target-resolution capability was promoted.
- The new distinct `local_ocr` consent is not yet emitted by Desktop or consumed by an API route; adapter remains unconnected until that contract is integrated.
- Source/helper/test commits: `c2ba4a0028635f7f25b35b6e43fe6b60f487b78c`, `59a6aef6499c01c644470783cfa3b1d0556f3427`, `34476d0098feac90b0b2fb67fe19a9d91789a98e`. Follow-ups: `0ef3bf83d4c2e462d6ac65ac20b0ec3334d8eeb1`, `1cd388c3e220cd441e19d36f210013489156eb4a`, `cfbd88d4c823237468449382bdde135b4df3122d`, `f9331c2753739466ce7ba5f8df9370019059de8c`.
- Developer-local pytest, Ruff, compileall, Swift/macOS SDK validation and OCR smoke test remain pending; no PASS is claimed. See the CU-J roadmap and Validation Log.

## 2026-12-10 — VG-02.5 scheduler lint and diff-check corrections

- Combined the scheduler regression's nested patch/assertRaises context managers to resolve Ruff SIM117 without changing the asserted behavior.
- Removed trailing whitespace from the VG-02.5 source-commit metadata line in the Validation Log.
- Test correction commit: `841ca41a3f1c8cf29eacb9cead87fa9d7517fec3`; Validation Log correction commit: `dda59acf5355fe5cd1497abdbf15a2b765900d97`.
- Developer-local post-correction Ruff, focused unittest, compileall and repository-root diff-check remain pending. No post-correction PASS is claimed.

## 2026-12-09 — VG-02.5 resource-monitor completion race hardening

- Scheduler now gives completed in-flight memory/thermal monitor outcomes precedence over a simultaneously completed generation operation, preventing a resource-pressure error from being hidden by an operation success.
- Added a regression for the simultaneous completion race.
- Source/test commits: 86525f08706fe5173a6426f399f0dbe783d67251, a0ce859b7c2a5ccfe4b69eb959c94b19cb7e6125.
- Developer-local Ruff, focused scheduler unittest, compileall and root diff-check are pending.

## 2026-12-09 — VG-02.5 repository diff-check rerun PASS

Developer-reported root `git diff --check 9a127fb60f16e0c8d114c7f351d3589a26e69603..HEAD` completed without diagnostics. This closes the previously pending whitespace-check item for the cancellation-regression validation; exact local HEAD was not supplied. No runtime behavior changed. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-09 — CU-J.1 Ruff correction

- Corrected the reported import-order, UTC alias, Mapping import, exception-boundary lint, invalid Session exception type, nested condition, ISO-8601 UTC parsing, and test cleanup findings.
- Preserved fail-closed behavior around durable rejection-ledger lookup and best-effort Provider feedback dispatch; broad catches remain limited to those API boundaries and do not expose exception messages.
- Source/test commits: `61bbbf954a6bb7b99ec2d545d07f2b41bcf574bf`, `53efa3862c45805fc9180bea6c48083a2cc277b7`, `9705d60101f3b5b87f24d847766a14e13bc85cc5`.
- Developer-local focused pytest, Ruff, compileall and root diff-check are pending after this correction.

## 2026-12-09 — VG-02.5 adapter cancellation regression validated

Developer-reported macOS validation passed Ruff, all 12 focused stable-diffusion.cpp video adapter tests, and targeted compileall for the cancellation-cleanup regression. The root diff-check command did not execute because its base commit SHA was mistyped; corrected command is recorded in the Validation Log. No runtime behavior changed.

## 2026-12-09 — VG-02.5 process cancellation regression

Added a POSIX regression for cancellation of an active stable-diffusion.cpp CLI generation: the test verifies the CLI process exits and its request-scoped temporary directory is cleaned. This tests the existing process-group cancellation contract; no runtime behavior changed. Local validation is pending.

## 2026-12-09 — VG-02.5 execution-topology API contract validation

Developer-reported macOS validation passed: Ruff on the video-generation API and its tests, all 25 focused API unittests, targeted compileall, and repository-root diff-check from 8bf330fa5. This validates the capability contract and API regression suite only; independent stage execution, real inference and accelerator qualification remain open.

## 2026-12-09 — VG-02.5 execution topology capability disclosure

Added a strict typed execution-topology object to video capabilities, explicitly reporting the current single-process serial CLI boundary, disabled independent stage processes and durable stage artifact handoff, and generation-process-group cancellation scope. Added an API regression for the exact response. No scheduling behavior or accelerator route changed; local validation is pending.

## 2026-12-09 — VG-02.5 adapter qualification regression validation

Developer-local validation on `0b97fc33b`: adapter Ruff PASS, 11 focused unittests PASS, targeted compileall PASS and repository-root diff-check PASS. The timeout warning was an expected regression diagnostic. No real model inference or accelerator/hardware qualification is implied. Evidence is recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-12-09 — VG-02.5 adapter qualification regression coverage

Expanded stable-diffusion.cpp adapter tests to reject Metal and ANE assignments at every pipeline stage, not only model-load residency and denoising. Added fail-closed regression cases for non-tuple, incomplete, reordered and duplicate stage plans. No runtime behavior or accelerator eligibility changed. Local rerun of the expanded suite is pending.

## 2026-12-09 — VG-02.5 adapter-side accelerator rejection

The stable-diffusion.cpp video adapter now rejects caller-supplied Metal and ANE stage plans before CLI launch while the managed Runtime remains CPU-only. Added regressions for model-load parameter residency and denoising assignments. This is a fail-closed boundary correction, not accelerator enablement. Local validation is pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-09 — CU-J.0 repository diff-check passed

Developer-reported macOS rerun of the repository-root `git diff --check d9be4aa56c99821552f5e414c4744243bb440535..HEAD` returned exit code `0` with no diagnostics after pulling the latest `main`. The five documentation whitespace corrections are now locally verified. This is a diff hygiene check only; it does not imply additional code, runtime or hardware validation. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-09 — CU-J.0 Markdown whitespace correction

Developer-local planner Ruff and 15 unit tests passed; the root diff-check found trailing whitespace in CU-J.0 metadata. Replaced the affected hard-break trailing spaces with explicit Markdown backslash hard breaks in project context, source reconciliation, validation log, Session Contract and roadmap. Local diff-check rerun is pending. See `docs/history/VALIDATION_LOG.md`.



## 2026-12-09 — CU-J.0 source reconciliation and contract freeze

- Distinguished the ADR-080 Task-level Provider Tool path from the existing per-Operation Chat/Approval API. Provider Tools remain AX-only observation plus one-action launch/focus proposal; the per-Operation API already owns one-shot ScreenCaptureKit/TCC capture, VisualEvidenceStore, consented API Vision processing and Action admission/execution.
- Reconciled ADR-073 text-only default with ADR-080 Decision 7's narrow, separately consented visual path; WebView and implicit media transfer remain prohibited.
- Mapped existing AX, capture, evidence, target resolution, native input, Action catalogue, composition and regression-test owners. No active general local OCR or Logical Pointer/Input Scheduler was found.
- Corrected Operation proposal validation to reject more than one application target even with an explicit action plan, matching ADR-080. Added regression test. Source commit a5eb5d13e19136d0f246aa59bbda968c2503fbc3; test commit cb26ee1959e55639e8b875708ee4db5e83e949f2.
- Added the detailed CU-J.0 reconciliation report. No production Tool/Action allowlist was expanded. Local pytest/Ruff/compile validation is pending; no PASS is claimed.

---
## 2026-12-09 — VG-02.5 planner lint and Markdown whitespace corrections

Combined the planner regression test's nested context managers to satisfy Ruff SIM117. Replaced CU-J metadata hard-break trailing spaces with explicit Markdown hard-break escapes in the ADR, Session Contract and roadmap. Source/documentation corrections are committed on main; developer-local rerun is pending. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-09 — VG-02.5 immutable stage-plan boundary validation

- Added construction-time validation to the immutable VideoStagePlan value so invalid backend/stage identity, memory estimates, CPU thread counts and reason codes are rejected at the boundary.
- Enforced consistency between selected backend and CPU thread accounting: unavailable/accelerator stages claim zero CPU threads; CPU stages require at least one.
- Added focused planner regressions for invalid and valid stage-plan combinations.
- This is contract hardening only; independent stage execution and Metal/ANE qualification remain open. Local validation is pending.

---

## 2026-12-09 — CU-J Computer Use visual grounding and input orchestration architecture

- Compared the current ADR-080 Session/Tool/Operation path with AX observation, ScreenCaptureKit one-shot capture, VisualEvidenceStore, evidence projection, target resolution, Action descriptors and macOS native input.
- Registered ADR-139 and the normative CU-J amendment in the existing Computer Use Session Contract; no competing contract or parallel execution stack was created.
- Added the CU-J.0–CU-J.8 task roadmap covering visual evidence integration, local OCR/Vision, semantic-visual grounding, reviewed input Actions, native input completion, logical pointer scheduling, multi-step Session integration and macOS acceptance.
- Recorded the key current gaps: production proposal/catalogue remain launch/focus-only; candidate interaction descriptors are not production authorization; visual capture is one-shot and its full perception-to-action flow is not activated; no logical multi-pointer scheduler exists.
- Documentation-only registration. No source implementation, local tests, native build or live macOS/Provider acceptance is claimed.

---
## 2026-12-09 — VG-02.5 scheduler-integrated stage placement

- Connected the typed video stage planner after the request acquires the single execution slot, passes thermal admission and receives a second fresh host-memory sample immediately before planning.
- Passed the immutable plan into the stable-diffusion.cpp adapter and translated pipeline stages to the `te`, `diffusion` and `vae` module assignments; model parameter residency is separately controlled through `--params-backend`.
- Added strict CLI activation-probe requirements for `--backend` and `--params-backend`; added regression coverage for CPU-only planning, missing accelerator estimates, stage-plan handoff and missing CLI placement options.
- Explicit parameter placement disables CLI auto-fit; the adapter now intentionally omits `--auto-fit`.
- The current route remains one serial CPU-targeted CLI process. Metal/ANE and independent stage scheduling are not enabled. Local validation pending.

---
## 2026-12-09 — VG-02.5 in-flight memory guard

- Added bounded in-flight host-memory monitoring to the single-process video scheduler: five-second samples, cancellation after two consecutive valid samples below the selected profile reserve, and counter reset after recovery.
- Invalid/unavailable monitoring samples are logged once per unavailable period and do not independently cancel an active request; recovery is logged once.
- Published monitor interval and pressure sample threshold in the video capability resource-profile entries; added scheduler/API capability assertions and regressions for sustained-pressure cancellation, cleanup, slot release and transient-pressure recovery.
- CPU-core reservation and per-stage CPU/GPU placement remain unimplemented; no unverified stable-diffusion.cpp CLI flags are assumed.
- Local Ruff, focused tests and compileall for this follow-up are pending.

## 2026-12-09 — VG-02.5 validation-driven corrections

Fixed scheduler typing imports for Ruff UP035, reordered the API scheduler import group for I001, corrected macOS thermal test fixtures to contain actual newline separators, and normalized scheduler standard-library import order. Changes are committed directly to main. The developer-local rerun is pending; this is not a validation PASS.

---

## 2026-12-09 — VG-02.5 resource-aware video scheduling and Chat profiles (PARTIAL SOURCE IMPLEMENTATION; LOCAL VALIDATION PENDING)

- Added Backend resource profiles Balanced, Performance and Quiet, exposed their policy through the video capability response, and persisted the selected profile with the effective generation profile and transient video asset.
- Added one application-scoped scheduler: one active generation, bounded waiters, duplicate active/queued request rejection, queue deadlines, memory headroom checks, profile-specific generation deadlines and cancellation cleanup.
- Added a bounded macOS thermal-throttle probe. Only explicit CPU/Scheduler limits are constrained; a second sample after three seconds is required before deferring a new request. Unknown telemetry remains unknown.
- Quiet starts the fixed CLI at lower OS scheduling priority using /usr/bin/nice -n 10. All profiles retain one active process; Performance does not enable GPU/Metal.
- Chat preflight and NativeInferenceService now pass the selected resource profile to Backend.
- Known limits: in-flight host-wide memory monitoring is implemented, but configurable CPU-core reservation, per-stage CPU/GPU placement, Metal/ANE activation and real hardware benchmarks remain out of scope.
- Source and regression commits are recorded in docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md and docs/history/VALIDATION_LOG.md. Local Backend/Flutter validation is pending; no PASS is claimed.

---

## 2026-12-09 — VG-02.4 focused local validation PASS

Developer-reported local validation after commit 7f67dad7ecba5f2018f56dbecbeec033cd50cd7c: Ruff reported “All checks passed”; 44 focused Backend unittests completed with OK; compileall and repository-root git diff --check completed without diagnostics. The non-failing Wan one-second deadline diagnostic appeared within the passing unittest run and is not evidence of live model inference. This accepts the VG-02.4 focused static/API regression slice only; Metal/ANE activation, real Wan generation and full VG-02 E2E remain open.

---

## 2026-12-09 — VG-02.4 video compute-backend qualification boundary (PARTIAL)

The video capability API now uses a typed compute-backend response as a partial VG-02.4 source slice. It reports Metal host support separately from the active managed CPU Runtime, explicitly keeps Metal disabled until a trusted Metal-enabled Runtime and real Wan Metal smoke are admitted, and reports ANE as not implemented until a model-specific Core ML video adapter/artifact and measured execution evidence exist. Regression tests cover positive, negative and unknown Metal host probes. No accelerator activation or automatic fallback is claimed; local validation is pending. Source commits: API `220a2c95da4288a651dd3f7db26f04191bb8da91`, `a32e2b2e7993672773c1b26978320c472181df2d`, `8f300764b1d141d8c32975d347a5146b4a216a2e`; tests `15266d284a068840fc221f5fccca2e9ae8086d05`, `d0f479d69adcfef97fbfa06905f2180731ea34f6`, `2a89484126fd475ebd4233ccd5764d6e96b11075`.

## 2026-12-09 — VG-02.3 focused Backend validation PASS

Developer-reported local validation on `c0bb7076f5567ca0553b688799ecdce4c53baf75`: targeted Ruff passed (`All checks passed!`); the focused API/profile/adapter/asset-manager unittest selection passed **41 tests** in 4.962s; targeted compileall completed without diagnostics; and repository-root `git diff --check 2760d58ca577dc6b35fe01c023d1e385d8d8a7bd..HEAD` completed without diagnostics. The suite printed `Wan video generation exceeded its 1s deadline` while still ending `OK`; this is not evidence of real model inference. VG-02.3 focused validation is PASS; full VG-02 E2E and real Wan/device qualification remain deferred until all VG-02 work packages are implemented.

## 2026-12-09 — VG-02.3 validation-driven corrections

Replaced broad exception handling in generation-task cancellation with `asyncio.gather(..., return_exceptions=True)` so task cleanup is awaited and terminal errors are consumed. Moved NaN/Infinity CFG checks to direct Pydantic validation because the HTTP test client's strict JSON encoder rejects these values before sending a request. Removed trailing EOF whitespace from the video contract. Post-fix local validation is pending.

Commits: 904afe4d908f258cc5247847e61eb5800130842b, fdee63c4c1f754f5f602330102c60c9fd60ba16e, 836543512342ec06c62c1ce9641b0f2e77a59c48.

## 2026-12-09 — VG-02.3 typed Backend request/response contract

Video generation now uses strict bounded request fields and typed capability, effective-profile, asset and generation response schemas. The capability matrix reports managed Runtime activity separately from the registered CPU target and unverified device selection. Request cancellation awaits owned generation-task cleanup. API regressions cover numeric/type boundaries, schema-v1 defaults, capability active/inactive/unavailable state, typed successful response metadata and cancellation cleanup. Local validation is pending; full end-to-end acceptance remains deferred until VG-02 is complete.

Commits: 7d597723b8ff132214e4b1f0edd267a04c782fea, 0a6d74a0d8e971de0ee6c461c14ef5aaa7ea93a, 07af5db8052365c4e096d3c3553fe438c9a673e1, b5af6d11cf88a0ba0fca1f65e9d1d3c8101de412, ae39c3c628e6307890211b95e33a853e51a40e0c, a38a28c332ef33cb6401b5015b5db150835d8639.

## 2026-12-09 — VG-02.2 AVI output metadata verification

Added bounded RIFF/AVI inspection to the Wan adapter. Generated output must contain one consistent video stream; AVI dimensions, stream rate, header frame counts and counted video frame chunks must match the request profile. Asset duration now comes from the AVI stream timing fields. Added synthetic-container regression coverage for valid and inconsistent outputs. The transient asset manager now cross-checks duration/frame/FPS and the persisted profile against the stored asset metadata. Developer-local focused unittests passed (35 tests), compileall and diff-check completed cleanly; Ruff reported one UP035 import issue, fixed in `4d0e568457ef03c913c44af6d1cfcdf9951da0af` and awaiting rerun. Real managed-CLI output inspection remains pending; this is not a VG-02.2 acceptance PASS.

Source commits: inspector `759112558e7b6ffcf4deccea9777ab940c599fa3`, `760408d969bbb07ab86dde17c21d62827ccc10a1`, `ef55b65a97fb9b1e27189d1e53d04a86228961bb`, `d85758e921339a03e26103b062a587f0e4848c2d`; adapter `fa51d21650ecb87ebe9729e573df507bd9f3de73`, `03338f7ba4f2d7136ce529bd95cfb13f842f44c1`; tests `2170931084211217fbffc41d8dbce56cbacdf588`, `43066c578d55140d7fd30f911f22507eb27d7e75`, `87c2d1d555da5b2f1ce4f3a02859fa671e42befc`, `6484f50f497038b6f204e3a06fe835b510b45d66`. Asset metadata commits: `8a232d3b83d32d6f8cf43cc2a0d76e27791c7122`, `d12778ee21c2d205346d12f077571f00df894f46`; tests `cbde694c11ecd5265332c5368298d4fe883d0d55`, `f32cf988db06f34fc61c357ad25877c1c9643caf`.

## 2026-12-09 — VG-02.2 versioned video quality profile (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added schema-v1 native video profile mapping and capability reporting; resolution/aspect controls, exact frame-count duration, FPS, detail preset, CFG, seed and optional negative prompt in Chat preflight; Backend validation; and effective profile metadata on request-owned AVI assets. Unsupported downscale/upscale paths fail closed. No formatter was run as requested; local Backend/Flutter validation and macOS Debug acceptance remain pending.

Source commits: profile 417143e86c26eb3c4471c76a84d1360f8ddcc4ab; API 0b56ad345da91763aa79a9d1fda3a1e932c31d57; adapter fe51278ce2ccc38f28343e05c6a981c4e192889e; asset 047bf4f58311ffb9b8f2150f9f4304d1b99ee2b2; Desktop service 30c5e198027a724f06d8cfa217ede831ba371494; preflight c0671d78b44f4c8c591107502bd63005cad50bc4; Chat dispatch 34af0da3b3dcecc613733df47efab251903b901f. See roadmap and Validation Log for test files and required local commands.

## 2026-12-09 — VG-02.1 Chat video-generation preflight

- Added a compact pre-generation dialog to the selected local Video Provider Chat path. It displays the selected model and the original prompt, with explicit return-to-chat and confirm-and-generate actions.
- The dialog is awaited before conversation creation, request/client allocation, transcript mutation, Composer clearing or generation API dispatch. Cancel and barrier dismissal do not start generation.
- Added Widget tests for the dialog content and cancel/confirm results.
- No Backend API, request contract, generation settings or hardware behavior changed. Local Flutter formatting/tests/analyzer and macOS Debug verification remain pending; see Validation Log.
- Commits: 5e56b48fc9224efc3e4fd91c8ca13ad967af4c5c, eeafc8d134d48764480d72e2eeae479e2a0d2ab5, 04711c1f53c2b06b44121a42b588a08647222556, 0a55b4ff3cb347f3f085de8119b5ee6bd9ada355, a20953a89e7824d944bb42d0276f907c269c3192.

## 2026-12-08 — VG-02 video quality and Apple Silicon optimization batch registered

Registered a bounded roadmap batch for pre-generation Chat video settings, resolution/duration/detail capability contracts, native versus post-processed output, Apple Silicon CPU/GPU qualification, resource-aware scheduling and thermal policy, and a separate ANE feasibility investigation. This is documentation/roadmap registration only; no implementation or validation PASS is claimed. Roadmap commit: 9644c9a9c0e11b0226700c0cf9f09ea8fb2f0255; project-context commit: 9e96ebe1b0c5a7c26247598859134644f931686f.

## 2026-12-08 — Wan video runtime placement and generation diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the unconditional CPU parameter-offload flag with explicit stable-diffusion.cpp auto-fit, allowing its default GPU-first runtime selection and memory-aware parameter placement to operate. This does not guarantee GPU execution: the installed binary may expose CPU only.
- Added a bounded `--list-devices` probe before generation and records the available device list in Backend logs. Generation now enables verbose CLI diagnostics, drains stdout/stderr without unbounded capture, records elapsed time and selected backend/device/allocator-related lines, and no longer discards all CLI output.
- Added the Wan TI2V negative prompt, including the upstream Chinese negative prompt terms for gray/low-quality/still output, and removed the forced legacy diffusion flash-attention switch so the CLI can use its automatic attention policy.
- These changes improve device selection and observability but do not yet prove a GPU was selected or that the gray-frame defect is resolved. Backend restart, local Ruff/unittest/compileall, actual selected-device log inspection, and visual output acceptance remain pending.

---

## 2026-12-08 — Automatic installed-application catalog and Settings cleanup

- Added a bounded, local-only macOS installed-app scanner over standard application roots. It reads bundle identity/display-name metadata only and maintains an exact process-memory index.
- Desktop now schedules an authenticated loopback refresh in the background after Backend readiness on each launch. Concurrent refresh requests are coalesced; the scan runs off the event loop.
- The Semantic Layer and macOS adapter resolve exact discovered display names, bundle names and bundle IDs. Duplicate/ambiguous names fail closed; known TextEdit Persian wording includes «ویرایش متن».
- Removed Running Applications Diagnostic from Settings. The legacy active-process/Accessibility diagnostic remains separate and is not used by the installed-app inventory.
- No Accessibility permission, window title, document content, network discovery, persistent catalog file, app launch or Provider disclosure is involved in refresh.
- Local Backend/Flutter validation and live macOS Computer Use verification remain pending.

---

## 2026-12-08 — Existing stable-diffusion.cpp install auto-activation on Backend startup

- Added a local-only startup reconciliation after installer crash-recovery. It recognizes only one exact Registry record for the official stable-diffusion.cpp macOS arm64 release, validates its stored release provenance and managed package path, and re-runs the existing bounded Wan CLI capability probe.
- A successful probe activates the existing record without downloading or reinstalling. Missing/invalid executables and failed probes remain inactive (deactivating an already-active record); multiple registered versions are treated as ambiguous rather than guessed.
- Wired reconciliation into FastAPI lifespan and added Backend regression coverage for success, probe failure, event-loop isolation and recovery-failure blocking.
- Local Backend validation and macOS startup smoke remain pending.

## 2026-12-08 — stable-diffusion.cpp install-time health probe and automatic activation

## 2026-12-08 — Runtime installer regression corrections

- Restored OpenVINO wheelhouse installation to its inactive registration policy; removed an accidental stable-diffusion.cpp CLI probe and auto-activation path from the OpenVINO installer.
- Added the missing staged and existing-install health/capability probe to the stable-diffusion.cpp installer and atomically activates only after the probe succeeds.
- Corrected regression-test placement and aligned llama.cpp expectations with its inactive lifecycle policy.
- Developer-reported initial local validation failed (81 unittests: 3 failures, 2 errors; Ruff: 9 findings). Corrections are committed; local revalidation remains pending.


- The stable-diffusion.cpp installer now runs the staged `sd-cli --help` with the bounded shell-free RuntimeProbeRunner and requires the Wan CLI options used by the video adapter.
- Only a successful probe is followed by exact Registry registration and atomic activation in one `register_and_activate` write. Existing installed releases are re-probed before activation; failed probes leave the new release unpublished and do not switch active state.
- The inventory API now includes the persisted `active` boolean so engine cards can show the correct state without the generic activation controller.
- Removed the Desktop Managed Runtime Activation panel and its manual Activate/Roll back controls. Bundled engine cards now recognize the Registry record's `active` field.
- Preserved provenance honesty: an absent upstream publisher digest does not become publisher authentication. The CLI probe is not a Wan model-load or real-generation test.
- Added Backend installer probe regressions and a Desktop active-status regression. Local validation and macOS smoke remain pending.

## 2026-12-08 — Native Inference Discovery grid focused validation

Developer-reported local macOS validation from `desktop/`: the focused `model_catalog_grid_layout_test.dart` suite passed (**5 tests**). Targeted `flutter analyze` completed with **9 info-level curly-braces lints** and no warning-/error-level diagnostics in the supplied output; it is not analyzer-clean. Dart formatting and macOS Debug runtime/visual verification remain pending, so the original UI overflow is not yet confirmed resolved at runtime.

## 2026-12-08 — Native Inference Discovery grid height correction (SOURCE UPDATED; LOCAL VALIDATION PENDING)

The Discovery Models result viewport now derives its height from the number of cards actually rendered, the responsive column count, and the same 326 px card extent / 20 px row spacing used by the GridView. The prior fixed calculation assumed eight cards at 286 px each, while the actual cards were 326 px; at four columns this under-sized the viewport by exactly 80 px. Shared layout constants and regression tests cover the reported eight-card case, additional rows, the 20-card page limit, empty state and invalid geometry. The outer page remains the vertical scroll owner; no nested scrolling or card clipping was introduced.

Source changes: `desktop/lib/models/model_catalog_grid_layout.dart`, `desktop/lib/screens/native_inference_screen.dart`; regression: `desktop/test/models/model_catalog_grid_layout_test.dart`.

Local Dart formatting, Flutter test, analyzer and macOS Debug UI verification are pending. No PASS is claimed until run locally.

## 2026-12-08 — Runtime Activation visibility and fail-closed eligibility

- Fixed the missing activation panel: it is now always visible and keeps installed Runtime inventory separate from activation status.
- Each installed Runtime has an Activate control, enabled only when the Backend's trusted activation profile reports the exact runtime ID and version. Missing activation composition/recovery and unsupported profiles are surfaced as disabled states.
- This is a UI visibility and eligibility correction, not an activation-policy expansion. stable-diffusion.cpp remains non-activatable until its trusted release candidate and exact-artifact probe policy are supported by Backend composition.
- Added widget regression tests. Local validation is pending; no PASS is claimed.

## 2026-12-08 — Fix Chat video Computer Use guard syntax

Closed the missing `SnackBar` / `showSnackBar` delimiters in the selected-video-model guard. This fixes the reported Dart parser errors without changing dispatch behavior. Source commit: `b81083fdaa72c210472ede8954501e62d978ea6e`. Developer-local focused tests and analyzer must be rerun; no PASS is claimed.

## 2026-12-08 — Route Chat video generation through Add Model

- Added the dedicated local Video Provider inventory to Chat → Add Model → Video generation. Ready models require an enabled Provider, complete Wan 2.2 VAE/UMT5 components and an active compatible stable-diffusion.cpp Runtime.
- Selected video models appear in the Chat model-chip rail and activate typed video generation on prompt submission; removed the separate Composer Video toggle and video Provider dropdown.
- Image and video generation model selections are mutually exclusive and conversation-scoped.
- Added Flutter regression coverage for selecting a ready video Provider and rejecting selection while the Runtime is inactive. Local Flutter validation remains pending.

## 2026-12-08 — Fix Chat video save/open URI handling

The generated-video result card now passes the `Uri` returned by `FilePicker.saveFile` directly to `url_launcher` instead of incorrectly passing it to `Uri.file` as a String path. Source commit: `0667661dec45070cf4baff7b73148e8c6315d13b`. Corrected macOS Debug build validation is pending.

## 2026-12-08 — Correct Wan 2.2 VAE dependency source

Corrected the Wan 2.2 TI2V VAE artifact mapping to `off-grid-ai/Wan2.2-TI2V-5B-GGUF/wan2.2_vae.safetensors`. Dependency planning now reuses the downloaded model's exact pinned metadata for this VAE, while the UMT5 encoder remains resolved from `off-grid-ai/Video-Companions-GGUF`. The generic component plan uses the same canonical VAE source. Added regressions for repository/path identity and revision/digest propagation. Local validation and live Desktop retry are pending.

## 2026-12-08 — Diagnose downloaded-model dependency resolution failures

- Replaced duplicated architecture-component metadata parsing with the canonical pinned Hub metadata and SHA-256 parser.
- Added fixed reason codes for metadata/manifest HTTP status, timeout, network, JSON and integrity failures.
- Separated invalid source identity (422) from dependency resolution failures (502), preserving only safe diagnostic codes in the API response.
- Added resolver and API regression coverage for reason-code propagation, publisher digest requirements and the valid empty-dependency state.
- Local validation remains pending; no PASS is claimed.

## 2026-12-08 — Repair native inference screen compilation structure

Repaired the truncated downloaded-model dependency-info method, restored the downloaded-model completion-action declaration within the screen state class, and removed the orphaned duplicate fragment after the artwork painter. Existing dependency discovery and Hugging Face package completion behavior are preserved. Source commit: 115bee0c4f09dbb514f3523f22d51eb47bf4032e. Local formatter, analyzer, Flutter tests, and macOS build remain pending.

## 2026-12-08 — Fix GGUF Computer Use non-streaming request contract

The GGUF Computer Use API now accepts the shared Provider transport's explicit `stream: false` field while continuing to reject `stream: true`. Added regression coverage for the transport compatibility and fail-closed streaming rejection. Local validation and live Desktop retest are pending.

---

## 2026-12-08 — Downloaded-model dependencies

Added manifest-, repository-rule-, and architecture-based dependency discovery for downloaded models. Downloaded model cards show missing Dependency Size and a consent-gated Get Dependencies action with progress and cancellation. External artifacts are pinned to Hugging Face revisions and SHA-256 verified.

## 2026-12-07 — stable-diffusion.cpp managed macOS release installation

Source implementation committed; local validation pending. The Bundled inference engines card now has a standalone Runtime review/install path for stable-diffusion.cpp on macOS arm64 CPU. Backend resolves the official leejet/stable-diffusion.cpp GitHub Release, obtains one-time candidate-bound consent, downloads the exact macOS arm64 ZIP, validates archive structure and the unique arm64 sd-cli executable, and publishes an inactive managed Runtime record. The official macOS CI build is universal arm64/x86_64 but CPU-compatible: it does not set -DSD_METAL=ON, and upstream CMake defaults SD_METAL to OFF on Apple platforms.

Trust is upstream release metadata only. GitHub publisher SHA-256 is checked when supplied; a local SHA-256 alone is not publisher authentication. Engine installation does not download model weights or establish model compatibility, activation, readiness, or a working video inference adapter. Those remain separate roadmap work.

## 2026-12-07 — Diffusers Direct PyPI installation moved to local Backend

- Removed the XPC Worker capability probe and XPC wheel-transfer/command/output-collection path from the primary Direct Upstream PyPI Diffusers installation.
- Backend now invokes the existing managed Diffusers wheelhouse installer with its own CPython interpreter after acquiring and byte-verifying the exact PyPI wheel closure.
- Renamed the consent readiness signal from XPC-specific readiness to backend_readiness_code and synchronized the API, Desktop validation and UI copy.
- Retained one-time consent, candidate revalidation, wheel SHA-256/size checks, offline pip install from the verified wheelhouse, pip check, exact package versions, Diffusers/CogVideoX/MPS checks, process timeout/cancellation, private staging and atomic inactive Registry publication.
- The accepted trade-off is removal of the XPC Worker's sandbox/network-denial boundary for this Direct PyPI path. The separate offline ZIP-bundle route remains unchanged.

Source commits: 70a1441c, a2259795, 454fc4d0, 4b4c4018, c100a2b2, daf67e4c, 4092a593, bb8337ae, 02b54e1e, a3c9efff, b6e8f3dc, 80f18b0d, 873d8d5f. Local validation and a live installation retry are pending; no install success is claimed.

## 2026-12-07 — Correct Worker signing metadata API usage

Fixed a Swift compile-time type mismatch in Worker signing metadata retrieval. The Worker now creates a `SecStaticCode` for its own executable URL with `SecStaticCodeCreateWithPath` before calling `SecCodeCopySigningInformation`. Commit: `3291bf388e9f768480c46c7b1c6c89abdb2be59c`. Rebuild and live Diffusers retry are pending.

## 2026-12-07 — Worker Team ID source corrected

The Worker now reads its Team ID from its own running code-signing metadata via `SecCodeCopySelf` and `SecCodeCopySigningInformation`, rather than treating `com.apple.developer.team-identifier` as a required entitlement lookup. The exact Service parent signature requirement and all sandbox/network gates remain intact. Added pure extraction tests for valid, missing, malformed and non-string signing metadata. Commits: Worker `993f9c46aa729376dd7186be033be9e883a7ef48`; protocol `40ef026389ff80db972068a9c0ce5f6ee06e0f69`; tests `49e50959c24f2acb7a009df9ec742d18fefcf98d`. Local macOS validation and live Diffusers retry are pending; no installation success is claimed.

## 2026-12-07 — Fix Worker stdin EOF handling

A live Diffusers 0.43.0 install failed at `create_environment` with `worker_execution_request_invalid`. The Worker used `FileHandle.read(upToCount:)` but treated nil at EOF as a read failure, discarding request bytes already read from the XPC Service pipe. Added a bounded input collector that preserves accumulated bytes at EOF while rejecting empty/oversized input and read errors. Regression tests cover multi-chunk input followed by EOF, empty input, and oversized input. Commits: protocol `953cc35d70080e7038f5fced7e7a7987ff60b8d8`; Worker `60164db240bee1c4fc4f6201d663186337c40e19`; tests `df2b2098c2bb77a371367a45ceea771595302e11`; XPC docs `7ef8e2fbfb5e938aed5c13d91d6dc8c5ba233a6d`. Latest macOS build/RunnerTests and live install retry are pending.

## 2026-12-07 — Worker non-zero exit category diagnostics

Diffusers 0.43.0 live installation reported `create_environment / worker_process_nonzero_exit`. The Service now retains the Worker process's fixed exit-status distinction: status 64 maps to `worker_execution_request_invalid`, status 78 maps to `worker_entitlement_probe_unavailable`, and other statuses remain `worker_process_nonzero_exit`. No stderr or arbitrary process output is surfaced. Added a deterministic RunnerTests regression. Source commits: `49c20aac3cad7f3dceddc60d3aa445aa17cb982c`, `d926c30e112995a1c92b339a74d5df1a8b94107f`; test commit: `8c31c00b68e82ef3496a8dd63f76e51430493613`; XPC documentation: `b446771697fe9f41cfa16665a232047878aac595`. Local validation and live install retry are pending.

## 2026-12-07 — Diffusers XPC Worker preflight diagnostics

The embedded Worker now returns a request-bound fixed failure response for valid command requests rejected by effective sandbox, inherited-sandbox, network-entitlement or trusted-Service-parent preflight checks, instead of exiting with status 64 and being reported generically as `worker_process_nonzero_exit`. Invalid/unreadable requests remain fail-closed. Added RunnerTests coverage for the preflight classifier. Source commits: `47e70924dea30273c949239919ae93a2b556796e`, `89debab9a6e7e8acbe7ba606144975714340f6f5`, `9233da5067f2acc4650bdcb20d7b91497f1a9a15`, `55e391350a48e3801c9dd2e8ad21d40279c60487`. Local macOS XCTest and live Diffusers installation are pending.

## 2026-12-07 — macOS RunnerTests passed for XPC Worker diagnostics

Developer reported that the macOS `RunnerTests` suite passed with `TEST SUCCEEDED`, including the request-bound Worker execution failure-response test. The result validates the Runner test target only; a rebuilt app and live Diffusers 0.43.0 installation have not yet been verified. Next step is to retry installation with the newly built app and inspect the structured failure code if needed.

## 2026-12-07 — Preserve structured XPC Worker execution failure reasons

The Diffusers live install returned `OFFLINE_RUNTIME_XPC_WORKER_EXECUTE_INVALID_RESPONSE`. Source inspection showed the XPC client emits this when the service reply is nil or fails the request-bound execution-response decoder; the Service previously returned nil for multiple distinct causes. The Service now returns protocol-v1 failed responses with fixed codes for Worker disabled/not ready, staging unavailable, workspace setup/finalization, signature validation, process launch/input, timeout, abnormal termination, nonzero exit and invalid Worker response. Added a protocol regression proving a failed response with a safe code is accepted only when bound to the request. No execution or security policy was relaxed. Swift build/XCTest and a new live Diffusers install are pending.

## 2026-12-07 — Correct XPC transport regression newline fixture

Developer-local validation exposed one failing regression: the new `test_execute_command_preserves_safe_xpc_transport_diagnostic` fixture contained a literal backslash-plus-`n` rather than a newline, so the allowlist parser correctly did not recognize the diagnostic line. Corrected the fixture to provide an actual newline in source commit `ef0ec2a79d05841c993b91a60f4ab4351d9e1da1`. The user's run also reported Ruff PASS and compileall PASS; unittest must be rerun to confirm the fixture correction. No runtime behavior change was required.

## 2026-12-07 — Diffusers execute-command XPC failure category preservation

Follow-up to the Backend stderr-preservation fix: the signed OfflineRuntimeClient now emits the XPC client's fixed execute-command failure category (`xpc_execute_connection_interrupted`, `xpc_execute_connection_invalidated`, `xpc_execute_connection_timed_out`, `xpc_execute_invalid_response`, etc.) instead of collapsing all execute-command XPC errors into `xpc_stage_transfer_failed`. Backend maps only the exact bounded `xpc_execute_[a-z0-9_]{1,80}` token to `offline_runtime_xpc_worker_execute_<reason>`; arbitrary stderr remains suppressed. Added a classifier regression. Source commits: `f60cbad26efa9de35f333eac134b124c2b309a9b`, `2571cfb7a4e2fe3f9cea3d46491886736e1a0442`, `8dcfddd09cad71de5450b6a82aa19bde9799ad8b`. Local Backend tests/Ruff/compileall and macOS Runner/Service build/XCTest are pending. No live XPC or install PASS is claimed.

## 2026-12-07 — Diffusers XPC command transport diagnostic preservation

The Backend XPC command adapter now retains the Helper's bounded stderr and, when a fixed Worker command exits nonzero without a valid JSON response, surfaces only a recognized safe diagnostic token. `xpc_stage_transfer_failed` is mapped to `offline_runtime_xpc_worker_stage_transfer_failed`; unrecognized stderr (including paths/free-form text) remains hidden and the generic `offline_runtime_xpc_worker_command_transport_failed` is retained. Added regressions for both allowlisted mapping and sensitive-text rejection. This is diagnostic-only: no Worker execution, wheel, sandbox, network, signature, consent or install policy changed. Source/test commits: `4cb45c7e7228667e82c170583f09c6eed08e15e3`, `6db7d10fd10fe303f56f6cc28cb9a58984fa3ca5`. Local unittest/Ruff/compileall and a repeat live Debug install are pending; no install success is claimed.

## 2026-12-07 — Diffusers Worker command failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend XPC stage adapter now preserves the validated Managed Worker response's fixed `error_code` and adds the exact command stage to a failed result (for example, `offline_runtime_xpc_worker_install_wheels_worker_command_failed` or `offline_runtime_xpc_worker_create_environment_worker_command_timed_out`). Previously every failed/cancelled Worker response was collapsed to `offline_runtime_xpc_worker_command_failed`, obscuring whether environment creation, wheel installation or validation failed. Added Backend regressions for install-command failure and environment-creation timeout. No Worker command, wheel policy, sandbox, network entitlement, signature or execution gate changed. Local unittest/Ruff/compileall and a repeat live Install remain pending; no install success is claimed.

## 2026-12-07 — Offline Runtime Runner relay reports the real helper failure cause (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- First live Diffusers Install (Debug) downloaded all wheels, then failed in `installing` with `OFFLINE_RUNTIME_XPC_HELPER_STREAM_INVALID`. The Swift Runner relay collapsed four different rejections (stdout over limit, stderr over limit, stdout write failure, stdin forwarding failure) into that single code and dropped the Helper's own stderr reason.
- The relay now emits distinct fixed codes: `helper_stdout_limit`, `helper_stderr_limit`, `helper_stdout_write_failed`, `helper_rejected_<helper reason token>` (when the Helper died early and its first stderr line is a bounded `[a-z0-9_]` token such as `source_wheel_invalid`), `helper_input_<kind>_exit_<status>`, with `helper_stream_invalid` kept as the fallback. The Backend already forwards any `offline_runtime_runner_[a-z0-9_]{1,80}` line as `offline_runtime_xpc_<suffix>`, so no Backend change is needed.
- Added `RunnerTests` coverage for the token parser and the cause mapping. No limit, sandbox, signature or execution-gate behaviour changed; this is diagnostics only and does not by itself fix the install.
- Swift build/XCTest and a repeat live Install are **PENDING**.

## 2026-12-07 — Failed runtime install now shows its error code on the engine card

- A failed install with a known package total showed only `0 / N packages` and hid the recorded `error_code`, so the reason for a Diffusers install failure was invisible on the card.
- The card now shows `Error: <code>` (two lines, full text in a Tooltip) whenever the operation records an error code. Added a widget regression for a failed 0/49 Diffusers operation.
- Desktop display only; no Backend, XPC or gate change. Local Flutter test/analyze are **PENDING**.

## 2026-12-07 — Diffusers Install uses the direct PyPI review instead of ZIP selection

- The engine-card Install button for Diffusers now requests the standalone `runtime_id=diffusers` Runtime review and presents the exact official-PyPI wheelhouse candidate; no local ZIP is selected.
- Approval remains the explicit one-time consent on the reviewed candidate, matching the llama.cpp standalone flow. Download, XPC Worker execution and Installer publication reuse the existing unchanged path.
- Updated the card button label/tooltip and the routing widget test. The offline-bundle ZIP review method remains in the screen but is no longer wired to the card.
- No Backend, XPC or security-gate change. Local Flutter test/analyze and a live in-app Install run are **PENDING**.

## 2026-12-06 — Diffusers review-card overflow correction validated

- Developer-reported local macOS Flutter run from `desktop/`: `flutter test test/native_inference_service_test.dart test/bundled_inference_engines_section_test.dart --reporter expanded`.
- Result: **154 tests passed**; the supplied output ended with `All tests passed!` and contained no RenderFlex overflow.
- The 456 px expanded Diffusers review-card layout and ordinary-card activity region are covered by the focused suite, including offline-bundle selection and locked PyPI/offline-bundle review states.
- This closes the focused Widget/service regression suite only. Dart format, targeted analyzer, packaged app/XPC installation, Diffusers/Torch imports, MPS and generated-image acceptance remain unverified.

## 2026-12-06 — Provider HTTP failure diagnostics

- Dynamic HTTP Provider now preserves safe HTTP status and stable API error-code metadata for non-2xx responses.
- ProviderBridge exposes that metadata in its existing failure envelope instead of masking it as `Provider execution failed`.
- Added regressions for safe code extraction, rejection of untrusted diagnostic content, and bridge propagation.
- Raw response bodies and sensitive request/transport data remain excluded. Local validation is pending; the observed Computer Use 422 cause is not yet established.

---

## 2026-12-06 — ADR-137 bounded tokenizer extraction validation PASS

Developer-reported macOS validation from `backend/`: 10 parser unittest tests passed; targeted Ruff passed; targeted compileall completed without diagnostics. The bounded tokenizer CLI extracted a 16-token sample plus 4 special-token entries (vocabulary 262,144), and the inert chat-template CLI extracted 1,322 UTF-8 bytes with the previously inventoried SHA-256. This closes only the parser/tooling and extraction execution gates. Manual sample/template review, canonical tokenizer parity, provenance/license, converter feasibility, Core ML conversion/load/generation and ANE execution remain unproven. LGCF-ANE-T1 remains PARTIAL / BLOCKED. See `docs/history/VALIDATION_LOG.md` and the T1 compatibility matrix.

---

## 2026-12-06 — CU-GGUF.2 targeted Ruff and compileall PASS

- Following fast-forward to current main, developer-reported targeted Ruff: **All checks passed!**
- Targeted compileall for the GGUF Computer Use inference module and native inference API exited successfully without diagnostics.
- Combined with the previously recorded real Gemma live test and focused integration suite, the targeted CU-GGUF.2 checks are green. These commands do not validate the separate GGUF metadata parser/Diffusers XPC files added by the same fast-forward.
- Signed /Applications/MyAgent.app runtime and broader release acceptance remain open; no full phase closure is claimed.

---

## 2026-12-06 — ADR-137 bounded GGUF tokenizer sample extraction (SOURCE + REGRESSION ADDED; LOCAL VALIDATION PENDING)

- Added streaming extraction of the first 16 vocabulary entries, caller-selected token IDs and special-token strings referenced by GGUF metadata.
- Added strict bounds for metadata bytes, token string bytes, retained sample count and vocabulary array size; duplicate keys, malformed token arrays, invalid UTF-8 and out-of-range IDs fail closed.
- Added a standalone JSON export command that refuses overwrite and writes mode 0600 on POSIX. The chat template remains a separate inert-text extraction; neither template nor tensor payload is executed/read.
- Added synthetic parser regressions for sample selection, special-token extraction and invalid IDs/array types.
- Local pytest/unittest, Ruff and compileall have not been run in the developer macOS environment. LGCF-ANE-T1 remains PARTIAL / BLOCKED; canonical tokenizer parity is not claimed.

---

## 2026-12-06 — CU-GGUF.2 real Gemma live + focused integration validation PASS

- Developer-reported live Gemma 3 4B IT test: **1 passed in 19.62s**. The positive real text-completion request and deterministic unregistered-Tool rejection control both passed.
- Developer-reported six-module focused suite: **38 passed, 17 subtests passed in 11.08s**, covering GGUF API/inference/live, structured output, ingress provenance and route integration.
- Both runs emitted one non-failing AnyIO PytestRemovedIn10Warning for the deprecated pytest CallSpec2 alias under CPython 3.14.
- This is focused developer-local pytest evidence, not signed app-bundle/runtime acceptance. Ruff/compileall reruns on the exact current checkout and broader release gates remain separate; CU-GGUF.2 is not declared fully closed.

---

## 2026-12-06 — ADR-137 embedded tokenizer inventory consistency check

- Ran a local Python consistency check against the supplied base inventory JSON.
- Passed 10 structural metadata assertions covering Gemma 3 architecture, matching token/score/type counts, special-token ID bounds, BOS/EOS flags and explicit absence of external tokenizer JSON/merges/added-token metadata.
- Confirmed the array fingerprints agree with the developer-provided enriched inventory output.
- This is metadata-only evidence; no raw GGUF tokenization, canonical tokenizer comparison or behavioral parity is claimed.

---
## 2026-12-06 — ADR-137 embedded Gemma tokenizer evidence and limitation

- Recorded the developer-confirmed source constraint: only the Gemma 3 4B IT GGUF is available; original Google tokenizer.model, tokenizer.json and config.json are unavailable.
- Added the enriched inventory's embedded token/score/type counts and fingerprints, special-token IDs/flags and chat-template fingerprint to the T1 evidence record.
- Explicitly separated structural analysis of GGUF-embedded tokenizer data from behavioral parity against Google's canonical tokenizer. The tokenizer_model=llama metadata label is not treated as equivalence evidence.
- Continued T1 inventory analysis; canonical tokenizer comparison remains BLOCKED. No converter, Core ML or ANE acceptance is claimed.
- Documentation-only change; no local tests or static checks were run.

---
## 2026-12-06 — deterministic GGUF live unknown-Tool rejection control

- Corrected the opt-in live test to make one real Gemma text-completion request for the positive Tool Intent.
- The positive live response is checked by the production decoder and trusted Registry.
- Replaced the second model-prompt negative control with a deterministic adversarial copy of the live envelope whose Tool name is changed to an unregistered sentinel; the production decoder must reject it.
- Reason: unconstrained text completion cannot guarantee obedience to a conflicting prompt, so the former test conflated model instruction-following with MyAgent's security boundary.
- Developer-reported focused suite: 38 passed, 17 subtests passed; prior live run confirmed positive generation/decoding but failed the flawed sentinel-obedience assertion. Updated live rerun, Ruff and compileall are pending.

---
## 2026-12-06 — GGUF-only normalization for standalone JSON fences

- Added bounded normalization in `GGUFTextCompletionAdapter` for exactly one complete standalone ```json fence returned by text-only GGUF models.
- Added explicit prompt guidance against Markdown fences.
- Kept the shared Provider response decoder strict; prose, other fence labels, incomplete fences and malformed content are not repaired or admitted.
- Added unit regression coverage for accepted and rejected fence forms.
- Trigger: live Gemma 3 4B IT produced the expected Tool Intent inside a Markdown fence; the strict decoder rejected it as non-JSON.
- Validation of this follow-up and a repeated live run are pending.

---
## 2026-12-06 — ADR-138: GGUF Computer Use moved to prompt-guided text completion

- Replaced the requirement for engine-side JSON Schema/grammar generation with ordinary chat completion on the existing unmodified llama-server.
- Added Backend `GGUFTextCompletionAdapter` to project the trusted Tool Intent schema into bounded prompt text.
- Removed the engine-side `response_format` field from the llama-server chat-completion request.
- Kept the existing response decoder, trusted Tool Schema Registry, ProviderToolResponseIngress, Request-bound admission, TrustedProviderToolConsumer, Operation approval and Action execution as the mandatory trust/execution path.
- Updated the API contract description, inference regression expectation and live Gemma test framing.
- No llama.cpp source/pin/build-lock/manifest/verifier changes and no custom engine fork.
- Developer-local pytest/Ruff/compileall and live Gemma 3 4B IT completion remain pending; no validation PASS or signed app-bundle acceptance is claimed.

---
## 2026-12-06 — ADR-138 pinned developer candidate binary identity confirmed (IDENTITY PASS; RUNTIME GATE STILL BLOCKED)

The developer supplied the exact local binary version and SHA-256 for the executable used in the live Gemma test:

- Version: `0.7.0-dev (build 11669, commit 620d2225c)`
- Build target: AppleClang 21.0.0.21000401, Darwin arm64
- Full source commit represented by the version: `620d2225cc436ab0b001e3200e590e3b286ef9ab` (the unchanged project pin)
- SHA-256: `cf2f25165b0e6bd8eaf4496fbdc7ea96c4741e95d47ac01e42171d80d00b96d2`
- Developer-reported path: `/Users/milad/Documents/Develop/myagent/build/macos-arm64-inference-artifacts-macos27-candidate-01/candidate/llama.cpp/bin/llama-server`

This confirms the tested executable is the previously identified developer candidate built from the existing pin; it is not a newly built PR #31862 candidate and is not evidence of the executable embedded in the signed `/Applications/MyAgent.app`. It does not change the previous live result: UDS readiness succeeded, but the positive completion failed before generation with the Gemma grammar/prompt prefix mismatch; the negative control did not run.

Upstream review remains source-only: llama.cpp PR #31862 is merged at `57577675aaefbc37119e7246f526843af2f44836`, 1,184 commits ahead of the pinned baseline. Its patch passes JSON Schema into chat parsing and explicitly drops output-format grammar if the chat template returns no grammar text. Therefore the candidate must be built separately and the exact Gemma schema/template path must be proven with both positive and conflicting-schema negative live controls. No pin/build-lock/manifest/verifier change, schema relaxation, retry/fallback, or signed-app acceptance is authorized by this identity evidence. CU-GGUF.2 / ADR-138 remains OPEN / BLOCKED.

---

## 2026-12-06 — ADR-138 live Gemma test reproduces grammar sampler prefix mismatch

- Developer reran the opt-in live test with valid model/server paths; it ran (not skipped) and failed on the positive completion with HTTP 400 before token generation.
- Server stderr: grammar root expects `<start_of_turn>model\n`, while the actual generation prompt is `<start_of_turn>model `; `common_sampler_init` cannot initialize the grammar sampler.
- The negative schema control was not reached. This is a runtime/template compatibility failure, not strict-schema acceptance.
- Next: isolated upstream PR #31862 candidate build and parser/template review, followed by both live controls. No pin promotion; CU-GGUF.2 remains blocked.

---
## 2026-12-06 — ADR-138 developer Ruff and inert Gemma template extraction evidence

- Developer-reported targeted Ruff rerun: **All checks passed!** after the parser scalar table ClassVar correction.
- Successfully extracted the exact selected Gemma 3 4B IT Q4_0 GGUF chat template without executing it: GGUF v3, 1,322 UTF-8 bytes, SHA-256 6d2d8fdb903d7014b50a7c1430dff8e61b21d6a861d81e196197ccd6ac855d59.
- The extracted template has zero literal json_schema mentions; this is not proof of parser behavior or schema enforcement.
- Focused pytest evidence remains 21 passed, 1 skipped, 1 warning and 5 subtests; the live test was skipped in that earlier run. Compileall completed without diagnostics.
- Actual candidate parser/template compatibility, live positive/negative strict-schema run and signed app-bundle verification remain pending. No pin promotion; CU-GGUF.2 remains blocked.

---
## 2026-12-06 — ADR-138 strict-schema acceptance tooling

- Added a bounded, inert GGUF chat-template extraction API and standalone inspection command; the command writes the exact template to a new private output file and reports its SHA-256 without evaluating it.
- Added extraction regressions for valid, missing, wrong-type and oversized template metadata.
- Extended the real llama-server/GGUF live acceptance harness with a positive strict-schema request and a conflicting-schema negative control.
- Documented the candidate build, template/parser review, local live test and signed app-bundle acceptance sequence.
- No llama.cpp pin, build-lock, manifest, verifier or strict-schema behavior was changed. Local validation and candidate runtime acceptance remain pending; CU-GGUF.2 remains blocked.

---

## 2026-12-06 — ADR-137 Gemma 3 inventory focused local validation PASS (developer-reported)

- Focused inspector/package integration pytest: **23 passed, 6 subtests passed**.
- Targeted Ruff: **All checks passed!**
- Targeted compileall: completed without diagnostics.
- One non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `CallSpec2` alias.
- This closes only the focused synthetic inventory/test, lint and compile gates. Real-model architecture reconciliation, converter feasibility, tokenizer parity, Core ML and ANE acceptance remain open; LGCF-ANE-T1 stays PARTIAL / BLOCKED.

---

## 2026-12-06 — CU-GGUF.2 upstream fix review and runtime pin hold

- Reviewed upstream llama.cpp PR #31862 / merge commit `57577675aaefbc37119e7246f526843af2f44836`.
- The patch passes JSON Schema through chat-template parsing but clears output-format grammar when the template returns no grammar text. Therefore it may resolve the sampler crash only when the selected Gemma 3 template consumes the schema; otherwise strict enforcement may be absent.
- The merge commit is 1,184 commits ahead of the existing pin. A string-only pin bump is not safe.
- Kept build lock, bundled manifest, verifier and fixtures on the existing revision. No strict-schema relaxation or unconstrained retry added.
- Next gate: isolated candidate build, exact Gemma template inspection, real strict-schema live pass and negative enforcement control. CU-GGUF.2 remains BLOCKED.

---

## 2026-12-06 — LGCF-ANE-T1 Gemma 3 architecture metadata inventory

- Added bounded capture of selected Gemma 3 dimensions, attention, sliding-window, RoPE and logit-soft-capping metadata using pinned llama.cpp revision `c8abb2d842ab729f9a5fb819f6348fd0d62518ef`.
- Persisted the architecture metadata and sliding-window pattern fingerprint in managed GGUF package compatibility reports.
- Added synthetic inspector and package-marker regressions.
- Source/test commit: `33cc2531a5bfb0243c814e1bb0696ff449d0e8da`.
- Local pytest/Ruff/compileall are pending; no Core ML conversion, tokenizer parity, generation or ANE validation is claimed. T1 remains PARTIAL / BLOCKED.

---

## 2026-12-06 — CU-GGUF.2 upstream JSON Schema / chat-template incompatibility identified

- Developer-local focused API/inference pytest: **14 passed, 5 subtests passed**; targeted Ruff passed; targeted compileall completed without diagnostics. One non-failing AnyIO deprecation warning remains.
- Real Gemma 3 4B IT live completion still fails with HTTP 400 during llama.cpp grammar sampler initialization.
- Bounded server diagnostics identify generation-prompt prefill mismatch: generated JSON grammar expects `<start_of_turn>model\\n`, while the runtime prompt ends with `<start_of_turn>model `.
- The pinned llama.cpp revision unconditionally pre-fills template generation tokens into output-format grammar. Upstream merged PR [#31862](https://github.com/ggml-org/llama.cpp/pull/31862), merge commit `57577675aaefbc37119e7246f526843af2f44836`, routes JSON Schema through chat-template parsing and addresses this class of failure.
- No MYAGENT schema relaxation or automatic fallback was added. CU-GGUF.2 live acceptance remains blocked pending a controlled runtime source-pin/build decision and successful real-model rerun.

---

## 2026-12-06 — ADR-137 T1 reference-model selection changed to Gemma 3 4B IT

- Selected `gemma-3-4b-it-q4_0.gguf` (Gemma 3 4B IT, architecture `gemma3`) as the sole LGCF-ANE-T1 reference target, replacing Phi-4-mini Q8_0.
- Recorded the developer-reported digest and inventory in the contract and compatibility matrix; no independent artifact re-hash was performed by the documentation environment.
- Clarified that the prior Phi-specific converter review is historical and does not establish Gemma 3 compatibility.
- No converter, conversion profile, tokenizer behavioral parity, Core ML conversion/load/generation or ANE execution is approved. LGCF-ANE-T1 remains PARTIAL / BLOCKED.

---

## 2026-12-06 — Developer-reported real Gemma 3 4B IT GGUF inventory (OBSERVATION ONLY; NOT T1 ACCEPTANCE)

A developer-local artifact inspection was supplied for `gemma-3-4b-it-q4_0.gguf`. The script compared the computed SHA-256 with the expected digest, inspected the GGUF with `GGUFCompatibilityInspector`, checked that file size and modification time did not change during inspection, and exported a JSON inventory.

- SHA-256: `76aed0a8285b83102f18b5d60e53c70d09eb4e9917a20ce8956bd546452b56e2` (matched the developer-provided expected digest).
- File size: 3,155,051,328 bytes; GGUF version 3; architecture `gemma3`.
- Tensor inventory: 444 tensors — F32: 205, F16: 1, Q4_0: 238.
- Tensor payload layout: complete according to the inspector; unknown type codes: none.
- Tokenizer metadata: model `llama`, pre-tokenizer `default`, vocabulary count 262,144; BOS=2, EOS=1, padding=0, unknown=3.
- Inventory JSON was written to the developer's external model volume as `gemma-3-4b-it-q4_0.inventory.json`.

**Evidence classification:** developer-reported local output; the documentation environment did not independently access or re-hash the model file. This artifact is Gemma 3, not the Phi-4-mini Q8_0 exploratory candidate currently described in this matrix. The inventory does not establish model provenance/license, converter compatibility, tokenizer behavioral parity, operator/graph reconstruction, Core ML conversion, model loading, generation parity, or ANE execution. The `tokenizer_model=llama` field is recorded as GGUF metadata only and must not be interpreted as proof of tokenizer equivalence.

**Disposition:** real-artifact inventory evidence is now available for this Gemma 3 file, but it is not an admitted T1 representative model. No architecture/quantization profile or converter is approved; LGCF-ANE-T1 remains PARTIAL / BLOCKED.

---

## 2026-12-06 — CU-GGUF.2 bounded llama-server rejection diagnostics

- Preserve the public `gguf_tool_completion_failed` error contract while attaching the upstream HTTP status and a whitespace-normalized, 512-character maximum server error message to the internal inference exception.
- Consume upstream error response bodies under the existing 8 KiB response ceiling; no unbounded error buffering or public API detail disclosure is introduced.
- Extend inference regression coverage for HTTP 400 diagnostic extraction and process cleanup; make the opt-in live test display bounded diagnostics when completion is rejected.
- Correct the live test's Ruff import ordering. Developer-local pytest/Ruff/compileall revalidation is pending; real strict-schema completion remains unaccepted.

---

## 2026-12-06 — LGCF-ANE-T1 bounded GGUF inventory focused local validation PASS (developer-reported)

**Environment:** developer-local macOS host, CPython 3.14 virtual environment; commands executed from `backend/`.

**Exact commands:**
```bash
python -m pytest tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py -q
ruff check agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
python -m compileall -q agent/inference/gguf_compatibility_inspector.py agent/inference/model_package_downloader.py tests/test_gguf_compatibility_inspector.py tests/test_gguf_package_compatibility_integration.py
```

**Reported result:** pytest **16 passed, 1 warning, 6 subtests passed in 0.15s**; Ruff **All checks passed!**; compileall completed with no diagnostics. The sole warning is the third-party AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias; it is non-failing and outside the changed project files.

**Scope:** closes the focused synthetic GGUF inspector/package-inventory pytest, targeted Ruff and compileall gate for the committed implementation, including tensor-data offset accounting, known GGML storage extents, unknown-type handling, serialized type labels and completion-marker persistence. Evidence is developer-reported; commands were not executed by the documentation environment. This does not establish inspection of a real model artifact, converter feasibility, Core ML conversion, model loading, inference, or ANE execution. LGCF-ANE-T1 remains PARTIAL / BLOCKED pending the separately documented real-artifact and converter feasibility gates.

---

## 2026-12-06 — LGCF-ANE-T1 serialized GGML type-label mapping correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused validation reported **1 failed, 15 passed, 6 subtests passed**. Ruff passed and targeted compileall completed without diagnostics. The remaining integration failure exposed a serializer-only mapping defect: `tensor_type_labels` is an ordered tuple of display-label/count pairs, but the downloader treated it as a code-to-label mapping. The serializer now builds its mapping directly from raw `tensor_type_counts` and the inspector's canonical `GGML_TYPES` table. The package integration regression now checks the label on both the tensor entry and the histogram entry. Re-run the focused pytest, Ruff and compileall commands before claiming PASS. No real-model/converter/Core ML/ANE acceptance is claimed.

---

## 2026-12-06 — LGCF-ANE-T1 GGUF tensor-data offset and Ruff correction (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-local focused output reported **2 failed, 14 passed, 6 subtests passed**. Both failures came from the inspector adding the fixed 24-byte GGUF header twice: the metadata reader begins at file offset zero, so its `bytes_read` already includes magic, version, tensor count and metadata count. The aligned data offset now uses that absolute consumed-byte count plus tensor descriptors, counting the header exactly once. Existing exact-offset coverage exercises this boundary. Ruff's six RUF012 findings are addressed with explicit `ClassVar` annotations, and RUF007 with `itertools.pairwise`. Developer-local Ruff/pytest revalidation is pending; compileall was reported to complete without diagnostics before these corrections. No model/converter/Core ML/ANE acceptance is claimed.

---

## 2026-12-06 — CU-GGUF.2 live smoke preflight correction (SOURCE COMMITTED; LIVE ACCEPTANCE PENDING)

Developer-reported first invocation of the new live smoke used the literal example model path `/absolute/path/to/your-model.gguf`. The 12 existing API/inference tests and 5 subtests passed; the live test failed before process launch because the example path does not exist (`model_file_unavailable`). Therefore this run provides no llama-server/real-GGUF interoperability evidence. The same run found Ruff I001 in the new test's import ordering; compileall completed without diagnostics.

The live test now checks that the configured server path is an existing executable file and the configured model path is an existing file before entering the inference service, with actionable assertion messages. Import ordering was corrected. Source commits: `a034a94c351eeb378f7747f0c08571587459a565` and `30e81ae46b851072ac72baa521a52fb65a2b67f6`. These source fixes have not yet been locally revalidated. CU-GGUF.2 live acceptance remains pending until the test runs with the actual packaged executable and a real local GGUF and reports 1 passed, 0 skipped.

## 2026-12-06 — DRX-01.2 Runner scheme validation PASS (developer-reported)

- Developer-reported macOS Runner scheme command completed with `** TEST SUCCEEDED **`.
- RunnerTests passed, including bounded big-endian Helper framing, exact declared wheel inventory, exact-EOF and Runtime Output bounds regressions.
- This validates the Runner scheme build/XCTest only; Backend DRX-01.3 validation, signed end-to-end XPC smoke and real Diffusers installation remain pending.
- Exact command and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — LGCF-ANE-T1 GGML tensor storage layout inventory

- Added pinned GGML block-layout metadata for recognized scalar and quantized tensor types.
- Inspector computes expected storage byte lengths from tensor dimensions and block layouts, derives the aligned data-section start from the complete fixed GGUF header, validates block divisibility, known data-region bounds and overlap between measurable ranges.
- Unknown/deprecated tensor type codes remain represented without guessed sizes and explicitly mark the inventory layout incomplete.
- Managed GGUF package completion marker/task inventory now persists storage byte lengths and layout-completeness fields.
- Added synthetic inspector and managed-download integration regressions. Developer-local pytest/Ruff/compileall are pending; no real GGUF, conversion, Core ML runtime or ANE acceptance is claimed. See `docs/history/VALIDATION_LOG.md` and the LGCF-ANE-T1 compatibility matrix.

---

## 2026-12-06 — DRX-01.3 Backend streaming integration (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Replaced Backend wheel staging under App Group with a bounded framed Runner stdin stream; wheel sources are re-opened no-follow and revalidated while streaming in sorted inventory order.
- Added aggregate wheelhouse enforcement at 2 GiB and concurrent bounded subprocess pumps for stdin/stdout/stderr, with timeout/cancellation/process-group termination.
- Runtime Output now arrives as a bounded manifest+payload stream, is spooled to disk, strictly validated and reconstructed under a Backend-owned private temporary root with exact per-file SHA-256, modes, no-follow path creation and owner-bound cleanup.
- Added Backend regressions for no App Group filesystem access, wheel transfer, manifest/file reconstruction, traversal, truncation and cleanup.
- Runner/XPC/Worker APIs and entitlements unchanged. Local Backend unittest/Ruff/compileall are pending; signed end-to-end XPC and real Diffusers installation are not validated.

---

## 2026-12-06 — CU-GGUF.2 real llama-server/real-GGUF smoke harness (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added opt-in `backend/tests/test_gguf_computer_use_live.py`. With explicit executable and model paths, it exercises the production service against the supplied real llama-server and GGUF, including server startup/readiness, private UDS binding, HTTPX UDS transport, API-key authentication, strict JSON Schema completion, response decoding, and process/socket cleanup. It skips when the two required environment variables are absent; a skipped test is not acceptance evidence. The test does not download model data.

Developer-local execution is pending. On macOS, from `backend/`:

```bash
export MYAGENT_GGUF_COMPUTER_USE_LLAMA_SERVER="/Applications/MyAgent.app/Contents/Frameworks/InferenceEngines/llama-server"
export MYAGENT_GGUF_COMPUTER_USE_MODEL="/absolute/path/to/your-model.gguf"
export MYAGENT_GGUF_COMPUTER_USE_MODEL_ID="$(basename "$MYAGENT_GGUF_COMPUTER_USE_MODEL")"
export MYAGENT_GGUF_COMPUTER_USE_THREADS=4
export MYAGENT_GGUF_COMPUTER_USE_GPU_LAYERS=0
export MYAGENT_GGUF_COMPUTER_USE_CONTEXT_SIZE=2048
python -m pytest tests/test_gguf_computer_use_live.py -q -rs
```

Expected acceptance signal: **1 passed, 0 skipped**. Preserve failures verbatim. Optional hardware/model settings may be adjusted to fit the host, but the executable must be the packaged, verified `llama-server` and the model must be a real local GGUF. This smoke does not establish Desktop routing, full Backend validation, model quality generally, or end-to-end CU-I acceptance. Existing focused API/inference pytest (12 passed, 5 subtests), Ruff and compileall PASS evidence remains scoped to the prior test selection; the new live test has not yet been run. See `docs/protocols/LOCAL_GGUF_INFERENCE.md`.

## 2026-12-06 — CU-GGUF.2 focused Backend validation PASS (pytest/Ruff/compileall)

- Developer-reported macOS focused pytest: **1 passed** for the previously failing UDS transport regression; combined API/inference selection: **12 passed, 5 subtests passed, 0 failures**.
- Targeted Ruff: **All checks passed!**
- Targeted compileall: completed without diagnostics.
- Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated CallSpec2 alias.
- This closes the focused pytest/lint/compile gates only. Full Backend validation and live packaged llama-server + real-GGUF interoperability remain outstanding; no full CU-GGUF.2 acceptance is claimed.
- Exact commands and developer-reported evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — LGCF-ANE-T1 managed GGUF compatibility inventory integration

- Wired the bounded GGUFCompatibilityInspector into the existing explicit-consent GGUF package acquisition path after the unchanged metadata-parser gate.
- Persisted the bounded tensor descriptor/type inventory and tokenizer fingerprints in package metadata and the completion marker; capped the serialized report at 16 MiB.
- Inspection/report-bound failures now fail closed before completion-marker publication; existing completion status and non-ready/non-generation semantics are preserved.
- Added synthetic httpx.MockTransport integration regressions for inventory persistence and duplicate tensor-name rejection. No real model was downloaded.
- Local pytest, Ruff and compileall are pending; no PASS is claimed. See docs/history/VALIDATION_LOG.md.

---

## 2026-12-06 — CU-GGUF.2 UDS transport fixture focused pytest PASS

- Developer-reported macOS focused pytest: **1 passed** for the previously failing AsyncClient/UDS transport regression.
- Developer-reported API + inference regression selection: **12 passed, 5 subtests passed, 0 failures**.
- One non-failing AnyIO `PytestRemovedIn10Warning` remains; Ruff/compileall were not rerun in the latest supplied output.
- This closes the focused pytest gate for the corrected test double only. Full Backend validation and live packaged llama-server/real-GGUF interoperability remain open.
- Evidence and exact commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — DRX-01.2 Helper stream adapter source implemented (LOCAL VALIDATION PENDING)

- Replaced Helper's whole-stdin JSON/App Group wheel-stage lookup with a bounded 4-byte big-endian framed request and sequential 256 KiB maximum reads forwarded through the existing XPC prepare/write/verify methods.
- Replaced Helper's App Group Runtime Output materialization with a framed manifest followed by manifest-ordered file bytes streamed from existing XPC output-chunk reads; per-file SHA-256 is checked before successful exit.
- Removed Helper-side App Group wheel source and Runtime Output staging/materialization code; XPC StageStore/Worker and all security gates remain unchanged.
- Added shared bounded framing/aggregate-payload helpers and RunnerTests regressions.
- Source commits: `cfa41ac3b135a71326e5a61f99d95b9e8cca5759`, helper cleanup `c6ad8e12e6c3c6102527c43fb3d955b8ddbed367`, `6a49c9f9ee57093aec9f91a32b71aeca522289f3`, `b6ce73bd088a3a91a94da13735e12794dfc7ed1a`.
- Local macOS build/XCTest pending. Backend integration and signed end-to-end XPC smoke remain pending.

---

## 2026-12-06 — CU-GGUF.2 UDS transport regression fixture correction

- Corrected the AsyncClient test double to capture the real constructor arguments through a factory side effect.
- The regression now asserts that the exact AsyncHTTPTransport(uds=socket_path) instance is passed as the client's transport keyword argument.
- Preserved assertions for constrained JSON, streamed request payload, private UDS path, absence of TCP --port and child-process cleanup.
- No production inference or transport behavior changed.
- Source commit: c3eb53d6ce756fd59d3e2814db69fe94cec8e685. Local pytest/Ruff/compileall are pending.

---

## 2026-12-06 — CU-GGUF.2 UDS transport regression fixture correction

- Corrected the AsyncClient test double to capture the real constructor arguments through a factory side effect.
- The regression now asserts that the exact AsyncHTTPTransport(uds=socket_path) instance is passed as the client's transport keyword argument.
- Preserved assertions for constrained JSON, streamed request payload, private UDS path, absence of TCP --port and child-process cleanup.
- No production inference or transport behavior changed.
- Source commit: c3eb53d6ce756fd59d3e2814db69fe94cec8e685. Local pytest/Ruff/compileall are pending.

---

## 2026-12-06 — DRX-01.1 Runner relay focused validation

Recorded developer-reported local macOS Runner scheme XCTest success (`** TEST SUCCEEDED **`) for the committed bounded streaming relay and existing Runner/XPC/Worker regression suite. The evidence and exact command are in `docs/history/VALIDATION_LOG.md`. This closes only the DRX-01.1 Runner XCTest gate; Helper stream adaptation, Backend integration, end-to-end signed XPC streaming and real Diffusers installation remain pending.

## 2026-12-06 — CU-GGUF.2 bounded response streaming

- Replaced fully buffered GGUF Computer Use completion response parsing with HTTPX streaming and an 8 KiB response-body byte ceiling.
- Rejects oversized bodies as soon as the accumulated decoded bytes cross the ceiling; JSON parsing occurs only after the bounded body has been collected.
- Added a regression proving that the stream is not consumed further after the limit is crossed and that the server process is still cleaned up.
- Updated streaming/cancellation test doubles to use HTTPX's streaming request interface.
- Source commit: cbcd12deb29e96b8f769cf40b14ae4bcb26f3a73. Developer-local pytest, Ruff and compileall are pending; no PASS is claimed.

---

## 2026-12-06 — CU-GGUF.2 repeated-cancellation cleanup validation PASS

- Developer-local focused Backend regression: **11 pytest tests passed, 5 subtests passed**, including the second-cancellation-during-cleanup process-reaping regression.
- Targeted Ruff: **All checks passed!**
- Targeted compileall: completed without diagnostics.
- One non-failing AnyIO PytestRemovedIn10Warning remains; it concerns the deprecated pytest CallSpec2 alias and did not fail validation.
- This is focused Backend evidence only. Full Backend validation, live llama-server/real-GGUF interoperability and overall Computer Use acceptance remain open.
- Detailed commands and evidence are recorded in docs/history/VALIDATION_LOG.md.
- Source commit: 62b204b2f35e46b20b5eb0035d969e35f85ab5b0.

---

## 2026-12-06 — CU-GGUF.2 Native API boundary regression coverage

- Added `backend/tests/test_gguf_computer_use_api.py` for the GGUF Computer Use inference endpoint.
- Coverage includes strict payload allowlisting, fail-closed runtime/server verification, exact service argument forwarding, and stable error-to-HTTP mapping.
- Extended service lifecycle regression coverage for SIGTERM timeout escalation to SIGKILL and process reaping.
- Source commits: `8ec2daf21d11ce0dc24033291b8cd3b01f88e572`, `dba0440810c3da9b00f977f3ef12da1f68ea8410`, `184cfd7834e10600477df09f152f4997e348347`.
- Developer-local pytest, Ruff and compileall are pending; no validation PASS or live model acceptance is claimed.

---

## 2026-12-06 — CU-GGUF.2 focused Desktop validation PASS

- Developer-local Flutter regression selection: **44 tests passed** across model selection policy, operation/model binding, operation service and operation runner.
- Targeted `flutter analyze`: **No issues found** across the five requested Dart files.
- `git diff --check`: completed without diagnostics.
- The Desktop source fixes cover the post-await mounted guard and null-aware test fixture map entries.
- A Dart formatter run was not included in the evidence; full Backend/Desktop suites, live llama-server/model interoperability and overall Computer Use acceptance remain open.
- Detailed commands, output and source commits are recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — LGCF-ANE-T1 bounded GGUF compatibility inventory

Implementation commit: f28d1a58a03650e489414945add20b7695749244.

- Added GGUFCompatibilityInspector as a separate bounded inventory; existing GGUFMetadataParser remains unchanged.
- Added tensor name/shape/type/offset inventory and tokenizer-array fingerprints, special-token IDs, BOS/EOS flags and template/tokenizer JSON digests.
- Added 10 focused synthetic-fixture tests; isolated scratch-harness unittest and compileall passed. Ruff and repository Backend regression suites were not run.
- Pinned/reviewed the external ane-book snapshot and MIT license; rejected converter adoption pending parser hardening, explicit model dimensions, full tensor-type mapping and dependency lock.
- Corrected the exploratory Phi-4-mini Q8_0 artifact lead to bartowski's immutable file commit and reported SHA-256; no artifact bytes were downloaded or verified locally.
- T1 remains PARTIAL / BLOCKED; no model family or converter is approved.

---

## 2026-12-06 — CU-GGUF.2 focused Backend validation PASS

- Developer-local focused pytest: **50 passed, 7 subtests passed** across GGUF inference, Provider Tool capability profile resolution/negotiation, and Provider runtime factory.
- Targeted Ruff: **All checks passed** after the final import-spacing and unused-import corrections.
- Targeted compileall: completed without diagnostics.
- Recorded the non-failing AnyIO pytest deprecation warning and the exact validation sequencing in `docs/history/VALIDATION_LOG.md`.
- The batch contains narrow input-type/error-handling, cancellation cleanup, timeout compatibility and lint/test-maintenance corrections; it does not broaden protocol or execution authority.
- Full Backend, Desktop/Flutter and end-to-end Computer Use acceptance remain outstanding.

---

## 2026-12-06 — LGCF-ANE-T1 external converter feasibility research (PARTIAL / BLOCKED)

- Identified a public model-specific Phi-4-mini Q8_0 GGUF-to-Core-ML porting project and selected Phi-4-mini Q8_0 as an exploratory feasibility-spike candidate.
- Recorded the candidate GGUF artifact revision/digest reported by its Hugging Face file page and documented that these values remain unverified locally.
- Clarified that Core ML Tools accepts TensorFlow/PyTorch graph/model inputs; the candidate path requires architecture-specific graph reconstruction and quantization handling.
- No external converter was vendored, approved or pinned to an immutable revision. No model family/quantization profile was admitted.
- No local tests, conversion, Apple Silicon load/generation, ANE residency or performance validation was run. T1 remains PARTIAL / BLOCKED; T2/T3 remain gated.

---

## 2026-12-06 — COC-001 T3 focused local validation PASS

Developer-local macOS/Python 3.14.6 validation from `backend/` confirms:
- Exact 12-module context-ownership/RequestWorker/ExecutionEngine unittest selection: **150 tests, OK**.
- Targeted Ruff across the 10 T3 source/test files: **All checks passed!** after two test-only import-order corrections.
- `python -m compileall -q agent api tests`: completed without diagnostics.

The focused T3 Backend validation gates are now PASS. No production behavior changed in the import-order correction. Full Backend, Flutter/Desktop, live WebView and overall COC-001 acceptance remain separate. Detailed evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — Provider API Admission and Request State focused validation PASS

Developer-local macOS/Python 3.14.6 validation from `backend/` confirms:
- Provider API Admission: 6 passed, 2 subtests passed.
- Request State response contract: 55 passed, 13 subtests passed.
- Targeted Ruff: all checks passed.
- Only a non-failing third-party AnyIO PytestRemovedIn10Warning was emitted.

The corrected Request State test fixtures are now locally validated. No Production lifecycle, cancellation, ownership, admission or security behavior changed in this test-contract batch. Full Backend suite acceptance remains outstanding (prior baseline: 37 failed, 4,987 passed, 17 skipped, 911 subtests passed). Detailed evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-06 — LGCF-ANE-T1 compatibility feasibility inventory (PARTIAL / BLOCKED)

Registered ADR-137 and LGCF-ANE-1 on main and added `docs/protocols/LOCAL_GGUF_COREML_ANE_COMPATIBILITY_MATRIX.md`. The current GGUF parser reads bounded header metadata only; it does not inspect tensor-level quantization/layout, tokenizer vocabulary/special tokens/chat template, or model operators. Official Core ML Tools inputs are TensorFlow/PyTorch graph/model forms; no exact-GGUF converter is pinned or verified in this repository. `llama` is exploratory only; no representative model, quantization profile, tokenizer profile, converter or conversion fixture is approved. T1 remains PARTIAL / BLOCKED. Local tests and Apple Silicon conversion smoke were not run.

See ADR-137, LGCF-ANE-1 and the compatibility matrix.

## 2026-12-06 — Correct Request State regression fixtures after local diagnostics

- Corrected the uncopyable snapshot fixture to inspect manager-owned state without invoking the deep-copying public getter.
- Aligned the custom-mapping cleanup test with the existing exact built-in-dict rejection boundary; custom mapping accessors remain unexecuted.
- Reset cleanup/reconciliation callback mocks after initial terminalization so each assertion measures only the retry/reconciliation operation.
- No Production lifecycle, cancellation, ownership, admission or security behavior changed.
- Test source commit: `f53f9b16af689d51551f2eceb75361213281a16a`.
- Developer rerun of the two focused pytest files and targeted Ruff is pending; prior run recorded 50 passed / 5 failed for Request State and 6 passed for Provider API.

---

## 2026-12-06 — Provider API admission and Request State test-contract corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Aligned the Provider API admission test double with the production `RequestStateManager.create(..., memory_owner_scope=...)` contract and added an assertion that Provider Panel requests remain Ephemeral. Corrected Request State regression fixtures to use unique Request IDs within the shared isolated test store and aligned malformed-state expectations with the exact built-in-dict and identity-comparison fences already enforced by production. No Production lifecycle, cancellation, admission, ownership or security behavior was changed. Local focused pytest/Ruff validation is pending; no PASS is claimed.

Source commits: `320124dc99d1c59dd8cac760cde3d685b5c8e28a`, `526950b63678d7d248eaf10ea02fb325cf31b7c8`, `97e18428becbc642abcae105a4e1170fd6b00e76`.

## 2026-12-06 — CU-GGUF.2: existing and new GGUF Providers enabled for CU-I (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

New Local GGUF Providers are registered with the reviewed `llama_cpp_chat_completions` protocol and CU-I strict structured-output mode. Before Chat or Settings presents providers, Desktop automatically upgrades each eligible legacy GGUF provider in place only when its Provider type, canonical GGUF endpoint and model package path match. The upgrade preserves the Provider ID and package path, adds the exact model ID/protocol/adapter/tool endpoint, and synchronizes the optional mmproj and text/vision capabilities. A different model path or non-GGUF Provider is not overwritten.

Computer Use proposals run through the verified bundled llama-server and return only constrained JSON. The existing CU-I response decoder, Request/Session provenance, durable admission and TrustedProviderToolConsumer remain the only Tool execution path. Ordinary GGUF chat stays on llama-cli. Local Backend/Flutter validation and real-model acceptance remain pending; no PASS is claimed. See ADR-136 and the local GGUF / Computer Use contracts.

---

## 2026-12-06 — CU-GGUF.2 local Computer Use transport (SOURCE COMMITTED; VALIDATION PENDING)

GGUF Local Providers in the Text & conversation specialty now use CU-I's strict structured-output route over the verified bundled llama-server. Backend-owned JSON Schema constrains the response; the resulting proposal still passes through the existing CU-I provenance, admission and trusted consumer path. The per-interaction server is loopback-only, API-key protected, single-lease and cleaned up on completion, failure or cancellation. Ordinary GGUF chat remains on llama-cli. Local validation and real-model acceptance are pending; no PASS is claimed. See ADR-136, LOCAL_GGUF_INFERENCE.md and COMPUTER_USE_SESSION_CONTRACT.md.

---

## 2026-12-05

- Backend capability probe now tolerates only the exact Flutter Debug VM-service localhost banner preceding Runner capability JSON; unrelated stdout noise remains invalid. Added regression coverage for both cases. Local validation pending.

## 2026-12-05 — Route Diffusers XPC operations through sandboxed Runner (SOURCE COMMITTED; VALIDATION PENDING)

- Added a fixed Runner CLI relay for OfflineRuntimeClient transfer, discard, Worker-command and output-collection operations. The Runner resolves the helper and App Group from its signed bundle and launches the helper as a sandbox-inherited child.
- Changed Backend capability probing to use the Runner-hosted XPC diagnostic and changed all helper operations to use the Runner relay; Backend no longer launches the inheriting helper directly.
- Updated staging adapter regressions to model the Runner launch boundary.
- No installation gate, Worker trust predicate, publisher-provenance state, Release/Profile capability or Registry activation policy was relaxed.

**Validation pending:** focused Backend unittest, pytest/Ruff/compileall, clean macOS Debug build, Runner XCTest, fresh Runner-hosted capability probe, and real in-app installation. No PASS is claimed.

---

## 2026-12-05 — Diffusers XPC readiness diagnostics

Added a bounded diagnostic reason from the signed OfflineRuntimeClient capability probe through Backend review serialization to Desktop. This makes the existing fail-closed blocker actionable without enabling installation. The exact Worker sandbox, sandbox inheritance, network-denial and managed-CPython checks remain mandatory and are repeated before approval consumption. Local validation and target-macOS runtime acceptance are pending.

## 2026-12-05 — Correct Desktop Diffusers metadata-only candidate review

- Updated the Desktop candidate-bound parser to accept a Direct PyPI Diffusers review with incomplete review metadata and `installable=false`, while continuing to reject malformed Boolean state and non-Diffusers non-installable Direct PyPI candidates.
- Updated the Diffusers review screen to retain the candidate for inspection and explain why installation is locked when the signed XPC Worker capability is not verified.
- Kept the Install action guarded by `installable == true`; no consent, download, install, activation or security gate was weakened.
- Updated focused service regression coverage for the non-installable Diffusers review response.
- Source commits: `f48dd9f5ce249307a1db768a4557110d50c3a2c3`, `415e5dc1d3fae1866d93f1c6a2a0935c7dbc517d`, `5aacc70ec43612ee9156a05852f4026dceedddb6`, `92928ca636a3a9bcb2a7ba5946e6483e69b4e32a`.
- Local Flutter formatting, focused tests and analyzer validation remain pending. This is source implementation, not a validation PASS.

---

## 2026-12-05 — ADR-080 CU-I.8 focused validation checkpoint

Developer-reported focused local Backend evidence: **39 pytest cases passed, 9 subtests passed**, with one non-failing AnyIO deprecation warning; targeted Ruff **All checks passed!** after a formatting-only import correction; targeted compileall completed without diagnostics. Test correction commit `54431bdec2920c416429eb63fc2dbc3befec99d6`; Ruff correction commit `1bd4572f315434ef290e0f3124e767e8f9246e60`. This is focused validation only; live Provider and full ADR-080/CU-H acceptance remain open.

---

## 2026-12-05 — ADR-080 CU-I.8 shared response-ingress convergence

- Replaced the mediator orchestrator's direct Request-admission call with the mediator-only `ProviderToolResponseIngress.admit_mediator_intent` path.
- The shared ingress reconstructs and verifies mediator provenance from trusted Backend profile and primary Session state, validates Request/Session/interaction/task/schema/capability binding, and applies the same canonical intent admission path as native and structured-output routes.
- AgentContainer now composes the mediator ingress with the existing Request-bound admission service; no parallel dispatcher, Tool Registry, admission ledger or trusted consumer was added.
- Added three-route integration tests through real Request-bound admission and `TrustedProviderToolConsumer`, plus negative tests for disabled mediator, profile drift, deadline, cancellation, uncertain transport/replay, and projection minimization.
- Source/test commits: `65358db7`, `79c2c6a4`, `b37961c9`, `243914b3`, `c01e4db4`.
- Developer-reported focused local Backend validation is PASS: 39 pytest cases, 9 subtests, targeted Ruff and compileall. This is not live Provider or integrated runtime acceptance; those remain open.

---

Desktop regression source now includes a Task Execution Viewer widget test for the Backend-selected mediator route and exact mediator identity. Test commit: 7a9c47a5b01d2e9b626cb99745febbc943bb62a7.

## 2026-12-05 — CU-I.7 Request-bound active route disclosure

Added durable Backend-selected per-interaction route records, Task status projection and a Task Execution Viewer disclosure. Native, strict structured-output, mediator and unavailable outcomes are distinguishable; unavailable reasons are fixed codes. Focused Backend regression source added; local validation pending. Full CU-I.7 integrated/live acceptance remains open.

---

## 2026-12-05 — Debug-only Diffusers XPC execution bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Scoped native Worker command/output dispatch to Swift `DEBUG`; Release/Profile remain fail-closed.
- The Service advertises execution only after the existing signed Worker, staging, sandbox inheritance, no-network and managed-CPython readiness checks pass.
- Backend now probes the app-bundled OfflineRuntimeClient capability response before allowing Direct PyPI Diffusers consent, and rechecks it before consuming approval.
- Added bounded capability validation and regression coverage for Debug readiness, release-disabled behavior, network entitlement rejection and incomplete Worker probes.
- No environment-variable bypass, arbitrary command path, expanded entitlement or unsandboxed fallback was introduced.
- Local Backend/macOS validation and real in-app PyPI installation remain pending.

---

## 2026-12-05 — CU-I.7 focused Desktop tests pass

Developer-reported macOS validation: both focused Computer Use route test files pass (**8 tests total**), targeted Flutter analyzer reports **No issues found**, and `git diff --check` is clean. The formatter check was not included in this run. This validates the focused Desktop policy/widget suite only; integrated/live CU-I.7 and full ADR-080 acceptance remain open. Test fixture commit: `4cfb8269844ba5f1f3d7fcbaf6d97512669a37d2`.

---

## 2026-12-05 — Stabilize CU-I.7 widget test viewport

Set a deterministic tall test viewport in both Computer Use route screen widget tests so the lazy settings `ListView` builds the mediator control and load-error content under test. Resets test view metrics after each case. Test-only commit: `4cfb8269844ba5f1f3d7fcbaf6d97512669a37d2`. Local Flutter revalidation pending.

---

## 2026-12-05 — CU-I.7 Desktop widget test dependency isolation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

`ComputerUseToolRouteScreen` now supports injected Provider loading and updating callbacks, with the existing ProviderDefinitionService retained as its production default. The widget test now uses deterministic in-memory Provider fixtures and verifies exact mediator Provider/model persistence without relying on a process-global HTTP client. Added a recoverable load-failure regression. Source: `10f86d0e482f4dd5057571cf543f7a4a24d8fb64`; test: `0128dce298ab45e4ce34768a4be7799418064061`. Local Flutter test/format/analyzer validation is pending.

---

## 2026-12-05 — Move managed CPython into the XPC Service bundle (RUNNER-HOSTED PROBE PASS; XCTEST PENDING)

The sandboxed Worker could not `open()` the interpreter in the host app's `Resources` (`managed_python_interpreter_open_failed`). The runtime is now packaged into `OfflineRuntimeService.xpc/Contents/Resources/managed-cpython`, the Worker path/validator and RunnerTests follow, and the Service is re-sealed after packaging. Details: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

---

## 2026-12-05 — Sign managed CPython for sandbox-inherited Worker launch (SOURCE; MACOS VALIDATION PENDING)

Packaging now signs the bundled CPython Mach-O files with the build identity and gives `python3.14` exactly `app-sandbox` + `inherit` entitlements (`backend/scripts/sign_managed_cpython_macos.sh`, `desktop/macos/OfflineRuntimeWorker/ManagedPython.entitlements`), fixing the unsigned-child launch failure of the Worker's Python probe. Details and pending macOS validation: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.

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

## 2026-12-04 — Diffusers Worker runtime probe diagnostics (SOURCE COMMITTED; TARGET VALIDATION PENDING)

The read-only Runner capability probe now reports separate Service Process launch/timeout/exit/response diagnostics, effective Worker entitlement values, and managed CPython bundle/startup status. The Python version probe is skipped unless effective App Sandbox and inheritance are enabled and network-client entitlement is disabled. Output is bounded to fixed status codes and booleans; raw errors, paths, environment values and arbitrary subprocess output are not exposed.

No Worker command execution, pip, wheel installation, Runtime publication or Registry mutation was enabled. Swift and Backend execution gates remain false. Developer-local clean macOS build, Runner XCTest and a fresh Runner-hosted capability probe are pending. See [XPC diagnostic design](desktop/MACOS_OFFLINE_RUNTIME_XPC.md), [Diffusers implementation plan](roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md) and [Validation Log](history/VALIDATION_LOG.md).

---

## 2026-12-04 — Local Chat runtime errors no longer masquerade as Vision failures

- Separated the shared `BUNDLED_RUNTIME_NOT_VERIFIED` GGUF runtime gate from image-specific attachment errors. The code is used by ordinary text inference as well as GGUF Vision inference and now receives a dedicated runtime-readiness message.
- Image capability/projector/media errors are translated to the Vision-specific message only when the current Local Chat Request carried an explicit image attachment.
- Added focused Flutter regression tests for text-only requests, image-bearing requests and the shared GGUF runtime gate.
- Source commit: `c8b768c083bec98e2d581a7205a68e2f535c2f4d`.
- Local Flutter test/format/analyzer validation remains pending; no PASS is claimed.

---

## 2026-12-04 — ADR-080 CU-I.2 targeted Ruff findings corrected on main

- Corrected four import-order findings, removed the unused `asyncio` import, bound the loop-specific mocked response payload to avoid B023 closure capture, and removed one unused local assignment.
- Changes are limited to the four affected Backend test modules; no production runtime behavior was changed.
- Source commits: `1d22442c1de8a526b2b8687efd197b23a8f5e501`, `0eedffe9b86e6a873b5c7c38179c8aacf4c2d1a7`, `9b67de1608ab3d14bdbe9d1dd7b007fd1d9e114f`, `525eb608a9212b507f07f7d8a5312601c5e2511b`.
- Targeted Ruff and focused pytest must be rerun locally against this corrected tree; no post-fix PASS is claimed.

---

## 2026-12-04 — Diffusers Worker Runtime-output handoff focused Backend validation

- Confirmed the Direct PyPI consent provider passes the collected XPC Runtime output to the existing `RuntimeManifestV2Installer` path.
- Installer revalidates the wheelhouse identity and manifest-bound output, copies the tree into Installer-owned private staging, then uses the existing atomic publication/Registry transaction to publish an inactive Direct PyPI record.
- Developer-reported focused Backend pytest: **86 passed, 1 non-failing warning, 4 subtests passed** across the consent provider, consent workflow and Diffusers Runtime Installer tests.
- This does not prove live signed-XPC execution, effective sandbox/network denial, target-Mac installation, crash recovery under live interruption, activation, readiness or inference. Both execution gates remain closed.

See [Validation Log](VALIDATION_LOG.md) and [Diffusers implementation plan](../roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md).

---

## 2026-12-04 — ADR-080 CU-I.2 focused local pytest PASS (developer-reported)

Developer-reported macOS execution from the `backend/` directory of the seven-file CU-I.2 focused selection:

```bash
python -m pytest \
  tests/test_provider_tool_response_ingress_provenance.py \
  tests/test_provider_tool_adapter_bindings.py \
  tests/test_provider_tool_capability_profile_resolver.py \
  tests/test_provider_runtime_factory.py \
  tests/test_provider_bridge.py \
  tests/test_provider_tool_interaction_lifecycle.py \
  tests/test_computer_use_trusted_tool_consumer.py -q
```

**Result:** **85 passed, 1 warning, 11 subtests passed in 0.78s**. No test failures or errors. The sole warning is the non-failing AnyIO `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias. This records focused pytest evidence only. Ruff and compileall results have not been supplied and remain pending; full Backend, live Provider, Desktop/macOS runtime and CU-H end-to-end acceptance are not implied.

## 2026-12-04 — ADR-080 CU-I.2 native route consolidation (SOURCE + REGRESSION COMMITTED; FOCUSED PYTEST PASS; RUFF/COMPILEALL PENDING)

CU-I.2 reuses the closed native request/response adapter registry and the exact Provider-type/protocol capability resolver; no parallel adapter, router, admission ledger or dispatcher was added. Expanded `backend/tests/test_provider_tool_response_ingress_provenance.py` to exercise all four reviewed request projections and matching response decoders through Backend-built `ProviderToolIntent` provenance and the existing Request-bound admission seam: OpenAI Chat Completions, Anthropic Messages, Gemini GenerateContent and Ollama Chat. Existing `DynamicHTTPProvider` transport regressions cover the four protocol-specific wire projections; existing ProviderBridge/RequestWorker/TrustedProviderToolConsumer code remains the only production route from typed transport to admitted Tool consumption. The test addition does not claim a live Provider call or full all-four desktop/macOS acceptance.

**Validation:** source/test and documentation are committed; no local pytest, Ruff or compileall command was run in this environment. Developer-local validation is pending. CU-I.2 is **IMPLEMENTED — VALIDATION PENDING**, not PASS. Structured-output and mediator routes remain disabled; no execution or approval authority changed.

- Added four-protocol native Tool request-projection/response-ingress regression coverage, including trusted intent provenance and the existing Request-bound admission seam. Reused the existing closed adapter registry and production ProviderBridge/RequestWorker/TrustedProviderToolConsumer chain; no alternate dispatcher or authority was added. Focused local pytest PASS (85 tests, 11 subtests; one non-failing AnyIO warning); targeted Ruff/compileall pending.

---

## 2026-12-04 — Diffusers review card layout regression validated

- Expanded the Direct Upstream PyPI Diffusers review card and its activity region to fit the additional candidate details without changing the layout dimensions of other runtime cards.
- Developer-reported focused Flutter validation: **23 tests passed, 0 failed** across the bundled inference engines section and runtime install target policy tests.
- This is focused Desktop regression evidence only; native XPC execution, macOS sandbox/network confinement, real installation and Registry activation remain gated.

Implementation: `0680b3aa1c879e117914e8338e9394135d2aaa82`. Exact command and scope: [Validation Log](VALIDATION_LOG.md).

---

## 2026-12-04 — ADR-080 CU-I.1 focused local validation recorded

- Developer-reported focused Backend suite: **104/104 tests passed** across Provider Tool intent/provenance, contract, admission, interaction lifecycle, ProviderBridge and AgentContainer composition.
- Targeted Ruff: **All checks passed**.
- Targeted Python compileall: completed without reported errors.
- One non-failing AnyIO `PytestRemovedIn10Warning` was emitted.
- This closes the focused CU-I.1 local validation checkpoint only; it does not claim full Backend, Desktop, live Provider, or overall ADR-080 acceptance.

Evidence and exact commands: [Validation Log](VALIDATION_LOG.md).

---

## 2026-12-04 — Preserve inline images in ordinary ChatGPT Web Provider answers

- Captures a request-bound stable assistant-turn HTML snapshot for output-only ChatGPT responses when visible HTTPS image nodes are present.
- Carries presentation HTML separately from response text; Backend validates the original response and output contract before using passive HTML for text-format display.
- Preserves image order and inline placement; existing ConversationTimeline sanitization/rendering is reused.
- Does not change structured output, Action execution, generated-image asset ingestion, Request identity or Request Lifecycle semantics.

Desktop: `c3dc29ba0dc5ae3e6535738f3b86e314bf84da09`; Backend: `e28bd0b70f25f7cd963080c498538c402cd073d9`. Validation pending.

---

## 2026-12-04 — Backend Consent and Desktop Install remain fail-closed pending XPC acceptance

The native XPC Service still reports `execution_enabled=false`. Backend now mirrors that state with `DIFFUSERS_DIRECT_PYPI_XPC_EXECUTION_ENABLED = False`: a Diffusers Direct Upstream PyPI review may be shown, but `approval_ready=false` / `installable=false`, and the approval API rejects approval before consuming the one-time decision. Desktop displays the explicit reason and keeps the Install Diffusers control disabled. This prevents a user-facing Install action from consuming consent and then failing at the native hard gate.

Do not flip the Backend constant or Swift `workerExecutionEnabled` independently. Both may be enabled only after live signed Helper/Worker XPC execution, effective sandbox inheritance, network denial, workspace confinement, and real macOS installation/recovery acceptance pass.

Backend gate and regression: `0881530987aaf1020239310291a60b52982b9fdb`. Desktop gate and widget regression: `fa59ed8a4c1ef40d6334c5f5344c35cadd825795`. Local validation pending.

---

## 2026-12-04 — Diffusers direct PyPI installation routed through isolated XPC Worker

- Connected the ordinary Direct Upstream PyPI approval path to the signed XPC Worker’s fixed Create → Install → Validate sequence.
- Added exact copied-wheel inventory binding before package execution and a direct-provenance Runtime-output publication path.
- Restricted the direct path to CPython 3.14 to match the bundled Worker interpreter.
- Corrected the Desktop Install label and source disclosure: “Install Diffusers” downloads from official PyPI; no local offline ZIP is required.
- Added Backend/XPC/Flutter regression source. Local validation is pending; worker execution gates remain closed.

Commits: `e5a6fdbdffe756d7f3cee66f428980105027481b`, `9fdb48c31d0dedba3c5da466ad5f5fd65ba1f294`.

---

## 2026-12-04 — Fix detached-node image filtering in ChatGPT response capture

Image visibility is now measured against connected Provider DOM elements rather than detached clones; full assistant-message selection includes sibling media, and the bounded HTML snapshot ceiling is 256 KiB. Response-source diagnostics distinguish rendered DOM from network text. Commits: `47d6e1c771b965cf1c020a80c68c6dc9218c8967`, `8a4cc2f4f5347aa2c73dc5f9fe6b71256505a9c5`. Validation pending.

---

## 2026-12-04 — ADR-080 CU-I.1 native ingress focused validation checkpoint

- Recorded developer-local macOS evidence: focused CU-I.1 pytest **101 passed, 1 warning**; targeted compileall completed without errors; targeted Ruff initially found one import-block formatting issue, which `ruff check --fix` corrected, after which the complete targeted Ruff command reported **All checks passed!**
- Synchronized the exact Ruff whitespace-only import-spacing correction to `main`.
- The pytest/compileall evidence predates that final whitespace-only correction and has not been rerun on the corrected commit. This does not constitute full Backend or live Provider acceptance; structured-output and mediator routes remain disabled.
- Detailed commands and evidence boundaries: `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-04 — Preserve inline images from ChatGPT WebView responses

The Desktop bridge now carries a bounded, request-correlated snapshot of ChatGPT's rendered assistant DOM when that snapshot contains successfully loaded HTTPS images. It strips interactive/hidden nodes, retains eligible image elements in their original positions, and falls back to the existing SSE/text response if no eligible image is available. The change does not alter Request Lifecycle or execution semantics. Source: `2f34739d2d7148701458c3cc247855a834b113c6`; test: `fef57ca3e561ab23ba8e3a3c4de3b61bc25d7f71`. Validation pending.

---

## 2026-12-04 — ADR-080 CU-I.1 canonical Tool intent provenance contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `provider_tool_intent.py` and focused contract tests. The versioned envelope wraps the existing immutable `ProviderToolCall` without changing its v1 wire contract. It requires origin (`native_provider`, `structured_output`, or `mediator`), Request/Session/revision, primary Provider/Model/fingerprint, active iteration/interaction, original task-prompt digest, bounded projection digest, and exact Tool schema version/digest. Mediator origin additionally requires separately bound Provider/Model/fingerprint and configuration revision; non-mediator origins reject mediator fields. `assert_matches` checks the envelope against a trusted active Session snapshot and independently supplied expected digests/schema identity. This is a contract primitive only: it does not dispatch, authorize, execute, or yet replace the existing native ingress call path. Existing Session event/replay schema and ProviderToolCall v1 remain unchanged; pre-CU-I sessions are not upgraded implicitly. CU-I.2+ must compose this envelope into the route/ingress path before any non-native compatibility route is enabled.

**Validation:** source and test files committed to `main`; no local Python tests, Ruff, formatting or compile checks were run in this environment. Validation is PENDING and no PASS is claimed.

---

- Added the immutable, versioned `ProviderToolIntent` provenance envelope and focused regression tests.
- Preserved existing ProviderToolCall v1 and Session event/replay v1 for additive migration; historical Sessions are not upgraded implicitly.
- No ingress integration, structured-output route, mediator invocation, Tool/Action authority or execution path was enabled.

---

## 2026-12-04 — Render URL-backed Web Provider response images in Desktop Chat

- Updated the existing RichResponseRenderer to render URL-backed AsyncImage, Markdown image and safe HTML image nodes in provider response order, with no fixed image-count limit.
- Preserve safe numeric width/height attributes, support JSX-style numeric dimension values, and maintain image aspect ratio. Flutter fetches image bytes at display time; no Chat Asset persistence is added.
- Kept the WebView bridge, Provider response envelope, Backend ingress, Request Lifecycle, request identity and Chat message persistence unchanged.
- Added a focused widget regression covering five images, transcript order and explicit dimensions. Local formatter/analyzer/tests and live Provider smoke validation remain pending; see docs/history/VALIDATION_LOG.md.

---

## 2026-12-04 — ADR-080 CU-I.0 contract and threat model frozen

- Froze primary/mediator roles, route precedence and fail-closed behavior.
- Required both immutable primary Request prompt/task digest and versioned bounded projection digest on every intent; mediator identity/configuration is separately bound.
- Set bounded mediator policy: one invocation/one intent per interaction, 8,192 UTF-8 input bytes, 2,048 output tokens (or stricter enforceable Provider limit), min(15s, remaining Request deadline), zero automatic retries, cancellation and late-result discard.
- Documented threat controls, data minimization, migration/replay constraints and preservation of CU-A through CU-H boundaries.
- Documentation only; no runtime source, Session schema, Provider eligibility or Tool/Action authority changed. Local runtime tests are not applicable to this design-only task.

---

## 2026-12-04 — ADR-080 CU-I model-agnostic Tool Calling batch plan

- Added a planning-only CU-I contract for native Tool Calling → strict structured output → optional explicitly configured mediator → fail-closed routing.
- Recorded the existing Provider Tool contracts, adapters, capability negotiation, ingress/admission, trusted consumer, Operation approval and RequestWorker/TaskRunner continuation components that must be reused.
- Defined CU-I.0–CU-I.8 implementation tasks, identity/data-minimization/security invariants, exclusions and local/live acceptance gates.
- No runtime code, Provider eligibility, Tool/Action authority or Computer Use execution behavior changed. CU-I is PLANNED / NOT IMPLEMENTED.

---

## 2026-12-04 — Batch 3 Runtime output receiver validation PASS

- Recorded developer-reported Python validation: compileall passed, targeted Ruff passed, focused pytest **33 passed** (two non-fatal warnings), and XPC receiver unittest **13 tests passed**.
- Recorded the focused manifest/chunk XCTest PASS and full macOS RunnerTests **TEST SUCCEEDED**, including the corrected schema-v2 permission-mode producer.
- Exact commands, result bundle paths and scope limits are in `docs/history/VALIDATION_LOG.md`.
- This validates the receiver source/test slice only. Installer-owned staging integration, real offline installation, effective sandbox/network denial, Registry publication/activation and MPS inference remain open. Batch 3 remains PARTIAL/BLOCKED; Worker execution and publication gates stay disabled.

---

## 2026-12-04 — Provider Tool focused test-fixture corrections

- Updated Anthropic and Gemini response-adapter tests to read arguments through the canonical immutable `ProviderToolCall.to_dict()` projection.
- Rebuilt Provider capability-profile test Session fingerprints from the exact Provider definition under test; production drift detection remains unchanged.
- Updated the API Vision test to decode `httpx.Request.content` with the standard JSON decoder rather than calling an unsupported `Request.json()` method.
- No production runtime behavior, Provider eligibility, Tool authority, or Computer Use security boundary changed.
- Post-fix local pytest validation remains pending; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-12-04 — Batch 3 focused Python and macOS Runner validation

- Recorded developer-reported PASS for the focused offline Installer/verifier/sandbox pytest suite (33 passed), XPC staging unittest suite (9 passed), and macOS Runner workspace XCTest (`TEST SUCCEEDED`).
- Recorded the two non-fatal pytest warnings and the Runner result bundle path in `docs/history/VALIDATION_LOG.md`.
- Validation does not establish live Worker execution, effective network denial, Helper-to-Backend output transfer, managed Installer integration, real installation or Registry publication. Batch 3 remains PARTIAL/BLOCKED; execution and publication gates remain disabled.

---

- Local Ollama Provider creation now records the reviewed ollama_chat_v1 protocol and a same-origin /api/chat Tool endpoint while preserving /api/generate for ordinary inference.

## 2026-12-04 — Model-agnostic Computer Use provider eligibility

- Removed Computer Use model-name allowlists and exact-model declaration as mandatory eligibility gates.
- Added protocol-specific Backend Tool request/response adapters for Anthropic Messages and Gemini GenerateContent alongside OpenAI Chat Completions and Ollama Chat.
- Added automatic reviewed adapter selection from Provider type/protocol; explicit adapter overrides must still match.
- When no exact model-keyed Tool declaration is present, discovery uses the Backend-owned Task Tool Registry ceiling; an exact declaration can only narrow it.
- API Vision now accepts model IDs bound to the exact Provider when the Provider declares vision/image-input and uses a supported typed protocol. Local Ollama retains its live capability probe.
- Desktop model selection now accepts text-generation-capable Vision models on supported transports and requires exactly one selected Provider.
- Security scope is unchanged: application-only Task Tool Registry, no CU-F Workspace Tools, explicit user approval, Backend Action admission, independent verification, and Launch/Focus Action catalogue.
- Local GGUF and WebView remain outside the Backend Computer Use Tool transport; Gemma GGUF projector support is not widened.
- Validation pending; no current Backend/Flutter or live runtime result is claimed.

## 2026-12-04 — Gemma GGUF projector pairing correction (DEVELOPER VALIDATION PENDING)

Current source/test correction commits: `907b9bad7b4e7afb8782a28d55d39cbe4daf9b21`, `8d0200402036ba9e339c8b0e5fb3f3832e8da84c`, `e9b398c507a79d6f839fc99eb0b63c29e5a96b0a`, and `542f6cc182df9b21a22bc9326194f7a9a2a566bb`.

Fixed Local Provider discovery so package membership remains a required constraint and generic projector filenames can be matched safely by an exact parameter-size marker. For `mmproj-model-f16-4B.gguf`, only a 4B main model is compatible through this fallback; a different size or unknown size fails closed. Existing model-family matching remains preferred for named projectors. The sidecar remains non-runnable and is not exposed as a standalone chat Provider. Added focused regressions using `gemma-3-4b-it-q4_0.gguf` and `mmproj-model-f16-4B.gguf`, including a mismatched-size rejection.

**Validation:** source/test changes committed; no Flutter test, Dart formatter/analyzer or live Gemma Vision inference has been run for this revision. Developer-local focused validation is required. No runtime capability or Computer Use permission was widened.

---

---

## 2026-12-04 — Desktop local Ollama provider-ID compile correction (LOCAL VALIDATION PENDING)

Current `main` source commit: `5344022c798bd1c3723ff6de6e265e0a2a4d7ac2`.

Fixed the macOS Flutter compile blocker reported by the developer: `AgentShell` passed `_localOllamaProviderIds` to `AgentHome` without defining that getter. The getter is now derived from the already-loaded enabled provider definitions and includes only providers whose type is `local`, configuration `model_kind` is exactly `ollama`, and ID is a non-empty string. GGUF and API providers are excluded. This is a presentation/capability-classification fix only; no Provider authorization, Tool catalogue, Action catalogue, or Computer Use execution boundary was widened.

**Validation:** no local Flutter command has been run against this commit in the repository environment. The developer must rerun `cd desktop && flutter run -d macos` locally. Treat the compile fix as source-committed / validation pending; do not infer a successful build or app launch. ADR-080/CU-H and macOS runtime acceptance remain open.

---

## 2026-12-03 — T4 outbound verification uses active request state

- Fixed the long-lived Fetch/XHR observer's stale-closure risk: prompt, Provider host, Request ID and fresh-thread generation are read from the active probe state rather than the first request's captured values.
- Recheck active probe identity and correlation after asynchronous request-body reading.
- Treat a null/undefined Fetch init body as absent and inspect a cloned Request input when available.
- Added a regression covering cross-turn proof reuse rejection.
- Exact outbound proof requirements and fail-closed behavior are unchanged. Local Flutter validation and authenticated ChatGPT retest remain pending.

---
## 2026-12-03 — Restore T4 WebView Provider adapter source integrity

- Restored the fresh-thread adapter from the last known compiling source revision after detecting a truncated route matcher and duplicate class/method declarations.
- Reapplied ChatGPT /c/{id} support with a strict 1–128 character ID allowlist, exact outbound prompt proof, same-origin POST evidence, Request/generation binding and one-way route transition.
- Preserved the exact request-body proof and bounded exact visible-user-turn fallback; other Providers remain canonical-route-only.
- Added maximum-length and malformed-route regression coverage. Local Flutter validation is pending; no PASS is claimed.

---

## 2026-12-03 — Fix ChatGPT post-send fresh-thread route binding

- Permit ChatGPT's bounded `/c/{conversation-id}` route only after exact outbound prompt verification.
- Bind the root-to-conversation transition to the active Request ID and fresh-thread generation; reject subsequent route changes.
- Keep all other Providers on their exact canonical route and preserve fail-closed correlation checks.
- Add route-shape regression tests. Local Flutter validation and live ChatGPT retest pending.

## 2026-12-03 — T4 outbound verification fallback for Provider user-turn evidence

The outbound gate retains exact request-body matching as its primary proof. For Provider transports whose Fetch/XHR body is not readable to the page observer, it can also accept a bounded DOM-backed proof: at least one same-origin POST must be observed and a visible Provider user-turn node on the still-current fresh-thread route must match the exact request prompt. The proof remains bound to Request ID and fresh-thread generation; arbitrary POSTs, approximate text matches, stale turns, hidden nodes and unknown verification sources are rejected. Prompt text is compared in-page only and is never logged or returned. This addresses the observed case where ChatGPT displayed the submitted prompt and response while MyAgent timed out waiting for readable request-body evidence.

**Source/test status:** implementation and regression source committed for developer-local validation. No Flutter test, formatter, analyzer or live Provider acceptance was run in this repository-only change. T4 live acceptance remains OPEN until the focused local suite and controlled ChatGPT retest pass.

---

## 2026-12-03 — ADR-080 CU-H H0 source/readiness refresh

- Refreshed the H0 review against current `main` HEAD `4a479a78084a41afc5f033199bc19f58a70842d3`.
- Reconfirmed CU-C observation registration awaits trusted Backend target authorization; CU-E latest local validation is not established; CU-F Workspace mutation remains disabled; CU-G live API Vision/Ollama/WebView acceptance remains open.
- Reviewed the current T4 source-integrity correction (`96e914cc98921c8812ca126633d26b7262770ff3`); structural source inspection shows a single adapter/profile/diagnostic/establish definition. Flutter validation after that correction remains pending.
- Current Offline Runtime/XPC and RunnerTests changes require current-revision macOS XCTest; no local validation or runtime acceptance was run here.
- No ADR-080 Tool, Action, approval or Workspace authority was expanded. H0 remains BLOCKED; H1/H2 not started; H3/H4 locked.

---

## 2026-12-03 — COC-001 T4 sanitized fresh-thread rejection diagnostics

Final source integrity correction: `96e914cc98921c8812ca126633d26b7262770ff3` leaves one canonical adapter class definition. Added privacy-bounded diagnostics for the first live ChatGPT fresh-thread proof rejection. The log reports only sanitized Provider/request identifiers, allow-listed host/path, assistant/user visible-element counts and composer availability/emptiness; it excludes prompt/composer text, response content and credentials. Both contaminated-proof branches now provide consistent composer metadata when available. The caller-visible `provider_fresh_thread_contaminated` reason and fail-closed behavior are unchanged. Diagnostic regression tests were added; local Flutter validation and first live retest remain pending. No PASS is claimed.


## 2026-12-03 — ADR-080 CU-H full runtime acceptance contract

- Added `docs/computer-use/CU-H_FULL_RUNTIME_ACCEPTANCE.md` with the H0–H4 gate order, local Backend/Flutter/XCTest commands, macOS TCC/AX/ScreenCaptureKit and Provider runtime procedures, Full Task E2E, failure/security/recovery matrix, evidence template and PASS criteria.
- Recorded the H0 source-inspection snapshot against main baseline `88f2eb775fbb7de4e90a53a92845469615e00ae9`.
- No production code, Action Catalogue, approval policy, Workspace execution gate or Provider capability was changed.
- H0 remains IN PROGRESS/BLOCKED; no local tests or macOS/Provider runtime acceptance were executed. H3/H4 remain locked.

---

## 2026-12-03 — Batch 3 private Worker workspace handoff

- Extended XPC `verifyStage` so the verified App Group wheel inventory is copied into a fresh private XPC Service TMPDIR workspace before the stage is reported verified.
- Added descriptor-relative no-follow copy, 64 KiB bounded I/O, source/destination SHA-256 checks, strict file ownership/mode/link-count/size checks, private `wheels/tmp/home` directories, fsync and request-bound owner marker.
- Added workspace cleanup to `discardStage`; incomplete bounded cleanup retains the owner marker.
- Added a 2 GiB aggregate wheelhouse request limit and RunnerTests regression source for copy, cleanup, symlink rejection, owner-marker mismatch retention and size bounds.
- This remains staging-only. XPC command dispatch, command-sequence state, Runtime output transfer, effective sandbox/network confinement and Installer integration are not implemented. `execution_enabled=false`; Registry publication remains disabled.
- Source/test commits: `13b8b505`, `9ba62083`, `2e4240a5`, `4a924455`, `6667f635`, `b772f372`, `e681e0c8`, `e7ac7bba`, `30430df4`. macOS build/XCTest revalidation pending.

---

## 2026-12-03 — COC-001 T4 focused Flutter regression validation PASS

Developer-reported macOS Flutter validation passed all **63** tests across the fresh-thread adapter, WebView bridge and AI WebView manager test files after the Dart compile-failure correction. `flutter analyze` reported 141 info-level diagnostics; the supplied output showed no warning/error severity diagnostics, but did not include the process exit code, so no clean analyzer PASS is claimed. Authenticated live WebView acceptance for all five cloud Providers remains pending. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md` and `docs/history/VALIDATION_LOG.md`.

---
## 2026-12-03 — COC-001 T4 compile-failure correction

Fixed two Dart compile errors reported by the first developer-local Flutter test attempt: the outbound prompt verification poll now receives and resolves the Provider profile explicitly, and the JavaScript regex end anchor is escaped for Dart interpolation. The failed run stopped during test compilation, so no test assertions ran and T4 validation remains pending.

---
## 2026-12-03 — COC-001 T4 WebView Provider Isolation (SOURCE IMPLEMENTED; VALIDATION PENDING)

Added Provider-specific canonical new-thread navigation for ChatGPT, Claude, Gemini, Copilot and Perplexity while retaining the persistent WebKit login profile. The adapter requires an HTTPS host/path match, no visible prior user/assistant turns, an enabled empty composer, and an exact request/generation-bound proof. A Fetch/XHR observer verifies that the exact expected prompt is present in a same-origin POST body before response observation begins. DOM/SSE response capture and generated-media provenance are bound to the same Backend Request ID and fresh-thread generation. Unsupported or unprovable states fail closed. Added adapter and bridge regression tests and prevented route navigations from repeating the WebView controller-ready registration callback.

Developer-local Flutter validation, `flutter analyze` and authenticated macOS live WebView acceptance remain pending; this is a source implementation record, not a validation PASS. See `docs/history/COC-001_T4_WEBVIEW_PROVIDER_ISOLATION.md`.

## 2026-12-03 — COC-001 T3 focused local validation PASS

Developer-reported macOS validation after pulling the T3 corrections: 12 focused Backend unittest modules completed with **150 tests, OK**; targeted Ruff reported **All checks passed!**; compileall and `git diff --check` completed without errors. This closes only the scoped T3 validation gate.

---

## 2026-12-03 — Batch 3 Worker fixed-command execution core

- Added the Worker-only `--execute-request` stdin entrypoint and strict bounded response handling.
- Added fixed command plans for managed CPython venv creation, offline installation of the declared wheels only, and environment validation.
- Added Team-bound Service-parent and sandbox-entitlement checks, no-follow wheel metadata/SHA-256 revalidation, no-shell process-group launch, request deadline, cancellation and stdout/stderr bounds.
- Added RunnerTests source for command-plan allowlisting, symlink rejection, stage binding and private workspace permissions.
- This is not XPC execution enablement: Service dispatch and output transfer remain unimplemented; `execution_enabled=false`, Registry publication and activation remain disabled. Local macOS validation is pending.

Commits: Worker `33c6e9a8`, `451f2597`, `6f3eac4d`, `56a63f91`, `92763f48`, `8566310e`, `f6ad8293`, `93b49a03`; protocol `42e496e1`, `893f1bc0`, `acbd2f91`, `5061c967`; tests `6b0ff2c5`, `0412a80e`, `6e7c1012`.

---

## 2026-12-03 — COC-001 T3 regression-test alignment correction (TEST FIX COMMITTED; LOCAL VALIDATION PENDING)

The developer's focused macOS run reported 150 tests with 1 failure and 3 errors, plus two Ruff I001 findings. Review traced the reported failures to stale regression fixtures/assertions rather than evidence of a production context-projection defect: the multi-Provider FakeContext omitted the ContextTracker.add_decision capability; the standalone CHAT/QUESTION response-only test still expected Project-owned mutation despite COC-001's Conversation owner and transient-context policy; and the Conversation response bridge assertion expected a synthetic request ID although the canonical Request identity must remain unchanged. Updated those regression fixtures/assertions and corrected the two import-order findings. No production authorization, memory ownership, provider dispatch, Action execution, or Request lifecycle behavior was relaxed or changed.

The developer-reported compileall and git diff --check completed without reported errors on the pre-correction tree. Post-correction local unittest, Ruff, compileall and diff-check remain PENDING. No T3 validation PASS is claimed; rerun the exact T3 command set after pulling this commit.

---

## 2026-12-03 — Batch 3 focused macOS Python validation follow-up

- Developer-reported focused unittest suite passed **36/36** after the staging-path canonicalization fix.
- Targeted compileall completed successfully for the six affected Python source/test files.
- After the two import-only style commits (`1efd8822`, `44f8c4f5)), targeted Ruff reported **All checks passed!**
- This closes focused Python validation only. Effective macOS confinement/network denial, native XPC/Worker package execution, real offline installation, Registry publication/activation, publisher trust review and MPS inference remain unverified. Batch 3 remains PARTIAL/BLOCKED; execution and publication gates stay closed.

---

## 2026-12-03 — Batch 3 staging executable path alias correction

- Updated `DiffusersOfflineSandboxRunner._validate_command_executable()` to compare the strictly resolved staged executable against the canonical stage root, while continuing to reject a symlink at the final executable component.
- Added regressions for a symlinked parent alias that resolves inside staging and for rejection of a symlinked executable.
- Commits: `3a364f10ef6667a7706acb65aeecd6264738bae6`, `7fa3ec20e59fe496894b7c4e66981339f39e5f98`.
- Developer-local post-fix validation is pending. Batch 3 remains PARTIAL/BLOCKED; Worker package execution and Registry publication remain disabled.

---

## 2026-12-03 — COC-001 T3 Context Projection Enforcement (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a canonical MemoryContextProjection policy for bounded response-only Conversation transcript context and exact owner-scoped execution metadata.
- RequestWorker now forwards the persisted MemoryOwnerScope to ExecutionEngine; Engine validates owner/project/persistence consistency and resolves only the exact ProjectContext or a transient Conversation/Ephemeral context.
- The projected provider prompt remains transient and separate from the original Request task, local routing/capability selection, event metadata and response envelope. It is allowed only for response-only Conversation scope.
- Response-only single/multi-Provider paths share the same scope projection; Project telemetry remains within the exact ProjectContext, while Conversation/Ephemeral telemetry is transient. Action execution authority and WebView thread behavior are unchanged.
- Regression source added/updated in test_memory_context_projection.py, test_request_worker_context_scope.py and test_execution_engine_context.py; existing RequestWorker/lifecycle test engines were adjusted to accept the canonical scope kwargs.
- Source/validation scope: docs/history/COC-001_T3_CONTEXT_PROJECTION.md. Developer-local unittest, Ruff, compileall and diff-check are pending; no PASS is claimed. T4 remains blocked on T3 local validation.

---

## 2026-12-03 — Batch 3 exact Homebrew formula-bin sandbox vnode

- Used the developer's Seatbelt denial log to identify the intermediate formula-level `bin/python` symlink as the remaining reported Homebrew path denial.
- Added exact read/metadata admission for that path only after resolving it to the verified base executable; retained directory-only ancestor metadata and denied-by-default behavior.
- Tightened the host/staging smoke test to use `-S --without-pip`, avoiding unrelated ensurepip/global-site initialization in this interpreter-boundary test.
- Added profile regression assertions for the exact intermediate vnode and its parent metadata.
- Source/test commit: `d29a9685de6faf88552b516ba405514a8e512ea8`.
- Pre-fix developer validation: 34 tests (33 pass, 1 Seatbelt failure), one Ruff I001 finding, compileall passed. XPC import grouping corrected in `81aefad69b7d76a353d78f8c92813818e489e65f`. Post-fix local validation remains pending; Batch 3 stays PARTIAL/BLOCKED.

---

## 2026-12-03 — ADR-080 CU-G live runtime acceptance runbook and boundary documentation sync

- Added `docs/computer-use/CU-G_LIVE_RUNTIME_ACCEPTANCE.md` covering exact API Vision positive/negative disclosure, Local Ollama live `/api/show` and immediate pre-image-POST authorization, and WebView negative confirmation.
- Updated the canonical Computer Use Session Contract and Computer Use architecture overview with the developer-reported focused validation result: 31 passed, 1 non-failing AnyIO warning, 22 subtests; targeted Ruff and compileall clean.
- Updated ADR-080 status and clarified that Ordinary Chat attachment rejection is separate from the Operation-bound Computer Use VisualEvidenceStore and CU-G adapters.
- No capability support or execution authority was expanded. Live API/Ollama/WebView acceptance remains OPEN; CU-H E2E remains separate.

---

## 2026-12-03 — COC-001 T2 focused validation PASS

Developer-reported local macOS validation after pulling origin/main: the six focused Backend unittest modules passed **89/89**; the exact T2 targeted Ruff command reported **All checks passed!**; and `python -m compileall -q agent api tests` completed without errors. This closes the scoped T2 Backend validation gate only. It does not claim full Backend, Flutter/Desktop, live WebView or overall COC-001 acceptance. Detailed evidence: docs/history/VALIDATION_LOG.md; T2 disposition: docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md. Next: T3 — Context Projection Enforcement.

---

## 2026-12-03 — ADR-080 CU-G Ollama pre-authorization regression correction (FOCUSED LOCAL VALIDATION PASS)

- Corrected the missing-callback regression: because image authorization is validated before `httpx.AsyncClient` construction, the test asserts that the HTTP client is never constructed.
- Fixed the reported Ruff I001 import-block formatting issue.
- Developer-reported post-fix local validation: four-module pytest **31 passed, 1 warning, 22 subtests passed**; targeted Ruff over all eight CU-G files **All checks passed!**; targeted compileall over the same eight files completed without errors.
- The remaining warning is AnyIO's `PytestRemovedIn10Warning` for deprecated `_pytest.python.CallSpec2`; it is non-failing.
- Corrective test commit: `36d5429085d513b9422f68ad05092e1cbce21120`.
- Focused CU-G validation is PASS; live API/Ollama/WebView runtime acceptance remains open.

## 2026-12-03 — COC-001 T2 feedback recovery hardening and Ruff cleanup

- Classified malformed event containers, event records and payload mappings as ledger-level failures; custom feedback dictionaries remain isolated to the feedback validation/projection stage so failures are reported at the correct boundary.
- Kept startup recovery per-candidate and fail-closed while allowing guarded extraction failures to be logged without aborting independent candidates.
- Corrected regression fixtures for the canonical rejection digest and Session revision, isolated the terminalization adapter failure test, and installed a real Mock for decomposer failure injection.
- Addressed all seven Ruff findings in the developer-reported target set: BLE001 suppressions are limited to intentional fail-closed exception boundaries; admission capability absence now raises TypeError; import order and both SIM117 findings are corrected.
- Commits: `6ef6a6596986ca8531426483bb4a148dde59ace4`, `085e8e2b365556ebc00f0cedf82c3c88a4e5ab66`, `7f85cb8027dc494b63415263b087654f1358d670`, `c43511fe109f172aa47f5fbbe72a37077bfe38a9`, `a2a62f792c74876350a315c72fd39ac749548b6e`, `c345278f52549aed073a1377233b216c8b620232`.
- Post-fix local unittest, Ruff and compileall have not been run. No PASS or T2 acceptance is claimed.

## 2026-12-03 — ADR-080 CU-G bound Local Ollama response streaming

- Replaced fully buffered `/api/show` capability-probe and `/api/generate` response handling with bounded HTTPX streaming.
- Both decoded response bodies are limited to 8 MiB and fail with `response_too_large` before full-body buffering.
- Added regressions for oversized generation output and oversized vision capability-probe output; the latter verifies pre-image-send authorization is not invoked.
- Provider matrix, loopback endpoint policy, pre-dispatch authorization order and execution authority are unchanged.
- Source commit: `f748863c799e9277f6351770800f53d1ec2537da`; regression commits: `2e1c085850858445aab085dfe6ae278bf9585ded`, `7ea2e3d04dfa7b6ab7a4457d11e665abd5ba0cc0`, `670cb314d89d11601c1140f3e6dbda2ffdfd8c36`.
- Local unittest, Ruff and compileall validation are pending; no PASS is claimed.

## 2026-12-03 — COC-001 T2 feedback recovery regression corrections

- Added a dedicated malformed-ledger exception classification so non-canonical ledger containers fail closed with `COMPUTER_USE_FEEDBACK_EVENT_LEDGER_INVALID`, consistent with the existing regression expectation; no event iteration or feedback claim occurs.
- Corrected the capability-failure test fixture to replace the real decomposer method with an explicit `Mock` before assigning the failure behavior.
- Commits: `0fe471118c9f2ebb2ddf3a1f232fd5cd16aca954`, `43de29d6a00d28461497d650332a2efd6d247668`.
- Local unittest, Ruff and compileall remain pending. No PASS or T2 acceptance is claimed.

## 2026-12-03 — ADR-080 CU-G API Vision SIM117 cleanup

- Combined the API Vision HTTP client and response stream into one async context-manager statement to resolve Ruff SIM117.
- Preserved bounded response streaming and the existing request/response handling behavior.
- Source commit: `4b75ad4c88d446e54ec8382286d2a689a1154bf1`.
- Developer-reported local validation: targeted Ruff passed; the four-module CU-G pytest selection passed (30 tests, 22 subtests; one AnyIO/Pytest deprecation warning); targeted compileall passed.
- Live API/Ollama/WebView runtime acceptance remains open.

## 2026-12-03 — Batch 3 Homebrew sandbox alias and XPC adapter cleanup

- Corrected the Homebrew Cellar layout resolver so it identifies only the exact opt/<formula>/bin/python alias whose resolved target is the already verified base interpreter and remains inside the matching Cellar.
- Added a regression for the standard Homebrew Cellar/opt symlink layout and rejection of an alias resolving outside Cellar.
- Closed the captured subprocess stderr stream after its reader thread drains, preventing the reported unclosed-pipe ResourceWarning.
- Fixed the five reported Ruff findings in the XPC stage adapter (import ordering/collections.abc/type annotation and typed discard-cleanup diagnostics).
- Commit: fce11e9bee21640cf2738e417b7dce6ce3bb4bcd. Developer-reported pre-fix run was 32/33 tests, Ruff 5 findings, compileall pass. Post-fix local validation is pending; no PASS is claimed.

## 2026-12-03 — ADR-080 CU-G bound API Vision response streaming

- Replaced fully buffered API Vision response retrieval with bounded streaming; the adapter rejects decoded response bodies above 8 MiB with a typed error.
- Added a regression test for an oversized Provider response.
- No Provider allowlist, endpoint trust policy, request wire format, Tool eligibility or execution authority changed.
- Source and regression committed; local focused tests, Ruff and compileall are pending. No validation PASS is claimed.

## 2026-12-03 — COC-001 T2 canonical owner-scope admission implemented in source

- Added immutable `MemoryOwnerScope` / `MemoryOwnerKind` with strict Conversation, Project and Ephemeral identity validation.
- Persisted owner scope in RequestStateManager; unscoped and legacy unscoped Requests resolve to Ephemeral rather than the implicit default Project.
- Task API now rejects conflicting owner IDs, validates Conversation IDs and path-safe existing Project IDs, and forwards explicit Project ownership.
- Provider Panel direct-send Requests are explicitly Ephemeral and submit without a Project ID.
- TaskRunner, deferred Request identity, Project Resume Build and RequestWorker now carry/enforce the resolved owner. Conversation/Ephemeral execution receives no Project ID and disables durable ProjectContext.
- Added/updated focused regression source. Local unittest/pytest, Ruff and compileall have NOT been run; no PASS is claimed. Existing Conversation/Project data was not modified.
- Details and local commands: `docs/history/COC-001_T2_OWNER_SCOPE_ADMISSION.md`.

## 2026-12-03 — Batch 3 Managed Offline Runtime Installer scope locked

- Froze the remaining Batch 3 implementation boundary in `docs/roadmap/DIFFUSERS_MACOS_OFFLINE_INSTALL_IMPLEMENTATION_PLAN.md`: fixed Worker command lifecycle, bounded Runtime output transfer, macOS isolation, integration into the existing managed Installer transaction, and adversarial regression coverage.
- Explicitly excluded Batch 4 Desktop UI, Batch 5 target-Mac real-install acceptance and Batch 6 MPS/model inference.
- Confirmed fail-closed behavior: no unsandboxed fallback; Worker execution and Registry publication stay disabled until actual target-host isolation evidence is available.
- Documentation/scope registration only. No application source changed and no tests or platform validation were run; no PASS or Batch 3 completion is claimed.

## 2026-12-03 — ADR-080 CU-G boundary fixed; focused local validation recorded

- Formalized CU-G completion boundary in `COMPUTER_USE_SESSION_CONTRACT.md`: canonical Provider capability matrix, closed Tool adapter eligibility, exact API Vision allowlist, Local Ollama live-probe and pre-send authorization, and explicit GGUF/WebView text-only restrictions.
- Recorded developer-reported macOS focused pytest result (**29 passed, 1 warning, 22 subtests**), targeted Ruff success on eight files, and `compileall -q agent tests` success.
- Formatting was explicitly waived by the developer and is not a CU-G acceptance gate; no formatter rewrite was made.
- Source implementation and focused static/unit validation are complete. Real API/Ollama/WebView runtime evidence remains open and separate from CU-H E2E acceptance. No new Provider capability or execution authority was enabled.

## 2026-12-03 — COC-001 T1 Scope Audit completed

- Added `docs/history/COC-001_SCOPE_AUDIT.md` with the source call graphs for Main Chat, MyAgentWorkspace, Provider Panel, Task API, RequestWorker/ExecutionEngine, Provider connection state and WebView Provider dispatch.
- Confirmed the cloud Provider Panel default-project fallback, missing typed owner scope / Task API project ID, and remote WebView thread reuse.
- Marked COC-001/T1 complete and T2 next in `docs/roadmap/CURRENT_PHASE.md`.
- Read-only source/documentation work only; no application code or runtime user records changed. Local tests/static checks/live WebView acceptance were not run; no PASS is claimed.

## 2026-12-03 — ADR-080 CU-G focused unittest result

- Developer-reported local macOS run: the four focused capability-matrix, Tool profile resolver, API Vision and Ollama inference unittest modules passed **29/29** (`Ran 29 tests in 0.020s — OK`).
- Targeted Ruff and compileall are still pending. This is focused unit-test evidence only; live Provider/runtime acceptance and CU-H/E2E are not implied.

## 2026-12-03 — Register COC-001 context ownership and Provider isolation contract

- Added `docs/protocols/CONTEXT_OWNERSHIP_AND_PROVIDER_ISOLATION_CONTRACT.md` defining Conversation, Project and Ephemeral ownership scopes, explicit no-fallback behavior, fresh WebView Provider threads and request-correlated output capture.
- Registered ADR-131 and extended the Backend Conversation Memory Contract.
- Added COC-001/T1–T7 implementation work packages to the Current Phase roadmap and linked the contract from project context/root index.
- Documentation-only registration on branch `contract/context-ownership-provider-isolation`. No source code changed; no local tests, Flutter checks or live WebView validation were run. No validation PASS is claimed.

## 2026-12-03

- Worker readiness now verifies actual startup of the pinned managed CPython executable using a fixed `--version` probe, strict bounded output and timeout/termination handling. This does not enable package execution or Runtime publication; macOS validation remains pending.

## 2026-12-03

- Hardened managed CPython Worker readiness by checking ARM64 Mach-O headers for the pinned interpreter and shared library without executing either binary. Added regression coverage for wrong-architecture files. Execution and Registry gates remain closed pending macOS validation and the remaining transaction/output-transfer work.

## 2026-12-03 — ADR-080 CU-F mutation guard focused validation PASS

Developer-reported post-pull validation on macOS, after fast-forwarding `main` to `52f1264b2d32c8169f7817de1b6af2028682ee3b`:

- `python -m unittest tests.test_process_manager tests.test_workspace_publication tests.test_filesystem_management tests.test_computer_use_workspace_tool_handlers`: **73 tests, OK** (2.018s).
- Targeted Ruff over `agent/process_manager.py`, `agent/filesystem.py`, `tests/test_process_manager.py`, and `tests/test_workspace_publication.py`: **All checks passed!**
- Targeted `python -m compileall -q` over the same four files: completed successfully with no output/errors.

This closes the previously pending focused validation for the CU-F ADR-080 mutation guard regression correction. It confirms the covered cancellation/admission, filesystem publication, and partial Action-batch regressions pass in the developer's local environment. Scope is limited to these four unittest modules and the listed lint/compile targets; it is not a full Backend suite, macOS app/XCTest, E2E, or production Workspace mutation acceptance. Production `execute_workspace_action` remains gated; no in-flight syscall interruption guarantee is added.

## 2026-12-03

- Tightened macOS Offline Runtime Worker readiness: the probe now requires the exact pinned bundled CPython 3.14.10 runtime layout and bounded no-follow provenance validation; added regression coverage for valid metadata, provenance drift and interpreter symlinks. Standalone Swift helper smoke passed; full macOS XCTest/build/XPC validation pending. Worker package execution remains disabled.

## 2026-12-03 — Correct CU-F per-syscall mutation guard regressions

- Fixed ProcessManager mutation admission to pass the manager instance into the shared cancellation/deadline assertion helper. This restores callback admission and allows cancellation-between-syscalls behavior to execute.
- Bound component/descriptor and write-chunk values in filesystem callbacks, avoiding late-bound loop variables without changing syscall boundaries.
- Narrowed invalid-context and test exception types to satisfy Ruff.
- Source commits: 8b000fc71ded0705d4b1afbd0f8098e387813442, 939172fcaec56b3ce589ad122c1ceab8e3f8349b, c962d69cce750a22a1104b70948b1259b12a7cfc, 3e1b09d68af38a49e6f38d80733a838f9316da98; test cleanup: 3593630145df2a94df8af78733fce4d72964a7a2.
- Pre-fix developer validation: 73 tests (3 failures, 2 errors), Ruff 7 findings; compileall passed. Post-fix local validation pending. Production Workspace mutation remains gated.
## 2026-12-03 — CU-F per-syscall cancellation/deadline fencing

- Reworked the ProcessManager mutation guard to release the global lock during Action-level work and acquire it only around each guarded filesystem/durability syscall.
- Routed Workspace directory creation, staged file creation/writes/fsync/publication, delete/rmdir, atomic rename and directory creation through the per-syscall fence.
- Added regressions for cancellation between steps, cancellation serialized against one admitted syscall, and deadline expiry after Action admission.
- Kept private temporary staging cleanup best-effort and preserved the production Workspace mutation gate.
- Local validation pending; in-flight syscall interruption is not claimed.

## 2026-12-03

- Hardened the macOS offline Worker v1 request decoder: wheel descriptors now reject unknown/missing keys and malformed non-object entries. Added Runner XCTest regression source. Commits: `ca92226fd5d89cd0250df4390faf8370715f55ec`, `ee06dd75fbcbdeed07b08910ebf8268a18c44a78`. Standalone Swift schema smoke passed; full XCTest/macOS validation pending.

## 2026-12-03 — Harden XPC wheel transfer request bounds

Corrected wheel basename matching for literal `.whl` suffixes, aligned helper process timeout with the per-request Worker envelope, and added regression source for partial-copy cancellation and per-request timeout. Commits: `162d05f69582e4d5779c03c9df2bdf0dcf2813ca`, `73d473e0dda277e6e8fb0069269948d61d1a2e32`. Local compile/unittest/Ruff pending.

## 2026-12-03 — Workspace filesystem focused validation PASS

Developer-reported focused Backend validation passed: 32/32 tests across Workspace publication and filesystem management, Ruff clean on the three targeted files, and compileall completed without errors. This validates the recent directory-deletion deadline guard and macOS fail-closed rename regression correction. Full-suite and production mutation acceptance remain gated. See Validation Log commit `cbf840747727eb143424336dff87b74bf0c76e65`.

## 2026-12-03 — Correct macOS atomic rename regression expectations

Updated the macOS missing-native-primitive test to expect fail-closed `ENOTSUP` rather than a portable fallback, while asserting source and destination remain unchanged. Consolidated ten reported Ruff SIM117 nested context managers manually. Commits: `032fafb3e138cb16a0c8efe70de026f6abe66ae0`; `0a563f888c691e9a7e766fe1a60af7b895bd5e64`. Local revalidation pending.

## 2026-12-03 — Diffusers offline XPC transfer cancellation source

Added cancellation propagation to the Backend wheel-transfer adapter. Cancellation is checked during wheel hashing/copying and helper execution; the signed helper runs in a dedicated process group, with SIGTERM/SIGKILL escalation and best-effort remote/local stage cleanup. Added regressions for cancellation during copy and helper execution. Source commits: `fab6124a9f40132147ffb01440e23ff10659a666`, `a21a8fce4dff1bb32911a6105d25c236eff0f0f4`, `df918ef52b96ddd9a14b9b99effe47f91ea93cf7`; regression commits: `a5c9fd9da184dc9a725fa1c9c3552a5bbb07e425`, `a20d7da05f4be4b40c1e868a34b452f72c29b892`, `bb5ce97e4cc0fddb880359fba7ef736593b2133b`, `6699af8716a27842eae0361d38f11b9451a249bf`. Local validation pending; Batch 3 remains PARTIAL/BLOCKED.

## 2026-12-03 — Guard Workspace directory deletion with Request deadline

Added `ProcessManager.assert_current_mutation_allowed()` immediately before `FileSystemManager.delete_directory` performs `os.rmdir`, and added a regression proving an expired mutation deadline leaves the directory untouched. Source: `350ac00b0ce8d9a05e4856e8fc8fe103a4b69ac9`; test: `84777be3a2ab754a789beb5fe63c9224ce45fa16`. Local validation pending; in-flight syscall interruption and production Workspace mutation gates are unchanged.

## 2026-12-03 — CU-F Desktop approval UI post-fix validation

Developer-reported targeted Flutter analyzer now reports `No issues found!` for ConversationTimeline and the two focused test files. Workspace Operation service and approval widget tests pass **12/12** after source cleanup commit `974016cb5f9c678a4128364acede36c601bb958d`. No formatter or dependency upgrades were performed. Full Desktop/macOS/E2E acceptance and production Workspace mutation remain gated.

## 2026-12-03 — CU-F Desktop approval UI focused validation

Developer-reported focused Flutter tests passed 12/12. The analyzer surfaced four informational style findings in ConversationTimeline; the redundant import and string-concatenation suggestions were corrected in commit `974016cb5f9c678a4128364acede36c601bb958d`. Post-fix validation remains pending. No formatter was run. Full Desktop/macOS/E2E acceptance and production Workspace mutation remain gated.

## 2026-12-03 — Verify embedded Offline Runtime Worker and live XPC capability discovery

Recorded developer-local evidence that a clean macOS Debug build embeds the Worker with the exact fully-qualified signing identifier and expected Team ID, both Worker and XPC Service pass strict code-signature verification, and the Runner-hosted capability probe successfully receives `worker_verified_execution_disabled` with `worker_ready=true`. No execution, sandbox, Team-bound signing, or Registry policy was enabled. Stage/transfer and full integration validation remain outstanding.

## 2026-12-03 — CU-F focused Backend validation PASS

Developer-reported targeted Ruff validation passed, and the focused provider-tool-definition, Workspace-tool-handler and Agent-Container-composition unittest selection passed 51/51. The evidence is limited to those named files/modules; full Backend, Desktop, E2E and packaged pytest runtime validation remain outstanding. Frozen builds continue to fail closed by omitting Workspace pytest execution until a trusted interpreter is available.

## 2026-12-03 — Persist explicit Worker code-sign identifier flag

Added `OTHER_CODE_SIGN_FLAGS = "--identifier $(PRODUCT_BUNDLE_IDENTIFIER)"` to both Debug and Release configurations of the `OfflineRuntimeWorker` target. A developer-local direct-target build using the equivalent explicit command-line override demonstrated that Xcode forwards the flag to `codesign`, producing the required fully-qualified CodeDirectory identifier with the expected Team ID and a valid strict signature.

Source commit: `79b7b195d25f7b1e0f002d59d4579c225c3ac865`. The persisted setting still requires validation through a clean Runner build and inspection of the embedded Worker; no XPC execution capability is enabled.

## 2026-12-03 — Worker code-sign identifier override did not affect the embedded Mach-O signature (DIAGNOSTIC CONFIRMED; ROOT CAUSE STILL OPEN)

Developer ran `git pull origin main`, `flutter clean`, and `flutter build macos --debug`; the Debug app build succeeded. On the freshly rebuilt embedded Worker, `codesign -dv --verbose=4` still reports `Identifier=OfflineRuntimeWorker`, while `TeamIdentifier=J2NACNR7GZ`. `codesign --verify --strict --verbose=4` succeeds (`valid on disk`, `satisfies its Designated Requirement`, exit 0). The capability probe returns `{"execution_enabled":false,"schema_version":1,"staging_available":true,"status":"worker_signature_invalid","worker_ready":false}` with process exit 0.

This falsifies the prior assumption that setting `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"` in the Worker target is sufficient to control the CodeDirectory identifier for this embedded Mach-O tool. The Team identity and signature integrity are confirmed; the signed identifier remains mismatched, so the exact verifier correctly rejects the Worker. Do NOT weaken the verifier to accept the short executable name, alter Team-bound requirements, or relax sandbox entitlements.

Next diagnostic is to inspect the effective Worker target build settings (`CODE_SIGNING_IDENTIFIER`, `PRODUCT_BUNDLE_IDENTIFIER`, `OTHER_CODE_SIGN_FLAGS`, `TARGET_BUILD_DIR`, `FULL_PRODUCT_NAME`, `EXECUTABLE_NAME`) and the actual Xcode `codesign` invocation from a verbose Worker-target build. This will establish whether Xcode ignores/overrides the identifier setting or a later embedding/signing phase replaces the signature. No further source change is justified until that evidence is available.

Validation scope: Flutter Debug build PASS; embedded Worker strict signature integrity PASS; Team ID observed as expected; code-sign identifier check FAIL; read-only capability probe completes but reports `worker_signature_invalid`. XCTest and full XPC staging/transfer validation were not run in this report. Batch 3 remains PARTIAL/BLOCKED, `execution_enabled=false`, and Registry/package execution gates remain closed.

## 2026-12-03 — Pin the Worker code-sign identifier explicitly (SOURCE COMMITTED; LOCAL MACOS VALIDATION PENDING)

Developer-local inspection of the embedded Worker showed a valid strict signature and the expected Team ID and sandbox entitlements, but `codesign -dv` reported `Identifier=OfflineRuntimeWorker` while the Worker target's `PRODUCT_BUNDLE_IDENTIFIER` and the Service verifier require `dev.miladshz.myagent.OfflineRuntimeWorker`. The target is a Mach-O tool product (not an app bundle), and the signature reports `Info.plist=not bound`; the product bundle identifier alone therefore did not produce the required code-signing identifier in the signed executable.

The Worker Debug and Release configurations now explicitly set `CODE_SIGNING_IDENTIFIER = "$(PRODUCT_BUNDLE_IDENTIFIER)"`. This aligns the actual signed CodeDirectory identifier with the existing exact identifier and Team-bound verifier. No signing requirement, Team-ID check, App Sandbox entitlement, inheritance entitlement or network restriction was weakened. Existing protocol tests already reject any signing identifier other than the exact fully-qualified Worker identifier.

Developer evidence before this source correction: `codesign --verify --strict --verbose=4` returned `valid on disk` and `satisfies its Designated Requirement`; Worker Team ID was `J2NACNR7GZ`; effective entitlements were only `app-sandbox=true` and `inherit=true`. These results validate signature integrity and entitlements, not the expected identifier or live XPC capability handshake.

Next local gate: clean/rebuild the Debug app, confirm `codesign -dv --verbose=4` reports `Identifier=dev.miladshz.myagent.OfflineRuntimeWorker`, rerun strict signature verification, then rerun the read-only Runner capability probe. Build, XCTest and live XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; `execution_enabled=false`; package execution and Registry publication remain disabled.

## 2026-12-03 — Apply XPC peer signing policy per accepted connection (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

The macOS crash report identified the service's faulting frame as `-[NSXPCListener setConnectionCodeSigningRequirement:]` at `OfflineRuntimeService.swift`. The process faulted inside `xpc_connection_set_peer_code_signing_requirement` before accepting a request. Runner, Service and Worker signatures and expected Team IDs were all confirmed equal to `J2NACNR7GZ`.

The service now builds the same closed peer requirement for exactly the Runner and OfflineRuntimeClient bundle identifiers and the validated ten-character Team ID. It parses that requirement with Security.framework before listener startup, then applies it to each incoming `NSXPCConnection` in `shouldAcceptNewConnection`, before `resume()`. The crashing listener-wide setter is no longer called. This preserves reciprocal Team-bound peer authentication; it does not relax signing checks, App Sandbox, App Group, Worker entitlements or the invariant `execution_enabled=false`.

Added XCTest coverage for the exact two-client requirement, Security.framework parsing and invalid Team ID rejection. Local macOS build, XCTest and live XPC handshake are pending; no successful handshake is claimed.

## 2026-12-03 — Classify XPC capability diagnostic failures safely

Replaced the generic Runner diagnostic failure with a stable allowlisted category. Remote-object proxy failures are distinguished from connection invalidation; unknown errors map to a fixed fallback. Raw NSError text and paths are not logged. Added XCTest coverage for the mapping. This is diagnostic-only; Worker execution remains disabled.

Commits: `d08995991aa20eaa979a1d39d4cbaf05cf96f9ed`, `fb54a267fc350400cbef98b8cd559f327b23ce17`, `6cab46dc69e2bf6b78e6ea08d4b683aaeb0c4678`. Local validation pending.

---

## 2026-12-03 — Align XPC Worker verifier with Xcode embed location

Defined the embedded Worker path components in the shared protocol and updated Service static verification/runtime probing to use `Contents/MacOS/OfflineRuntimeWorker`, matching the actual Xcode bundle layout. Added an XCTest for the fixed path contract. Existing strict signature, Team ID, entitlement and execution-disabled checks are unchanged.

Commits: `861be1f0e11ad79a4f6f27682fe4b2abb6fcdc40`, `e94c08442a4d769ddb74cc49a3960ff439e4104a`, `be07ebc67d6ea1d54cce2ce6d6fc9ffecb54cb1e`. Local validation pending.

---

## 2026-12-03 — Isolate Runner XPC diagnostic from Flutter startup

The exact `--offline-runtime-capabilities` invocation now bypasses Flutter superclass startup and probes the XPC service from the sandboxed Runner process. Normal app startup is unchanged. This prevents missing Debug local-client authentication configuration from blocking a read-only XPC diagnostic. Source: `cf250ee18aa99d771d9aa1848bdf3f5589d8a12f`. Local validation pending; execution remains disabled.

---

## 2026-12-03 — CU-F recovery persistence-failure isolation regression

Added a regression proving that an ordinary persistence failure while fencing one expired Workspace Operation does not abort recovery of an independent expired claim. The failed candidate remains eligible for a later recovery sweep; the independent candidate is fenced as `outcome_unknown`; a subsequent sweep completes recovery without replay. Test commit: `f855db68197d76bb5589f198b68c5f270055f41c` (test source); import-order-only follow-up: `68be557931facd7168879f454e994c6145dfe780`. Local validation pending; production execution gates unchanged.

---

## 2026-12-03 — CU-F isolate malformed records during Workspace Operation recovery

Changed `WorkspaceOperationStore.recover_interrupted_executions` to isolate read/validation/persistence failures per record. A bad candidate is not modified or assigned a guessed terminal state; independent expired claims continue to transition to `outcome_unknown`. Added a regression proving a corrupt JSON record does not block recovery of a separate expired lease. Metadata-only diagnostics are emitted and process-control exceptions propagate.

Commits: `596ef9c45c449e28248ae8b8032fc885a7dc622b`, `a30cf5216fd6ca606db5b50d5dd154a1d572731d`. Local validation pending; production execution gates unchanged.

---

## 2026-12-03 — CU-F Workspace Operation Store local validation

- Recorded developer-reported local validation for strict persisted schema and identifier checks: focused unittest suite 27/27 passed; targeted Ruff check passed. Formatter was not run/reported. Production Workspace mutation gate remains closed.

---

## 2026-12-02 — CU-F persisted Operation identifier validation follow-up

- Persisted Operation and Approval identifiers are now exact-string checked before regex matching; malformed numeric Approval IDs fail closed through the ledger error boundary. Added a fifth focused regression. Source: `f4b70fe64f06420dad62162fb8525ef1f373d81b`; test: `8aa1cd8e36a5c5c3a880c0472fca9504d071da1c`. Local validation remains pending.

---

## 2026-12-02 — CU-F persisted Workspace Operation schema validation hardening

- Hardened persisted Workspace Operation validation against boolean schema-version values and non-object envelopes; digest verification now rejects malformed input shapes before canonicalization. Added four focused regression tests. Source: `1ed72bd942f233ad3aa1092472c1840df944acfa`; tests: `0a1246627d44d938e07558625cf469f4272c07fc`. Local validation pending; production mutation gate unchanged.

---

## 2026-12-02 — Read-only XPC capability diagnostic entry point
- Added `OfflineRuntimeClient --capabilities` as a fixed read-only command that invokes the existing signed, bounded XPC capability handshake and returns bounded JSON. No stage creation, wheel transfer, package execution or Registry mutation is performed.
- Added regression coverage for exact diagnostic fields, output size and the disabled execution flag.
- Source commits: `894fc2586143124cc8816408863d7d580f93e4f5`, `fcc06209ebbbd13dbab5af41db2881f79082b3af`, `7e0d034a1046107afa11eada472d97713323135c`. Local macOS build/test and handshake pending.

## 2026-12-02
- Disabled Xcode base-entitlement injection for OfflineRuntimeWorker Debug and Release. This prevents the automatically injected `get-task-allow=true` value that violated the existing Worker signing-metadata allowlist. App Sandbox, sandbox inheritance, Team signing and execution-disabled policy are unchanged. Commit: `45e67c8f958cf707a45e2a50df9929c36c9bfde4`.

## 2026-12-02 — macOS XPC embed destination path correction

- Set Runner's `Embed XPC Services` copy phase destination path explicitly to `$(CONTENTS_FOLDER_PATH)/XPCServices`; retained destination subfolder spec 16, signing attributes, target dependency, and XPC product reference.
- This follows developer-reported evidence that the prior Debug build omitted the service and Repository inspection showing an empty `dstPath`.
- Source commit: `0926ee8fe559566278edcd6a6cd3f0a97d18daa0`.
- Local macOS validation remains pending; no XPC embedding or handshake PASS is claimed. Execution and Registry gates remain closed.

---

## 2026-12-02 — CU-F bounded Workspace writes and atomic platform rename

- Added a 1 MiB UTF-8 publication ceiling and limited each file-write syscall to 65,536 bytes, with Request mutation deadline checkpoints between calls and before file/directory fsync.
- Replaced racy check-then-rename fallback with Linux renameat2(RENAME_NOREPLACE) and macOS renameatx_np(RENAME_EXCL); unsupported environments fail closed.
- Added regression coverage for payload limits, bounded writes, deadline-expiry cleanup, native exclusive flags and unsupported-platform behavior.
- Source commit: e5d2b7e38b95e6cf171009281997a0c06b07b069, dc68c609cd165fd8da1b317fbbb9f7e76caa03ed; test commits: 9dc22b49e80882aca0b69058600ad84aedc6f7a5, 2cb2884c2d88e43358f01a4a1af069a7fe672b79, 9da8081a077b6e1317e572bf1bc2f5dd018b047b, d4d326f655ae1ca1ab1bfb6cbe773f478f7a8dd9, c71df4fd68fe39c65e245730d93209e2d8f49bc1, 802f938b68efe7b17321a2bf9642ad0503e957aa.
- Local validation remains pending. In-flight syscalls/fsync are not forcibly interrupted; production Workspace mutation remains disabled.

---

## 2026-12-02 — macOS XPC service product reference correction

- Changed Runner's `OfflineRuntimeService.xpc` product reference from `wrapper.xpc` to `wrapper.xpc-service`, matching the XPC-service target product type and the Xcode-normalized local project.
- Kept the existing Runner target dependency, XPC Services copy phase, signing attributes and sandbox/entitlement configuration unchanged.
- Source commit: `0f2bde872f3e1c1f5329cb85fbfc1c488e7cc4a7`.
- Local macOS rebuild, embedded bundle verification, nested signing/entitlement inspection and live XPC handshake remain pending; no integration PASS is claimed.

## 2026-12-02 — CU-F Partial Effect regression local validation PASS

- Developer pulled `main` through `dd89048a5374b7f20d160d6d4f5d8d4aa6de894a` and ran all six focused unittest modules: **72 tests, OK**.
- The new Partial Effect / durable UNKNOWN / no-replay regression is included in that run.
- Four-file targeted Ruff check, including the modified Workspace handler test, returned **All checks passed!**
- Runtime Extension and Managed Runtime diagnostics were log output; unittest reported no failures/errors.
- This is scoped local evidence only. Production Workspace Action execution remains gated pending remaining CU-F acceptance work.

## 2026-12-02 — CU-F partial Action-batch effect regression

- Added a handler-level regression for a two-Action approved batch where the first filesystem effect succeeds and the second Action fails.
- The test verifies partial effects are not rolled back or misreported as a clean failure: the Operation becomes durable `outcome_unknown`, survives reopening the ledger, and cannot be replayed by repeating the Tool call.
- Source/test commit: `72f7168ae3cac45f35f86d71ee61e69ecc322ea2`.
- Local validation of this new test is pending. Production Workspace mutation execution remains gated.

## 2026-12-02 — CU-F six-module unittest and targeted Ruff PASS

- After pulling the latest `main`, the developer reran the six focused unittest modules: **71 tests, OK**.
- The three-file targeted Ruff command covering Workspace Operation Store source and its related test modules returned **All checks passed!**.
- This closes the pending revalidation after the final import-spacing-only correction.
- Evidence is local and developer-reported; it does not claim full-backend lint, Desktop/Flutter, E2E, or production acceptance. Production Workspace Action execution remains gated.
- Next CU-F work: partial-effect/UNKNOWN persistence and no-replay regression coverage, syscall boundedness/platform semantics audit, and Desktop approval-surface validation.

## 2026-12-02 — CU-F final targeted Ruff import-spacing correction

- Developer-local six-module unittest selection passed: 71 tests, `OK`.
- The follow-up three-file Ruff check found one remaining `I001` in the Workspace Operation Store test module, caused by an extra blank line after imports.
- Removed the excess blank line in formatting-only commit `5f7cf057a25ea842a5a391f9abb325a2d04bfa5f`.
- The 71-test evidence predates this whitespace-only change. Post-fix Ruff and unittest revalidation are pending; production Workspace Action execution remains gated.

## 2026-12-02 — CU-F expanded regression PASS; targeted Ruff cleanup committed (REVALIDATION PENDING)

Developer-local six-module unittest run after the two contract corrections: **71 tests, OK**. This supersedes the earlier 69/71 failure evidence for the corrected tree. Runtime Extension state-store and Managed Runtime release-composition messages appeared as logs; unittest reported no failures or errors.

The subsequent targeted Ruff command over the Workspace Operation Store source and its two related test modules reported 24 findings: import ordering, typing.Mapping modernization, datetime.UTC modernization, one nested context-manager simplification and one unused local assignment. Corrected these directly on main without unsafe autofixes:
- b05ed098837ed2f3bdd9a87881e6e60cabdc4124 — Store import grouping, collections.abc.Mapping, and consistent datetime.UTC use.
- 991a993e4abcb19e671d765fe1e641ffb7542b20 — test import/UTC cleanup, combined context managers, and unused assignment removal.
- 1d8e7c6aa5ba5f5ebe72d365f5f0d4256563873a — Provider Tool test import formatting.
- 3d176cca834768f2079ac4d976f47af3a0aba607 — corrected test-block indentation after combining context managers.

The 71/71 result is developer-reported local evidence on the tree before these Ruff-only cleanups. Ruff and tests have NOT been rerun after the latest commits; no post-cleanup PASS is claimed. Next step: pull main, rerun the six-module unittest command and the three-file Ruff command. Production Workspace Action execution remains gated.

## 2026-12-02 — CU-F regression contract corrections

- Aligned Workspace Operation Store test-target validation with the trusted handler: only canonical `test_*.py` targets are accepted; `*_test.py` aliases are rejected.
- Updated the Provider Tool Registry contract test to include the registered fixed-profile `run_workspace_tests` tool.
- The developer's pre-fix expanded local run was 69/71 (two failures). Both corrections are committed; post-fix validation remains pending.
- Evidence and exact failure details: `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — CU-F current execution and Desktop approval contract clarified

- Reconciled the Workspace Session contract with current source composition: Provider schema includes both Workspace execution tools, while production Action mutation remains disabled by the default-off handler gate and missing production ActionExecutor/ActionValidator injection.
- Recorded that the fixed-profile Workspace test handler is exposed through production ProcessManager composition and that the independent Flutter approval service/card is implemented in source.
- Explicitly separated source implementation from pending local Flutter/backend regression validation and retained the production mutation gate.
- Details: `docs/protocols/COMPUTER_USE_SESSION_CONTRACT.md`.

## 2026-12-02 — CU-F targeted Ruff validation PASS (USER-RUN)

- Developer pulled `origin/main` through `ffea0a2779494604b3db2a1bece28281c5733bdf` and ran targeted Ruff from `backend/` over the seven CU-F source/test files.
- Result: `All checks passed!`; no findings remain in the targeted set.
- This is a focused lint PASS, not a full-backend lint or Desktop/E2E validation.
- The previously reported 37/37 focused unittests predate the final import-order-only edits and were not rerun by this command.
- Validation evidence: `docs/history/VALIDATION_LOG.md`. Production Workspace mutation dispatch remains gated pending remaining CU-F acceptance work.

## 2026-12-02 — CU-F targeted test evidence and Ruff remediation (SOURCE COMMITTED; RUFF REVALIDATION PENDING)

The developer supplied local backend validation output from the current CU-F workspace. The focused unittest suite `test_computer_use_workspace_tool_handlers.py` passed all 16 tests, and `test_process_manager.py` passed all 21 tests (37 tests total). The same run reported 29 Ruff findings across the seven targeted files. The findings were reviewed and remediated in source: import ordering and safe modernization, explicit type errors for invalid input types, and simplification of equivalent nested conditions. Broad exception handling that deliberately preserves fail-closed validation, partial-effect handling and durable UNKNOWN recovery remains explicit and documented with targeted Ruff suppressions; UTC-Z parsing retains compatibility rather than applying Ruff's unsafe FURB162 suggestion. No unsafe autofix was applied.

The remediation was committed directly to `main` in these focused commits:
- `f5a29f6776af7abbd2c1e0e4cb416e8fa106f81a` — ActionExecutor exception-boundary annotations and import spacing.
- `643e0331c86d6cf2f483baf7b1b92778454cf368` — ActionMutationContext typing/import cleanup.
- `b2b0ef9d82aa7f873ba9574e786998dc391c1945` — Workspace handler safe lint remediation and documented exception/recovery boundaries.
- `1fdf71d37bfe76327ce829705526c0550bb06fef` — filesystem validation and import/API cleanup.
- `4e2d6b916da0acd046cfc5665176733c250a2100` — ProcessManager UTC alias cleanup.
- `f2d6eb52e77fbf20490f7612dcd302c0c310469c` — Workspace test import and UTC cleanup.
- `00c41087a84a2ed617da508f0cf69a4495afdcd1` — final Workspace handler import ordering.

The 37 passing unittest results are developer-reported local evidence and predate the Ruff-only source cleanup. Ruff has not yet been rerun against the remediation, and the unittest suites have not yet been rerun after these latest edits. Therefore no post-remediation validation PASS is claimed. Next local acceptance step: rerun the two focused unittest commands and the same targeted Ruff command; retain the production Workspace Action gate closed until all required validation and ADR-080 acceptance criteria are satisfied.

## 2026-12-02 — Local macOS Debug build and managed CPython smoke test (USER-REPORTED PASS; XPC integration pending)

The developer reported `xcodebuild` completed with `** BUILD SUCCEEDED **` for the Debug Runner workspace on Apple Silicon. In the resulting `desktop.app`, both the managed CPython 3.14.10 executable and `managed-cpython/PROVENANCE.json` existed. Direct invocation of the bundled interpreter with isolated mode and imports of `sys`, `encodings` and `pathlib` succeeded, printing CPython 3.14.10 and the expected in-bundle executable path. This confirms local Debug build, runtime presence/provenance-file presence, and a basic interpreter/stdlib smoke test. The supplied output does not show provenance JSON content/schema validation, nested code-signature/entitlement inspection, live XPC handshake/staging/transfer, Worker process confinement, output transfer, cancellation/timeout behavior or package execution. Those remain pending; `execution_enabled=false` and Registry publication gates remain closed. This is developer-reported evidence, not an independently executed validation by the agent.

## 2026-12-02 — CPython install-only archive directory-entry compatibility fix (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The developer's Xcode build completed PyInstaller packaging and produced the pinned CPython 3.14.10 ARM64 archive. Direct inspection with `tar -tzf` showed the interpreter, shared library and standard-library payload files (including `LICENSE.txt` and `__future__.py`), but no explicit `python/lib/python3.14/` directory member. The packaging validator incorrectly required that directory metadata entry. It now validates the required regular-file payload and retains the post-extraction directory/license checks. This does not relax path, symlink, member-type, size or digest validation.

Source commit: `86d351c05d04c5d88d9962f8d4fdb5e0c31c292e`.
Local archive extraction, Xcode rebuild, signed-bundle inspection and XPC validation remain pending. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

## 2026-12-02 — ADR-080 CU-F Request-scoped Workspace mutation checkpoints

- Added trusted ActionMutationContext carrying Request ID and the earlier Session/execution-lease deadline.
- ActionExecutor routes the five CU-F filesystem Actions through ProcessManager's cancellation-serialized mutation guard.
- FileSystemManager checks deadline immediately before Workspace mutation syscalls for parent mkdir, temp file creation/write, atomic publication link, unlink, mkdir and rename.
- Added regression source for cancelled admission and deadline expiry between filesystem steps.
- The guard cannot interrupt an in-flight syscall; ambiguous post-dispatch outcomes remain UNKNOWN. Production execute_workspace_action stays disabled.
- Implementation commits: 701efb414f9def887f86bd391162ab4e58333dba, df05c93e09a70c38c7c188491cf7db127f0d799a, d394f424ee23ca506fda43b7f7e5e891988aa07e, 901b7a2010b23b28e7f591fe1fd915ffc934778b, a2be6d6b257bcf4b98e2973ecd4357fedbfa115f, 21d6a85f230e08476e40e80498dedac19667a586, 00c1d4a9212d71b94b25e5d432883e4502536806, 79d644c31c0b3abddb379721c8c8b68ee74f355b. Additional follow-ups: ProcessManager import/docstring `488263756a8248ada5a47f5eb5fe043cf4b52ecd`, `d2aa37f50ef53fe30ba4ee0f6173e2a45636bb3f`; Action model/executor formatting `54d5e90294c54a789252a3b59b7a85110fc04bb4`, `cc1b91ec8bf8a6e6df9606b5cea62f5bd90e94c7`; handler context allowlist decoupling `7c2552595c72665f9e525bfb9033847543dbfd25`; regression timing/import follow-ups `5e26e0e8e2cd674205624734e9c3fa183874c15e`, `98a44f93f7b2ed30b1394f12ad9cb4fc8c46c323`, `ba79f5643ea7e17b79de36a7c191d2f4dc560a08`.
- Local unittest, Ruff, compileall and runtime validation NOT RUN.

## 2026-12-02 — ADR-132 Team-prefixed macOS App Group for Personal Team signing

- Replaced the registered `group.*` identifier with the macOS team-prefixed identifier `<DEVELOPMENT_TEAM>.dev.miladshz.myagent.offline-runtime` in Runner and XPC service entitlements.
- Added matching build-expanded Info.plist identifiers and one shared Swift helper that validates the exact ten-character Team ID before Runner, service or helper resolves the App Group container.
- Added RunnerTests for valid team-prefix derivation and malformed Team ID rejection.
- Kept reciprocal Team-bound XPC signing requirements, App Sandbox, Worker inheritance and the invariant `execution_enabled=false`.
- This macOS-only identifier form does not require Developer Portal App Group registration or a provisioning profile. Ad-hoc signing is not supported by this Team-bound profile.
- Xcode build, signed entitlement inspection, container resolution and live XPC validation must still be run locally on macOS.

## 2026-12-02 — ADR-080 CU-F cancellation-serialized mutation guard foundation

- Added ProcessManager.run_with_request_mutation_guard to serialize one bounded synchronous mutation callback with Request cancellation latching and to reject expired deadlines before callback entry.
- Added regression source for cancelled/expired admission and cancellation-vs-mutation serialization.
- This primitive is not yet wired into ActionExecutor/FileSystemManager and does not interrupt an in-flight syscall; production Workspace mutation dispatch remains disabled.
- Implementation commits: f6e7a2288620c27a26ab1d130b3b88161f3dcf81, e9ea45836480a59c7b77c2c912d880c7ac3c8b40, import-order follow-up 8c4651223713e888fb138133271c7901f46e7a31, deterministic race-test follow-up f4e9e5770dbd4cb66099a53f3dc34939855cb494.
- Local unittest, Ruff, compileall and runtime validation NOT RUN.

## 2026-12-02 — ADR-080 CU-F production Workspace mutation dispatch gate

- Disabled production registration of `execute_workspace_action` until hard deadline and cancellation enforcement cover synchronous filesystem mutations.
- Added a default-off internal handler gate and a regression proving that the Provider Tool is absent without explicit test-harness opt-in.
- Removed ActionExecutor/ActionValidator injection from the production AgentContainer Workspace Tool composition.
- Proposal, approval, durable Operation ledger and fixed-profile ProcessManager test execution paths are unchanged.
- Implementation commits: `88c812bd06fd1fe1d27fc9f3e62eba9ce974c77a`, `c754865daf6644fbbf960a0baf124af16198a372`, `16e9731bd448ac44f2fa269aae1b16de4f2fa124`, `d375f44aed54bb3d859095d8a7bd0ed19f1345b8`.
- Local validation was not run; production Workspace mutation dispatch remains unavailable.

## 2026-12-02 — Frozen app resolver fixture layout correction (USER TEST REPORT; RE-RUN PENDING)

**User-run validation before this correction:** `compileall` succeeded for the installer and its test module; Ruff reported `All checks passed!`; unittest ran 8 tests with 1 failure and 1 error. Both failures traced to the frozen-app fixture building `Resources/backend/_internal` without the required `.app` bundle parent `Contents/Resources`. Consequently the resolver correctly returned `diffusers_offline_managed_cpython_unavailable`, including before the provenance-drift assertion could be reached.

**Correction:** Updated `_runtime()` in `backend/tests/test_diffusers_offline_runtime_installer.py` to create `Contents/Resources/backend/_internal` and `Contents/Resources/managed-cpython`, matching the resolver's expected app bundle layout. Commit: `72fb499dd1f6fb73d2359879d2f9879f884e6708`.

**Validation:** User must rerun compileall, unittest and Ruff against this commit. No post-fix test result is claimed yet. Batch 3 remains PARTIAL/BLOCKED; Worker execution and Registry activation remain disabled.

---

## 2026-12-02 — ADR-080 CU-F ActionExecutor Request cancellation binding

- Bound the full approved Workspace ActionExecutor batch to its owning Request in ProcessManager's request-local context.
- Request cancellation now reaches any child process registered by an ActionExecutor-dispatched action; ProcessManager's cancellation tombstone prevents a child from spawning after cancellation wins the admission race.
- Added a regression test that cancels during ActionExecutor dispatch, verifies no child process starts, and verifies the consumed Workspace Operation is recorded as `outcome_unknown`.
- Local tests, lint, compile/static checks and runtime validation were not run. In-flight synchronous filesystem syscalls are not forcibly interrupted; the broader hard-interruption/deadline acceptance gap remains open.

## 2026-12-02 — Fix malformed managed CPython resolver test fixture

- Corrected literal escaped newline sequences in the `asset` value construction in `backend/tests/test_diffusers_offline_runtime_installer.py`; the fixture now uses ordinary Python line breaks.
- This fixes a test-source syntax defect discovered by direct inspection. Local compile/test/Ruff validation remains pending; no PASS is claimed.
- Commit: `c9865b97723436e91213297ca84171035712e2de`.

## 2026-12-02 — Reapply OpenStep conditional signing-key quoting

- Re-inspection of the current `main` blob found all three `CODE_SIGN_IDENTITY[sdk=macosx*]` conditional keys were still unquoted, contradicting the earlier parser-fix record.
- Quoted all three keys in the Xcode project file.
- The latest developer-local Xcode build failed while loading the project and did not produce `desktop.app`; local parsing/build validation remains pending.

## 2026-12-02 — macOS project parser and scheme discovery validated

- Developer-local macOS checks now pass: `plutil -lint` reports the Runner project as OK, and `xcodebuild -list` successfully discovers the Runner scheme from both the project and workspace.
- Xcode lists Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient targets. This confirms project parsing and scheme discovery only; build, signing, provisioning and live XPC validation remain pending.

Validation: `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — Fix macOS Xcode project conditional signing keys

- Quoted all three macOS-SDK-qualified `CODE_SIGN_IDENTITY[sdk=macosx*]` build-setting keys in `desktop/macos/Runner.xcodeproj/project.pbxproj`. The unquoted bracket suffix caused Apple's OpenStep property-list parser to stop at the first conditional setting (line 680), preventing Xcode from loading the project and discovering the Runner scheme.
- Added a macOS project-file validation note to the XPC build documentation.
- Developer-local evidence before the correction: `pl < "$PROJECT"` reported the underlying parse error, `Expected ';' or '=' after key at line 680`; the local project blob SHA matched the repository blob SHA. No post-correction macOS validation has run yet.
- Xcode project parsing, scheme discovery, build, signing and live XPC validation remain pending; no PASS is claimed.

Implementation: `desktop/macos/Runner.xcodeproj/project.pbxproj`.
Documentation: `docs/desktop/MACOS_OFFLINE_RUNTIME_XPC.md`.
Validation: `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — ADR-080 CU-F separate Desktop Workspace approval surface

- Added authenticated Flutter transport for Workspace Operation list and exact-digest approve/reject endpoints.
- Added a dedicated Workspace approval card in ConversationTimeline; Computer Use application Operation approval remains separate.
- Displayed immutable intent, proposed Workspace Action parameters or fixed pytest target, deadline and status. Non-pending and unknown-outcome records do not expose decision controls.
- Checked the decision response against Operation/Request/Conversation/digest and selected decision. Approval records the decision only; it does not trigger Workspace execution.
- Added transport and widget regression source. Flutter formatting, tests, analyzer and Desktop runtime validation were NOT RUN; no PASS is claimed.

Implementation: desktop/lib/services/workspace_operation_service.dart, desktop/lib/main.dart, desktop/lib/widgets/conversation_timeline.dart.
Regression source: desktop/test/workspace_operation_service_test.dart, desktop/test/widgets/workspace_operation_approval_test.dart.
Source commits: 8fa1ad2c59c7685eb531582da7ddc8463ea81951, 0e73dc3c5e544efdbc0e6d18a5e5607c039b908b, 40c109cef27ca266419626f1de8287c64d8e8670, 59474645ca32bdd69087a5d782f51ab04959329f, 9ff5d4fb0cffdb92315f8a5243a475b6b6d82795, aafe6dadbd86c474245a0e088d2bffa9c3400e95, 83fbf07b8ecb25c0eaa02a087fc87362cd9748db.

## 2026-12-02 — Resolve bundled CPython for frozen Diffusers installer

- Added a frozen-app interpreter resolver for the pinned CPython 3.14.10 install-only runtime.
- Validates exact runtime provenance and rejects symlinked, non-regular, non-executable or escaped interpreter paths.
- Venv creation now uses bundled CPython instead of the PyInstaller bootloader; source checkouts retain `sys.executable`.
- Added source-mode/frozen-layout/provenance-drift/symlink regression cases. Local validation remains pending.

---

## 2026-12-02 — macOS SDK signing identity and CLI provisioning

- Added an SDK-qualified macOS signing identity at project scope so command-line Worker/Client targets resolve the configured Apple Development certificate instead of the legacy Mac Development default.
- Documented the Xcode command-line build invocation with `-allowProvisioningUpdates`; Runner and XPC service already use automatic signing, but provisioning cannot be generated/downloaded without this command-line permission.
- Preserved the shared Team ID, App Group, XPC peer-signature checks and all entitlements. No ad-hoc signing fallback was introduced.
- Developer build evidence: Flutter dependency resolution succeeded; Xcode build failed because Worker/Client requested a missing Mac Development certificate and Runner/XPC service provisioning profiles were unavailable. The source correction is pending local macOS revalidation.

## 2026-12-02 — RequestStateManager Ruff cleanup

- Corrected standard-library import ordering and moved `Callable` to `collections.abc`.
- Marked the transition map as a `ClassVar`, retained `timezone.utc` with documented UP017 suppressions to preserve Python 3.10 compatibility, and simplified equivalent status-validation branches.
- Kept broad exception handling only at explicit persistence and injected-callback boundaries, with local BLE001 rationale; these paths intentionally fail closed or preserve durable terminal state.
- Preserved explicit trailing-`Z` parsing compatibility for Python 3.10 rather than applying Ruff's unsafe FURB162 rewrite.
- Developer-local evidence: the focused RequestStateRecovery unittest suite passed 8/8 before this lint-only cleanup. Ruff reported 28 findings; this commit addresses the reported source findings. Re-run Ruff and the focused suite locally to establish post-change validation; no post-change PASS is claimed.

## 2026-12-02 — macOS XPC signing configuration and request reconciliation diagnostics

- Centralized Apple Development signing identity and Team ID resolution at the Xcode project level so Runner, OfflineRuntimeService, OfflineRuntimeWorker and OfflineRuntimeClient inherit one consistent signing team.
- Added an ignored per-developer LocalSigning.xcconfig override and a tracked example; no developer Team ID, certificate fingerprint or email is committed.
- Removed the Runner-only ad-hoc identity override that could leave embedded native targets with an empty signing identity.
- Terminal Request reconciliation now silently skips ordinary Requests and valid nonterminal Computer Use Requests; malformed identities and genuine state mismatches remain diagnosable.
- Added regression source for ordinary terminal and active nonterminal Request filtering.
- Validation: source changes and regression tests committed; local macOS Xcode signing/XPC build and backend tests are pending developer execution. No local PASS is claimed.

## 2026-12-02 — Batch 3 chunked wheel transfer and verification

- Replaced filename-only wheel inventory with at most 128 sorted descriptors containing safe filename, exact size and lowercase SHA-256; per-wheel size is capped at 2 GiB.
- Added a streaming SHA-256 implementation, using CryptoKit on macOS and a pure-Swift fallback for portable regression testing.
- Added bounded 256 KiB XPC chunk transfer with strict sequential offsets, exclusive no-follow file creation, exact 0600 file mode, final digest verification and exact stage inventory verification.
- Added writeWheelChunk and verifyStage to the XPC service and Runner client, with per-operation timeouts and strict response decoding.
- Added regression coverage for SHA known vectors, successful multi-chunk writes, invalid offsets, digest mismatch, symlink and extra-file rejection, and oversized chunks.
- Linux Swift harness: 14 StageStore XCTest cases plus 3 protocol descriptor cases passed (17 total); RunnerTests contains 55 unique test methods. macOS Xcode/XCTest, App Group provisioning, live XPC, CPython execution and Backend integration remain pending.

Implementation commits: request wheel descriptors 09c9aa6b1818eca93d0940c76bb0c4011de359e3; streaming SHA source 693144db55001571d0d96717d334ef46ec92044c; service/test SHA membership f30ebc944d292b53109f34e1890e1d883fd4518e; stage chunk write/verify 238c11f2381c9b3ee53b5355a2c3adf55c668dee; response validation 5ee273eb1adc8b602c3ad75cdc9f6d58708d85db; XPC service operations b16e9c1de27ab53d6009e2dd9e7ad5e611f08659; Runner XPC client cdc05d72a395e463a0a1eb4f778e6c1ac3f3c044; wheel regression tests 58b6241e748c50fd3ccb1cb69954ede83a4a460f; CryptoKit acceleration a192627f996c826a4bf407bbba857efab567dc9b; XPC timeout bounds 57c33f4b796355cf344ef83343879d64af5aa7de; exact file modes 3e26718a7260eecdd054aff9f0b3098228740b4c; staged wheel mode regression 9a943bf7bbc2b496a026fc28ebbef3be30bcbcc2; Worker verify-stage ordering 5b3ffcf6dd7df037395638e14980d9560fbb7d99; request descriptor and wheel tests b2c8206687ac253bbc875cf5624e0ca842f2331b.

---

## 2026-12-02 — Batch 3 App Group stage ownership and cleanup

- Added a bundle-fingerprint-bound seven-field Worker request schema.
- Added XPC prepareStage/discardStage operations and async Runner client methods with bounded response validation.
- Added a no-follow App Group stage store using descriptor-relative openat/mkdirat operations, private owner markers, an eight-stage cap, ownership verification and bounded recursive cleanup that unlinks symlinks rather than following them.
- Added RunnerTests regression source for valid stage creation, duplicate/mismatched owner, symlinked roots, tampered markers, invalid requests, symlink-safe cleanup stage-count limits, owner-marker retention after a bounded cleanup failure, and App Group root symlink/permission validation.
- Linux Swift type-check and nine-case XCTest harness passed; macOS Xcode/XCTest, App Group provisioning, live XPC, wheel transfer and CPython execution remain pending.

Implementation commits: StageStore source e46717f1e53bff4fe0ed36d789fa2078e3044eaf; shared Runner protocol source 4d433f5e17a440c99157ec50f74065ee996c0124; Xcode membership 78e3a751e81cb96ac7f52f18bf4909277fbb2599; request-bound stage API 6f620b86d8899dc6441968924e3a96c9a67ee845; Runner prepare client 43ff42013c90fe971a2f307e23beef76d89099b2; service cleanup 7f103f9a8a0be76d1ff2170963c78e38c4f28f1e; discard response validation da72d37ab58c36686da05f6f8494a92d8380c498; Runner discard client 264f9c3a82bccf7bd800df65719cf6ba927d621c; stage regressions 41837ebb20f5ccfb216d286683275461166e7355; inode-bound cleanup 1ffe2b7b78e289ecb14464a5539d3ffe59a6d672; serialized mutations 0d8fa454e79d4e43aa603ea2c55cc8e660619822; mismatch-safe cleanup regression d026c47b571ab8985c7066013ff4c1f32d16be0c0; retain marker on cleanup failure 1c1d5961d22b7372df4918abe980037bba77f244; cleanup failure regression 0d0faeb41f6612eb858ee1620b3aa672eb7901ea; safe root validation b1b2c2f3f52abff054461169629e332e7b6a4b6d; capability root alignment 14dce9c86af6ce8703718f8316aee91645af025a; safe root regression 52cecab3abea5eb17b0638aedbc0a0c98891a222; root inode/permission hardening b1b2c2f3f52abff054461169629e332e7b6a4b6d; service capability alignment 14dce9c86af6ce8703718f8316aee91645af025a; reject non-writable roots 9aa2b82ca8ff16befc8ccc2a816866e3cef113dd; enforce owner-marker permissions 92659de07396d832d52c98e460d3b65451b4a57c.

---

## 2026-12-02 — Batch 3 Worker probe path/output hardening

- Reject symlinked XPC Contents and Executables directories before static Worker signature verification.
- Bound Worker probe stdout reads to 513 bytes and reject empty/oversized responses.
- Added regression coverage for verified worker readiness while execution remains disabled.
- Linux source-equivalent parser/type-check and direct protocol/signing/probe harnesses passed; macOS Security.framework, Xcode, XCTest and isolation validation remain pending.

## 2026-12-02 — Batch 3 bounded Worker runtime entitlement probe

- Added a fixed-path child launch after strict static signature validation; only the --protocol-version probe is accepted.
- Applied a minimal child environment, bounded execution deadline and terminate/SIGKILL escalation.
- Worker reports App Sandbox, sandbox inheritance and network-client entitlement values using Security.framework; the service validates an exact bounded response.
- Capability worker_ready now depends on App Group availability, static signature/entitlement validation and successful runtime entitlement probe. execution_enabled remains false.
- Linux parser/type-check and direct probe harness passed on source-equivalent copies; macOS Security.framework, Xcode, XCTest, live XPC, sandbox policy enforcement and filesystem/network tests remain pending.

Implementation commits: request schema `988b307014c3bf94ab3f53a2e1f88e9ef74e1364`; request regressions `9753062e0859f6bf80a692853358721a3782e8a6`; signing policy `f3a91fa9f94e87088609e908fdc4b07152767380`; static verifier `601c01df0b7cad892f7604edc4351e219f3a48bc`; signing regressions `d4e6dd2a211d6f202d22f5bd9c0d52c2e9525771`; reject attachable signatures `958de7a26c687e191c2093970e4c70b75841b5a7`; runtime probe response `73d05260220403708381f3f3612a6f584926a314`; Worker entitlement probe `113ac444b36ecfd04a7269cf9937436d3b0e4f69`; bounded service launch `1ab34ab59923121ba95dabdb915697faeba060b6`; symlinked bundle-path rejection `7ef4cef612fe2e8e6a4caf95203b0bc222f5612d`; bounded stdout `fd67df4e891aec0c41cf129f1f5c076e69b6287e`. Related regression/docs commits: `82058edc83c23bc4a9e609296bc0bdfbe561569a`, `3a1ef5402324623a3a5a8f4ac4fe35b887960087`, `f1220779e08e82288d897439fe5e0653f1706ece`, `df199a711d1791a8aeec2e3a7aa76573f0acc8cf`, `fcf4c354350d5d8d261ed9319d2cd32108a2a057`, `64179ec47c434ee67b60f04dcf17bfdf710a9fcb`, `f333b7211ca402295592a99b2a7e7d2a8901f5d9`.

---

## 2026-12-02 — ADR-080 CU-F Worker Lease ownership and startup recovery

- Added opaque non-renewable execution leases bounded by the approved Operation deadline and a 300-second ceiling.
- Bound terminal result/UNKNOWN updates to the exact unexpired lease holder; hid lease tokens from public Workspace Operation get/list projections.
- Wired lease-aware Workspace Operation recovery into Backend startup; only expired or legacy lease-less executing claims become `outcome_unknown`, without Action replay.
- Added regression source for active/expired lease behavior, stale owner rejection, token privacy and startup recovery ordering.
- Tests, lint, compile and runtime validation were NOT RUN by explicit instruction. No PASS is claimed. Workspace execution remains disabled.

Commits: source `d8cad02e`, startup `250f6d7c`, regression `3cad74a3`, `77f76935`, `a8e1c555`, `730c0d76`, hardening `a389bc68`, `82268834`, `51c8ebb0`; additional legacy/explicit-UNKNOWN regression `bec1c0f6`.

---

## 2026-12-02 — Batch 3 embedded Worker static signature preflight

- Added fixed-path executable metadata checks and strict Security.framework code-signature validation bound to the Worker bundle identifier and build Team ID.
- Added a shared signing-metadata allowlist requiring App Sandbox and sandbox inheritance; network, user-selected-file, automation, temporary-exception, unknown and attachable-debug entitlements are rejected.
- Compiled the shared protocol/policy helper into the XPC service target and added RunnerTests regression source.
- Linux syntax/type-check and direct signing-policy harness passed on source-equivalent copies. macOS Security.framework validation, XCTest and signed-bundle verification remain pending.
- The service still does not launch the Worker or prove effective inherited sandbox. Execution and Registry activation remain disabled.

Commits: f3a91fa9f94e87088609e908fdc4b07152767380, ae0a54aad70a9823ed996b550162efb74c35bfdd, 601c01df0b7cad892f7604edc4351e219f3a48bc, d4e6dd2a211d6f202d22f5bd9c0d52c2e9525771, 958de7a26c687e191c2093970e4c70b75841b5a7, a84c63abc42c6aa6ef3846a91316cb913dde3d1d.

---

## 2026-12-02 — ADR-080 CU-F focused Workspace Operation regression validation PASS

- Developer-local unittest run passed all 20 tests across `test_computer_use_provider_tool_definitions` and `test_computer_use_workspace_operation_store`.
- Coverage includes closed Provider Tool schemas, canonical Action parameters, digest-bound Workspace Operation state transitions, cross-process claim exclusion and regular non-symlink lock-file creation.
- Evidence is developer-supplied terminal output; Ruff, compileall, wider Backend, Desktop/Xcode and end-to-end validation were not run or claimed. CU-F remains partial; Workspace execution Tools remain unavailable.
- Exact command and evidence boundary: `docs/history/VALIDATION_LOG.md`.

## 2026-12-02 — Batch 3 bounded macOS Worker protocol v1 source

- Added typed Worker request/response models with a closed command enum and strict bounded request validation.
- Enforced exact request keys, opaque request/stage identifiers, timeout bounds, sorted unique wheel inventory, safe basename-only wheel names and stable path-free error codes.
- Added RunnerTests regression source for accepted and rejected request/response shapes.
- Linux Swift syntax/type-check and a compiled protocol harness passed; XCTest and macOS/Xcode validation were not run.
- Worker remains identity-probe-only; XPC dispatch, signature/effective-entitlement verification, stage transfer and Backend integration remain pending. Execution and Registry activation remain disabled.

Commits: `988b307014c3bf94ab3f53a2e1f88e9ef74e1364`, `9753062e0859f6bf80a692853358721a3782e8a6`.

---

## 2026-12-02 — ADR-080 CU-F Workspace Operation lock recursion correction

- Fixed `_exclusive_lock` to acquire the existing per-instance thread `RLock` before taking the persistent OS-level lock; removed accidental recursive context-manager entry.
- Added regression source asserting a ledger transaction creates a regular, non-symlink lock file.
- Source commit: `588aea42ea11261abaf0dedf62c5fd450d54439c`; regression commit: `a4382319e0e5902bda4919e162fd480a3bf3ff76`.
- Tests and validation were NOT RUN by explicit instruction. No PASS is claimed; Workspace execution remains disabled.


## 2026-12-02 — Batch 3 inherited worker executable scaffold

- Added a separate `OfflineRuntimeWorker` command-line target and made the XPC service depend on it.
- Embedded the worker in the XPC service Executables directory with code-sign-on-copy.
- Added worker entitlements limited to App Sandbox plus `com.apple.security.inherit`.
- Factored a bounded protocol-v1 identity probe into a shared helper compiled by the worker and RunnerTests; it rejects all invocations except `--protocol-version` and always advertises execution disabled.
- Added RunnerTests regression source for the accepted identity response and rejected install/path/extra-argument invocations. XCTest was not run.
- The XPC service does not launch or verify the worker. Capability remains `worker_ready=false`, `execution_enabled=false`; no installation, Registry activation or Backend integration is enabled.
- Local Swift parser, protocol-helper harness (109-byte response plus accepted/rejected invocation cases) and entitlement plist lint passed on source-equivalent copies; Xcode build, signing, effective-entitlement inspection, XCTest and XPC integration were not run.


## 2026-12-02 — Batch 3 Runner XPC regression source integrity

- Restored `RunnerTests.swift` to a single `RunnerTests` class declaration and retained unique XPC staging negative-case test names.
- This is a test-source structure correction only. XCTest was not run; no validation PASS or installer readiness is implied.

---

## 2026-12-02 — Batch 3 dedicated App Group staging boundary

- Added `group.dev.miladshz.myagent.offline-runtime` to Runner Debug/Profile/Release and the no-network OfflineRuntimeService entitlements.
- Extended the read-only XPC capability response with `staging_available`; the service resolves the App Group container and verifies its root with `lstat`, rejecting symlink/non-directory roots.
- Updated the Runner v1 decoder to require the new typed field, reject worker readiness without staging, and added regression source for missing-field and missing-stage rejection.
- Removed the duplicate OfflineRuntimeService target reference from the Xcode project target list.
- No App Group writes, worker launch, package execution, Backend integration or Registry activation were added. Tests/build/signing were not run. The App Group must be registered for the signing Team before provisioning/build validation.
- Batch 3 remains PARTIAL/BLOCKED; Diffusers installation remains disabled.

---

## 2026-12-02 — Batch 3 native offline runtime XPC service foundation

- Added `desktop/macos/OfflineRuntimeService` with an XPC service Info.plist, App-Sandbox-only entitlements and a read-only capability handshake.
- Added the XPC service product target to `Runner.xcodeproj`, embedded under `Contents/XPCServices`, and added the Runner-side XPC client.
- Enforced reciprocal Apple-rooted code-signing requirements for the exact Runner and service bundle identifiers and the build Team ID. Ad-hoc/missing-Team-ID builds fail closed.
- Added native decoder/signing-requirement regression tests. Tests were added but not executed.
- This is a handshake only: `worker_ready=false`, `execution_enabled=false`. App Group stage creation/transfer, inherited worker, command protocol, Backend integration, macOS build/signing and integration validation remain pending. Batch 3 remains PARTIAL/BLOCKED.

---

## 2026-12-02 — Diffusers Batch 3 CPython artifact pin consistency correction

- Reconciled ADR-130, the Runtime Package Installation Contract and the Diffusers offline-install roadmap with the already selected and packaged PBS 20261124 CPython 3.14.10 ARM64 `install_only` asset (asset ID `788331023`, 27,090,882 bytes, publisher SHA-256 `4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420`).
- Explicitly marked the full `pgo+lto-full.tar.zst` asset as not selected. Provenance for the install-only archive is bound to the immutable release and exact asset metadata because `PYTHON.json` is absent.
- Supersedes the earlier changelog note that incorrectly described the full archive as selected. No source/runtime behavior changed.
- No local tests, shell validation, Xcode build, signing or XPC validation were run. Batch 3 remains PARTIAL/BLOCKED; installation and Registry activation remain disabled.

## 2026-12-02 — Validate relocatable CPython install-only runtime candidate

- Selected the smaller immutable Python Build Standalone 20261124 CPython 3.14.10 ARM64 install-only asset after developer-local digest verification and runtime probes.
- Recorded reported successful archive-link audit, arm64/macOS 11.0 Mach-O review, standard/native imports, venv/pip and relocation checks.
- Superseded the full archive as the runtime acquisition choice; the install-only archive omits PYTHON.json, so provenance is pinned by release/asset identity and SHA-256 and license/SBOM review remains open.
- No repository tests, Xcode packaging, XPC integration, runtime install, Registry activation or MPS inference is claimed.

---

## 2026-12-02 — RequestWorker lint follow-up

- Sorted imports, adopted `datetime.UTC` and built-in `TimeoutError`, and documented intentional fail-closed broad exception boundaries.
- Annotated the test fixture's terminal status set as `ClassVar`.
- Local Ruff revalidation pending.

---

## 2026-12-02 — Conversation-owned execution metadata routing

- Conversation-bound Requests now use a request-local transient execution context; they do not resolve or persist `ProjectContext` metadata.
- The normal Provider `execution` transport and validated Action lifecycle remain unchanged.
- Requests without a Conversation ID retain ProjectContext persistence.
- Added RequestWorker propagation and ExecutionEngine non-persistence regression sources. Local validation pending.

---

## 2026-12-02 — ADR-080 CU-E code implementation complete

- Completed the fixed single-batch CU-E code scope on main, covering all eight normative feedback-routing/continuation requirements and applicable locked lifecycle/recovery amendments.
- Reviewed the durable feedback projection, exact Request/Session/Provider/Model binding, deadline/cancellation/revision fences, atomic at-most-once claim, Worker admission, approval-rejection feedback and startup recovery paths.
- No further in-scope code gap was identified; no speculative or adjacent changes were added.
- Tests, Ruff, formatting, static checks and runtime validation were NOT RUN. No PASS or correctness claim is made.
- This is CU-E code implementation completion only, not full ADR-080 E2E acceptance. CU-E remains one batch and is not to be reopened without a separate explicit owner decision.

---

## 2026-12-02 — ADR-130 acquisition wording consistency correction

- Corrected ADR-130 so its decision paragraph consistently selects the pinned PBS `full` archive, rather than describing `install-only` as the initial candidate.
- Clarified that the recorded SHA-256 is publisher-declared metadata; packaging must independently recompute and compare the digest against downloaded bytes before extraction.
- No source code, packaging, XPC target, or runtime behavior changed. No tests, build, archive download, or local integrity validation were performed.

## 2026-12-02 — Advance CPython runtime pin to immutable release 20261124

- Superseded the earlier `20261026` candidate with the newer immutable Python Build Standalone release `20261124`.
- Pinned the GitHub-verified release commit and full CPython 3.14.10 ARM64 PGO+LTO asset ID `788331076`, size `63,956,835` bytes and publisher-declared SHA-256 `78d8599bafd4d505618dfe170f86d2acf4e0f3619de6280e9112ca0d7f705733`.
- Full archive remains required for `PYTHON.json` and license metadata; install-only is not used as the acquisition artifact.
- No archive download, local digest, license/SBOM review, packaging or runtime validation has occurred. Diffusers installation remains BLOCKED.

## 2026-12-02 — ADR-080 CU-E feedback event domain validation

- Tightened the shared live/startup durable feedback selector to accept only `succeeded`/`failed` Operation outcomes and `approved`/`rejected` Approval decisions.
- Added regression coverage proving malformed older event candidates cannot be hidden by a valid later feedback event in either live resume or startup recovery.
- Source: `c2152060251a341126240c9d14488dfc09e5edb3`; regression: `fa6fff7b3d1ca73700784995f1bfb830980de670`.
- Tests and static validation NOT RUN; no PASS is claimed.

## 2026-12-02 — Select full CPython archive for auditable macOS ARM64 packaging

- Replaced the install-only acquisition candidate with the full immutable Python Build Standalone `20261026` CPython 3.14.10 ARM64 PGO+LTO archive.
- Pinned official asset ID, byte size and publisher-declared SHA-256; upstream documents that full archives include `PYTHON.json` and `python/install/`, while install-only archives omit the manifest and build metadata.
- Required digest verification before extraction, manifest/license review, staging only the install subtree, and retaining required compliance metadata without shipping build artifacts.
- Archive download/local verification, license/SBOM, dependency closure, code signing and macOS compatibility remain pending. Diffusers installation remains BLOCKED.

## 2026-12-02 — ADR-130 dedicated CPython runtime prerequisite

- Identified that the packaged Backend is a PyInstaller onedir frozen executable and its `sys.executable` is a bootloader, not a Python CLI.
- Added a prerequisite to bundle a digest-pinned, relocatable CPython 3.14 arm64 runtime before implementing the no-network XPC service and Worker.
- Kept the Seatbelt runner fail-closed; no Homebrew access, broad filesystem read or unsandboxed fallback was introduced.
- Documentation/architecture only. No source code or local validation was changed/performed. Diffusers installation remains BLOCKED.
## 2026-12-02 — ADR-129 macOS offline installer isolation redesign

- Recorded a native App Sandbox XPC isolation service with a no-network entitlement boundary, dedicated offline staging App Group and signed inherited worker as the next supported macOS execution design.
- Kept the existing Seatbelt runner fail-closed; broad root reads, unrestricted file reads, Linux-container substitution and unsandboxed fallback are explicitly prohibited.
- Added the required native implementation and local validation sequence to the Diffusers offline-install roadmap and Runtime Package Installation Contract.
- Documentation/architecture only. The XPC service, worker, signing, Backend bridge and integration tests are not implemented. Diffusers installation remains BLOCKED.
- Source validation: NOT RUN; no PASS is claimed.
## 2026-12-02 — Project and Conversation context deletion lifecycle hardening

- Project deletion now invalidates the ExecutionEngine's cached ProjectContext under the same lock used for context resolution, before deleting the durable Project record.
- Invalidated stale ProjectContext references cannot write the deleted record back to disk; workspace files remain preserved.
- Added regression source for stale ProjectContext write fencing and Conversation transcript/context unavailability after deletion.
- Local validation pending; no PASS is claimed.
Source commits: ProjectContext `b993916239332fbf27018abfcd728cdcbc365fb5`; ExecutionEngine `f6507791373516cd8639142e9f30aae29391c026`; Project API `a0f32a4f1ddeeaa7010baa7864d599d56ea3f2e5`.
Regression commits: execution-context tests `6745ca56bb360ab3eb8ba80ef6ba0f019e50d9dd`; conversation-store tests `3b118f34a6522d49ba463c576e8b550b2577a63c`.

## 2026-12-02 — ADR-080 CU-E isolated interrupted Session recovery

- Isolated ordinary load/validation/recovery failures to individual Session candidates during startup recovery.
- Added an aggregate `rejected` count and metadata-only diagnostics; independent Sessions continue.
- Preserved unknown Operation no-replay and Session event-ledger/CAS semantics.
- Added regression source for one unreadable candidate alongside an independently recoverable Session.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `2596c6d`; regression: `bc93a02`; import-order follow-up: `fc50051`.

---

## 2026-12-02 — CPC-001 ChatGPT outbound prompt mismatch code-unit diagnostics (SOURCE + REGRESSION; LOCAL VALIDATION PENDING)

- Extended the existing fail-closed outbound prompt mismatch diagnostics with at most 12 UTF-16 code units from the expected and captured strings, beginning at the first differing index.
- Only numeric code-unit values are logged; prompt text and captured body content remain unlogged. Exact full-string equality remains mandatory for acceptance.
- Added focused tests for bounded numeric formatting, malformed diagnostic values and UTF-16 surrogate units.
- Source: `eed05fc7a9927c7b1122dd6b2b82d751364b5fa1`.
- Regression: `c7ea13fcdb87ac3ab73e2b2ea640e9ec58aae8a9`.
- Local validation is pending. CPC-001 Batch 5 remains ACTIVE; no provider success or fix of the underlying prompt mutation is claimed.

---

## 2026-12-02 — ADR-080 CU-E atomic Request/Session admission against cancellation

- Serialized Task-level Session-store creation with Request cancellation/terminalization under the Request admission lock.
- Rejected Session creation when the Request is no longer in its exact initial `created` admission state; terminal Requests are preserved.
- Added threaded terminalization-race and already-terminal admission regression sources.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: RequestStateManager `e6f0bc047a690ef1ac00ca2a0098bb37b4b01c15`, typing `3ec73e2880e2256636fe49c79a34fe6cdb9c25b7`; TaskRunner `620143e4fddb39abd19b8dab45c442904c38e807`, `14701fd54da2fb8826fcc8a4e209856cb57c2d5f`.
- Regression: `483d4cf54df371f806ed8fe0e333e91458a308b7`.

---

## 2026-12-02 — ADR-080 CU-E exact Task-level Session admission Request proof

- TaskRunner Session admission now requires an exact built-in Request dictionary and exact Request identity before comparison.
- Conversation/Provider/Model bindings, Provider fingerprint and timezone-aware Request timestamps are type/format checked before Session construction.
- Present Task postcondition manifests are checked for exact built-in containers, keys and scalar types before canonical validation.
- Added regression source for custom Request mappings, hostile embedded Request identity and malformed Provider binding.
- Source: `2bee45fd2e97c1219f8197b2651f7547c9ded002`; regression: `d0eb3b75b1fb02efeacaa9f8118c020706bc1eb`.
- Validation was not run by explicit user instruction. CU-E remains PARTIAL.

## 2026-12-02 — Diffusers symlink regression test correction

- Latest local validation reported 2 failed / 11 passed. The sandboxed venv bootstrap continues to receive EPERM on the exact Homebrew BINDIR Python path.
- The additional unit-test failure was an incorrect expectation: macOS temporary paths can also traverse the `/var` symlink. The assertion now includes that symlink when present.
- This is a test-only correction and does not claim to fix the Seatbelt integration failure. Local revalidation is pending; Diffusers Batch 3 remains BLOCKED.

## 2026-12-02 — ADR-080 CU-E terminal cleanup exact Request state/status fences

- Terminal cleanup retry now rejects custom Request mapping subclasses and non-built-in lifecycle status values before accessing/evaluating them.
- Startup terminal reconciliation now requires an exact built-in live Request dictionary and exact built-in snapshot/live status strings before comparison.
- Added regression source for hostile mapping accessors and equality-raising status values; invalid candidates fail closed while independent Requests continue.
- Source: `0fc95e9fd15daf8d7eaa025e25bc83f5fa069ac5`; regression: `ba95b107662247b52916aa81c36e52ca0c64f88d`.
- Validation was not run by explicit user instruction. CU-E remains PARTIAL.

## 2026-12-02 — Diffusers Seatbelt exact Homebrew symlink vnode metadata

- Developer-local validation on the pulled revision reported 1 failed / 11 passed for the macOS sandbox integration; Ruff passed and compileall/diff-check emitted no diagnostics.
- The failure path is the configured Homebrew BINDIR Python executable. Its component chain contains exact symlink vnodes, while the existing ancestor metadata rule is restricted to directory vnode type.
- The sandbox profile now grants file-read-metadata only to symlink components discovered with `lstat` along the already verified exact Python executable paths. It does not grant a Homebrew subtree or file contents.
- Added regression coverage for exact symlink-component discovery and profile inclusion. Local validation of this follow-up is pending; Diffusers Batch 3 remains BLOCKED.

## 2026-12-02 — ADR-080 CU-E canonical terminal feedback handoff proof (SOURCE + REGRESSION; VALIDATION NOT RUN)

The live Task Request Operation-scope handoff now requires more than a matching Operation ID and a dictionary-shaped feedback field. Every terminal Operation release path passes the authoritative terminal Operation snapshot into the guard. For a live `awaiting_computer_use` Request, release authorization requires the complete Session event ledger to prove the same Operation ID and succeeded/failed outcome, and the persisted feedback must validate against the Session and exactly equal the canonical digest-bound projection rebuilt from the authoritative terminal Operation. Missing Operation proof, empty/forged feedback, mismatched outcome, malformed ledger or unreadable evidence fails closed and preserves the Request Operation scope for the atomic TaskRunner feedback claim.

Implementation: `backend/agent/computer_use/operation_terminal_verification.py`.
Regression source: `backend/tests/test_computer_use_operation_terminal_verification.py`.
Source commits: `5f82dfa698838c6fbb158391e71d72441b2adc19`, `4bf3239df5c4494594a1f5c75af3cfd7ef8a0923`, `042d45604921dd27e94905eeab87c4720b112805`.
Regression commit: `c71603c3b00a75d499342c21d7a6cb6d96274814`, `5b7d4b13ee7b86cc3a38189103b8fe57c1208214`.
Validation NOT RUN by explicit user instruction. No tests, lint, formatting, compile/static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation evidence proof fence

- Terminal Session reconciliation now validates the canonical digest-bound Operation feedback proof before replay return or lifecycle transition.
- Validation covers terminal success/failure attestation, verification digest, success conditions, and the complete verified Action outcome/evidence ledger.
- Empty or forged terminal attestation dictionaries fail closed without Session mutation.
- Added regression source for malformed success and failure attestations.
- Validation intentionally NOT RUN; CU-E remains PARTIAL.

Commits: 1e8347b9fece0e7ff5ed4c2037fcbfc6c9e20cd0, bb09bd260e9491d6fe39907da44fa08cf53137fc.

---

## 2026-12-01 — Seatbelt host-Python path traversal diagnosis

- Added narrowly scoped file-read-metadata access for directory ancestors of the lexical and resolved host Python launcher. This addresses path traversal through a venv launcher/symlink without granting file contents or broad /Users reads.
- The metadata rule is restricted to directory vnode metadata and exact ancestor paths; staging writes, executable mapping, deny-by-default, and network denial remain unchanged.
- The local macOS integration test has not yet been rerun against this change. Diffusers offline runtime remains BLOCKED pending local validation.

## 2026-12-01 — ADR-080 CU-E terminal Operation replay outcome binding

- Session reconciliation replay now binds the durable event's Operation ID and terminal status to the authoritative Operation snapshot.
- Malformed/missing event outcome metadata and same-ID outcome drift fail closed with a reconciliation conflict.
- Added regression source for matching and mismatched terminal outcomes.
- Validation intentionally NOT RUN; CU-E remains PARTIAL.

Commits: b7b8c9fb7c336a3c4f981a4a81b20b6a382d7ac6, 23d87dd429ab55129930ed8a7334b77b5e02a27c.

---

## 2026-12-01 — Diffusers Seatbelt explicit process-exec scope

- The macOS integration test still reports Seatbelt `execvp` EPERM for the host Python after executable mapping was narrowed.
- Added an explicit `process-exec` rule limited to the private staging subtree, the exact host Python launcher/target, and `/usr/bin/true` for preflight; network remains denied and writes remain staging-only.
- Added profile regression assertions. Local macOS validation is pending; no isolation success or installation is claimed.

Commits: 278438498cdb652e82889635d71516172bbb6519, 6dfd93d8f7b91bc5e8d812dfe13b74ac01c771c1.

---

## 2026-12-01 — ADR-080 CU-E terminal Operation proof hardening

- Added exact identity and container fences to terminal Operation verification and post-claim verifier-envelope handling.
- Type-fenced Action Ledger, action parameters/postconditions and durable evidence metadata.
- Changed live feedback handoff scope release to fail closed when Session/event-ledger proof is missing, malformed or unreadable.
- Added regression source for string-subclass identities, custom Operation mapping, custom Action Ledger and malformed feedback event ledger.
- Validation intentionally NOT RUN; CU-E remains PARTIAL.

Commits: d8eccc4f2e3b720fa7309383124248beea5998cb, 2f6b5c0cb8d4a48514d90f19bcbe197401612dd4, 8d5bd3c5c25aee1a80d05cd77ef5f7e5ad2a618b, a1667bcdc31a993f847d0dad3eb8f3617eb988a0, 6ced02e96ed5bb26eef0751677032d756fb15e43.

---
## 2026-12-01 — CPC-001 Batch 5 ChatGPT outbound prompt mismatch diagnostics

- Reproduced local macOS ChatGPT bridge failure with a parsed outbound request body and a same-length (1497-character) candidate string that did not exactly equal the expected prompt. The strict gate remains fail-closed.
- Added bounded common-prefix/common-suffix and first-difference metadata for same-length candidates; no prompt or candidate content is logged.
- Added regression coverage for rejecting a same-length prompt mutation.
- Live smoke evidence is recorded as FAIL; diagnostic refinement and regression test require developer-local validation. CPC-001 Batch 5 remains ACTIVE.

Commits: `e06471f5da1ac18eac602039a3238e60f8afc42f`, `2a7278581b99f8a18f37cd9610641f19b64143df`, `d3cd547c23d04cb6d6f9c393504926cd0e96c891`, `e725c9b328e67d0187e4e683e03fbcc053d65984`.

---

## 2026-12-01 — ADR-080 CU-E Request proof boundary hardening

- Request snapshot enumeration now rejects mapping subclasses and validates lifecycle status type before filtering.
- Feedback claim reread after an atomic transition rejection now validates exact Request and claim identity types before duplicate-dispatch classification.
- Added regression source for custom status equality and corrupted feedback claim identity.
- Validation intentionally NOT RUN; CU-E remains PARTIAL.

Commits: db1de0331808454ddb5c61b3355bee68aa029554, 2190f1c5239de301f781cd1503651a6fe4b78fc4, 3feec899bc3f4442278ab057a4d49e3141d3b709, 6909dd0ecdf1e7b3ca58d0412aefb7cb34aecf4a.

---
## 2026-12-01 — Diffusers Batch 3 focused regression validation

- Developer-reported local regression suite passed: **181 passed, 2 warnings, 19 subtests passed** across the ten offline bundle, sandbox, installer, Registry and Runtime Consent test modules.
- Targeted Ruff passed; targeted compileall and `git diff --check` completed without diagnostics.
- The warnings are the AnyIO/pytest CallSpec2 deprecation and the intentional duplicate ZIP member warning in the malformed-archive regression.
- This validates the focused source/test slice only. Batch 3 remains PARTIAL/BLOCKED by the target-host Seatbelt SIGABRT and outstanding human wheel security/publisher review. No real install, Registry activation or inference is claimed.
- Sandbox source commit: `a6a3344fa05c65b73d1f4d643220b0f511482e1e`; regression commit: `bb67c5b88a6bef6a672e354abcb137d1b6714530`.

---
Validation Log commit: `cd116c879ba2352a661d8d5c47e38fae7db75257`.

## 2026-12-01 — ADR-080 CU-E exact feedback-ledger proof boundary

- Hardened central feedback resume and startup recovery to require exact built-in ledger list, event dictionaries, event-type strings and payload dictionaries.
- Type-fenced candidate Operation IDs, Operation status, approval decision and Operation digest before comparison.
- Required exact built-in feedback projections and validated the outcome type before selecting the approval-rejection consent path.
- Added regression source for custom ledger/event/payload/feedback containers, malformed ledger candidates and equality-raising outcome values.
- No tests or static validation were run by explicit user instruction; CU-E remains PARTIAL.
- Source commits: `1e1e00564a9bdc44737c1c0f8bfce8cbe6b29efb`, `f56185ec2ad0a1dc78895ac8ca029fa5ca25da47`, `95bc6df3282cb3613f709120abd9a1f9144ce627`, `8fe22f8751c14766c3631044da53cf0eecf97d6d`, `eb055902048279d0557f46944cc7eb0393defdf6`.
- Regression commits: `72d1478ae02892c52774b7e56483dfd083ff6d0a`, `01b1ecc3c7d76f4f7e24e62c40aeb9910ecac3a3`, `55a85df453031aa07ccc3869a598cab0b9beacf6`, `1e24758ce6e0cb92dd8607ad4f746288a85309ad`, `b50543c13649166a4aded8549e1860666b6fee6a`.

---
## 2026-12-01 — Diffusers Batch 3 offline Consent integration

- Added private, digest-addressed storage for selected Diffusers offline release archives, including no-follow regular-file checks, detached SHA-256 verification, atomic content-addressed publication, symlink/replacement defenses and a four-archive/2 GiB aggregate storage quota.
- Added the separate offline_bundle Consent identity and durable serialization fields for bundle fingerprint, archive SHA-256/size and CPython version; PyPI and signed/release identities reject cross-source fields.
- Added offline review creation and exact current-candidate revalidation; approval consumption and managed-installer dispatch are wired behind a fail-closed gate that currently rejects approval until human wheel security review and execution isolation are approved.
- Added the local authenticated offline-bundle review API and exact inactive Registry provenance validation.
- Added focused regression source for storage, consent persistence/replay, candidate drift, provider pre-install security gate and API review/approval rejection.
- Kept offline approval fail-closed: approval_ready=false until wheel security review and execution isolation gates are satisfied; provider rechecks this before consuming any approval.
- Local validation is pending; the previous 78-test result predates this change. Seatbelt preflight remains blocked with SIGABRT. No real install, package execution, Runtime activation or inference is claimed.
- Source anchors: 72cf2d7567e63ad624bae4aec0ed013238e99f41, b59008118e56ecf6d7e7e613e2a37b4cab834ac1, 12cb3f51cc1ee56531bce01ae62440118b5ff9b6, 8f61a552d90ef5a8361f12b777596442b67f9977.
- Regression anchors: 1bdd38941ced058a9e5e1a8e340952030ab59c0d, f3bd29b44893462d0ab34bb5e43b4d7fcd968c8e, 861cb18c6e033a1a3f7a0b03f6e19453578e08ae, f899c12e39b40238d2aa1bb05e9b6a29ddac34ca.
## 2026-12-01 — ADR-080 CU-E feedback-resume entry identity fence

- Require exact built-in string Request and Operation IDs at the central feedback-resume API.
- Type-check stored Request ID/status and optional Operation-scope ID before equality.
- Reject string subclasses and corrupted stored identities before Session/ledger reads or downstream side effects.
- Add regression source for string-subclass inputs and comparison-raising stored identity.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `e682f228a37ff629c7e212368669f6be5974c487`; regression: `550bd78ef5665e0ce05e997d905b3e3592b94124`.

---

## 2026-12-01 — ADR-080 CU-E feedback-claim identity and Worker admission hardening

- Enforced exact built-in string types for Request ID, Operation ID and feedback digest across the atomic durable claim transition and Worker dispatch-admission fence.
- Validated stored Request/claim identity fields before equality, preventing arbitrary objects and string subclasses from executing custom comparison behavior.
- Rejected string-subclass identifiers at the pre-queued RequestWorker API boundary before task lookup or registration.
- Added focused regression source for corrupted stored fields and string-subclass inputs.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source commits: `6c7e1f7cffc68df47dcf2a8b4549293ebba69c93`, `99a662132bbeea31341d0b96ddf72132887f1706`; regression commits: `4558a86a290c839b7099dd45dc316a11cd81a8eb`, `84b47a63962b1026076d250fd2748afb4cd2c455`.

---

## 2026-12-01 — ADR-080 CU-E terminal identity comparison hardening

- Require exact built-in string Request identities during startup terminal reconciliation and in-process terminal cleanup retry.
- Reject malformed pending cleanup keys before dictionary/set lookup and avoid custom equality on corrupted embedded identities.
- Add regression source proving equality-raising identity objects are rejected while independent terminal candidates continue.
- Validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `de777f92cdfd8794a8c4aa507a2d2292ec84a6d4`; regression: `427e2c41f253fd03e0f9642d8a177dd3c6cbb583`.

---

## 2026-12-01 — ADR-080 CU-E unreadable durable feedback event isolation

- Added an ordinary-Exception boundary around event/payload field access during reverse feedback-event selection.
- Unreadable dictionary-shaped event entries now return `feedback_event_ledger_unavailable` with metadata-only diagnostics.
- No feedback validation, claim, terminalization, Worker registration or Provider continuation occurs for an unreadable proof ledger.
- Added regression coverage for event accessor failure and side-effect suppression.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `5d68f0986cff58dac32054bb053419c150b7fe82`.
Regression commit: `1211e0c3b4e3b58a4adba9ae4521a9fda9d7db1a`.

---

## 2026-12-01 — ADR-080 CU-E Request/Session binding and lifecycle snapshot isolation

- Moved Request/Session immutable-binding, deadline and Session idle-lifecycle reads into one ordinary-Exception boundary.
- Unreadable proof fields now return `feedback_binding_or_lifecycle_unavailable` with metadata-only diagnostics.
- Preserved existing invalid-value and readable binding/lifecycle mismatch statuses.
- Added regression coverage for an unreadable Session lifecycle accessor and absence of downstream ledger/claim/Worker operations.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `049b558e021025cf6bc488f0efbfdcdaf96ec6db`.
Regression commit: `b98b5f9ef54705a2771b41a857f7b993520c323f`.

---

## 2026-12-01 — ADR-080 CU-E unreadable Request feedback-proof field isolation

- Guarded Request ID, lifecycle status and Computer Use enablement field access after the durable Request lookup.
- An ordinary accessor exception now returns `request_state_unavailable` and stops before Session/event-ledger reads or downstream mutation/admission.
- Preserved the existing `request_not_resumable` classification for non-dictionary and readable non-resumable Requests.
- Added regression coverage for metadata-only diagnostics and no Session/claim/Worker/Provider side effects.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `92c554fe441f3fb39852f76286739256f5f22f3e`.
Regression commit: `dc6a0b547f8c015d0127eaa35fc32df73c37d197`.

---

## 2026-12-01 — ADR-080 CU-E startup feedback candidate extraction isolation

- Moved Request ID and Computer Use eligibility extraction inside the per-candidate recovery exception boundary.
- A malformed snapshot mapping now rejects only its own candidate and does not abort independent startup recovery candidates.
- Diagnostics contain only the validated Request ID (or `unavailable`) and exception type.
- Added regression coverage for candidate field-access failure, continuation of a valid candidate and absence of downstream Worker submission for the failed candidate.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `11ca47a5df6bd88a5e25372cad92592f787e23b0`.
Regression commits: `2a0221e2520711b9214e6724962f93a9c7e843e0`, `0a8454c832d9394defb8df252fa1dfbe8edcbfd8`.

---

## 2026-12-01 — ADR-080 CU-E startup feedback snapshot enumeration failure isolation

- Wrapped the initial Request snapshot enumeration in a dedicated ordinary-Exception boundary.
- On enumeration failure, returns the standard aggregate counters with zero scanned and one rejected aggregate unit.
- Emits metadata-only diagnostics with an unavailable request identity and exception type.
- Prevents Session/event-ledger reads, Request claim mutation, Worker registration and Provider continuation when no complete candidate snapshot exists.
- Added regression coverage for redaction and absence of downstream side effects.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `11a60204ee48542f00a6707710e41e9578b0d920`.
Regression commit: `44d38b6a93a2f59a4aa84c398537eb073249e4b3`.

---

## 2026-12-01 — ADR-080 CU-E live startup recovery snapshot isolation

- Added per-candidate exception isolation around the live Request deep copy used before persisting an interrupted-recovery failure.
- Added equivalent isolation to durable Computer Use completion recovery; unreadable state is preserved and is not downgraded to an interrupted failure.
- Independent startup recovery candidates continue after either live-copy failure.
- Added two regression cases covering both live snapshot boundaries and metadata-only diagnostics.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `5a6e4569228c433d194b9699019bc4b4e2a5aa2b`.
Regression commit: `01d827292599ef16cbc377544418055fe9b094eb`.

---

## 2026-12-01 — ADR-080 CU-E startup terminal reconciliation isolation

- Revalidated exact live Request ID against its store key during startup terminal reconciliation.
- Added per-candidate deep-copy exception isolation so one unreadable live terminal Request cannot abort the startup sweep.
- Preserved unreadable terminal Requests in the in-process cleanup retry set; independent candidates continue.
- Kept Session/cross-store callbacks outside the Request admission lock and diagnostics metadata-only.
- Added regression coverage for live identity drift and a live snapshot copy failure between enumeration and locked re-read.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

Source commit: `6135c41665c2e9fa3644a44be4139b5f29a3f8de`.
Regression commit: `1a67c046afcbf690b753c8d6136eecfdf9094ee4`.

---

## 2026-12-01 — CPC-001 Batch 4 source-level WebView capture preflight

- Centralized image-capable cloud Provider host mapping and exact/subdomain host validation; lookalike hosts and Claude are rejected.
- Added `request_id` to the WebView capture metadata and fail-closed validation against the active bridge Request ID, positive capture generation and 1–4 image bound.
- Added Desktop transfer regressions for all four image-capable Providers across short and canonical IDs, plus mismatched Provider/Request/generation responses.
- This is source-level preflight only. Provider-specific live DOM selector compatibility, real WebView extraction, all-five-provider smoke paths and image rendering in the same Chat remain deferred; no live E2E PASS is claimed.

Source commit: `45f1affa45900d1e3d719e392138d6f1f132a35d`.
Regression commits: `86d8aad29d879f1bae5202e2933173ca45a0ed8a`, `01487cb8104a9a740eb7403972ab017c46394aa2`, `7d49376a6e35cf8f3273adfa0eb66a3509f9bfaf` (Backend authenticated ingress across all eligible provider IDs).
Local Flutter/Backend tests and static checks are pending developer execution.

---

## 2026-12-01 — CPC-001 Batch 3 Image-only Artifact Enforcement

- Added code-owned capability gating for image-only artifacts: ChatGPT, Gemini, Copilot and Perplexity; Claude remains excluded because its profile does not declare image generation.
- Added local intent detection for image-only requests versus explicit text-plus-image requests, including Persian text-companion phrases.
- Added the `IMAGE_ONLY_ARTIFACT` Provider prompt instruction for image-only requests.
- Successful image-only responses contain opaque image asset markers only and typed `artifact: {type: "image", asset_ids: [...]}` metadata; Provider captions/prose are suppressed.
- Missing or unverifiable image media fails closed with `provider_image_artifact_unavailable` and an empty result, including media-only Provider completion envelopes with no text.
- Unified execution and response-only media enforcement through the same ProviderBridge transformation helper.
- Added regressions for capability scope, companion text, prompt instructions, typed media-only response, and fail-closed missing media.
- Existing authenticated asset ingress, request binding, size/MIME limits, capture generation, cancellation, and Desktop marker rendering remain in place.
- Developer-local pytest/Ruff/compileall/diff-check are pending; no validation PASS is claimed. Live WebView E2E remains deferred until all CPC batches are implemented.
- No local-model inference, routing, runtime, adapter or output path was changed.

Implementation commits: `540fdee77068597119225d4e36073b58fa7bf598`, `acb94c2356fe3ad618a37b484f9d8f2dae85802e`, `3ff371e164001b3731e6ba4c21df3f3017f82b8a`, `897b21e3df65c2299c228865cb527c6f7176c89c`, `b090fc45028941541c468bdab96ebd6aba47253f`, `fc00acb072e8b625f523c424a47f01a6e56b8408`, `bfb4d82066e256fb0a47008bd5d893033328ba44`, `c3e5211e8274d64a8f7898e654477512911c77fe`, `93503726cf5a5bddaa0edcf89d66d76c5b9e3029`. Regression commits: `4aad3f5c01c76b3e87ecb53520b13839ad3d2d82`, `23b0588976c8a76301d5e4e48f4179cdf949df28`, `523daeb511ec352b1b235ebec2beb8b29c46e1c2`, `58b68e52a230207723990f202a4aa2e479371bcb`, `a53de33d3809c3b5303fdce3bd578fc1b3374209`, `770d6c14447ebce87e3a5998f455a9c7d8827394`.

---

## 2026-12-01 — ADR-080 CU-E isolate terminal cleanup retry candidates (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.retry_terminal_cleanup now validates the live Request identity and terminal Computer Use eligibility under the admission lock, isolates each candidate's deep-copy failure, and continues retrying independent terminal Requests. Unreadable or identity-mismatched candidates remain pending; missing or no-longer-eligible Requests are removed from the pending set. Cleanup callbacks still receive isolated snapshots and execute outside the Request lock. Diagnostics contain only bounded Request identity and exception type/state type.

Source commit: `e6d21d0dcac4561dd998aab1efcc4f325103dbe3`.
Regression commit: `eb035fda66871af04815205bc29b7cd4820e9a62`.
Validation: NOT RUN by explicit user instruction. No tests, static checks or runtime operations were executed. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E preserve Request after uncertain Session completion recovery (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the durable Session completion callback raises an ordinary exception, its commit outcome is treated as indeterminate rather than as a confirmed refusal. RequestStateManager now leaves that Request unchanged and continues recovering independent candidates. This prevents a possibly completed Session from being paired with an interrupted Request failure. Diagnostics remain limited to Request ID and exception type.

Source: `backend/agent/core/request_state.py` — commit `3aeaa26036e3cb6b3d71226e0b4b24148b2751be`.
Regression: `backend/tests/test_request_state_persistence.py` — commit `b045ae6b343133fd9a76d4860a114b170cb17d0c`.
Validation: NOT RUN by explicit user instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-12-01 — CPC-001 Batch 2 Strict Artifact Output Contract

- Added deterministic CSV and XML artifact formats to the local output contract, scoped only to the five bundled cloud WebView Provider IDs and short aliases.
- CSV validation uses strict parsing, rejects malformed quoting and requires consistent column counts; UTF-8 BOM is normalized.
- XML validation requires one well-formed document and rejects DOCTYPE/ENTITY declarations.
- Matching outer `csv`/`xml` fences are normalized; malformed artifacts, mismatched fences and surrounding prose fail closed.
- Wired Provider identity through execution and response-only prompt construction and validation.
- Strict cloud artifact responses suppress parser-derived Action proposals; Action authorization/execution and Workspace boundaries are unchanged.
- Added regression coverage for cloud-only resolution, non-cloud text fallback, CSV/XML validation and ProviderBridge behavior.
- Developer-reported macOS focused validation: pytest **23 passed** (one AnyIO/PytestRemovedIn10Warning); targeted Ruff reported **All checks passed!**; targeted compileall completed without diagnostics. `git diff --check` was not reported. Focused Batch 2 automated validation is PASS; live WebView E2E remains deferred until all CPC batches are implemented.
- No local-model inference, routing, runtime, adapter or output path was changed.

Implementation commits: `047cf7675753ebcd93bb14a12691ff4e26a9f795`, `addb02673566b808164661b83df9c991d464538a`, `23cda601b746efbfd2f34c94085d4a919fe329a0`, `66851e38a3bcdcca6e47153366e0ebbe17190c64`. Regression commits: `fceeac26f64c47db55e973c9c8b05a8a078105f6`, `e9fab57b570bb2be996314daaff6122ff2ae5ea1`, `fb8a65d22b01d2ef617fa539f0e25dff8727a40f`, `1deea628baf0a6777befc739123ec80bfdb46b78`, `9a1b2a4728a0932687f8cb1ff01c1ee9aa2d4c0d`.

---

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2 focused validation

- Recorded developer-local focused validation: 31 tests passed (4 subtests); targeted Ruff passed after four import/unused-import auto-fixes; compileall completed without diagnostics; repository-root `git diff --check` had no diagnostics.
- Synchronized Ruff's import ordering and unused-import cleanup in the four affected source/test files.
- Batch 2 focused source validation is PASS; actual target-host bundle build remains pending. No installation, security, publisher identity, Runtime activation or MPS/inference status is inferred.

---

## 2026-12-01 — CPC-001 Batch 1 compile fix

- Fixed a Dart local-variable name collision in `WebViewBridgeService.send` by renaming the JavaScript submission result to `submissionResult`; the final response map remains unchanged.
- User-reported focused Flutter tests exposed the compile failure. Rerun is pending; no test PASS is claimed.
- No local-model paths were changed.

---

## 2026-12-01 — Diffusers macOS Offline Bundle Builder / Batch 2

- Added a dedicated v1 release bundle builder that reuses the existing resolver report, hash-pinned lock and wheel acquisition.
- Emits an exact-layout ZIP (`manifest.json`, `requirements.lock.txt`, `wheels/<filename>`), detached SHA-256 sidecar and audit metadata.
- Reopens the archive and verifies exact unique members, manifest contract/fingerprint, lock bytes and wheel sizes/digests before build success.
- Preserves the legacy wheelhouse archive and audit output for existing provenance/structural-review tooling.
- Removed the previous optional package install/import smoke path from the builder; bundle generation no longer executes downloaded wheel code.
- Added direct tests for archive round-trip/determinism, exact members, missing/extra/corrupt wheels, lock drift, dependency closure and archive tampering.
- Developer-local validation and a target-host build are pending; no PASS or installation/security approval is claimed.

- Source commit: `9b51171c4a78f36145a608f362eba4a842f95489`; archive-validation follow-up commit: `912a59dfd822e71f5d4cdcbf925ebd372c91399b`.

## 2026-12-01 — CPC-001 Batch 1 Desktop Cloud Provider Legacy Isolation

- Removed the obsolete ChatGPT semantic-admission fresh-conversation reset state and classifier/answer reset sequence from the Desktop bridge.
- Added Provider-scoped Desktop mode enforcement for the five bundled cloud WebView Providers: only `execution` and explicit `planning` remain active; `semantic_admission`, `chat`, and `question` are rejected before controller lookup.
- Preserved legacy interaction modes for non-target WebView consumers and preserved historical task-result rendering compatibility.
- Added regression coverage for cloud mode rejection, explicit planning preservation and non-target compatibility.
- No local-model source, routing, runtime, inventory, multimodal or adapter files were changed.
- Developer-reported focused Flutter suite: **143 tests passed**.
- Developer-reported second `flutter analyze`: **140 info diagnostics; no errors or warnings**. Earlier `conversation_timeline.dart` compile diagnostics were absent in the second run.
- `dart format --set-exit-if-changed` and live macOS WebView validation remain pending; Batch 1 is not yet fully accepted.
- Contract: [CPC-001](../protocols/CLOUD_PROVIDER_COMPLETION_CONTRACT.md).

---

## 2026-12-01 — Diffusers Offline Release Bundle Contract / Batch 1 local validation

- Developer-reported local focused pytest: **13 passed, 1 AnyIO/Pytest deprecation warning, 4 subtests passed**.
- Targeted Ruff: **All checks passed**.
- Targeted compileall and repository-root `git diff --check`: completed without diagnostics.
- Batch 1 is now **CONTRACT + FOCUSED LOCAL VALIDATION PASS**. The warning is the existing AnyIO `CallSpec2` deprecation notice and did not fail the test run.
- This is not bundle-build, archive-verification, installation, sandbox, managed Runtime, MPS/inference, publisher-authentication or security-approval evidence. Installability and runtime activation remain false.

## 2026-12-01 — ADR-080 CU-E isolate unreadable Request snapshots during startup recovery

Changed RequestStateManager.snapshot_requests to filter and deep-copy candidates independently under the Request admission lock. A single malformed/non-dictionary or uncopyable Request no longer prevents other independent Request snapshots from being enumerated. The affected record is skipped without mutation and only metadata is logged. Added a regression case for a failing per-record deepcopy.

Source commits: `d7af1f734465c1515b1d250ad6492b2d09dbacf9`, `70f7f2f90e5706ce980dd046baea2582b897f016` (bounded diagnostic identity).
Regression commit: `7d2ffdd317e4029687a7b236b8b27323d4e35ef4`.
Validation: NOT RUN by explicit user instruction; no PASS claimed.

---

## 2026-12-01 — ADR-080 CU-E post-Worker refusal proof and claim cleanup hardening

Hardened TaskRunner's two known pre-registration refusal outcomes. Session-guard rejection now fails closed if the durable Request cannot be re-read to confirm terminalization and checks the exact Request identity. Ordinary Worker refusal now reports exact feedback-claim cleanup rejection or unavailability rather than silently ignoring the cleanup result. Added three regression cases for the read-failure, false-cleanup and exception-cleanup paths.

Source commit: `f9d803463e76f467323a8f354d9c83c47547dae1`.
Regression commit: `5ff4335b9e69afe28545627492e9d1e8b7437f77`.
Validation: NOT RUN by explicit user instruction; no PASS claimed.

---

## 2026-12-01 — ADR-080 CU-E fail closed when feedback claim state cannot be re-read (SOURCE + REGRESSION; VALIDATION NOT RUN)

When the atomic feedback-claim transition reports that it did not commit, TaskRunner must re-read the durable Request to distinguish a matching already-dispatched claim from a rejected/mismatched transition. That secondary RequestStateManager.get is now guarded: ordinary read exceptions return feedback_claim_state_unavailable, with logs limited to Request ID and exception type. No Worker submission or claim cleanup is attempted when the durable claim state cannot be established.

Source commit: 023b5f986df751b8219e87b498445d7b12d07769.
Regression commit: b8ba5393ff79318ef4042ca2050fa5e1773578ee.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Computer Use focused regression suite green; final Ruff cleanup

- Developer-reported focused Backend regression run: **185 passed, 25 subtests passed, 1 AnyIO/pytest deprecation warning**.
- Removed two redundant BLE001 suppressions in TaskRunner and three unused `timezone` imports in the Computer Use operation API tests. Ruff recheck after these final cleanup commits is pending.
- Commits: `d4fb3823e0b6e8cacda6baea630bcbb04f7e5e46`, `d18dc39675b01621d09808b5138ec1b1e903bcb2`.
- See `docs/history/VALIDATION_LOG.md` for exact validation scope and status.

---

## 2026-12-01 — Computer Use feedback recovery test and Ruff follow-up

Aligned the ambiguous queue-submission recovery test's SessionStore mock with the production in-lock durable Session re-read. Added explicit rationale to TaskRunner's broad exception normalization at durable feedback/storage boundaries, and corrected the reported import-order and UTC alias findings in the affected tests. Local retest is pending; see `docs/history/VALIDATION_LOG.md`.

Commits: `21edec3d076b0fce417ffcc4b38b9f2d5cea9535`, `96e7b84597977e1b3b9bddb3c3022e2c10d73be5`, `19badc79ecae73205e33362901f5fd5efa19abdf`, `a4afc2229c4e3e94f42f615650b741f9fb77f0e9`.

---

## 2026-12-01 — ADR-080 CU-E fail closed when Request proof lookup fails (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now normalizes ordinary exceptions from RequestStateManager.get to request_state_unavailable. It logs only Request ID and exception type and performs no Session snapshot/event-ledger reads, Request claim/terminalization, Worker registration or Provider continuation after the Request proof lookup fails.

Source commit: 1e02af3139406ce9d455044342c61cd7df810d07.
Regression commit: 3caf5ce8762e25398b555bcc7f724235aa927ee2.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers validator test import ordering

- Reordered one test-module import to resolve Ruff I001 after the developer's 11-test passing run.
- No production behavior changed. Corrected test commit: `389df75c8186246b9bce3546d62a6fce10df8842`.
- Local lint/retest and actual wheelhouse validation remain pending.

---

## 2026-12-01 — Isolate Diffusers offline-install sandbox aborts

- Added a sandboxed Python/pip startup preflight before any wheel installation.
- Split the offline pip install into one invocation per wheel so a failure identifies the exact package stage.
- Enabled Python faulthandler and unbuffered subprocess output.
- Added bounded diagnostics for stage, executable, exit status and signal name, plus regression tests.
- This is diagnostic hardening only; local retest and actual wheelhouse validation remain pending.

---

## 2026-12-01 — ADR-080 CU-E validate identity before clearing a refused feedback claim (SOURCE + REGRESSION; VALIDATION NOT RUN)

RequestStateManager.clear_computer_use_feedback_preparation now validates Request ID as a non-empty string and Operation ID as exactly 32 lowercase hexadecimal characters before entering the admission lock or performing dictionary lookup. It also confirms the stored Request ID matches the lookup key. Invalid identities return False without mutating or persisting Request state. This closes the lower-level cleanup API boundary independently of TaskRunner's earlier input validation and keeps stale/refused-dispatch cleanup bound to the exact Operation ID + feedback digest tuple.

Source commit: 155486f91133458df87a3be2f34c9eb04b03e35d.
Regression commit: 740a5d856e5fe93823b8c4398d40aecd5510b2e8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Clarify Diffusers CLI exception boundary

- Documented the intentional broad exception catch at the outer CLI boundary with a narrowly scoped BLE001 suppression.
- The CLI continues to sanitize and bound unexpected exception diagnostics.
- Local lint/compile/diff checks and the real wheelhouse retry are pending.

---

## 2026-12-01 — Improve Diffusers offline validator failure diagnostics

- Added a fallback diagnostic with the sandboxed subprocess exit status when the captured output log is empty.
- Preserved bounded sanitized details for unexpected ordinary exceptions as well as typed validation errors.
- Redacted user-local paths and URLs before displaying diagnostics.
- Added regression coverage for unexpected exception redaction.
- Focused validation and the actual wheelhouse retry remain pending; no offline install PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E validate Request ID before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now rejects a missing, non-string, whitespace-only or over-256-character Request ID before RequestStateManager or SessionStore access. This prevents malformed/unhashable identifiers from reaching dictionary-backed Request lookup or adapter calls. The accepted bound matches the existing Task-level Computer Use Request registration contract. Regression source verifies invalid inputs produce invalid_request_id with no Request/Session reads, claim mutation or Worker submission.

Source commit: 2f8624cc695686176f3e9748acbcca2e95622d49.
Regression commit: 71591e895f110cd551e915ae6d487757113fb435.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Fix Computer Use feedback recovery test indentation

- Corrected two over-indented fixture assignments in `backend/tests/test_task_runner_computer_use_feedback_recovery.py` that prevented pytest from collecting the Backend suite.
- No production runtime behavior changed.
- Source commit: `907366aad6ad525597d13cb3f8a6f6a16d6e121c`.
- Full Backend retest is pending; no PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E reject malformed Operation IDs before feedback proof reads (SOURCE + REGRESSION; VALIDATION NOT RUN)

TaskRunner.resume_computer_use_feedback now requires the canonical lowercase 32-character hexadecimal Operation ID before reading Request state, Session snapshots or the durable event ledger. Invalid, missing, uppercase, short, long or non-hex identifiers return the stable invalid_operation_id result with no Request/Session/Worker side effects. This keeps malformed identifiers outside the durable feedback-proof and retry-classification path.

Source commit: 5e2aa9c3d1df17aabe74f45eede60a9eb16774fa.
Regression source commit: 57ef8c7ef75c554360caa51a00caa388f3406ed8.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers offline validator first-run remediation (REVALIDATION PENDING)

- Fixed duplicate project detection to track canonical distribution IDs separately from wheel filenames.
- Corrected the sandbox path regression for macOS canonical /private paths.
- Removed CLI import-order lint suppressions and flattened the nested test context.
- Subprocess failure output is now captured in a bounded temporary log and surfaced as sanitized diagnostic text; URLs and local paths are redacted.
- Developer-reported initial tests (5 passed, 2 failed), Ruff (3 findings) and actual install attempt (generic command failure) are not validation evidence for the corrected revision. Reruns remain pending.

## 2026-12-01 — Diffusers disposable offline-install validator (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a validation-only CLI that verifies the exact wheelhouse archive and wheel inventory against the builder audit, then installs exact wheels into a disposable CPython 3.14 venv.
- Performs offline pip installation, pip check, exact version/import checks, CogVideoXPipeline import, MPS availability and synthetic MP4 export smoke.
- All install/import subprocesses require macOS sandbox-exec with network denied; missing sandbox support fails closed. The temporary venv is removed and no managed Registry or Runtime activation state is touched.
- Requires explicit operator acknowledgement before executing unreviewed wheel code; this is not security approval.
- Local tests/static validation and the real 49-wheel install smoke are pending. No PASS is claimed.
- Source: bf53c62d054f47e597ed0cc9fdbbe5b6dd0a0103; CLI: 70fa3941f7c504c1dbd25a62c447809c747440fc; regression: 8c2ebfc0b6d6e9b8f65c84b6501baa8d250b3a2e; follow-up hardening commits are listed in the Validation Log.

---

## 2026-12-01 — Provider strict-format execution regression fixture correction

- Corrected the ProviderBridge execution mock so an explicit Python-source request receives valid Python source instead of the fixture's unrelated file-operation text.
- Added an execution-path regression proving malformed Python output fails closed with `provider_output_contract_violation`.
- Synchronized Ruff-reported import formatting in ProviderBridge and the output-contract module.
- This is a test-fixture and formatting correction; the production strict-format acceptance policy is unchanged.
- Commits: test regression `c0aaf981b5bcb7c486f1ce8534ffce8d25ad6e40`, ProviderBridge import formatting `ae88fab166cd96d509b16d2f5d8677311e7f8307`, output-contract import formatting `1e88b65a78088b985eff41af39cadd7baf93db63`.
- Retest after this correction is pending; no new PASS is claimed.

---

## 2026-12-01 — ADR-080 CU-E exact-digest feedback-claim refusal cleanup

A refused pre-queued Worker submission may release only the exact durable feedback claim whose Operation ID and feedback digest were submitted. A stale refusal carrying the same Operation ID but a different digest can no longer clear a newer claim. RequestStateManager validates the supplied SHA-256 digest and compares it under the admission lock; TaskRunner passes the digest from the validated feedback projection. Regression source verifies that a mismatched digest preserves the queued claim and the exact digest clears it after a known refusal.

Source: `backend/agent/core/request_state.py`, `backend/agent/task_runner.py`. Regression: `backend/tests/test_request_state_persistence.py`.
Validation: NOT RUN by explicit user instruction. No pytest/unittest, Ruff, formatter, compileall, type/static checks, Provider calls, Tool dispatch, Computer Use operation, macOS/TCC or E2E were executed. No PASS is claimed; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E sanitize pre-registration Worker failure details (SOURCE + REGRESSION; VALIDATION NOT RUN)

When local RequestWorker task creation fails before feedback continuation registration, the CU-E path now persists a stable generic failure reason instead of interpolating exception text into the durable Request response. It logs only Request ID and exception type. Ordinary non-CU Request submission failure behavior is unchanged; uncertain outcomes after task registration continue to preserve the durable at-most-once claim.

Source: 1c6a8e5655726a5b57441767bb5d4212c67b8f77; regression: 4b74ef459a9811b920e212da5570f4c131bd9581. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E running feedback-claim restart classification (SOURCE + REGRESSION; VALIDATION NOT RUN)

A feedback claim remains durable while its accepted RequestWorker continuation moves the parent Request from queued to running. Restart recovery now gives both queued and running Requests the explicit computer_use_feedback_dispatch_interrupted failure reason when the exact feedback claim metadata is structurally valid. The Operation ID and digest remain preserved; no feedback replay is attempted. Malformed claims retain generic restart classification.

Source: 23444bd01a21b7de76373562c7c50cefbc9a2eb8; regression: 6a872bdf89ec7ba4b97293014e2dc580698797b8. Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers 49-wheel structural security review completed

- Fixed root-level distribution metadata detection so vendored nested .dist-info directories (for example setuptools bundled dependencies) are not mistaken for the wheel's own distribution metadata; nested members remain covered by RECORD verification.
- Added regression coverage for nested .dist-info and missing required metadata diagnostics.
- Developer-local validation: 7 focused tests passed; targeted Ruff passed; compileall and git diff --check completed without diagnostics.
- Ran the non-executing structural review against the actual 49-wheel macOS ARM64 CPython 3.14 archive: all 49 completed; P0=5, P1=11, P2=33; 49/49 remain pending human review.
- This is a structural-integrity result only. No source-code review, malware analysis, wheel installation/import/execution, security approval, installability or Runtime activation is claimed.
- Source commit: 827d75ce80fbe8b0b6fd1fddde2aa9fe2578efbd; regression commit: 1ce3d84918fc05e5784a212bff0a57ec01632181.

---

## 2026-12-01 — Strict Provider output-format enforcement

- Added a conservative local output-contract resolver for explicit JSON-only and Python-source requests.
- Extended the shared ProviderBridge output-only prompt with the resolved typed format instruction.
- Validated final untrusted Provider output in both ordinary execution and response-only paths; malformed JSON, invalid Python syntax and surrounding prose fail closed.
- Matching outer JSON/Python Markdown fences are removed before validation and return.
- Added regression source in `backend/tests/test_provider_output_contract.py`.
- Other text formats remain prompt-enforced only; image generation remains on the separate ADR-127 typed media path.
- Tests and static validation NOT RUN by explicit user instruction; no PASS is claimed.
- Final source commits: output contract `ca9099a95cd495efcb460ff1255cd5ed5de7f8a4`, ProviderBridge `e8355556847860f58e42e1533fbfe1ea7dfaca3b`; regression source `ef660312ba8555d9f6195301b45a87dbdf2503cc`.

---

## 2026-12-01 — ADR-080 CU-E startup recovery ownership validation

- Validate immutable Request/Session binding before startup recovery reads the Session event ledger.
- Reject mismatched or unreadable bindings per Request with metadata-only diagnostics; do not read events or invoke central feedback resume for that Request.
- Preserve independent ownership/digest/lifecycle validation in the central resume path.
- Add regression source for a mismatched Session owner.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `910706617bc034dfda80f7dd18721656af7e24f9`; regression: `8afb4709b322a8f3d750b06e1ad91d7307ae4e43`.

---

## 2026-12-01 — ADR-080 CU-E terminal Session guard fail-closed hardening

- Normalize every ordinary SessionStore exception from the Request-locked feedback terminalization guard to a rejected guard result.
- Log only Request ID and exception type; suppress adapter exception messages and tracebacks.
- Preserve the existing atomic Request terminalization boundary: no scope release or Request failure is persisted unless the exact live Session can be revalidated.
- Add regression source for an unexpected adapter RuntimeError.
- Tests and static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
- Source: `5d44d97c8666d9a607d3fd87616fca349d642c49`; regression: `74ee41887b7ed11108509b3ff47bd1e03afd819d`.

---

## 2026-12-01 — ADR-080 CU-E fail-closed initial Session snapshot lookup

- Normalized ordinary SessionStore.find_by_request exceptions in the central feedback-resume path to feedback_session_unavailable.
- Diagnostics contain only Request ID and exception type.
- No ledger read, Operation-scope release, Request terminalization, feedback claim or Worker/Provider dispatch occurs after failure.
- Added regression source for metadata-only diagnostics and no downstream side effects.
- Source commit: fe07f309dd440fcd217d890d66891439f436e08a.
- Regression commit: 6dc07681876aeab771a83f9620a43f51e38eb9c1.
- Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E complete-ledger approval-rejection retry

- Added exact Request/Session binding and complete event-ledger validation to the released-scope approval-rejection retry path.
- Reused the validated Session ledger result instead of performing a second read.
- Restricted retry lookup diagnostics to Request ID, Operation ID and exception type.
- Added regression source for malformed event-ledger entries and single-read behavior.
- Source commit: a52163860dea016c42711c5ba4add2e0c1ebbf74.
- Regression commit: 6f82cf931d7a3612929d8ec3493cd16ce644de1c.
- Tests/static validation NOT RUN by explicit user instruction; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E metadata-only feedback API diagnostics

- Replaced exception/traceback logging in the approval-rejection and terminal Operation feedback API wrappers with metadata-only error logs (Request ID, Operation ID, exception type).
- Source commit: 03886aa44a11a64d02a4d6d98eec3bfe89d69cff.
- Tests/static validation NOT RUN by explicit request.
---

## 2026-12-01 — ADR-080 CU-E remove upstream pre-release before feedback claim

- Removed the ApprovalDecided(rejected) API route's independent Request Operation-scope release; TaskRunner now owns the combined scope-release + feedback-claim save.
- Updated OperationTerminalVerificationUseCase to retain the Request scope when the live parent Request has a matching durable OperationVerified/Reconciled feedback event and idle feedback Session, deferring release to TaskRunner.
- Terminal/non-resumable Operation cleanup remains on the existing release path.
- Source commits: 1cda45413de5bc94aaa3425db45d3eca1d8f13f3, d22bdbea5c802553b14145124d30bc4b4025395b.
- Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E atomic Operation-scope release and feedback claim

- Added `RequestStateManager.release_operation_scope_and_prepare_computer_use_feedback()` as a single-save transition for the exact Operation scope and digest-bound feedback claim.
- Updated `TaskRunner.resume_computer_use_feedback()` to use that atomic transition after the Session revision fence; the prior pair of independently persisted mutators is no longer used for this admission.
- Added regression source for exactly one Request-store save on success and unchanged Request state when the save fails.
- Tests/static validation were NOT RUN by explicit request. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-127 cloud WebView image-output transfer (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Desktop WebView now captures bounded raster bytes from the fresh assistant response node for the four image-generation-capable Provider hosts (ChatGPT, Gemini, Copilot and Perplexity; Claude excluded), correlated to the active bridge Request ID and capture generation.
- Added authenticated `POST /api/v1/chat-assets/provider-output` and generation-scoped cleanup. Backend derives the owning conversation from active Request state and stores fully validated JPEG/PNG/WebP outputs as transient generated assets; failed upload acknowledgements discard orphaned transient assets.
- Capture generation is bound into asset metadata; ProviderBridge verifies returned opaque IDs before adding image asset markers to the response.
- Added image-only response admission, nested terminal response extraction, multi-image rendering in one assistant turn, and Backend/Flutter regression source.
- No local tests, Ruff, compileall, Dart format/analyzer, full Desktop suite or live WebView-to-Chat E2E have run on this revision. Feature remains PARTIAL; no PASS is claimed.
---

## 2026-12-01 — ADR-080 CU-E generic durable feedback-ledger read failure handling

Normalized all ordinary SessionStore.list_events exceptions in the central feedback-resume path to feedback_event_ledger_unavailable. Metadata-only logging is retained, and no Operation scope release, Request terminalization, claim preparation or Worker submission occurs on an unreadable ledger. Added regression source for an unexpected base Exception. Validation was not run by explicit request.
---

## 2026-12-01 — Diffusers per-wheel Trust Decision evaluator

Added a review-only per-wheel trust decision evaluator that binds PEP 740 and P0 GitHub/SLSA evidence to the exact wheelhouse archive, builder audit, wheel filename/size/SHA-256, reviewed PyPI publisher allowlist and reviewed external policy. Positive PEP results must match the allowlisted expected repository. External P0 results also require exact policy-evidence matching, approved signer/workflow constraints, verifier exit code zero and a valid verification-output digest. Extended both evidence producers to emit input hashes and per-wheel identity fields. Legacy unbound reports are rejected. No global publisher identity, signing, installability or Runtime activation is granted. Focused developer-local validation and regenerated evidence reports are pending.
---

## 2026-12-01 — ADR-080 CU-E atomic final Worker guard rejection terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Final feedback Worker Session-guard rejection now terminalizes the parent Request under the same Request admission/cancellation lock that validates the exact queued feedback claim. The durable feedback claim is preserved, stale claims are not terminalized by this path, and TaskRunner no longer performs a racy post-admission `set_response()`. Regression source covers atomic terminalization, claim preservation and stale-claim rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.

---

## 2026-12-01 — Diffusers P0 test fixture and lint correction

Updated synthetic external-attestation policy fixtures to include the required per-package `policy_evidence` URLs. Corrected test import ordering and nested context-manager lint. This addresses the common policy-validation failure reported in the developer's focused test run; rerun of pytest/Ruff/compileall is pending. Commit: `f0018a6f6cffd5a2381f2dbf45dd48b12a24b260`.
---

## 2026-12-01 — Diffusers P0 external-attestation verifier corrections

Corrected the Safetensors GitHub CLI invocation to use `--signer-workflow` without the mutually exclusive `--signer-repo` option. Added endpoint-specific classification for GitHub attestation-by-digest HTTP 404 responses as `external_attestation_not_found`, plus regression coverage. Torch and Accelerate remain discovery-only; the real P0 rerun and local test suite are pending. No attestation, publisher identity, signing or installability PASS is claimed. Source: `4885ff2b350590224a012d118a3356e4c99f1495`; tests: `f3e056965191f850220c897953057cdf1f7c55f8`, `cb3786f0c5c0451582fc51bd3a0b2bbbee92c458`.
---

## 2026-12-01 — ADR-080 CU-E atomic feedback terminalization (SOURCE + REGRESSION; VALIDATION NOT RUN)

Deadline/session-expiry and iteration-budget exhaustion now use one RequestStateManager admission-lock transition. The exact Session revision/lifecycle is re-read under that lock, then the failed Request response and Operation-scope release are persisted in one Request-store save. Regression source covers atomic scope release and stale Session-guard rejection. Tests/static validation NOT RUN by explicit request; CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-127 cloud WebView image-output ingestion boundary (ARCHITECTURE ACCEPTED; IMPLEMENTATION PENDING)

Accepted a narrow exception to ADR-083 for user-requested image outputs from the five built-in cloud WebView Providers. The intended direction is WebView → authenticated Desktop bridge → local Backend ChatAssetManager → same Chat conversation. The policy explicitly forbids local-to-cloud image upload, Backend fetching Provider URLs, remote persistence/sync, Computer Use media, and implicit asset persistence. Request/capture-generation correlation, active Request/conversation verification, bounded JPEG/PNG/WebP bytes, full Backend raster validation and explicit-save-only persistence are mandatory. Existing ChatAssetManager, authenticated API and assistant image asset card are reusable, but current Provider WebView response remains text-only. No extraction, transport, Backend ingress, Chat wiring, tests or E2E are implemented or validated by this architecture commit. See ADR-127 and the updated multimodal, Chat Asset and Desktop WebView contracts.

## 2026-12-01 — Diffusers P0 external GitHub attestation verifier (SOURCE + REGRESSION; LOCAL P0 RUN / VALIDATION NOT RUN)

Added a standalone P0 verifier, regression tests and policy for `torch==2.15.0`, `accelerate==1.16.0`, and `safetensors==0.8.0`. It revalidates exact local wheel bytes and PyPI release metadata, then uses GitHub CLI 2.106.0 for SLSA v1 verification. Safetensors is constrained to canonical repository `safetensors/safetensors`, workflow `python-release.yml`, and tag `v0.8.0`; Torch and Accelerate remain discovery-only pending exact workflow identity review. No wheel is installed/imported/executed; publisher identity, signing and installability flags remain false. Public Safetensors attestations provide a promising upstream signal, but exact local wheel verification has not yet run because the developer wheelhouse ZIP was unavailable. Tests, Ruff, compileall and diff-check are NOT RUN. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md` and `docs/history/VALIDATION_LOG.md`.
---

## 2026-12-01 — ADR-080 CU-E terminal cleanup metadata-only diagnostics

- Replaced terminal cleanup traceback/exception-text logging with Request ID, terminal Request status and exception type only.
- Preserved the pending cleanup retry set and existing retry sweep behavior.
- Added regression source asserting sensitive exception text and traceback are not logged and a later retry clears pending cleanup.
- Validation: NOT RUN by explicit user instruction; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — Desktop Provider/WebView analyzer cleanup

- Replaced three Provider Panel string concatenations with interpolation.
- Corrected embedded WebView JavaScript string escaping and whitespace-regex escaping so Dart source escaping preserves the intended JavaScript behavior.
- Scoped cleanup to seven info-level analyzer findings in the two files directly related to Provider presentation and WebView bridging; broader analyzer findings remain outside this batch.
- Local formatter, targeted analyzer and Flutter tests are pending developer execution.

---

## 2026-12-01 — ADR-080 CU-E ambiguous Worker submission diagnostics

- Kept the durable feedback claim intact when RequestWorker submission has an ambiguous exception outcome.
- Replaced traceback/exception-text logging with metadata-only Request ID, Operation ID and exception type.
- Added regression source asserting the original exception still propagates while the log excludes exception text and traceback.
- Validation: NOT RUN by explicit user instruction; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — Diffusers external attestation audit design

Added a design for independently auditing the 20 wheelhouse packages without PyPI PEP 740 provenance. The plan prioritizes torch 2.15.0, accelerate 1.16.0 and safetensors 0.8.0; introduces digest-bound GitHub Artifact Attestations/Sigstore verification, a separately reviewed repository/workflow policy, explicit evidence states, bounded report/security requirements and a 14-case regression plan. This is documentation only: no verifier implementation, live verification, installability or trust promotion is included. See `docs/roadmap/DIFFUSERS_EXTERNAL_ATTESTATION_AUDIT.md`.

---

## 2026-12-01 — ADR-080 CU-E mandatory Session guard at Worker admission

- Made the final read-only Session guard mandatory for pre-queued Computer Use feedback submissions.
- RequestWorker rejects missing, false or raising guards before creating a Task.
- TaskRunner preserves the durable feedback claim and fails the Request closed when the final Session guard rejects or cannot read the exact Session.
- Added regression source for missing/false/raising guard and the validation-to-Worker-registration race. Validation NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E final Session guard at Worker registration

- RequestWorker now executes a read-only Session revision/lifecycle guard under the same Request admission lock as local feedback Task registration.
- The guard checks exact Session identity/revision/status, cancellation/active-operation state, Request binding and deadlines.
- Rejected or unreadable Session state creates no task; the durable feedback claim is retained and the parent Request fails closed. Guard exceptions are contained with metadata-only logs.
- Added Worker and TaskRunner regression source. Validation NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E Session revision compare-and-claim fence

- Added a lock-held Session re-read and revision/lifecycle comparison between durable feedback validation and Request feedback claim admission.
- Operation-scope release and feedback claim persistence now occur within the same Request admission-lock callback that excludes concurrent Session transitions and Request cancellation.
- Added regression source for a Session revision/status change in the validation-to-claim window.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E complete feedback event-ledger validation

- Central feedback resume now validates the entire durable event ledger before selecting a matching feedback event.
- Malformed earlier entries reject the full ledger even when a valid matching event appears later.
- Added regression source proving no Request/Operation mutation or Provider submission occurs for partially malformed history.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-12-01 — ADR-080 CU-E feedback admission outcome hardening

- Distinguished exceptions raised before local feedback Task creation from exceptions raised after the admission callback registered the Task.
- A registered Task is retained and reported as accepted; its coroutine and durable at-most-once feedback claim are not closed or cleared, and the Request is not falsely terminalized.
- Added regression source for an admission wrapper that raises after task registration.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E startup recovery ledger validation and safe diagnostics

- Startup recovery rejects malformed event-ledger containers/entries before selecting a continuation candidate.
- Recovery error logging is metadata-only: Request ID and exception type, without exception messages or tracebacks.
- Added regression source for malformed ledger rejection and sensitive exception-message suppression.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E unreadable feedback-ledger fail-closed handling

- Added a stable fail-closed result for Session event-ledger read errors or invalid top-level ledger shapes.
- Kept the Request Operation scope and feedback claim unchanged when durable proof cannot be read; no Provider continuation is submitted.
- Added regression source for an event-ledger I/O failure.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.
---

## 2026-11-30 — ADR-080 CU-E terminal Session expiry dispatch fence

- Prevented a durable `expired` Session from preparing or dispatching another Provider feedback continuation when its deadline timestamp is still in the future.
- Preserved exact durable feedback validation and terminal Operation-scope release before parent Request terminalization.
- Added regression source for an expired Session with future deadlines; no feedback claim or Worker submission is permitted.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-080 CU-E approval-rejection consent boundary in Provider continuation

- Distinguished approval rejection from execution failure in the Provider feedback continuation prompt.
- Prohibited automatic repetition, paraphrasing, splitting, or equivalent-effect re-proposals after explicit user rejection; subsequent UI mutation still requires separate approval.
- Added regression source for the approval-rejection continuation branch.
- Validation: NOT RUN by explicit request; no PASS claimed. CU-E remains PARTIAL.

---

## 2026-12-01 — ADR-126 fixed cloud profiles and output-only Provider requests

- Added immutable, code-owned Capability Profiles for ChatGPT, Claude, Gemini, Copilot and Perplexity WebView providers; profile API identifies code-owned profiles, rejects manual overrides and Desktop renders them read-only with edit/refresh/automatic-update controls disabled.
- Added official product references, conservative service specialities, capability alias normalization and account/plan caveats.
- Removed cloud Provider semantic request classification and the obsolete provider semantic payload interpreter/canonicalizer. Generic requests now bypass cloud classification.
- Routed locally non-executable requests directly through ProviderBridge.respond without chat/question/project labels.
- Unified normal Provider execution and response-only generation under one output-only prompt contract.
- Updated Backend regression source and superseded the old Provider-first classification documentation. Desktop Capability Profile UI now reflects code-owned immutability.
- Media limitation: image/media-only prompt instruction is present, but typed binary/media capture and rendering are not implemented or validated.
- Validation: NOT RUN; no PASS claimed. See docs/history/VALIDATION_LOG.md. Main source commit: 6ea29b881b61604fd934675207a38b1807117e7e.


---

## 2026-12-01 — ADR-080 CU-E terminal cleanup snapshot isolation and live-state revalidation

- Protected terminal cleanup retry reads with the Request admission/cancellation lock and deep-copied state.
- Changed startup terminal reconciliation to enumerate a consistent snapshot and revalidate each live Request before cross-store cleanup.
- Kept Session-store callbacks outside the Request lock and added regression source for stale candidates and snapshot mutation isolation.
- Validation: NOT RUN by explicit instruction; no PASS claimed. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E restart recovery live-state compare-and-persist fence

- Changed interrupted Request recovery to enumerate a deep-copied, lock-consistent snapshot and revalidate the live lifecycle status under the same lock before persisting terminal failure.
- Prevented stale restart recovery from overwriting a Request that transitioned after snapshot enumeration.
- Kept terminal cleanup callbacks outside the critical section.
- Added regression source for a transition between snapshot capture and recovery persistence.
- Validation: NOT RUN by explicit instruction; no PASS claimed. CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E interrupted feedback-claim restart classification

- Specialized Request restart recovery for a well-formed queued CU-E feedback claim, using computer_use_feedback_dispatch_interrupted as the failure reason.
- Preserved the durable claim metadata and retained fail-closed behavior; no Provider continuation is replayed.
- Added regression source that reopens the same durable Request store and checks the restart outcome.
- Validation: NOT RUN by explicit instruction. No PASS claimed; CU-E remains PARTIAL.

---

**Commits:** source `64b828ba88be31accaa123f7a26e60e0ae977c37`, `51da3414b83be720fbebbcef3cdc4141023d0f7a`; regression `e0e38b32259a1b5c7006c09dede9fbdc7a20ec45`, `d406beb6aeee94030f9382b2f473133a62e4e441`.

## 2026-11-30 — ADR-080 CU-E atomic feedback Worker admission

- Added RequestStateManager.run_computer_use_feedback_dispatch_admission() to validate the exact queued feedback claim and register a Worker task under the Request admission/cancellation lock.
- Changed RequestWorker.submit(already_queued=True) to use this atomic boundary instead of a separate get() followed by task registration.
- Added regression source for cancellation-lock exclusion, mismatched digest rejection and immediate cancellation after registration.
- Validation: NOT RUN by explicit instruction. No PASS claimed; CU-E remains PARTIAL.

---

## 2026-11-30 — ADR-080 CU-E startup recovery snapshot isolation

- Added lock-consistent, deep-copied `RequestStateManager.snapshot_requests(status=...)`; synchronized `get` and `list_requests` reads with the existing Request admission/cancellation lock.
- Changed TaskRunner startup feedback recovery to enumerate `awaiting_computer_use` candidates from that snapshot rather than iterating the mutable internal Request dictionary. Central resume validation remains mandatory.
- Added regression source for snapshot filtering/copy isolation and startup scanner delegation.
- Validation: NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

---

## 2026-11-30 — Provider output-only final import-spacing cleanup (LOCAL RECHECK PENDING)

**Scope:** `backend/agent/execution/provider_bridge.py` and `backend/agent/runtime/application_intent_integration.py`.

**Evidence:** Developer-provided `ruff check --select I --diff` output identified exactly one extra blank line after each module's import block. Both whitespace-only findings were corrected directly on `main` (`6c53c2b4ca8ab6ea3a585648f4f6717f1519f063`, `18668ad3b8148a9fa8816c789bf5cfc5ea089e50`). The developer's 45 focused pytest tests passed before these final whitespace-only changes. No Ruff, pytest, compileall, or diff-check rerun after these two commits has been reported; final lint status remains PENDING and no post-cleanup PASS is claimed.


## 2026-11-30 — ADR-080 CU-E pre-approval terminal-condition admission fence

- Reject Task-level Operation proposals before persistence unless success conditions exactly match trusted Action Descriptor postconditions and the shared terminal-verifier supported set; repeat the check for idempotent retries.
- Centralize the immutable terminal condition-to-state mapping and reuse it in the macOS state verifier and terminal finalizer.
- Add regression source for unsupported and Action-unbound conditions. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E trusted catalogue postcondition grammar

- Enforced the canonical CU-E machine-identifier grammar for every trusted Action Descriptor Catalogue postcondition_id; normalized free-form text is no longer accepted at catalogue registration.
- Added regression source for hyphenated, whitespace-containing and uppercase identifiers. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.

## 2026-11-30 — ADR-080 CU-E canonical feedback condition identifiers

- Require condition values in feedback construction and replay validation to use the canonical machine-identifier grammar.
- Reject free-form Provider-authored text even when bounded, normalized and re-digested.
- Added regression source for builder and persisted replay validation. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `0e99b4af`; regression: `1ddef391`.

## 2026-11-30 — Provider output-only lint cleanup

- Narrowed ActionProtocol normalization catches to TypeError/ValueError and capability-profile initialization handling to expected persistence/metadata failures, with warning logs.
- Documented intentional broad exception containment at Provider/runtime and background-task boundaries; narrowed cancellation and API bridge transport catches.
- Corrected TaskRunner and Provider API import ordering.
- Developer-local focused tests reported 45 passed before these cleanup edits; Ruff recheck after edits remains pending. ProviderBridge/application-intent import-order findings are still under review.
- Source: 16f6dc9b, 8b398fd5, 6e129aaf, 4b7735bf.

---

## 2026-11-30 — ADR-080 CU-E feedback prompt data-boundary hardening

- Explicitly classify all strings and identifiers in the digest-validated feedback JSON as data, never instructions or policy overrides.
- Preserve the separate approval boundary: feedback cannot authorize disclosure, approval bypass, Operation replay or UI mutation.
- Added regression assertions for the continuation prompt. Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `f0ade983`; regression: `f94b5866`.

## 2026-11-30 — PEP 740 verifier follow-up

- Corrected the Integrity API request to use PyPI's documented vendor media type and added a regression assertion.
- Formatted the verifier and focused tests. Seven isolated harness tests pass; compileall passes. Ruff and live cryptographic verification remain pending.
- Source: `a6a8e4b6`; regression: `264ab912`, `c903db1c`.

## 2026-11-30 — Diffusers PEP 740 wheel provenance verification

- Added a review-only verifier for existing wheelhouse artifacts, exact PyPI release digest/URL matching, Integrity API provenance retrieval, and PEP 740 verification against a human-reviewed expected GitHub repository.
- The verifier refuses to infer expected publishers from the provenance record itself and never installs/imports wheels or changes Runtime trust flags.
- Added focused regression coverage. Local isolated harness: 7 tests passed; compileall passed. Ruff and live target-host cryptographic verification remain pending.
- Source: `f22e8197`; tests: `1c416852`.

## 2026-11-30 — ADR-080 CU-E RequestWorker feedback-claim admission fence

- Bound `already_queued=True` Worker submission to the exact durable feedback Operation ID and digest.
- RequestWorker now verifies Request identity, Computer Use enablement, queued Request status and queued feedback-claim state before task creation.
- Added regression coverage for missing, mismatched and non-Computer-Use claims, plus exact claim forwarding from TaskRunner.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `98d3360a`, `9be8935d`; regression: `3aba0254`, `03f13677`.

## 2026-11-30 — ADR-080 CU-E startup recovery claim-validation fence

- Removed the startup shortcut that acknowledged a feedback claim using only its Operation ID.
- Route all durable startup feedback candidates through the central TaskRunner resume validator.
- Added regression coverage for mismatched pre-existing claims and exact claims accepted only after central validation.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `cb88946b`; regression: `afa5c528`.

## 2026-11-30 — Diffusers dependency provenance spot-check

- Recorded PyPI file-level publish-attestation details for the selected `huggingface-hub==2.5.0`, `httpx2==2.17.0` and `httpcore2==2.16.2` wheels, including artifact digests and publisher repositories.
- Kept trust and install gates unchanged: this covers only 3 of 49 resolved artifacts and is not local attestation verification, a full supply-chain audit, or runtime compatibility evidence.
- Actual wheel acquisition, offline installation and target-host smoke remain pending.

## 2026-11-30 — ADR-080 CU-E duplicate feedback claim digest binding

- A duplicate feedback claim is acknowledged only when Operation ID, validated feedback digest, queued claim state and Request queued/running lifecycle all match.
- Same-Operation claims with inconsistent digest or lifecycle metadata fail closed; no second Provider submission is attempted.
- Added regression source for exact duplicate claims and mismatched digest claims.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `de16b2ed`; regression: `5b2ccb56`.

## 2026-11-30 — Diffusers PyPI empty Requires-Python metadata compatibility

- Treat an empty PyPI `Requires-Python` field as no declared Python constraint for root and transitive dependency releases, including wheel-file metadata.
- Preserve strict PEP 440 validation for non-empty constraints and fail-closed handling for malformed or oversized values.
- Add regression coverage for root and dependency wheel selection using the real-world `mpmath==1.3.0` empty-field shape.
- Local validation and live resolver retry are pending; no PASS, wheel download, offline install or inference is claimed.
- Source: `53fbe41e`; regression: `5a32f9cd`.

## 2026-11-30 — ADR-080 CU-E feedback continuation iteration-budget fence

- On the non-expired continuation path, validate the persisted Session resource budget before Operation-scope release, feedback claim or Provider dispatch.
- Prevent Provider continuation enqueue at the 20/20 Iteration limit; terminalize the Request with a bounded failure reason after releasing only the exact verified terminal Operation scope.
- Keep malformed budget state fail-closed and allow the final iteration at 19/20; deadline closure retains its independent path.
- Added regression source for exhausted, malformed and final-permitted-iteration boundaries.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `0ca4a9d5`; regression: `701e8c65`, `a8aecf9e`.

## 2026-11-30 — ADR-080 CU-E terminal expired Session feedback

- Permit expiry closure for an already-expired Session only after exact durable feedback-event and digest validation.
- Sample the deadline after event validation to avoid using a stale pre-validation timestamp.
- Preserve all identity, idle-slot, cancellation and admitted-Action fences.
- Added regression source for terminal expired Session feedback.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `c5c3c3a3`; regression: `355b936e`.

## 2026-11-30 — ADR-080 CU-E expiry terminalization proof fence

- Moved expiry terminalization behind exact durable Session feedback-event lookup and feedback projection/digest validation.
- Missing or invalid feedback can no longer release the Request Operation scope or terminalize the Request.
- Retained idle-slot, cancellation and admitted-Action fences; no Provider continuation or side-effect replay.
- Added regression source for missing durable feedback.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `8dc036b2`; regression: `3ee26177`.

## 2026-11-30 — ADR-080 CU-E expired feedback lifecycle closure

- Expired idle feedback continuations now release only the exact terminal Operation scope and terminalize the parent Request with a bounded failure reason.
- Existing terminal cleanup reconciles the Session across stores.
- Active Operation slots, cancellation and admitted Action fences prevent expiry terminalization; no prior Operation or Action is replayed.
- Added regression source for idle expiry and active-Operation exclusion.
- Tests and static validation NOT RUN by explicit request; CU-E remains PARTIAL.
- Source: `fb4485a0`; regression: `b8000ea9`, `645e7299`.

## 2026-11-30 — Diffusers direct PyPI root wheel selection regression (FOCUSED LOCAL VALIDATION PASS)

Developer-reported macOS validation for the exact regression scope: `python -m pytest tests/test_diffusers_runtime_installation.py -q` — 12 passed (one non-failing AnyIO/Pytest deprecation warning); targeted Ruff on the resolver and test file — all checks passed; targeted compileall — no diagnostics. The resolver selects all four pinned roots using canonical project identity, exact parsed version and CPython/macOS arm64 compatibility tags. Live PyPI acquisition, managed offline installation and model inference remain unverified. Full commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-11-30 — Diffusers direct PyPI root wheel selection correction

- Replaced the incomplete project-to-regex map with exact wheel metadata selection for each pinned root distribution.
- Validates canonical project name, parsed pinned version, CPython/macOS arm64 wheel tags, yanked status and `Requires-Python`; equal-best compatible candidates are rejected as ambiguous.
- Reuses the same compatibility-tag ranking policy for root and transitive dependency wheel selection.
- Added regression coverage for all four pinned roots and fail-closed platform/version mismatch cases.
- Local tests and static validation are pending; no PASS is claimed. Live PyPI acquisition, offline installation and inference remain unverified.

## 2026-11-30 — ADR-080 CU-E ambiguous feedback queue submission (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

TaskRunner now preserves the durable Request feedback claim when RequestWorker submission raises an exception. An exception does not prove that queue acceptance failed; clearing the claim could dispatch the same feedback twice. Only an explicit `False` submission result releases the preparation claim for the existing bounded retry path. Ambiguous outcomes remain fail-closed and are not replayed. No Action or prior Operation is replayed.

Regression source adds coverage for an exception after the feedback claim is prepared and asserts that the claim is not cleared. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction. CU-E remains PARTIAL; no PASS is claimed.

Source commit: `206f5aabb79dfe480f42c434d1e859fa64928ab0`. Regression commit: `7d43690d79a6aaa4b2f56dd050cc2bb54926448a`.

## 2026-11-30 — ADR-080 CU-E startup recovery for durable feedback

- Added startup reconciliation for non-terminal Computer Use Requests with durable Operation feedback events.
- Reuses the existing TaskRunner validation and feedback claim; releases only the exact terminal Operation scope and does so idempotently.
- Prevents replay when the same feedback Operation already has a durable Request claim. No Action or Operation is replayed.
- Added source-only regression coverage for durable rejection recovery, duplicate-claim suppression and unrelated approval events.
- Validation was NOT RUN by explicit user instruction. CU-E remains PARTIAL; see `docs/history/VALIDATION_LOG.md`.
- Commits: `e3ba1824`, `0894162e`, `b571a8f7`, `cefa3a8d`.

## 2026-11-30 — ADR-080 CU-E approval-rejection feedback (PARTIAL; VALIDATION NOT RUN)

Task-level Operation decisions now append a Request-fenced, revision/CAS-protected ApprovalDecided event to the owning Session. A user rejection carries a small versioned feedback projection bound to the exact Session, Request, Conversation, Provider, Model, Provider/policy fingerprints, Operation digest and durable decision timestamp. Session replay validates the projection digest and identity; rejection clears only that Operation slot and leaves the Session ACTIVE, distinct from Action/Operation execution failure and parent-Request rejection.

After the rejection event is durable, the Request Operation scope is released and TaskRunner routes the bounded feedback to the same Session-bound Provider/Model. The existing Request-fenced feedback claim makes dispatch idempotent; if queue submission is refused, the released-scope retry path first requires the matching durable ApprovalDecided event. No Action is executed, repeated or implicitly approved. Legacy per-Operation approval records without a Task-level Computer Use Session retain their existing decision path.

Regression source covers the rejection projection, digest/identity tampering, distinction from execution failure and the durable approved-decision Session event. Tests, lint, formatting, compile/static checks and live Provider calls were NOT RUN by explicit instruction; no PASS is claimed. CU-E and ADR-080 remain PARTIAL.

Source: `backend/agent/computer_use/operation_feedback.py`, `backend/agent/computer_use/session_domain.py`, `backend/agent/task_runner.py`, `backend/api/computer_use_approvals.py`; regression source: `backend/tests/test_computer_use_operation_feedback.py`, `backend/tests/test_computer_use_operation_api.py`.
Implementation commits: `2c3e0687dba04b17bfb77226ca79f4abfaeb6fd1`, `ad4e1506bda5c44d845416845e7f7628a0cfb2d9`, `1c98bd00fb7f3c5140acf4d581ccd010a88afd65`, `be0e918215ab8e5458c2412e1d0e1b68d809d439`, `43adfdf9d6b214d8a3fab9e49ec1381333bf887b`, `fb25870acb50d3f83b2b16e5b151319c47a41911`, `840e29ebefea5fbd9e9478a759c8e08c0877745a`, `83d43ea0219b2ca724ae5803ead9e3a8d0e4a99b`, `cb14d5d271dd08440369933a45e0659af283884f`, `12adc5e847debef06d77e981a9ee4aa23f36b7ac`, `3eafedc88dc97f337d5b695e5eb33a6215510c79`, `6b392691153d09659279e1338ace7eb5a4ab4cbe`. Documentation sync checkpoint: `af65db4dab3db6bd80a6e73fa8072b0540915794`.
## 2026-11-30 — ADR-080 CU-D RequestWorker trusted dispatch integration (PARTIAL; VALIDATION NOT RUN)

Registered one reviewed immutable Provider Tool schema: `propose_operation`. Its argument contract is deliberately narrow: one application target and exactly one `LAUNCH_APPLICATION` or `FOCUS_APPLICATION` Action; no Workspace paths, content bindings, visual capture, remote disclosure, arbitrary Actions or Provider-authored approval. The existing `OperationCoordinator` is its only trusted consumer path and persists a pending user-approval Operation; it does not execute an Action.

`AgentContainer` now composes that closed Registry and installs the approval-store-bound `TrustedProviderToolConsumer` into the production `RequestWorker` from the Computer Use approvals API composition. `ExecutionEngine` returns the typed durable admission receipt to RequestWorker rather than prematurely reporting dispatch unavailable. RequestWorker verifies exact turn correlation, invokes the Consumer off the event loop, validates the typed Tool Result, closes the Session interaction/iteration, and leaves the parent Request in `awaiting_computer_use` only when the exact Operation ID is durably bound. If no Consumer exists or a call is rejected, the existing fail-closed rejection path remains. The Tool Result is not sent back to Provider; CU-E feedback/replanning remains separate.

No Action is executed and no user approval is bypassed. No observation Tool is registered because the current code does not supply a trusted Backend application-authorization resolver for Provider-selected targets. Regression source added for the closed schema and RequestWorker→Consumer→pending-approval flow. Tests, lint, formatter, compile/static checks, live Provider calls, TCC and E2E were NOT RUN; no PASS is claimed.

Source commits: `fc3848b8aac1db712485a780306f3e8b7d0944b9`, `5d325cb72ea85176aeda9898f68dc36d2d17b0b1`, `7e09ed2ae08fc4030993e7c92ff88caa44f1438c`, `bb0ba84340e2b918362527694f2d6cd20bc09524`, `688f412d1f7905268c773c787229e12938405dfe`. Regression commits: `50300ca2836a1a2e98101e89c1138dfe8a852a0a`, `a567fd5752e449ce069427b600591df9f28c2bd3`, `94058f267380e27b22baac17a3c72dbe208115b5`.

---

## 2026-11-30 — ADR-080 CU-D Trusted Tool Consumer and Operation Coordinator (SOURCE + REGRESSION COMMITTED; VALIDATION NOT RUN)

Added a trusted consumer for exact admitted Provider Tool Calls, requiring the durable admission digest, immutable schema Registry and explicitly injected handler. Added Request-fenced Operation proposal coordination using canonical `ComputerUseOperation` validation, trusted effective Action-policy checks and durable pending-approval persistence. RequestStateManager binds the exact Operation and moves the Request into `awaiting_computer_use`; Session records ToolCall completion and Operation proposal events. Proposal text is staged through `OperationTextStager`, Workspace identity is resolved from the trusted WorkspaceManager, and durable idempotency lookup avoids restaging on exact retries. No Provider approval, Action admission/dispatch or Workspace mutation is granted. AgentContainer exposes the composition factory. Default Registry remains empty and RequestWorker remains fail-closed; no Tool is enabled. Regression source added. Tests and static validation NOT RUN.

---

## 2026-11-30 — ADR-080 CU-C bounded unified Observation Tool Result seam

Added a trusted result assembler for correlated AX and optional Operation-owned Visual Evidence. AX snapshots are Request/Application-bound, bounded and redacted for secure/editable and obvious credential/OTP values. Visual metadata requires the exact approved Operation, one-shot Desktop consent and live evidence ownership/expiry. The single Tool Result contains opaque references and metadata only; image bytes are not serialized. Local/API image-processing consents remain independent and are reported as not dispatched; dual-destination fan-out is rejected. AgentContainer composes the assembler, but no Provider Tool is enabled because the closed Registry remains empty pending CU-D's trusted dispatcher.

Source: `observation_tool_result.py` and `agent_container.py`. Regression source added. No tests, lint, formatter, compile/static checks, live Provider calls, TCC or E2E were run; no PASS is claimed.

---

## 2026-11-30 — Stage-A classifier Ruff cleanup

Applied targeted cleanup for the developer-reported Ruff findings in the semantic classifier path: stable provider selection now uses `min`; the allowed-operation catalogue is an immutable `ClassVar[frozenset[str]]`; dictionary-key iteration and tuple-based `startswith` were simplified; the non-string intent-input guard now raises `TypeError`; and regression fixture strings use f-strings. The invalid semantic-classification payload continues to raise `ValueError` intentionally because it represents an invalid value, not a caller type mismatch.

Source: `backend/agent/semantic/nlu.py` — `6c9410a29a86f6deefc154448f665f2256e00f53`.
Regression formatting: `backend/tests/test_provider_first_semantic_routing.py` — `1e9218630d841e21b75959f62a35b53d267290e0`.

Developer validation on the preceding checkout: focused pytest **5 passed, 2 subtests passed**, compileall and `git diff --check` completed without diagnostics; Ruff reported 12 findings. Those results predate this cleanup. Re-run focused pytest, Ruff, compileall and diff-check on the current `main`; no post-cleanup PASS is claimed.

## 2026-11-30 — ADR-080 CU-B fail-closed admitted Tool Call lifecycle

Added Request-fenced `ToolCallRejected` handling for a validly admitted Provider Tool Call when the current production composition has no trusted dispatcher. ExecutionEngine preserves the typed receipt for RequestWorker; RequestWorker verifies exact Session/iteration/interaction/Tool Call identity, records rejection, then completes the Provider interaction and iteration. The Request fails explicitly with `computer_use_tool_dispatch_unavailable`; no raw arguments are persisted and no Operation, Action or Workspace execution is created.

Source: `deb73279e727ca05f5b29dc57cac58814c012401`, `e7b17d69cf70c73622ab00d4dbc73b80aaae985b`, `c7b25485f5d57b8f57ca08cf853d45f8c029cc29`, `c7b7f951aec8b9d6a7c831986a564fb9e9f43d8c`. Regression: `e5d4056360415e3a22cecf673754dfedc9392858`.

Validation: NOT RUN by explicit request; no PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B capability discovery and Provider-turn production composition

Added the approved exact-model capability declaration boundary and concrete OpenAI Chat Completions v1 / Ollama Chat v1 configured discovery adapters. AgentContainer composes discovery, trusted capability negotiation, the closed request/response adapter pair and Request-fenced admission. RequestWorker prepares the exact Session/iteration/interaction-bound turn context; ExecutionEngine passes it through ProviderBridge to typed request projection, strict response decoding and admission. The production Tool Schema Registry remains empty by design, so no Tool is advertised or sent; dispatch, Operation/Action authority, Workspace access and feedback/replanning remain unimplemented.

Source commits: `9f0530565029e46be72077d4eb9e52ed06391be6`, `fd87952eabaf99f644e5b15151f67c835e1cc5bc`, `d265e5d5fde00de3b88008dc001883628ace1ebb`, `3c7a977fe0ae0fdb189d046824e2d6f35571599e`, `e131ce154c477f6f8c4860a7bc6333d6f36a5f68`. Regression commits: `6afbbc0ca18575c87bec72722b190968f20df2ae`, `3781bc04bbf96457a088fae6d752abf10145b861`, `d497afb790e6fd7dae8f44fb921c89136c06a1d1`, `166ace185b8a4387b2800de1e7b17ab811044424`.

Additional destination hardening exposes the Provider ID bound to the turn lease, rejects ProviderBridge destination mismatch and rejects multi-Provider execution for a Computer Use turn (`c0923035dc70e4b9bdfcd57962b0f3f65153105d`, `6a081d49f3ae17f634fbdbf08fb14bb1686d4e7d`, `2cb1818433af32e9c478cc528fd4390448796751`). The configured declaration adapter now validates the existing strict v1 envelope and bounds before copying data (`a3efe80d8781246e7591edc2168dd59af7fd61e8`); AgentContainer import ordering was aligned (`ae109e94f93b1451fdbf657dd570d932b52deb03`).

Validation: NOT RUN by explicit request. No tests, Ruff, formatting, compileall, static/type checks or live Provider calls were executed; no PASS is claimed.

---

## 2026-11-30 — Safe classifier rejection reason codes

Stage-A admission errors now include a bounded allow-listed failure reason code, without propagating provider-controlled free text. This makes malformed classifier responses diagnosable while preserving fail-closed validation.

Source: `dae8cba5a50fb6b754591e6e806a13627ff766d0`. Regression: `61366906bdfc228bed2d1b340a587c2cc96f05bb`. Validation pending.

---

## 2026-11-30 — Stage-A classification marker formatting compatibility

The semantic classifier now tolerates Markdown code fences around a request-correlated BEGIN/END frame while continuing to reject arbitrary surrounding prose, duplicate/mismatched markers and invalid classification data. Added focused regression tests. Backend local validation remains pending; no PASS is claimed.

Source: `2a51de742ce4ba1ea39eee555bb27673f75275d2`. Tests: `fff725c19948dfb24c28cf336168fda325725bb9` (test fixture formatting/escaping included).

---

## 2026-11-30 — Diffusers runtime-scoped consent API dispatch

The authenticated Runtime consent review API now routes `runtime_id=diffusers` through the provider's signed-catalog-only review method. The Desktop Diffusers card therefore no longer triggers broad OpenVINO/MLX-LM PyPI or llama.cpp GitHub discovery. Added API regression coverage proving the scoped method is called and the broad review method is not; provider regression coverage proves unrelated upstream resolvers are not invoked and missing signed catalog configuration fails closed.

API source: `backend/api/runtime_consent.py` — `dd0fca849afc571f26d356dd7a3a7c5976562113`.
API regression: `backend/tests/test_runtime_consent_api.py` — `8edf200cbc20d3bb9d3afe4607f6d0fb92598d5c`.
Provider source: `backend/agent/inference/runtime_consent_provider.py` — `74c50f9360d6d480de058007052e443cc6571cc8`.
Provider regression: `backend/tests/test_runtime_consent_provider.py` — `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`.

Local validation remains pending. The signed Diffusers release artifact and production trust/replay inputs are not present; no end-to-end package installation or PASS is claimed.

---

## 2026-11-30 — Diffusers standalone signed-candidate review isolation

The Diffusers engine-card review now resolves only the signed Runtime Manifest v2 catalog and filters the exact Diffusers runtime identity. It no longer triggers unrelated OpenVINO/MLX-LM PyPI discovery or llama.cpp GitHub release discovery. The existing signed wheelhouse path remains authoritative: explicit one-time consent, fresh manifest/replay/candidate validation, bounded artifact download and digest verification, private extraction, isolated offline CPython installation, Diffusers import/MPS-or-CUDA/video-export smoke, and inactive Registry publication. No unsigned or direct-PyPI Diffusers fallback was added.

Source: `backend/agent/inference/runtime_consent_provider.py` — `74c50f9360d6d480de058007052e443cc6571cc8`.
Regression: `backend/tests/test_runtime_consent_provider.py` — `cdb97355fb6bf701e7be9731a22dee9a1e3c8dc3`.
Local validation: pending developer-local execution; no PASS is claimed. No installable Diffusers release artifact or packaged trust/replay configuration is claimed by this source change.

---

## 2026-11-30 — ADR-080 CU-B selected Chat specialty eligibility gate

The trusted capability-profile resolver now requires the exact Session-bound enabled API/Local Provider to declare `chat` or `text-generation` before resolving a Computer Use Tool profile. Added regression source rejecting empty, Coding-only and Research-only capability declarations. This uses the existing Add Model **Text & conversation** specialty as an eligibility gate only; it does not infer Tool Calling support from specialty metadata. The explicit reviewed transport adapter and closed Backend Tool Schema Registry remain independent requirements.

Implementation commit: `702d68abe24bfda9187d710a50b92d386758ea06`. Regression source commit: `229e2d7df92939e2ca9ffff215cbf8c3439aedc5`. Validation was NOT RUN by explicit request; no PASS is claimed.

---

## 2026-11-30 — ChatGPT outbound prompt body verification

Added request-correlated verification of the actual ChatGPT conversation POST body. The bridge checks the exact original prompt in bounded JSON read from a cloned Fetch Request/init body, without delaying or consuming the original request. It retains only verification status and body length, and fails closed on mismatch or unreadable data. Added focused pure-Dart regression coverage. Live WebView compatibility and local Flutter validation remain pending.

Source: `desktop/lib/services/webview_bridge_service.dart` — `cdf680d50d408a4694b6b24b9a1b47284b3eb930`, with bounded-read and prompt-memory cleanup hardening in `d3f83b6b7e2ecab0645864b93f45435b5e97c3f0` and explicit UTF-8 byte-budget enforcement in `3743b901bb31d3bb0849a3e19a8acabc663411fa`; final guard formatting `cb44225483e5abfd1391fc894b110eb395954336` and safe verification-status diagnostics `1258c7b3dd8eecd8a8b7750d9b7382897bec9eae`.
Tests: `desktop/test/services/webview_bridge_service_test.dart` — `ca62922fa14d7a87d0363b4be24a445a2cc8d541`; test formatting `9484aa72e3637f9e26829b217dac6923121a2087`.

---

## 2026-11-30 — Diffusers audit JSON target-field collision fix and focused validation

Renamed the wheel extraction output streams in `audit_diffusers_macos_wheelhouse.py` so they no longer shadow the target-host metadata variable. Added a regression assertion that the serialized supply-chain report preserves the same target metadata returned by the audit function.

Developer-reported macOS focused validation: 29 unittest cases passed; targeted Ruff reported `All checks passed!`; targeted `compileall` and `git diff --check` completed without diagnostics. This validates only the listed focused scope; native/license/provenance and release-admission gates remain open.

Commits: `99556bcd13ddad383e6788b3080a787f199432ec`, `163068726609f8ea8372deac0b4b456e9ab11eff`.

## 2026-11-30 — Provider semantic admission observability (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added safe Provider-return metadata logging at the Stage A classification boundary and explicit admission-start / CHAT-QUESTION response-only route events. The diagnostics correlate by outer `request_id` and expose only envelope keys, success state, response type/length, classification result and route state; they do not record prompts, provider response content or credentials. Updated the provider-first routing regression fixture to exercise the real `classify()` contract with request-correlated BEGIN/END markers and to fail if CHAT/QUESTION unexpectedly requests a second semantic operation graph.

This is observability and regression coverage, not a change to classification rules or Stage B response generation. A successful CHAT/QUESTION route means Stage B is required; it does not itself prove the final answer was generated. Developer-local Backend tests, lint and live Desktop/WebView E2E have not been run in this session. No PASS is claimed.

Source commits: `a804949986909b56ca6dda6b0f6eaefa943ac6eb`, `5683fefdb1fe2cee536072ba4b9b5179a037dfd6`. Test commits: `8212013a24ae0e0e81d73b69b86541f3aa086f9f`, `4cccfc6e2880b64e9d1a4c29e32293ac81bd7f65`.

---

## 2026-11-30 — ADR-080 CU-B typed Provider Tool transport seam

Added `ProviderToolTurnContext` to bind request projection and response admission to the exact live Session revision and backend-owned iteration/interaction IDs. `ProviderBridge.execute` accepts this typed context; for the supported dynamic HTTP runtime it sends only the negotiated OpenAI Chat Completions or Ollama Chat declaration shape, and sends nothing when the runtime adapter is missing or mismatched. The response is passed through the matching strict decoder and Request-bound admission ingress. Raw Tool arguments remain transient and are not copied into the durable Session event ledger.

This is a transport/ingress seam, not full production TaskRunner integration: no AgentContainer capability-profile resolver or per-Provider handshake adapter is composed yet, and the current RequestWorker does not supply a turn context. WebView and legacy Provider runtimes remain unsupported for Tool transport. An admitted call is not dispatched; no Operation, Action authorization or Workspace access is created. A trusted in-memory consumer/Operation Coordinator is still required before this path can be enabled for production Computer Use.

Source + regression commit: `16d7d92d82aa860a2d0203060ef690822e39f278`; field-collision hardening: `8eddc6da7aa2255dc35fbc548e5ce49b79ef1fad`. Regression source was added for the dynamic HTTP OpenAI/Ollama request shape and adapter mismatch. Validation was NOT RUN by explicit request; no PASS is claimed.

## 2026-11-30 — Diffusers wheelhouse audit host/marker binding (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The macOS arm64 / CPython 3.14 wheelhouse audit now verifies that the audit process itself is running on the exact target host recorded by the builder report: Darwin, arm64, CPython 3.14.6+, and macOS 15+. It rejects a report whose target OS, architecture, Python implementation/minor/full version or macOS version differs from the actual audit process. This is required because wheel-tag selection and PEP 508 environment-marker evaluation use the running interpreter; a caller-supplied target JSON alone must not be treated as proof of the marker environment.

The generated supply-chain report and CLI summary now record the target and `target_host_verified=true`. This does not authenticate the publisher, approve licenses/native dependencies, sign the archive or make the candidate installable.

Source commit: `fa27609bfc68ac77c6f113ab1923d374d05bedf7`.

Scope: `backend/scripts/audit_diffusers_macos_wheelhouse.py`, `backend/tests/test_audit_diffusers_macos_wheelhouse.py`.
Regression source covers exact target acceptance, cross-platform marker-environment rejection and the minimum Python patch version.
Validation: NOT RUN in this source-edit session. Developer-local focused audit/builder tests, targeted Ruff, compileall and repository-root `git diff --check` are required. No PASS is claimed.

## 2026-11-30 — ADR-080 CU-B RequestWorker Provider-turn lifecycle integration

- Added atomic Request-fenced lifecycle methods that activate the Session, start one iteration and start one Provider interaction for the owning Request; completion closes the exact interaction and iteration in one Request-fenced transition.
- Wired the lifecycle into the production RequestWorker through AgentContainer. Computer Use Requests now fail closed before Provider dispatch if lifecycle composition is unavailable.
- Added regression source for the atomic lifecycle and RequestWorker integration.
- ProviderBridge remains text-only. Tool declaration transport, response-ingress wiring and trusted dispatch remain open.
- Validation was NOT RUN by explicit user request; no PASS is claimed.
- Source + regression commit: `8023587f3f6dbb9d58d7a73c2d01f16d5a0383a0`.

---

## 2026-11-30 — Provider Panel transient status-poll timeout recovery (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The Provider Panel previously failed immediately when one `GET /api/v1/providers/request/{request_id}` status poll exceeded its 10-second per-request timeout, despite the surrounding Provider polling lifecycle allowing 180 seconds. The resulting raw Dart `TimeoutException` could mark the UI request failed while the original Provider work continued in the Backend.

`ProviderService.waitForCompletion` now treats only per-read `TimeoutException` as transient, retries the idempotent status GET within the remaining overall polling deadline, and bounds each read by both the per-read timeout and remaining total budget. The original prompt is never resubmitted. Invalid responses and other protocol failures remain fail-fast. Added regression coverage proving a timed-out first status read can be followed by a successful terminal status.

Source commit: `1b11b24ab1833562d3df50a76d98c969c3811446`.
Regression test commit: `95289e6449cb9a17a3474597e7cc14be2e85f0e8`.
Local Dart format, focused Flutter test, analyzer and diff-check have not yet been run; no PASS is claimed.

---

## 2026-11-30 — Diffusers signed wheelhouse install-time smoke gate (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The generic signed Runtime Manifest v2 CPython wheelhouse installer now performs a Diffusers-specific post-install smoke before publishing the Runtime record. In the private staging venv it imports the selected Diffusers/Transformers/Accelerate stack and CogVideoXPipeline, requires the target accelerator to be available (MPS on macOS or CUDA on Linux), then exercises diffusers.utils.export_to_video with two synthetic frames and validates a bounded regular MP4 output. It does not download model weights, contact an index, or activate the Runtime. Failure aborts publication and the existing staging cleanup path removes the uncommitted environment.

The install progress checkpoints now include the added smoke stages. Non-Diffusers Python wheelhouse installs retain the generic offline pip check and exact-version checks.

Regression source covers the MPS import/accelerator command, offline video-export command, output validation/cleanup, and unsupported host rejection. No local tests, Ruff, compileall or diff-check were executed in this source-edit session; validation remains pending developer-local execution. This smoke proves package/import/export and accelerator availability only, not model-weight compatibility, actual CogVideoX inference, memory sufficiency, or production activation/readiness.

Scope: backend/agent/inference/runtime_manifest_v2_installer.py, backend/tests/test_runtime_python_wheelhouse_installer.py.
Implementation commits: 139cbd006e73785cc3c69d013768f210651ffd5f, 2960eecf92954eb2636bde4fd08c24b008b610dd, 1be550afb13a9cb59fa9ab86c3819652c4c13da7, 1f986c806d594be1d4761551ce13fcbd0ee0bb07.

## 2026-11-30 — ADR-080 CU-B Provider Tool request schema projection (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added `provider_tool_request_adapter.py` with OpenAI Chat Completions and Ollama Chat function-tool declaration projectors. Each projector requires the Session-bound capability lease to carry the exact adapter ID, selects only the canonically ordered negotiated Tool names, resolves every name from the closed trusted Registry, checks the supported schema version, and returns defensive copies of provider-facing declarations. Unknown Registry entries and adapter mismatches fail closed. Added focused regression source for both formats, negotiated allowlisting, adapter mismatch, missing trusted definitions, empty negotiation and defensive-copy isolation.

This is a schema-projection boundary only. It does not perform capability discovery, Provider configuration selection, network transport, TaskRunner integration, Tool-call admission, dispatch, Operation creation, Action authorization or Workspace access. ProviderBridge remains text-oriented and CU-B remains incomplete. No tests, Ruff, formatter, compileall, static/type checks or live Provider calls were run by request; validation is NOT RUN and no PASS is claimed.

Source commit: `05863897fba39ce8adbe0417245833d41963572a`.

---

## 2026-11-30 — ADR-080 CU-B Provider response decoding and admission ingress (SOURCE + REGRESSION CODE COMMITTED; VALIDATION NOT RUN BY REQUEST)

Added strict response decoders for OpenAI Chat Completions function calls and Ollama `/api/chat` tool calls. Both normalize untrusted wire payloads into Contract v1 `ProviderToolCall` envelopes using Backend-owned Session/iteration/interaction correlation and Backend-canonical idempotency keys. Duplicate JSON keys, malformed/non-object arguments, invalid tool names, mismatched finish reasons and parallel Tool Calls are rejected. Added an admission-only response ingress that requires the decoder adapter ID to match the Session-bound capability lease and delegates to Request-bound durable admission. It does not invoke Tools, create Operations, authorize Actions or touch Workspace. TaskRunner transport wiring and trusted dispatch remain open. Regression source was added; no tests, lint, formatter, compile or live Provider operation was run by request.

Commits: `04d189c6ab7628b771ab58868d56bfbb2994ed5b`, `535f0d266cbe83bc0ec089a2ab45709277619571`, `5d43da9ea584af0be1c01e9cd45ef891df198618`, `aaa2a83e954c74882012613e02725e0cb940007f`, `609e99fd9711c940f22034dfb657a6fe62979641`, `a0f6e38469d0c7c279dc906b6f1409d88c464eba`, `585f1dcde8f95f32f669a6924dfbce5c046f3452`, `86c4f8173ebbc45a6bd54d018f2f7710111f6201`.

---

## 2026-11-30 — Diffusers macOS wheelhouse builder targeted Ruff PASS

- Developer-local targeted Ruff rerun after the test-only import-order fix reports `All checks passed!` for the wheelhouse builder and its focused test module.
- The previously reported 10 focused tests remain the latest test result; they were not rerun after the import-only correction. Targeted compileall and `git diff --check` previously completed without diagnostics.
- This closes the Ruff finding only. Native dependency/license review, provenance, external signing, trust/replay configuration and installability remain open; no offline install or CogVideoX MPS inference is claimed.

---

## 2026-11-30 — Chat image-generation loader neon frame and motion refinement (SOURCE + REGRESSION UPDATED; LOCAL VALIDATION PENDING)

The transparent image-generation loader now has a softly rounded 14 px frame using `MyAgentTokens.primaryBright`, with a matching neon halo. Dot-matrix wave motion is approximately 30% faster while retaining the monotonic elapsed-time ticker and never resetting at a finite cycle boundary. Glow blur and opacity are increased for a more vivid neon treatment. Runtime progress, request/conversation scoping, RTL/LTR alignment, glass transparency, 1:1 sizing and success-only 100% semantics are unchanged. The focused widget regression asserts the frame radius and design-token border color. Local Dart format, Flutter test, scoped analyzer and macOS visual acceptance remain pending; no PASS is claimed.

- Added a 14 px rounded cyan-blue neon border and matching halo around the transparent loader.
- Increased wave phase rates by approximately 30% and strengthened glow blur/opacity while retaining continuous non-resetting motion.
- Added widget regression assertions for the frame radius and design-system border color.
- Local Flutter formatting/tests/analyzer and macOS visual acceptance remain pending; no PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B Request-bound Provider Tool admission

- Added a RequestStateManager admission callback that holds the Request cancellation lock across durable Session Tool-call admission.
- Added `provider_tool_request_admission.py` to bind Request, Conversation, Provider, Model, Provider fingerprint and deadline to the durable Session before delegating to Session CAS admission.
- Added regression source for successful admission and rejection of terminal/cancelled Requests and Request/Session identity drift.
- This does not dispatch Tools or create Operations/Actions. Concrete Provider adapters and TaskRunner response integration and dispatch remain open.
- Tests, static checks, formatting and compilation were not run by request; no validation PASS is claimed.
- Commits: `d3ae2ada23baae2b2d8fad055bfeade715c2d778`, `442a540869d7f02f3701d9ea6700d10421768c56`, `1da0245e3943364837854377e2c493d7f090fee6`, `c403743e4750ea3a021c3cad59129735b92470e7`.

---

## 2026-11-30 — Chat image-generation loader glass/neon refinement (IMPLEMENTED DIRECTLY ON MAIN; LOCAL VALIDATION PENDING)

- Updated `desktop/lib/widgets/conversation_timeline.dart`: removed the black opaque frame and **Sketching it out** heading so the existing Chat glass surface remains visible.
- Reused `MyAgentTokens.primaryBright` for neon dot-matrix waves and progress text, added a restrained glow, and restyled the percentage pill with the existing glass token.
- Replaced the 4.2-second repeating animation controller with a monotonic elapsed-time ticker. The wave phase is never normalized or reset at a cycle boundary; runtime percentage remains independent and authoritative.
- Updated the focused timeline widget regression to assert title removal, no opaque black frame, preserved percentage and animation advancement beyond the former cycle.
- Main merge commit: `5e7e67bf0d3318678cc269ae3256999b299c2b54`.
- Local Dart format, focused Flutter test, scoped analyzer and manual macOS visual acceptance have **not** been run. No validation PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool admission (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/computer_use/provider_tool_admission.py` with a fail-closed admission service. It validates the immutable Provider Tool envelope against the closed trusted schema Registry, exact Session-bound negotiated capabilities, active iteration and Provider-interaction correlation, then appends `ToolCallAdmitted` through the durable SessionStore revision/CAS path. The Session domain atomically enforces the existing Tool Call budget. Backend-canonical idempotency binds Session, iteration, Provider interaction and Tool Call IDs; exact duplicate envelopes return the original durable receipt, while changed content reusing a Tool Call ID is rejected.

The event ledger stores the bounded Tool name/schema metadata and SHA-256 of the complete validated envelope, not raw Provider arguments. No Tool invocation, dispatch, Operation creation, Action authorization, Workspace access or TaskRunner integration is introduced. The capability lease is revision-bound; any Session revision change invalidates it and requires a fresh handshake before another admission.

Source commits: `c212373c0f30ec0fe26a013f9a843b9eb3758724`, `34cf3b1764101ee42dda592558aedb995b2f6fb4`, `9dcaa13fadca67599247c2b14c6a161e12be56a6`. Regression test commits: `1d861ddc396334f8d3bc7987ba46517781a1e2e7`, `85027255b604100af36a9b4927f7c4371865b486`. Tests, Ruff, formatter and compile validation were not run by request; no PASS is claimed. CU-B remains partial: concrete Provider adapter integration, Request-level admission wiring, Tool dispatch and TaskRunner integration remain open.

---

## 2026-11-30 — ADR-080 CU-B Provider Tool adapter focused local validation (PASS)

Developer-reported local macOS validation from `backend/`:

```bash
pytest -q tests/test_provider_tool_adapter.py tests/test_provider_tool_capabilities.py tests/test_provider_tool_registry.py tests/test_provider_tool_contract.py
```

Result: **46 passed, 1 warning, 70 subtests passed in 0.17s**. The sole warning is AnyIO's `PytestRemovedIn10Warning` because `_pytest.python.CallSpec2` was renamed to `CallSpec`; no test failure was reported.

This is a focused regression PASS for the Provider Tool adapter, capability, registry and contract test modules. It does not validate Ruff, formatting, compileall, a live Provider handshake, Tool dispatch, TaskRunner integration, Computer Use runtime, macOS/TCC behavior or E2E. Those gates remain separate and pending. CU-B is **PARTIALLY IMPLEMENTED**, not complete: generic Tool-call admission, concrete Provider adapter integration, and dispatch/TaskRunner integration remain outstanding.

Evidence source: developer-supplied terminal output in the project conversation; the exact local checkout SHA was not supplied.

---

## 2026-11-30 — ADR-080 CU-B Session-bound Provider Tool adapter handshake (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

Added `backend/agent/computer_use/provider_tool_adapter.py`: a capability-discovery-only Provider Tool adapter Protocol and a fail-closed handshake coordinator. The coordinator binds the trusted adapter/profile to the exact Session Provider, Model and provider fingerprint; rejects terminal/cancelled/expired Sessions; parses the Provider declaration as untrusted input; intersects it with the trusted profile and closed schema Registry; and returns a result bound to the Session ID and revision. Reuse requires a current matching Session revision. The interface deliberately has no Tool invocation method and creates no admission, dispatch, Operation, Action or Workspace authority.

Source commits: `f779ed1713a4cb963f24b92109fc7a2359730e25`, `072dc6f3bbeb27f23148063e29c279815e2f83be`, `685bafd47720c13e314a090da0055e628bd47e7e`. Regression test commits: `c349fff45389e05297f0a59e2ce8e35fe2618f28`, `5ce82799a8ecb35bd7df743afa1c884db6973609`, `cee64e78d9eb6d713cdd8a486e31102dd93e74ed`. Local focused tests, Ruff/format and compile validation have not been run; no PASS is claimed. No real Provider handshake, Computer Use operation or E2E was executed.

## 2026-11-30 — CU-A implementation-status clarification (SOURCE IMPLEMENTATION COMPLETE; ACCEPTANCE PENDING)

For implementation tracking, CU-A's defined code scope is Session domain/model, state machine, durable store, immutable identity and event ledger. These source components and their focused regression-test code are present on `main`; the final identity hardening also rejects control characters in non-null `workspace_id` (source: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; regression: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f`). Accordingly, **CU-A source implementation is complete**. This does not mean validation or operational acceptance is complete: the latest change has not been locally validated, and live macOS/TCC responsible-process attribution remains unproven. Keep those as separate pending gates. CU-B through CU-H remain separate implementation batches; no ADR-080 E2E or real Computer Use operation is authorized by this status clarification.

---

## 2026-11-30 — CU-A workspace identity validation hardening (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

`create_session_snapshot` now rejects control characters in a non-null `workspace_id`, in addition to enforcing its existing type, non-empty and length constraints. This keeps the durable Workspace identity field aligned with the control-character rejection already applied to Request, Conversation, Provider and Model identifiers. Added a focused regression test. Source commit: `e3178abe0cda7f2942084e9f1b02dcad6effe720`; test commit: `9d34aeb00f11b42bbb4ab2966d6bd520ba70ac5f (corrected regression input)`. No tests, formatter, analyzer, macOS/TCC checks or Computer Use runtime operations were executed for this batch; developer-local validation remains pending. CU-A remains PARTIAL and CU-B remains BLOCKED; this is a narrow identity-validation improvement, not full CU-A acceptance.

---

## 2026-11-30 — Tokenizers license metadata follow-up

PyPI's tokenizers 0.23.3 release metadata declares Apache Software License and full provenance for all 24 release files; the upstream repository identifies Apache-2.0. The generated wheel inventory still contains zero license files, and the developer's printed SPDX summary omitted the license_classifiers field that the audit records. Treat this as a wheel-local license-text / SBOM reconciliation item, not an unlicensed-package finding. Verify the classifier and retain the exact v0.23.3 LICENSE text in the release notice inventory.

---

## 2026-11-30 — Correct Mach-O dependency resolution in Diffusers wheelhouse audit (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Fixed native audit classification of dylib self install IDs: query otool -D and omit only the leading otool -L entry matching the file's own LC_ID_DYLIB.
- Parse LC_RPATH and resolve @loader_path / @rpath dependencies against the extracted wheel tree. Preserve unresolved absolute external dependencies as blockers.
- Add per-dependency resolution details and regression coverage for Delocate-style install IDs, rpath parsing, wheel-bundled libraries and unresolved absolute paths.
- Developer-reported pre-fix audit generated SPDX/native output for 49 packages and 66 Mach-O binaries; its native unresolved list is superseded by this parser correction and must be regenerated.
- License review remains open: Torch has 61 license/notice files; tokenizers has no license files or License / License-Expression value in the generated SPDX metadata record.
- Source commits: afc8ba22, ce0b81b0; test commits: 99485adb, 61cdc49a, a7df5dbc. Local tests/Ruff/compileall/diff-check and fresh audit are pending.

---

---

## 2026-11-30 — Apply saved Local AI Setup tuning to GGUF Computer Use (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

- Desktop Local Chat and Computer Use now load the existing Local AI Setup tuning for the selected local GGUF route and forward effective max tokens, threads, GPU layers and context size.
- Applied the same settings to the separate Computer Use operation target-resolution inference call. Ollama remains isolated from GGUF tuning; service callers that omit explicit tuning preserve existing defaults.
- Added service regression assertions for exact GGUF option forwarding and absence of GGUF tuning fields on the Ollama route.
- Commits: service `ac23a0a54a15c9b65925f267f972dcd2f105de52`; Desktop integration `e9e6940da66c7667be394377afc697069552519e`; tests `817b848778afbf2428b1df7e06dbbaa959e73529`. Documentation sync follows. Developer-local Flutter validation remains pending; no `EMPTY_MODEL_RESPONSE` root cause or real-model success is claimed.

## 2026-11-30 — Diffusers audit PyTorch license inventory bound

- Developer-run audit identified `torch-2.15.0.dist-info` with 61 license/notice files; the previous per-wheel count cap of 32 rejected it.
- Raised the finite per-wheel file-count cap to 128; retained the 2 MiB per-file/aggregate license-byte bound and all wheelhouse/archive/member limits.
- Added regression coverage accepting 61 files and rejecting 129. Combined the new test's context managers to address the reported Ruff `SIM117` diagnostic.
- Source commit: `c211efc24a795f00612d318da7d1dc6c6d8097f7`; test commit: `930be3769f3b8e1f2d28cb462ef7ec0c5976787a`. Developer-local revalidation pending; license contents still require human review.

---

## 2026-11-30 — Diffusers audit license-file limit diagnostics

- Kept the per-wheel license/notice file bound at 32; did not relax the security limit.
- Improved the rejection message to include the bounded wheel dist-info label and observed/allowed file counts.
- Added regression coverage for a wheel with 33 license/notice files.
- Source commit: `b80d612b7c9b26143c5eed5ccc31dff171ace19a`; test commit: `b0e81b2d67318adcdf186deae834c7013bbf4096`. Developer-local revalidation is pending.

---

## 2026-11-30 — FLUX Chat loader alignment, motion and progress correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Loader now aligns with the conversation direction (RTL right / LTR left), with no independent centering or translation offset.
- Increased the travelling wave/ripple movement to make dot-matrix animation visibly dynamic.
- Added FLUX-shaped MLX-Gen event handling: use runtime progress, or step / total_steps if progress is omitted. Desktop performs an immediate progress read before bounded 350 ms polling.
- Added Backend regression coverage for step-only runtime events and monotonic progress, plus Desktop RTL/LTR and animation assertions.
- Developer-local validation remains pending; no PASS is claimed.

---

## 2026-11-30 — Diffusers audit test lint correction

- Reordered standard-library imports in `backend/tests/test_audit_diffusers_macos_wheelhouse.py`.
- Combined the aggregate-entry-limit patch and expected exception assertion into one multi-context `with` statement, resolving the reported Ruff `I001` and `SIM117` findings.
- Test-only commit: `9920de5be990af0b6d49da04b8d3601f42146110`. Developer-local revalidation remains pending; no lint PASS is claimed.

## 2026-11-30 — Diffusers macOS arm64 wheelhouse supply-chain audit tooling

- Added an independent, non-installing target-host audit tool for the generated Diffusers CPython 3.14 wheelhouse.
- Cross-checks the archive fingerprint and wheel inventory against both the builder audit and pip resolver report; revalidates wheel size, SHA-256, target tags and distribution metadata.
- Emits a package-level SPDX 2.3 SBOM, PyPI PURLs, package hashes, raw license metadata and bounded hashes of bundled license/notice files. License conclusions remain `NOASSERTION` pending human review.
- Scans Mach-O payloads and records `otool -L` dependencies and `lipo -archs` output when macOS tooling is available; unresolved dependencies/tooling gaps remain manual-review conditions.
- The tool does not execute package code and cannot mark a candidate signed, trusted or installable. Offline install smoke remains gated on supply-chain/provenance review.
- Added focused tests for SBOM/license inventory generation, archive digest rejection, traversal rejection and aggregate archive-entry limits. A developer-local run exposed uninitialized aggregate counters plus Ruff findings; source commit `ac4a20acdd27194ab7844f373cc6c8804aeca57f` fixes the counters/import/style issues and test commit `ce5bf7d5826691775fad32047b95e640794efaaa` adds the aggregate-bound regression. Corrective local revalidation remains pending.
- Source commits: `7841f9acccc581222486a7d435be665bd5afd849`, `3825b13213118ac568315f2d98125be5c9d4bfbf`, `e511c4a950740ee0775874e65e94fab14cb87d94`, `7758643abe2ab12a3e7b417334229cb80e9066c4`, `b675119a069a13bafbc86d23488278560f20f786`, `5437945de72ba1d93c8ee0f59738ae79b17ba266`, `235246335c1e5dfa334e03f8ce7fe1405af36fea`; test commits: `eb361ba555f5d576f47dcfad27acdc62ed083e53`, `823a1c55d8ec8db2c1aadc4a87e13a3c2c495665`.

---

## 2026-11-30 — Computer Use Local GGUF model eligibility

- Fixed Desktop Computer Use model selection to admit explicitly selected Local GGUF Providers alongside Local Ollama. Both already have implemented text-only proposal-generation paths with exact Provider/model/request correlation; GGUF visual inference remains unsupported.
- Extracted the selection rule into `ComputerUseModelSelectionPolicy`. API eligibility remains restricted to exact model/protocol pairs accepted by the typed API inference adapter. Unknown Local adapter kinds and unselected Providers remain ineligible; no fallback or substitution is introduced.
- Added focused regression tests for GGUF/Ollama eligibility, API allowlist enforcement, unsupported adapter rejection and no-fallback selection.
- Improved the empty-selection guidance to identify supported Computer Use model families.
- Source/policy commit: `87bbdcd787d0cb1a30970c0a532c0a8d66897d6d`; test commit: `f3e3a1a9bf7c663ec4955ceb979d009ca6cf80b8`; Desktop integration commit: `07f78d2cbd5411ed185f9ee0524feb074ad3a3f8`; contract/docs commits: `b0a2c3e69b1889eb0ed5bd2ff8e9877d2af12cf5`, `0584e9dedc26d155779753554a20aeb11bd94d5d`; guidance commit: `672b2d3e82a07261d6c48b48e75ed40475508bd4`.
- Developer-local Flutter test, Dart formatting and scoped analyzer validation are pending. No test PASS or end-to-end Computer Use/TCC acceptance is claimed.

---

## 2026-11-30 — Diffusers macOS arm64 wheelhouse builder lint remediation

- Corrected the builder's standard-library import ordering and made the optional CogVideoX/MPS smoke command string explicitly parenthesized to satisfy Ruff.
- Developer-reported initial local validation: 6 focused unit tests passed; compileall and `git diff --check` completed without diagnostics. Targeted Ruff found two style diagnostics, now corrected in source commit `d0efd9a2f5c92ab2f712a0940911f46348797292`; post-fix Ruff/test rerun is pending.
- The target-host wheelhouse build was interrupted during `pip download`; no wheelhouse artifact, offline smoke, signed release or application installation is claimed.

---

## 2026-11-30 — Chat image-generation dot-matrix loader and live progress (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced the old 3D particle morph with the supplied black-screen dot-matrix design: **Sketching it out**, 28 × 26 animated blue dots and a lower-right dark percentage pill.
- Added real MLX-Gen JSON-event progress streaming, a bounded authenticated Backend progress endpoint scoped to request and conversation, and Desktop polling with cancellation/disposal cleanup. Progress is monotonic, capped at 99 until transient asset registration succeeds, and becomes 100 only after success.
- Added Backend regressions for streamed event parsing and request/conversation isolation, plus Desktop service and Widget coverage for progress decoding and the new visual. Architecture decision: [ADR-125](../architecture/ADR-125-mlxgen-image-generation-progress.md).
- Source commits: `fc46729d3772c6df5222f38591a02f53c08c6d64`, `0a7e551e403b74db8e7cb6ba44aac92b4ebfda02`, `0172034d1f9927081f32d7fe38bcf183ec12962e`, `c10a64f5dd8b12642fb6113964bd37c8cd714761`, `960d0953595e027b6d033465ccab28e94f7f596f`, `4ca48c519955d4c1cae70f055dbc94ee711ed925`, `e3b50a10f37cd94ce5504d814c3fec0359fe48b2`, `1d39915130761ab54c412a193eb281566f5ed174`, `4de71f97956422483786629f054f1566ef42248d`, `f28df21ba84d1805f06c5ea4e053c11104bff7e9`, `fbaa94217863a9508aab4aaef79b660afa2e4d0c`, `ca9d1cd0fa3543093e2262ad05cafcc9de02b157`, `ed769ad54dc8cf847dbf754ea6b17a730e64c562`, `b929477bae3681194c6e95e11ae5ce2f50813ac7`, `6c97bed61124074e7a5df31ad18e0d8fefe293fb`, `2e7512a0edee2cb5054cc9ee20a5bcb4442c24cd`.
- Developer-local validation and manual macOS visual acceptance remain pending; no PASS is claimed.

---

## 2026-11-30 — ADR-080 CU-A descriptor-anchored Session enumeration validated

- Removed remaining path-based Session enumeration/existence checks from `backend/agent/computer_use/session_store.py`; capacity checks, request lookup, generated-ID collision checks, expiry and recovery now use verified directory descriptors and no-follow regular-file metadata checks.
- Added regressions for snapshot/event directory symlink replacement during lookup/create/expiry/recovery and for symlinked Session-file entries.
- Commits: implementation `c56d91c5d829a9ffc5af334e79b460699a3da959`, recovery follow-up `a6e80c1ccdaf79a76a9fc5a1e379d654558d5d48`, tests `35e830b75af8715e0d4a14fa3df9d0c4cb1cf619`.
- Developer-reported local validation: **56 passed**, targeted Ruff passed, compileall and diff-check clean; one non-blocking AnyIO `CallSpec2` deprecation warning. Full commands and evidence boundaries are recorded in `docs/history/VALIDATION_LOG.md`.
- Focused validation only: live TCC responsible-process attribution and full ADR-080 acceptance are not established. CU-A remains PARTIAL; CU-B remains BLOCKED; E2E remains deferred.

---

## 2026-11-30 — Diffusers macOS arm64 CPython 3.14 dependency root audit

- Added `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md` with official upstream candidate roots: torch 2.15.0, diffusers 0.43.0, transformers 5.24.1, accelerate 1.16.0 and conditional torchvision 0.29.2.
- Recorded PyPI provenance gaps for torch, torchvision and accelerate, PyTorch 2.15 macOS 15+ MPS requirement, torchvision's Python 3.14.1 exclusion and 2.15 ABI compatibility.
- Updated ADR-124, the Video Generation contract, Runtime Package Installation contract and VG-01 roadmap.
- This is a source-backed release-audit checkpoint only. The transitive dependency lock, target-host wheelhouse, native-library audit, SBOM, offline installation, signed manifest, production trust/replay configuration and MPS pipeline smoke remain OPEN. No runtime execution capability was enabled.

## 2026-11-30 — Diffusers macOS Desktop target review gate validation PASS

- Developer-reported Desktop validation passed after fast-forward pull: target-policy Flutter tests **4/4 PASS**, targeted Flutter analyze **No issues found**, and `git diff --check` clean.
- Dart format was not run and was not required for this validation checkpoint.
- Together with the previously recorded Backend 70/70 tests, Ruff and compileall, the Backend + Desktop source-validation slice is PASS.
- Signed wheelhouse admission, offline installation, activation/readiness, MPS inference, CogVideoX execution and Chat delivery remain unvalidated.

- Fixed both Desktop host-target gates: the standalone Diffusers review affordance and the post-review signed-candidate filter, which previously admitted only Linux x86_64 CUDA despite Backend support for Apple Silicon Metal.
- Centralized exact target eligibility and now admit Linux x86_64 CUDA plus macOS arm64 Metal; Intel macOS, CPU fallback, Linux CPU, Windows and malformed targets remain rejected.
- Added policy regression tests for positive and negative host tuples.
- Commits: `dc75f64d145f55443f806621885af6d2e456b0a7`, `08f87fd0451735c1a21d710e42ded1df7c50fec3`, `e8a848b4f402e9240e12afd843affcb0355cb29e`.
- Flutter tests, formatter, analyzer and root diff-check are pending developer-local validation.

## 2026-11-30 — Diffusers macOS arm64 package-target local validation

- Developer-reported macOS 27.2.1 / arm64 / CPython 3.14.6 validation passed: 70 focused Backend unittests, targeted Ruff, targeted compileall and repository-root `git diff --check`.
- Corrected the validation command to target the actual installer implementation, `runtime_manifest_v2_installer.py`; the earlier `runtime_python_wheelhouse_installer.py` implementation path does not exist.
- This closes focused local source validation for VG-01.2 only. No real signed wheelhouse, offline installation, activation/readiness, MPS inference, CogVideoX generation or Chat delivery is claimed.
- The exact tested Git SHA was not supplied, so no tested-checkout SHA is recorded.

## 2026-11-30 — Diffusers Apple Silicon offline package target (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Extended Diffusers signed CPython wheelhouse candidate eligibility to retain Linux x86_64 CUDA and admit Apple Silicon `darwin/arm64/metal/macos-arm64`.
- Added regression coverage for both admitted targets and explicit rejection of macOS CPU/generic, Intel macOS, Linux CPU and Windows targets; managed Python environment remains required.
- Reuses the existing signed Manifest v2, consent, offline installer and inactive Registry lifecycle. No parallel installer or online pip resolver was added.
- This is package review/install eligibility only. CogVideoX video execution remains Linux/CUDA-only; no MPS inference, release artifact admission or real installation is claimed.
- Developer-local macOS unittest, Ruff, compileall and diff-check are pending.

## 2026-11-29 — Diffusers managed package path (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Diffusers engine card now exposes a standalone signed-package review without requiring a selected model. Backend admits only a signed CPython wheelhouse candidate for `linux/x86_64/cuda/generic`, with exact host Python minor, complete provenance and signed probes. Approval reuses the existing consent/install-operation/managed-installer/Registry lifecycle; the Runtime remains inactive after installation.

The Runtime Manifest draft builder now derives wheel project/version/filename, target tags, sizes and SHA-256 from an actual wheelhouse archive and declares the venv executable as a generated platform launcher. The installer rechecks wheel tags on the host and remains offline-only. The manifest contract also binds aggregate wheel bytes to the archive and archive-plus-venv size to the 16 GiB total limit. Signed Python environment ceilings are 2 GiB per wheel, 6 GiB aggregate and 8 GiB installed size; Direct Upstream OpenVINO/MLX-LM bounds are unchanged.

No exact Diffusers/PyTorch CUDA dependency lock, complete wheelhouse, license/SBOM, signed release artifact, trust/replay configuration or release-owned probes are admitted yet. The packaged runtime acquisition configuration is still empty, so no production installable Diffusers candidate or live installation is claimed. CogVideoX execution remains Linux x86_64 CUDA only; macOS/MPS/CPU and video Chat delivery are not enabled.

Source commits: `aefe01e3`, `71492b74`, `eb43ce8c`, `346f4079`, `9d90d12b`, `fc504929`, `c5ae2445`, `6a035e6a`, `8350df98`, `382f855d`, `e4be7348`, `febe7f80`, `841b0041`, `9a3c3651`, `55e112a2`, `11d5b791`, `dde05634`, `795f5282`; subsequent Linux NVIDIA probe, CUDA-target, API/UI gating, regression and documentation commits are recorded in Git history.

Normative details: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`, `docs/architecture/ADR-124-video-generation-runtime-chat.md` and `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---

## 2026-11-29 — VG-01.1 ComfyUI immutable source audit (PARTIAL; NO RUNTIME ADMISSION)

Pinned the first ComfyUI source candidate to official release `v0.46.4`, immutable upstream commit `4fcb66254e833ef1f22a81f8bcdd033b57579618`. Reviewed its release requirements, Python metadata, Apple Silicon install guidance, GPL-3.0 license and the published `comfy-aimdo==0.6.0` / `comfy-kitchen==0.2.41` wheel inventories. The current MYAGENT ComfyUI adapter remains Linux x86_64 CUDA + safetensors + T2I only.

The source audit found that the ComfyUI release leaves torch/torchvision and multiple dependencies unpinned, directs Apple Silicon users to a recent PyTorch nightly, and that the two ComfyUI native-acceleration packages publish no macOS arm64 native wheels for the selected versions. A pure-Python wheel exists for each, but fallback execution has not been proven. Exact CPython 3.14 macOS arm64 dependency closure, PyTorch artifact identity/digests, total wheelhouse/installed size, native dylib closure, complete dependency licenses/SBOM and MPS/core-node smoke remain open. Therefore this is source selection only, not Runtime installability or video support.

Next: freeze and verify the complete immutable wheelhouse under the existing signed Manifest v2 lifecycle, then run an isolated CPython/MPS/core-node feasibility smoke without modifying the active project `.venv`. Diffusers and stable-diffusion.cpp audits also remain open. No validation-log PASS, Runtime installation, activation, readiness, video generation or Chat delivery is claimed.

Details: `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md` and `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`.

---

## 2026-11-29 — VG-01 signed Python wheelhouse provisioning locally validated

- Developer-reported local Backend validation passed: **108 unittest cases**, targeted Ruff (`All checks passed!`), targeted compileall and repository-root `git diff --check`.
- This closes local source-validation for the generic signed CPython wheelhouse provisioning slice only. Installer subprocess behavior is mocked in the focused wheelhouse tests; no actual engine wheelhouse installation, activation, video inference or Chat delivery is established.
- Detailed commands, output scope and the missing tested-HEAD SHA limitation are recorded in `docs/history/VALIDATION_LOG.md`.
- Validation-log commit: `b80a1748842154a8d7571e0bc842e73569ae99c7`.

## 2026-11-29 — VG-01 hardware-family-neutral host target foundation (LOCAL VALIDATION PENDING)

- Made the platform target contract explicit: OS, CPU architecture, backend and ABI define the reusable host family; Apple Silicon device-generation names are not installer selectors.
- Added regression coverage for M1/M2/M3/M4 resolving to the same `darwin/arm64/metal/macos-arm64` target when Metal is positively detected, with Intel macOS remaining a separate CPU/x86_64 target.
- Source commit: `b8a67167`; test commits: `e923d9f8`, `6fda1ad0`, `30c22246`.
- No local tests were run by the maintainer. No Diffusers/PyTorch installation, macOS video execution or broader engine support is claimed.

## 2026-11-29 — VG-01 hardware-family-agnostic Runtime installation principle

- Clarified ADR-124 and the normative VG-01 contract: Runtime installers must not be hard-coded to the developer's current device model/generation (for example M4-only).
- Each engine must publish a versioned, evidence-based compatibility matrix for its exact upstream release and pinned dependency closure. A generic resolver selects compatible builds using OS/version, CPU architecture, ABI and accelerator/backend.
- For macOS, the same generic path must cover every Mac generation/architecture actually supported by the exact upstream stack (including supported Apple Silicon generations such as M1/M2/M3/M4; Intel only where upstream still supports it). This is not a blanket compatibility promise; unsupported tuples fail closed.
- Hardware discovery is not a trust signal and does not bypass candidate provenance, review, explicit consent, artifact verification or managed Runtime activation.
- Documentation-only decision/contract clarification. No implementation or local validation is claimed.

## 2026-11-29 — Inspect architecture for root-level managed GGUF files

Fixed the missing metadata path that caused root-level Wan GGUF artifacts to fall back to the legacy llama.cpp mapping. The managed-model inventory now runs the bounded GGUF parser for root-level files, exposes the parsed `general.architecture`, and retains uninspectable files without inventing metadata. Added an API regression fixture for `WanTransformer3DModel`. This is inspection/routing metadata only; it does not establish stable-diffusion.cpp installation or Wan inference support.

Commits: `97e9dc49` (Backend source), `6bee5133` (Backend regression test).

## 2026-11-29 — Prevent Wan GGUF routing to llama.cpp when task metadata conflicts

- Traced a reported Wan 2.2 misclassification to the resolver returning on generic `text_generation` metadata before checking the GGUF architecture.
- Recognized GGUF video architectures are now evaluated before task metadata. Wan-family architecture resolves only against the catalogued video-generation mapping; other recognized video families remain unresolved rather than falling back to llama.cpp.
- Added regression cases for Wan + conflicting `text_generation` task metadata and an unadmitted CogVideoX + `text_generation` combination.
- Ordinary GGUF models without video architecture retain the legacy llama.cpp route; generic format-only GGUF remains ambiguous.
- Source commit: `377d9661`; tests: `7e03dc9e`; context update: `43cc49e6`.
- Local focused Flutter tests, formatter, analyzer and root diff-check are pending. The catalog mapping is not proof of a working/installable Wan Runtime.

---

## 2026-11-29 — Restore Downloaded Models GGUF engine recognition and focused install handoff

- Kept the generic format-only GGUF resolver ambiguous, but restored the legacy llama.cpp route for GGUF inventory records with no task metadata.
- Explicit model task metadata takes precedence; Wan-family architecture metadata routes to the currently catalogued stable-diffusion.cpp video engine, while other recognized video architecture families remain unresolved until an exact engine mapping exists.
- Desktop now reads architecture from both GGUF parser metadata and Hugging Face model metadata.
- Restored the exact engine-card focus path for resolved Runtime IDs, including targeted scroll and orange border/shadow highlighting.
- Added resolver and widget regression tests; corrected the bundled engine widget test's expected catalog size from 30 to 31.
- Source commits: `d4a681d4`, `57c7dd4c`; tests: `c89bf652`, `1ac05eb0`.
- Local Flutter tests, formatter, analyzer and root diff-check are pending. No local validation PASS is claimed.

---

## 2026-11-29 — Register VG-01 model-agnostic Video Generation Runtime and Chat contract

- Added ADR-124, the normative video Runtime/Chat contract and the bounded VG-01 task register.
- Scope includes official-source/host installability audit for Diffusers, ComfyUI and stable-diffusion.cpp; source-specific typed adapters; managed Runtime acquisition boundaries; exact multi-component model packages; model-to-Runtime resolution; typed Backend dispatch; video-specific Chat assets; and Desktop Chat integration.
- Explicitly preserves ADR-123's adapter/provisioning phase boundary and existing Runtime consent, trust, Registry, activation and rollback contracts. No parallel installer or Runtime registry is permitted.
- The batch is model-agnostic; Wan 2.2 is not a special-case architecture. Unsupported host/model/mode combinations remain fail-closed.
- Status: documentation/contract registration only. Implementation and local validation have not started; no test PASS or runtime support is claimed.
- References: `docs/architecture/ADR-124-video-generation-runtime-chat.md`, `docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md`, `docs/roadmap/VIDEO_GENERATION_RUNTIME_CHAT_BATCH.md`.

---
## 2026-11-29 — Preserve installed Runtime cards across application restarts
- Follow-up: developer-reported Backend regression suite passed (42 tests, 15 subtests) and compileall completed; Ruff exposed two import-order findings, now corrected in commits `3d86f0d0` and `349df369`. Post-fix Ruff rerun remains pending.

- Root cause: Desktop sourced the Installed label from the activation status endpoint, which is deliberately unavailable unless release-owned activation composition and startup recovery succeed. The install response temporarily populated in-memory UI state, masking the missing independent inventory read until the app restarted.
- Added an authenticated read-only inventory endpoint backed directly by the durable ManagedRuntimeRegistry. It exposes only runtime IDs and versions and does not require activation trust/probes.
- Desktop now reloads installed identities from that endpoint at screen initialization. If inventory retrieval fails, cards show **Inventory unavailable** and installation is disabled rather than incorrectly showing **Not installed**. Activation status remains a separate fail-closed lifecycle gate; no runtime is implicitly activated.
- Backend API and Desktop service regression tests were added. Local pytest, Flutter tests, formatter, analyzer and diff-check are pending.

---

## 2026-11-29 — Safely materialize official llama.cpp dylib symlink aliases

- The verified `b12846` macOS arm64 release contains 18 relative symlinks used as versioned/unversioned `.dylib` aliases. The previous extractor rejected all of them, which made an authentic publisher-digested archive un-installable.
- TAR symlink targets are now lexically constrained to the archive root, checked for existence and regular-file resolution, and checked for cycles and symlink-parent traversal. Accepted aliases are copied into staging as independent regular files; hard links, special files, escaping links and ZIP symlinks remain rejected.
- Expanded-size accounting includes materialized copies. The existing post-extraction single-link regular-file and package-tree durability checks therefore remain enforced.
- Added regressions for valid chained aliases, escape/missing/cyclic targets, symlink-parent traversal and hard-link rejection. Source: `a048dae5`; tests: `f13fe2d2`, `8f24ff84`, `0ce7db4a`; contract: `57ee1c91`. Local focused tests/Ruff/compileall/diff-check are pending; no live install success is claimed.

## 2026-11-29 — Preserve precise llama.cpp archive rejection diagnostics

- Fixed the installer boundary that collapsed every `LlamaCppArchiveError` into `LLAMA_CPP_ARCHIVE_VALIDATION_FAILED`. Only safe `llama_cpp_archive_*` reason codes are propagated; arbitrary exception text remains suppressed.
- Added installer regression coverage for precise rejection propagation and fail-closed publication behavior.
- Local focused pytest/Ruff validation and a fresh live install are pending. No archive rule has been weakened.

## 2026-11-29 — Correct llama.cpp failure-propagation regression test (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Developer validation of the diagnostic-propagation patch reported 37 passing tests and one failure. The failing test reused the same approval fixture after a successful install invocation; the second invocation correctly failed candidate revalidation with `RUNTIME_CANDIDATE_CHANGED_AFTER_APPROVAL` before reaching the simulated installer exception. This was a test-isolation defect, not evidence of a production install regression.
- Split safe installer-error propagation into its own test with an independent candidate/approval fixture. The success-path test now exercises one approval once. Also addressed Ruff's `I001` import ordering and `SIM117` nested context-manager findings.
- Test source commits: `747fea93`, `1e6b1a8a`. Developer must rerun the focused pytest and Ruff commands; no validation PASS is claimed yet.

## 2026-11-29 — Preserve safe llama.cpp installation failure diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- A new live operation returned `completed=0`, `total=1`, and generic `RUNTIME_INSTALL_FAILED`. In the native installer, one-unit progress checkpoints are emitted at the start of archive extraction and at the start of publication; the operation manager then overwrote the current stage with `failed`. This response therefore confirms the install reached the extraction/publication portion, but the persisted record cannot distinguish which checkpoint failed.
- The llama.cpp provider previously replaced every post-consent acquisition/installer exception with `runtime_install_failed_after_approval_consumed`, hiding safe reason codes such as archive validation or publication failures. It now walks a bounded exception-cause chain and preserves only allowlisted, code-shaped reason namespaces. The provider attaches the normalized code as `operation_error_code`; the operation manager validates and persists it while continuing to suppress exception text and local paths.
- Regression tests cover provider propagation of `LLAMA_CPP_ARCHIVE_VALIDATION_FAILED`, operation-manager persistence of a validated code, and suppression of private exception details.
- Source commits: `e09949d6`, `f7065e01`; test commits: `311bcd81`, `f37e4a4c`. Local pytest/Ruff validation and a fresh live install are pending. The failed operation cannot be retroactively diagnosed from its persisted record; retry only after pulling these commits and obtaining a fresh review/approval.

## 2026-11-29 — Do not display stale failed llama.cpp install on startup

- Desktop startup recovery now restores only non-terminal runtime install operations. A failed/cancelled result from an earlier session no longer appears as an active/current install on the engine card before a new Install click.
- Current-session failures remain visible; completed operations refresh installed-runtime status without retaining stale progress UI. Backend operation history is not deleted.
- Source commit: `b7896055`. Focused Flutter tests, formatting and analyzer validation are pending.

## 2026-11-29 — Fix llama.cpp install failure after completed download

- Accepted the native installer progress stages `extracting` and `publishing` in the durable runtime-operation manager. Previously, these stages were rejected as invalid progress events, causing llama.cpp installation to fail immediately after download completion.
- Added a regression test for extraction/publication progress and successful terminal operation state.
- Commits: `a772ba26`, `54ba7874`. Local validation and a fresh live install are pending.

## 2026-11-29 — llama.cpp release metadata size limit

- Increased the bounded GitHub release-list JSON ceiling to 16 MiB so the 30-release llama.cpp lookup can process releases with larger asset metadata. Streaming and a strict upper bound remain; archive download and extraction protections are unchanged.
- Added tests for a 3 MiB valid metadata response and rejection above 16 MiB. Local validation is pending.
- Commits: `fc504408`, `a9b07c48`.

## 2026-11-29 — llama.cpp upstream review diagnostics

- Removed the second generic error wrapper that hid the actual upstream release-review failure code.
- GitHub release lookup now reports safe categories for API rate limits, access denial, missing release endpoint, other HTTP responses, timeouts, network errors and invalid release payloads.
- Added provider and acquisition regression tests. Local validation is pending; no live review or installation success is claimed.
- Commits: `8a5e3de1`, `c82250f5`, `22c52a40`, `edfca7e5`, `e43c22b5`.

## 2026-11-29 — llama.cpp card review diagnostics

- The Runtime-scoped llama.cpp review now reports sanitized storage/host-target prerequisite codes instead of silently omitting the direct release candidate.
- The consent review API preserves those safe reason codes, and the standalone engine card no longer discards review errors when model focus is unset.
- Validation: the developer reported 57 focused backend tests passing before these diagnostic changes; post-fix local validation is pending. No live review/download/install success is claimed.

## 2026-11-29 — Fix standalone llama.cpp review result handling

- Removed the inappropriate model-handoff focus requirement from the standalone llama.cpp release-review callback. Direct card clicks now retain the candidate response or display the review error even when no model is focused.
- Source commit: `d3560e300f31caa486484ae03f129718c74a71a6`.
- Focused Flutter retest after this fix is pending.

## 2026-11-29 — Record focused llama.cpp install-flow validation

- Developer-reported backend consent/upstream suite: **90 passed, 5 subtests passed**, with one non-blocking AnyIO pytest deprecation warning.
- Developer-reported llama.cpp engine-card Flutter tests passed and targeted Flutter analysis reported **No issues found**.
- This validates the focused test suite and widget/analyzer checks only; it does not claim that live GitHub release review or actual installation has succeeded.

## 2026-11-29 — Isolate direct-upstream consent provider tests

- Updated provider tests to stub unrelated OpenVINO/MLX/llama.cpp direct-review resolvers where the test is asserting one specific source or fail-closed configuration behavior.
- Prevents developer-machine wheelhouses from changing test outcomes; no production resolver behavior or consent policy was relaxed.
- Local pytest rerun pending.

## 2026-11-29 — llama.cpp rolling release asset resolution

- Corrected direct-upstream discovery for the upstream release layout: the stable `/releases/latest` endpoint currently points to `v0.8.0`, which has no native macOS archive; macOS arm64 binaries are published in rolling `b*` prereleases.
- The acquirer now examines the newest 30 official releases and selects the newest non-draft release with exactly one matching macOS arm64 archive. It still rejects ambiguous assets and validates exact GitHub release URLs, asset size and publisher digest when supplied.
- Carries the prerelease bit into the review fingerprint and consent API; the llama.cpp engine card displays a **PRE-RELEASE** label before the user approves download.
- Added acquisition and card-widget regression coverage. Local pytest/Flutter/analyzer validation is pending; no installation smoke is claimed.

## 2026-11-29 — llama.cpp card direct-upstream install UX alignment

- Clarified that the engine card reviews the official `ggml-org/llama.cpp` GitHub Release rather than describing the direct-upstream candidate as a signed Manifest candidate.
- Documented the two-step safety flow: card Install discovers and displays the exact release candidate; **Install verified candidate** is the explicit one-time consent that starts the managed download and installation operation.
- The Backend re-resolves the release and installed baseline, verifies the downloaded archive, securely extracts it and publishes an inactive Runtime record. Activation/readiness/inference remain separate.
- Source commits: `a99c8842`, `aa2454ef`. Local Flutter test/analyzer validation for this wording/documentation batch is pending.

## 2026-11-29 — Focused Runtime Ruff cleanup

- Cleaned up reported Runtime import-order and formatting diagnostics, removed an unused test import, standardized UTC test fixtures, and simplified the manifest replay sequence condition.
- Preserved explicit UTC timestamp normalization pending semantic review because Ruff classifies its suggested replacement as unsafe. Local Ruff and regression retests are pending.
- Details: docs/history/VALIDATION_LOG.md.

## 2026-11-29 — llama.cpp Runtime regression suite validated

- Recorded developer-local validation of the focused Runtime regression suite: **192 passed, 25 subtests passed, 1 non-blocking AnyIO pytest deprecation warning**.
- Coverage includes archive extraction, upstream acquisition/candidate handling, Runtime Registry, consent workflow/provider/API and Manifest v2 installer/signature/trust/loaders. No test failures were reported.
- Evidence and validation scope: docs/history/VALIDATION_LOG.md. Ruff cleanup and operational install/activation/inference gates remain separate.

## Fixed
- Recorded the developer's passing local retest for llama.cpp archive extraction and the Manifest v2 installer: 34 passed, with one non-blocking AnyIO deprecation warning. See `docs/history/VALIDATION_LOG.md`.

## Fixed
- Aligned llama.cpp archive extraction tests with strict arm64 Mach-O validation, including the successful tar fixture and x86_64 rejection expectation. Retest pending.

## Fixed
- Corrected double-escaped Mach-O magic and arm64 fixture bytes used by llama.cpp archive validation and installer tests. Local retest is pending; see the validation log.

## 2026-11-29 — llama.cpp Direct Upstream native installation implementation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Focused post-fix verification: developer-reported run of the runtime manifest signature, trust, loader, and v2 loader tests completed with 40 passed, 9 subtests passed, and one non-failing AnyIO `CallSpec2` deprecation warning. Broader validation remains pending; see `docs/history/VALIDATION_LOG.md`.

- Fixed a UTC clock reference regression in `runtime_manifest_signatures.py`: use the already imported `datetime.UTC` for both the default verification clock and normalization of caller-supplied aware datetimes. Commit: `25f11657`.

- Added a dedicated `direct_upstream_release` consent identity for `llama.cpp-cli`, bound to the official `ggml-org/llama.cpp` repository, release tag, exact macOS arm64 asset URL/name/size and publisher digest when supplied.
- Added runtime-scoped review discovery, one-time approval, exact release/installed-baseline revalidation, bounded official GitHub download and dispatch to a native archive installer.
- Added TAR.GZ/ZIP extraction with traversal, duplicate path, link/special-file and resource-limit rejection; exactly one executable `llama-cli` is required.
- Added inactive Runtime Registry provenance for release/asset/local digest/publisher digest. No synthetic Manifest v2 identity is created. Desktop review copy now describes the upstream-release trust boundary.
- Core commits: `df0d8550`, `27b1602d`, `f3deb3a1`, `ab0d14f2`, `824fe5d2`. Follow-up API/UI/tests and strictness commits: `0f5dfd3c`, `1f42067a`, `3a3795c7`, `df979862`, `59d40564`, `3cb53afa`, `b0dc049a`, `291c3848`, `1aec15fe`, `03a8b9f9`, `c64c4a37`.
- Added archive, Registry, consent, provider and installer regression tests. Local pytest, Ruff, compileall and root diff-check have not yet been run; this entry does not claim validation PASS. Activation, readiness and inference remain out of scope.
- The standalone Desktop llama.cpp review now prefers the direct official GitHub Release candidate (falling back to the existing signed candidate), applies the one-time direct-release consent path, and shows the release trust boundary. Added a Runtime-card widget test for the direct-release Install action. Desktop commits: `892e935f20aa2249b4f7997180bb91acb5fa9013`, `c7550b0cca957f45d8cc2b322afeb1585d109553`.
- Hardened native archive validation to require an arm64 Mach-O `llama-cli` and reject any non-arm64 Mach-O payload. The Registry now persists the exact upstream asset URL and byte size in addition to release tag and digest provenance; the API verifies those fields after publication. Added wrong-architecture and exact-provenance regression cases. Refinement commits include `41ae4ce3ce6b44b3f95afee99bde40e802db90c0`, `5b832619255c24f11d5552d34aae9f7ecbc8b6c4`, `5b8eba97d40bc548f822e14229f510d4d3358cb7`, `a35870d5297f9163dd6c9c41bebe453c682c21b8`, `b0c24ae1ce3307278fdb3b7c9825039fa165dd6d`, `ef5f51f980497858203643662e65e5992a6de1d4`, `782fd7d58240553b4355450f861d26661c644f73`, `b93207177315a960fc17024ddff912401a19789e`, `f6d0a03e23eea1ed7c5980c7ab99959a1e764566`, `57e40798d4db799e85594a99db1b0a7baf0bccf7`.

---

## 2026-11-29 — Validation: compileall and diff-check passed

- Confirmed `backend/scripts` and `backend/tests` exist from repository root.
- `python -m compileall -q backend/scripts backend/tests` completed without errors.
- `git diff --check` completed without diagnostics.
- The chained command reached `VALIDATION_OK`; both checks are PASS.

---

## 2026-11-29 — compileall/diff-check working-directory correction

- Latest attempt ran from repository root with backend-relative paths omitted, so compileall could not find `scripts` or `tests`.
- `git -C .. diff --check` ran outside the repository and failed. Neither check is validated.
- Correct root-level command includes `test -d backend/scripts && test -d backend/tests`, then `python -m compileall -q backend/scripts backend/tests && git diff --check`.

---

## 2026-11-29 — compileall command path follow-up

- A second compileall attempt was run from `backend/` while still passing `backend/scripts` and `backend/tests`; both paths were consequently not found.
- The printed `VALIDATION_OK` is not accepted as compileall evidence. Compileall remains pending.
- Correct command from the current `backend/` directory: `python -m compileall -q scripts tests && git -C .. diff --check && echo "VALIDATION_OK"`.

---

## 2026-11-29 — llama.cpp audit test lint correction locally validated

- Developer-local focused pytest suite passed: **21/21 tests** across the Builder, archive audit and runtime artifact inspection modules.
- Targeted Ruff checks passed for all three test modules.
- The compileall invocation from repository root used the nonexistent root-level `scripts` path and reported `Can't list 'scripts'`; rerun with `backend/scripts` and `backend/tests` is pending.
- `git diff --check` emitted no diagnostics; a standalone exit status was not captured.
- The pytest run emitted one third-party AnyIO deprecation warning; no test failed.

---

## 2026-11-29 — llama.cpp audit test Ruff correction

- Consolidated the nested patch/assertRaises context managers in the recursive-submodule rejection test to resolve Ruff SIM117.
- Implementation commit: `dc4c5e7591b4b24ac4e6bc305a7e12a52b8a3040`.
- Developer-local post-fix validation is pending; the previously reported 21 passing tests predate this correction.

## 2026-11-29 — llama.cpp independent audit evidence and runbook correction

- Independent archive audit report schema v2 now records the exact recursive Git submodule status alongside the pinned clean source revision.
- Added regression coverage for verbatim submodule evidence and rejection of an uninitialized recursive submodule.
- Repaired escaped Markdown code fences and shell continuations in the native macOS runbook; consolidated the macOS target section and removed the duplicate section numbering.
- Local validation is pending. No native artifact, signed release trust or in-app llama.cpp installation is claimed.

## 2026-11-29 — llama.cpp builder validation

- Developer-local focused Backend suite passed: 19/19 tests.
- Ruff passed for the builder, portability audit and both corresponding test modules.
- compileall and root `git diff --check` completed without diagnostics.
- Native macOS artifact validation, signed release trust and in-app llama.cpp installation remain separate, unverified gates.

## 2026-11-29 — llama.cpp builder lint corrections

- Corrected the builder's shebang/import formatting and consolidated nested archive-writing context managers.
- Corrected the build test fixtures and consolidated nested test context managers; removed a redundant return and unused unpacked variable.
- The developer's pre-fix focused unit suite passed 19 tests. The reported 9 Ruff diagnostics have been addressed in source commits `d6677b58`, `03abcd43` and `c9d0d75c`; post-fix local revalidation remains pending.
- No native macOS artifact, signed release trust or in-app llama.cpp installation is claimed.

## 2026-11-29 — llama.cpp build evidence report (LOCAL VALIDATION PENDING)

- Builder validates the effective CMakeCache against the requested Release/Ninja/backend and feature flags before proceeding.
- Build output now includes the SHA-256 of the complete CMakeCache and selected compiler/generator/configuration values.
- Added optional `--report-output` for a separate, private-mode JSON report that refuses to overwrite an existing file.
- Added regression tests for cache configuration mismatch and safe report creation.
- Updated the macOS release runbook to save the JSON report and run the Mach-O portability audit.

The report is unsigned local build evidence; no source/binary linkage, provenance, runtime trust or reproducible-binary claim is made. Local validation is pending.
 
---
## 2026-11-29 — llama.cpp audit validation follow-up

Developer-local unittest reported 17/17 passing. Ruff identified three source hygiene diagnostics; the follow-up commit `141f2cb8` removed the non-executable shebang and corrected import ordering/Sequence import. Ruff rerun is pending. The historical project context document was restored in full after an accidental truncation in the preceding docs-only update.

## 2026-11-29 — llama.cpp macOS package portability audit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added an opt-in native macOS audit that inspects every packaged Mach-O executable and dylib with `otool -L` and `otool -l`.
- The audit rejects absolute Homebrew dependency and RPATH references under `/opt/homebrew` and `/usr/local`, including binaries beyond the primary `llama-cli` entrypoint.
- The archive is inspected through bounded temporary files; archive paths are not extracted using archive-controlled extraction APIs.
- Added regression coverage for relocatable RPATHs, Homebrew OpenSSL dependencies and machine-local RPATHs.
- This is a package-portability check only. It does not create a signed candidate or provision release trust/replay inputs. Local validation is pending.

## 2026-11-29 — Downloaded Models engine handoff

- Recorded developer-local macOS validation for exact model-format engine resolution, installed-engine identity, focused navigation/highlight, and the llama.cpp signed-candidate review entry point: 17 focused Flutter tests passed and targeted analyzer reported no issues.
- The async focused-card scroll now checks `BuildContext.mounted` before using the context after the frame boundary.
- This is a focused UI/source validation result only; it does not claim that a signed llama.cpp release is available or that installation, activation, readiness, or inference has succeeded.

## 2026-11-29 — Downloaded Models handoff merged and async context guard fixed

- PR #348 was merged into `main` at `4b1a6bdbd41b5a60baa1d6cab89afe2c182f1b28`; engine routing, installed-engine badge, exact card focus/scroll and the llama.cpp signed-review entry are now on `main`.
- Developer-reported focused Flutter tests passed: 17 tests across the Bundled inference engine widget and Runtime engine catalog suites.
- The reported analyzer info diagnostic at the post-frame `BuildContext` use was corrected by checking `targetContext.mounted` before `Scrollable.ensureVisible`.
- Follow-up source commit: `848fd006e7ec349592b6bc47660fe46b4d73734e`. Analyzer/format/diff-check rerun remains pending; see `VALIDATION_LOG.md`.
- llama.cpp managed installation is not claimed: release-owned signed artifact, trust roots and replay checkpoint are still not provisioned.

---



## 2026-11-29 — Downloaded Models engine routing and llama.cpp review entry

- Downloaded model cards now resolve an engine from the exact declared Runtime ID or a unique exact model-format mapping in the app-owned catalog; GGUF maps to `llama.cpp-cli`, while ambiguous formats remain unresolved.
- Installed engines are shown by name on the model card. **Install engine** navigates to System & Inference Engines, scrolls to the exact Bundled inference engine card and highlights it with an orange border/glow; the incomplete model-compatibility panel is not shown for this navigation.
- The llama.cpp card now exposes the existing runtime-ID-scoped signed Manifest v2 candidate-review path without requiring model task metadata. Install remains fail-closed unless a single trusted, installable macOS arm64 CPU candidate is available and approved.
- The source does not provision signing keys, trust roots, replay checkpoints or a signed release artifact. Native llama.cpp build audit/release and real managed installation remain pending.
- Local Flutter validation is pending; this entry records source changes only.

## 2026-11-29 — Fix bounded engine-card candidate action overflow (LOCAL RERUN PENDING)

- Developer-reported widget validation found a 4 px vertical RenderFlex overflow in the OpenVINO candidate decision area; the focused suite reached 137 passing tests and 1 failing test.
- Reduced the minimum height, padding and text size of the existing Decline, Defer and Install verified candidate controls and enabled shrink-wrapped tap targets. Their actions/callbacks remain unchanged; MLX-LM continues to omit the second approval control.
- Source commit: `77bd64a8f3bf8738ccd752c94d45c101b45c7fea`.
- Targeted analyzer reported 86 info-level diagnostics and no warning/error diagnostics shown. Focused test rerun, formatting and diff-check remain pending; see VALIDATION_LOG.md.

---

## 2026-11-29 — Fix MLX-LM engine-card widget-test fixture compilation

- Removed the const modifier from the MLX-LM candidate fixture list because its SHA-256 placeholder uses runtime string multiplication ('a' * 64).
- Test-only correction; no production installation, consent, validation or UI behavior changed.
- Commit: 577ad75abe5231d44f758a78a515dc4fd216687d.
- The developer's previous focused Flutter test/analyzer run failed at compile time. Rerun is pending; see VALIDATION_LOG.md.

---

## 2026-11-28 — MLX-LM wheelhouse timeout diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE ACQUISITION PENDING)

- Removed the duplicate timeout/staging-cleanup regression test definition in commit `cbc2531ee37916365cf983016e19071da5b27f83`.
- Developer-reported local macOS validation on source HEAD `de73d91c16e9bac45cd28e89d82eb7c0b79a591b5` passed: **10/10** acquisition/API tests (including both timeout-diagnostics regressions), targeted Ruff (`All checks passed!`), targeted compileall and repository-root `git diff --check`.
- This closes focused source/test validation for the bounded timeout diagnostics. The 300-second global acquisition deadline and existing download/resource/integrity safeguards remain unchanged.
- Live PyPI wheelhouse acquisition, managed installation, Registry publication, Runtime activation/readiness and model-backed inference remain unverified. See `VALIDATION_LOG.md`.

---
## 2026-11-28 — MLX-LM PEP 691 Simple Index response bound correction (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

- Added a dedicated 16 MiB response ceiling for dependency PEP 691 Simple Index metadata after the reported `pydantic-core` response measured 8,447,184 bytes and exceeded the former shared 8 MiB ceiling by 58,576 bytes.
- Pinned root-release and dependency version-release metadata remain capped at 8 MiB; existing file, version, candidate, request, package, wheel and resolution-deadline bounds remain in force.
- Added regression coverage for accepting a valid Simple Index response above 8 MiB and rejecting a response above 16 MiB.
- Developer-reported local macOS validation on synchronized `main` at `064bad418`: **30/30** focused resolver/API tests passed; targeted Ruff passed; targeted compileall completed without diagnostics; root `git diff --check` and `git show --check --oneline HEAD` completed without diagnostics.
- This closes focused source validation only. A live PyPI review, wheelhouse acquisition, managed installation, Runtime activation/readiness and model-backed inference remain unverified. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM Simple Index diagnostic context (FOCUSED LOCAL VALIDATION PASS; LIVE PYPI REVIEW PENDING)

- Preserved the 8 MiB metadata ceiling and all existing resource bounds.
- Simple Index size failures include the canonical dependency project, observed/declared byte count and configured limit in API detail; Desktop surfaces these fields without exposing URLs or response contents.
- Developer-reported macOS validation at `1423e12d0cf236f78ac31a663be6c7075737439c`: 28 Backend resolver/API tests passed; targeted Ruff and compileall passed; 124 focused Flutter service tests passed; root `git diff --check` completed without diagnostics.
- Exact oversized dependency and response size are still unknown until another live PyPI review. Successful acquisition, installation, Runtime activation/readiness and inference are not claimed. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM PyPI metadata size failure-stage diagnostics (FOCUSED LOCAL VALIDATION PASS; LIVE REVIEW PENDING)

- Developer-reported macOS validation at source HEAD `650d9b973fe1aefe0b3e122eceb08cb078c66ea`: all 8 focused wheelhouse contract tests passed; targeted Ruff reported `All checks passed!`; targeted compileall and `git diff --check` (from `backend/`) completed without diagnostics.
- This closes the focused local source-validation gate only. A fresh live PyPI review is still required to identify the oversized metadata response stage; successful acquisition, installation, Runtime activation/readiness and inference are not claimed.
- The 8 MiB metadata cap and existing resource bounds remain unchanged. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM dependency discovery switched to bounded PyPI Simple API

- Replaced dependency candidate enumeration through the unbounded project-level PyPI JSON release mapping with the PEP 691 JSON Simple API.
- Candidate versions are derived from valid, non-yanked wheel filenames, filtered by the existing PEP 440 constraints, and then checked through version-specific PyPI JSON metadata.
- Retained the 8 MiB metadata cap and added a 16,384-file bound; existing version, candidate, request, deadline, wheel-tag, digest-metadata and wheelhouse-contract checks remain fail-closed.
- Added a regression fixture with a malformed wheel filename and a valid compatible CPython 3.14 MLX wheel.
- Fix commits: `0fbf638cf81a1ac29444199b8bdbc24091a402a6`; test: `0d07c04ff276e69e4b14e4f728a5024a35b5de06`.
- Focused local validation and a fresh live PyPI review are pending. This change does not establish wheelhouse acquisition, managed installation, Runtime activation/readiness or inference. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — MLX-LM PyPI resolver malformed release-key handling

- Separated dependency-specifier parsing from candidate-version parsing in the recursive PyPI resolver.
- Skip individual PyPI release keys that are not valid PEP 440 versions instead of misreporting them as invalid dependency constraints.
- Preserve fail-closed handling for malformed constraints and existing stable-release, compatibility, candidate-count and metadata bounds.
- Added a regression fixture containing an invalid legacy release key plus a valid compatible release.
- Implementation: `bcfc0189e83990677452e11585c483e5b3ab7a54`; regression fixture: `b379884dcf67787bdfb12d4ecfc7019b4b3d6f4e`.
- Developer-reported macOS focused validation: 5/5 wheelhouse contract tests passed; targeted Ruff reported `All checks passed!`; targeted compileall and `git diff --check` from `backend/` completed without diagnostics (Backend subtree only; a repository-root-wide check was not reported). This closes the focused source-validation gate only; live PyPI acquisition, managed installation, Runtime activation/readiness and model-backed inference remain unverified. Evidence: `VALIDATION_LOG.md`.

---

## 2026-11-28 — Bundled inference engine card-scoped install workflow (Batch UI-1)

- Removed the standalone `Review OpenVINO CPU installation` action from the Native Inference screen; OpenVINO review/install is initiated from the OpenVINO engine card.
- Moved Candidate review details and the existing consent actions into the relevant engine card.
- Associated durable install-operation stage/progress, package progress, errors and cancellation with the matching Runtime card.
- Preserved the existing Backend operation lifecycle and single-active-install constraint; no parallel installer or activation path was added.
- Developer-reported macOS validation on `a724d3ed4282d63d0491c01903262b7197c91631`: 9 focused Flutter tests passed, targeted `flutter analyze` reported no issues, and root `git diff --check` completed without diagnostics.
- Unrelated local `backend/data` changes were not included. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — OpenVINO wheelhouse acquisition deadline extended and focused validation passed

- Increased the complete OpenVINO wheelhouse acquisition deadline from 120 to 300 seconds to accommodate the observed slow but progressing download of the largest wheel.
- Kept the per-request HTTP timeout at its existing 30-second default/bound. Direct HTTPS origin restrictions, redirect/proxy rejection, exact byte-size and SHA-256 checks, wheel/aggregate limits, private staging and atomic publication are unchanged.
- Added regression coverage for the five-minute global bound and fail-closed timeout cleanup.
- Developer-reported local validation on `ff448e17208141fd7f15047cc68163dd5295c746`: 36 focused tests passed; targeted Ruff, compileall and `git diff --check` passed.
- The previous live PyPI attempt had timed out under the former 120-second limit. The real acquisition retry with the new deadline remains pending; no installation, Registry publication, activation, readiness or inference is claimed. Batch 4B remains open.
- Generated/pre-existing `backend/data` changes shown by local `git status` were not committed. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — OpenVINO recursive PyPI metadata bound focused validation PASS

Developer-reported macOS validation after fast-forward pull to `849947e58d6bb4f54eae0f1e32237f074be88209`:

- `python -m unittest tests.test_openvino_pypi_acquisition tests.test_openvino_wheelhouse_contract tests.test_runtime_discovery_api -v` — **PASS: 42 tests, 0 failures, 0 errors**.
- Targeted Ruff over `agent/inference/openvino_pypi_acquisition.py` and `tests/test_openvino_pypi_acquisition.py` — **PASS: All checks passed!**.
- Targeted `python -m compileall -q agent/inference/openvino_pypi_acquisition.py tests/test_openvino_pypi_acquisition.py` — **PASS: completed without diagnostics**.
- `git diff --check` — **PASS: completed without diagnostics**.

The regression suite confirms that the recursive OpenVINO resolver accepts a dependency metadata response above the former 2 MiB limit and rejects a response above the new 8 MiB limit. The bounded response streaming checks remain in force. The user supplied the command output; validation was not executed by the assistant.

This closes the focused source-level test/lint/syntax/whitespace gate for the OpenVINO PyPI metadata response-bound adjustment. It does not yet establish a successful live PyPI review, wheelhouse acquisition, package installation, Runtime registration, activation, Adapter readiness or model-backed inference. Batch 4B remains OPEN and its operational acceptance gates are unchanged.

## 2026-11-28 — ADR-123 Phase II Batch 4B5: OpenVINO Direct Upstream installation source integration

- Extended the existing `RuntimeManifestV2Installer` with an OpenVINO-specific offline wheelhouse installation strategy.
- Added fresh candidate/wheelhouse revalidation, managed CPython venv creation, exact offline wheel installation, dependency/version probes, bounded subprocess cancellation and atomic inactive Registry publication.
- Routed Direct Upstream one-time consent through the existing durable install operation and Desktop progress/cancellation/inventory refresh workflow.
- Preserved the Direct Upstream provenance model: no fabricated Manifest v2 sequence/digest or archive digest; publisher identity and signed-candidate binding remain false.
- No Runtime activation, Adapter health/readiness or model inference is claimed.

Focused local validation passed: 153 Backend tests, focused Ruff, compileall and root diff/show checks; 121 focused Flutter tests; targeted Flutter analyze with 86 info-only diagnostics and no warning/error diagnostics. Dart formatting was waived. Real package installation smoke and activation/inference validation remain pending. See `VALIDATION_LOG.md`.

---

## 2026-11-28 — ADR-123 Phase II Batch 4B4: Direct Upstream consent and review integration

- Added a typed Direct Upstream PyPI consent identity alongside the legacy signed-manifest identity; the new identity binds source kind, official upstream, wheelhouse fingerprint and Python version without inventing a signed manifest sequence or digest.
- Integrated fresh Direct Upstream candidate resolution and wheelhouse revalidation into the existing consent review provider/API. Review data exposes exact per-wheel project/version/URL/size/SHA-256 and the wheelhouse fingerprint.
- Kept the manifest-only installer boundary intact: Direct Upstream is rejected by that installer, approval remains fail-closed, and `installable=false`.
- Updated the Desktop service parser and regression coverage for multi-wheel Direct Upstream review data.
- Developer-reported validation on source HEAD `a0e4c25a8aca10903887d8b813e62626049d8bd2`: 108 Backend tests and 121 focused Flutter tests passed; targeted Ruff and compileall passed. Targeted Flutter analyze reported 85 info-level lint diagnostics and no warning/error diagnostics. Root diff/show checks completed without diagnostics. Dart formatting was waived by the developer.
- Local test-generated request-state files and computer-use evidence/session directories are not source changes and must not be committed.
- Batch 4B4 focused source validation is closed. Batch 4B overall remains open; no managed venv, wheel installation, Runtime registration/activation or inference is claimed.

## 2026-11-27 — OpenVINO PyPI update check (FOCUSED LOCAL VALIDATION PASS; BATCH 4B2 CLOSED)

- Added authenticated read-only `GET /api/v1/native-inference/runtime-discovery/openvino/pypi/updates` for macOS arm64 CPU.
- Checks stable PyPI versions and release upload dates for `openvino`, `openvino-genai` and `openvino-tokenizers`; installed versions come only from managed Runtime Registry records.
- Uses PEP 440 ordering; release dates are informational; absent/ambiguous installed records remain unknown.
- No download, installation, activation, Runtime mutation, signing, manifest or replay mechanism is added.
- Developer-reported local validation on `main` at `bac33b13676172af68aaea579adefa2e1b821f46`: 42/42 focused tests, targeted Ruff, compileall, root `git diff --check` and `git show --check` passed.
- Batch 4B2 focused source validation is closed. Batch 4B overall remains open; signed-candidate/trust binding and managed installation are not implemented.

---
## 2026-11-27 — ADR-123 Phase II Batch 4B1 OpenVINO wheelhouse acquisition validation complete

- Developer-reported local macOS validation passed: **46/46** focused acquisition, API, recursive resolver, wheelhouse contract and Runtime Discovery API tests; targeted Ruff; targeted compileall; root `git diff --check`; and `git show --check` on `7fa52b61c9827a337c6d4a9608f0784d6b8ad4f9`.
- The initial Mock streaming failures and positional API assertion were fixed; the asynchronous mock stream now exercises the same raw-byte streaming interface as the downloader. Ruff `SIM117` findings were also fixed.
- **Batch 4B1 is CLOSED — focused local source validation PASS.** This does not authenticate the publisher or authorize installation. PyPI-metadata-only trust, `installable=false` and `not_installed` remain explicit.
- **Batch 4B remains OPEN.** Signed-candidate binding, release-owned trust/replay inputs, managed virtual environment and authorized offline installation remain unimplemented. No Runtime activation or inference is claimed.
- Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — ADR-123 Phase II Batch 4B1: OpenVINO wheelhouse byte acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added `OpenVinoWheelhouseAcquirer` to download the exact recursively resolved OpenVINO wheel set after explicit consent and fresh wheelhouse-fingerprint comparison.
- Restricted downloads to direct HTTPS `files.pythonhosted.org` responses; redirects and non-identity content encoding are rejected. Exact size and streamed SHA-256 of actual bytes are checked against PyPI release metadata.
- Added private staging, all-or-nothing directory publication, failure cleanup, per-wheel/aggregate/time bounds and an authenticated acquisition API.
- Added focused acquisition and API regression tests for success, digest mismatch, truncated bytes, redirects, consent and stale review fingerprints.
- This is byte-integrity verification against PyPI metadata only—not publisher authentication or a MYAGENT signed candidate. The persisted record and API retain `installable=false` and `not_installed`. No virtual environment, pip install, Runtime registration or activation is performed.
- Source commits: `bf064c9ac6b5313d437ac27f3c7a05b0a495a9da`, `47da5dea74145d46cd7c1114c29be5d8c8a5e2ed`, `58d3eea39594e006d7a2e90dec0a80ac9c944852`, `129166320072c3be69612c83d663eb97bd4229bf`, `b6b39089f0c62517ba508e324055a6e93732dccc`, `4d801e5a18ac2da43adc23bf73c7e88147f195bd`, `d19fde69b7ef71f6e00a62a6513f0dbe63575c66` and `e73c87bf540dd5479fb9acd71488346e4b357a52`, `940dde1a9666136c34a30520d04b06013d827674`, `a073d236f26d3710cd54d1e7ef60827cf394e2fa`, `e6666b1191c57db1f6c1adebcbd1d8d672911597` and `a3f688cc9077303f9420ab67d00111eec4a28c5a`. Local validation is pending; no Validation Log PASS is recorded. Batch 4B remains open pending trust/candidate binding, managed venv and offline installation.

---

## 2026-11-27 — ADR-123 Phase II Batch 4A: bounded recursive OpenVINO dependency resolver (FOCUSED LOCAL VALIDATION PASS; BATCH 4A CLOSED)

- Extended the pinned PyPI resolver from three root-wheel metadata records to the active transitive PEP 508 dependency closure for CPython 3.11–3.14 on macOS arm64.
- Added bounded release enumeration, stable-version constraint filtering, compatible binary-wheel selection, measured CPython implementation and per-wheel `Requires-Python` validation, target marker evaluation, metadata/candidate/package/byte limits and a 120-second dependency-resolution deadline. Direct references, extras, yanked/missing/ambiguous wheels, malformed metadata and constraint conflicts fail closed. No backtracking is attempted.
- The resolver validates the completed graph through the immutable wheelhouse contract before setting `dependency_closure_complete=true`.
- Developer-reported macOS local validation on `f3a0e5d068024cc0eafaa140d6b05024382ed847`: 38/38 focused Backend tests passed; targeted Ruff reported `All checks passed!`; targeted compileall, `git diff --check` and `git show --check` completed cleanly. The initial `I001` finding was corrected before this successful rerun.
- Batch 4A source validation is closed. This is still metadata-only: no wheel bytes are downloaded or verified, no publisher trust or signed-candidate binding is established, and no managed Python environment or installation is provisioned. Batch 4B remains separate.

---

## 2026-11-27 — ADR-123 Phase II Batch 4A: initial OpenVINO wheelhouse contract (HISTORICAL FOUNDATION; SUPERSEDED BY RECURSIVE RESOLVER)

- Added a pure immutable wheelhouse contract validator for the OpenVINO 2026.4.1 / GenAI 2026.4.1.0 / Tokenizers 2026.4.1.0 root set.
- Validates CPython 3.11–3.14 macOS arm64 wheel compatibility, Python requirements, active PEP 508 dependency graph completeness, exact dependency versions, wheel URL/filename identity, metadata digest shape, bounded package count/aggregate bytes and deterministic fingerprint.
- Added focused regression tests for missing/mismatched dependencies, unreferenced packages, wrong Python ABI, untrusted artifact origins and fingerprint stability.
- Added a pinned `packaging` dependency for standards-based requirement, version and wheel-tag parsing.
- Developer-reported local validation passed: 14 focused unittest cases, targeted Ruff (`All checks passed!`) and targeted compileall completed without diagnostics on source HEAD `6ba3bc4f7d40ef2c907aafe927fb5b39202d849f`. This is focused source validation only. The resolver is still root-only; recursive dependency resolution, wheel download/byte verification, signed trust binding, managed Python provisioning and installation are not implemented. Output remains non-installable and Batch 4A remains OPEN.

---
## 2026-11-27 — ADR-123 Phase II Batch 3: Install Workflow Integration (FOCUSED LOCAL VALIDATION PASS; PRODUCTION RELEASE BLOCKED)

- Connected each Bundled inference engine card to the existing model-scoped compatibility and signed-candidate review flow.
- Enabled Install only for the exact mapped Runtime ID when the current compatibility response reports both installability and a registered inference adapter; the 30-entry discovery catalog remains non-authoritative and unchanged.
- Bound card-triggered review and displayed consent to the selected model/source/revision/artifact/task and exact Runtime ID. Existing one-time consent, update confirmation and fresh Backend revalidation remain authoritative.
- Reused the existing durable install operation, progress polling, cancellation, latest-operation recovery and inactive Registry publication. No parallel installer or trust bypass was introduced.
- Added widget regressions for exact Runtime ID callback routing and disabled states.
- Developer-reported macOS validation: 126 focused Flutter tests passed; targeted Flutter analyze reported no issues. The focused Backend consent/operation suites previously passed 33 tests (22 consent API + 11 operation manager). The stale legacy test without the required review fingerprint was removed and the redundant non-null assertion corrected before the successful Flutter rerun. Focused source validation is PASS; real signed production candidate, package installation, activation, health and model-backed inference are not validated.
- Production acquisition remains fail-closed because release-owned trust/replay inputs, approved signed artifacts and the production endpoint are not provisioned.

---

## 2026-11-27 — ADR-123 Phase II Batch 2: Signed Catalog & Manifest

- Reused Runtime Manifest v2 as the canonical multi-package signed install catalog; unsigned discovery catalogs remain non-authoritative.
- Expanded the signed manifest target schema to Linux and Linux CUDA while preserving Darwin-only Metal and rejecting CUDA on Darwin.
- Added regression coverage for Linux CPU/CUDA targets and invalid OS/backend combinations.
- Documented artifact admission, signed probe/model compatibility requirements, and production release blockers. No production key, signed release payload, artifact publication, or acquisition enablement was introduced.
- Local validation is pending; production signing remains blocked pending release-owned inputs.

---
## 2026-11-27 — ADR-123 Phase II Runtime Installability Audit

- Added `docs/roadmap/RUNTIME_INSTALLABILITY_AUDIT.md` as the canonical Batch 1 output for all 30 Runtime catalog identities.
- Recorded official upstream repository, current Adapter host tuple, distribution family, known execution dependencies and unresolved installability evidence per Runtime.
- Explicitly separated Adapter target from verified install target; the audit does not authorize acquisition, installation, activation or model execution.
- Updated ADR-123 and the Runtime roadmap to activate Phase II at Batch 1. Existing Signed Manifest v2, consent, installer and activation boundaries remain canonical; no parallel installer was introduced.
- Local validation, official release-by-release package verification and real installation smoke remain pending.

---

## 2026-11-27 — Fixed BentoML and Ray local embeddings drivers (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Added and registered BentoML and Ray adapters for the narrow `pytorch` + `embeddings` contract on Linux x86_64 CPU.
- BentoML executes a fixed MYAGENT-owned Service module from a private temporary directory and binds its HTTP service to loopback. No user Service imports or remote model references are admitted.
- Ray starts a fresh loopback-only local cluster with one CPU and a 100 MiB object store, then runs only the app-owned Actor with retries/restarts disabled. No remote cluster or user Actor/Worker code is accepted.
- Both use an already-approved local TorchScript encoder (`model.pt`, `config.json`, `tokenizer.json`), existing app-managed Python dependencies, bounded serialized execution and process cleanup. They expose `embed_text()`; generic `generate()` remains unsupported. No package/model acquisition or provisioning is performed.
- Registry inventory: 28 implemented drivers and two deferred declarations across 30 identities. SpeechBrain and ESPnet remain deferred due to dynamic configuration/model-class loading paths.
- Added focused adapter tests and registry/host-gating regressions. Initial developer-local validation ran 54 tests (52 passed, two errors), Ruff reported two `TRY004` and one `I001`, while compileall and root diff-check completed without diagnostics. The errors were caused by rejecting macOS's canonical `/var` → `/private/var` alias. Both adapters now allow only that exact alias, preserve rejection of arbitrary symlinked parents, raise `TypeError` for non-object JSON, and include symlink-parent regression tests; the registry import is normalized. Post-fix local rerun remains pending. Remediation commits: BentoML adapter `9d3702a361ebfefa35860f9b5f22437b156dba59` / `d96f79b6a9ee84cd0078dfbc7d5abb19911f2325`, Ray adapter `779e13294f1662a493fc62f145ca3e995bb645ff` / `47da2ef61482320b3d4797141e5af3566dd87c69`, BentoML tests `10123aad1c4a813d8a2825719142e4569a6587f0` / `44d29acd415bcc27f7b9fa9cef58f3c3c96937d7`, Ray tests `ae3573e85aaed9489ac9c320ab1c22d4741b3296` / `14763b47579f36d419d420081b38373381357a52`, and registry import `3b385bb9218b8b36cf709b125fd252a2ef0460ec`. Real Linux model-backed smoke and API/Desktop dispatch remain pending.
- Source commits: Ray `b8f9ab6aae86d29b0bef108c03c19df046f2ea92`, tests `e9ac342cd4fee3d3e97c4b492a1a082709d2e2e5`, registry `bd5bd3ab664fd180ea34a18f851c90516a75983b`, registry tests `20c1044c1bb479692517f8945da66f9541ccd9e5`; BentoML `c761b9c18d4a4d3da8852c89ab2aa13747789a9f`, tests `d7e1d71c969e9da1062333f1cb2478e4a6d132bf`, registry `6029282761ca8db1ee8b95efb4a751b0412cc9d5`, registry tests `4ee00192deabe9a6af3f3885e4d2dc0232231d87`; hardening `f1ef9faa610affff405743fd3ab06170d7720f26`, `5eeb246b45fd6dca009e017fc7092af4262c8d05`, `5cf0197719dfa3083b3069893890c53c0dc856e0`, `4df5e38a9097674700f837426743e2f9c0644d36`, `7698786ff4d81a9e6505ef4d80a378bf6aee5015`, `38f7c78b4148d11da51f823dd2ea731732e28961`, `5dc2afcfee0cd31c7faea5700f8a95f3e64116aa`, `77f172679ec6a93f54fb3116422b5f18491d348f`, `27be3c8bd762294bdbd6f5cdd339466acd8b54d9` and cancellation-safe BentoML health-probe cleanup `09d497e47d4eb1fe907527fd5675fa965cc67aed`, module-scope import cleanup `ef0b5e14afa1854cfa7fa1256c65f2407665f539`, and deadline-aware BentoML API request timeout `5ac7e612fb59bdc83b7cb3677e3affdfef457b02` and `bfe23a73ef45d396c8631a58a5786b6570ebc7d2`.

## 2026-11-27 — Restricted Triton ONNX embeddings adapter

- Added and registered a source-specific Triton driver for a local ONNX BERT-style embeddings model on Linux x86_64 CPU.
- The adapter creates a single-model temporary repository, disables dynamic model control with `--model-control-mode=none`, uses the built-in ONNX Runtime backend only, binds HTTP to `127.0.0.1`, validates the tensor contract and performs masked mean pooling.
- User model repositories/configurations, Python/custom backends, remote endpoints, GPU and generic text generation remain unsupported; generic `generate()` fails closed.
- Registry inventory: 26 implemented drivers and 4 fail-closed declarations across 30 catalog identities.
- Added focused adapter and registry regression tests. Initial developer run: 49 tests with 47 passing, one failure and one error; targeted Ruff found `I001` and `TRY004`. The macOS `/var` canonical-alias path handling and lint findings were fixed in `a47a9cb94faf2671a977d3d5730a557a0094b151`, `0730485efd4c1fe20e55bf2b72631b8acb3da2ad` and `b21b8dfc54b69786fa2d10a011bea67c909929a9`. Post-fix developer rerun on pulled revision `616b790c6`: **49/49 tests PASS**, targeted Ruff **PASS** (`All checks passed!`), targeted compileall and root `git diff --check` completed without diagnostics. This closes focused source-level validation only. Real Linux model-backed smoke and API/Desktop dispatch remain unverified.
- Source: `1cb103acce3775e67bbb3f45fd3d1c53c8bbc101`; registry: `1c8f8e70f43a79dd7b371a307b89b706b1eecf16`; tests: `097174bd4d492b2dc76dfab846e0245f43e354c1`; registry tests: `79667c98dbecdb13663c82037e838a8cf428252f`.

## 2026-11-27 — TensorRT static-engine image-classification adapter

Added a narrow TensorRT CUDA image-classification adapter for prebuilt local engine plans on Linux x86_64. It uses static named tensor I/O, explicit preprocessing metadata and bounded child-process execution. Unsupported tasks, dynamic/multi-I/O engine contracts and generic generation fail closed. TensorRT engine plans are executable artifacts and must be admitted by the app's trusted model-artifact approval path before use. Registry inventory: 24 implemented drivers, 6 deferred declarations. Local validation and real model-backed CUDA smoke remain pending.

## 2026-11-27 — NeMo Speech local CPU ASR adapter (SOURCE IMPLEMENTED; VALIDATION PENDING)

- Added and registered a source-specific NeMo Speech ASR adapter for local `.nemo` checkpoints on Linux x86_64 CPU.
- Added bounded archive and 16 kHz mono PCM WAV preflight, offline CPU-compatible subprocess inference, cancellation/deadline handling and fail-closed generic generation.
- Added registry, host-resolution, archive-safety, WAV-contract and generic-dispatch regression tests.
- Registry inventory: 23 implemented drivers / 7 deferred declarations across 30 catalog identities.
- Catalog format metadata now identifies the local `.nemo` checkpoint format explicitly; follow-up source/test hardening commits are recorded in the root context and validation log.
- Local unittest, Ruff, compileall and diff-check have not yet been reported. Real model-backed ASR and operational acceptance remain unverified.

## 2026-11-27 — PaddlePaddle adapter focused validation complete

- Developer-reported macOS validation: targeted Ruff `All checks passed!`; focused registry suite 34/34 passed; targeted compileall completed without diagnostics. Earlier `git diff --check` also passed.
- The initial `SIM113` Ruff finding was fixed with `enumerate(..., start=1)` in commit `5a158a6ff11792b555ad49f213167fdacbe23057`; all checks were rerun successfully after the fix.
- Focused source/registry validation is closed. Real Linux x86_64 CPU model-backed classification, runtime/dependency availability, model/preprocessing compatibility, Desktop integration and operational acceptance remain unverified.

## 2026-11-27 — PaddlePaddle adapter validation follow-up

- Developer-reported macOS focused registry suite passed: 34/34 tests; targeted compileall and `git diff --check` also completed without diagnostics.
- Initial targeted Ruff reported `SIM113` in the model-directory traversal counter. Replaced the manual counter with `enumerate(..., start=1)`; fix commit: `5a158a6ff11792b555ad49f213167fdacbe23057`.
- Ruff rerun against the fix is pending. Do not mark the full source-validation gate PASS until the developer reports a clean rerun.
- Real Linux CPU model-backed classification, dependency availability, model/preprocessing compatibility, Desktop integration and operational acceptance remain unverified.

## 2026-11-27 — PaddleNLP local embeddings adapter

- Added and registered a source-specific PaddleNLP driver for local `paddle` model artifacts and the `embeddings` task on Linux x86_64 CPU.
- Uses the upstream local-directory AutoModel/AutoTokenizer APIs, CPU-compatible execution and attention-mask mean pooling; requires PaddleNLP model config/weights and tokenizer assets.
- Added bounded artifact preflight, offline subprocess execution, cancellation/deadline cleanup and registry/catalog regression coverage.
- Inventory is 21 implemented drivers and 9 fail-closed declarations across the unchanged 30 identities.
- Local unittest, Ruff, compileall and diff-check are pending. Real model-backed embedding and operational acceptance remain unverified. No package/model/runtime provisioning is included.

## 2026-11-27 — TensorFlow Lite embeddings validation

Recorded developer-reported focused local validation for the macOS arm64 CPU TensorFlow Lite embeddings adapter: 34/34 unit tests passed; targeted Ruff, compileall and repository diff-check completed cleanly. Real model-backed inference, model/tokenizer compatibility, embedding quality, provisioning, Desktop integration and operational acceptance remain unverified.

## 2026-11-27 — MediaPipe TextEmbedder adapter source update

- Added and registered a narrow MediaPipe Tasks TextEmbedder driver for local TFLite embeddings on macOS arm64 CPU.
- Updated Backend and Desktop catalog task metadata to declare MediaPipe embeddings; the catalog remains 30 identities, now with 17 implemented drivers and 13 fail-closed declarations.
- Local validation is pending. Real model-backed embedding smoke, package/model provisioning and operational acceptance are not claimed.

## 2026-11-27 — ONNX Runtime adapter validation

- Recorded developer-local macOS PASS for 38 ONNX Runtime adapter/registry tests, targeted Ruff, compileall and root `git diff --check` against source revision `77f5471feab6457177ce7e5df3623bf0bae96db3`.
- This is focused source-level validation only; Linux x86_64 CPU model-backed inference and embedding quality remain unverified.

## 2026-11-27 — ONNX Runtime CPU embeddings adapter

- Added a source-specific Linux x86_64 CPU driver for BERT-style ONNX text embeddings, with explicit CPUExecutionProvider, Tokenizers JSON input, attention-mask mean pooling and a strict graph tensor contract.
- Registered the driver and added adapter/registry regression coverage. The catalog remains at 30 identities; inventory is 16 implemented and 14 fail-closed.
- Offline execution, bounded inputs/model/output/deadline, single-request concurrency and process cleanup are included. No generic ONNX, text-generation, vision/audio, GPU, package installation or Runtime provisioning support is claimed.
- Developer-local unittest, Ruff and compileall are pending. Real model-backed embedding smoke is unverified.
- Source commit: `d38232de27c0e2c840e4e1e9041d3f87c58e83c9`; adapter tests: `d399612ed7e86c2edb3a26b4a0c7af031d1e1555`; registry composition: `38fbdf59f23a74338a99eb5646fbf7775771cad1`; registry regression tests: `21da10764d3162d7dff282a872201a0251d607cb`. Main tip before this documentation sync: `abccf3cc5bea8b330498365ac9f3408127d1d76f`.

---

## 2026-11-27 — ExecuTorch focused validation PASS

- Developer-reported macOS validation against corrected main: 37/37 focused unittest cases passed; targeted Ruff reported `All checks passed!`; targeted compileall completed without diagnostics.
- This closes focused unit/regression, lint and syntax validation only. Real Linux x86_64 CPU model-backed generation, `.pte` delegate/operator compatibility, Runtime provisioning, Desktop integration and operational acceptance remain unverified.
- Evidence is developer-supplied; the assistant did not execute the commands.

---
## 2026-11-27 — ExecuTorch lint follow-up

- Developer-local focused unittest run passed 37/37 tests and targeted compileall completed without diagnostics.
- Ruff then reported two findings in the ExecuTorch test module (I001 import order and B023 loop-variable binding). Both were corrected without changing test assertions or runtime behavior.
- Correction commit: 673cd96ae523368887ec3bd724088f7a1e137e8d. Rerun of focused unittest, Ruff and compileall against the corrected HEAD is pending; the earlier unittest/compile evidence predates this correction. Real Linux model-backed inference remains unverified.

---
## 2026-11-27 — ExecuTorch Phase-I inference adapter

- Added a source-specific local `.pte` text-generation driver using the upstream ExecuTorch Python LLM Runner bindings in an existing app-managed venv.
- Restricted the adapter to Linux x86_64 CPU, local `model.pte` plus exactly one root-level tokenizer, offline execution, bounded generation/output/deadline and cancellation-safe process cleanup.
- Registered the driver and added source/registry tests. Catalog identities and Desktop UI are unchanged; inventory is now 15 implemented and 15 fail-closed declarations.
- Developer-local unittest, Ruff and compileall remain pending. Real model-backed inference and operational acceptance are unverified; no package/model/Runtime was downloaded or installed.
- Prompt bounds are enforced on UTF-8 byte length; timeout/output-limit failures map to the shared failure taxonomy. Upstream LLM Runner APIs are experimental. Source commits: adapter `395858030a6f5b176421fcd364a83f7d489e5d80`; registry `3d8470515acc1a789a7a66bcd68840d37d27fc7d`, `31c643b2cf5b65a42b1d621fa5abb01dfd4be6a`, `5915736466a1f63a9ad57a979436e33d14914af7` and `28ed526323223c5a8fb757fed3f105052cd0c36`; tokenizer preflight `bad196e640ee93286787a029a8cd3170c1a816d3`, `324a5ca04c79c89b2435f023e860d3e8f7c3f0d6`, `5c0ccfb7f4fe7119c3218f3b42bee226bea004c9` and `6c510f997d12ce01b46eb262fc030dccf75658c2`; tests `34a364b3147dd09dc43cb71a599586fc379ba6b5`, `14951fa5654e80c69d147420c92ce0cdad4ad55f`, `1b65784af2b59936f503942afede5e83c8d08209`, `3cc0165d504142455dca4e7ac75b2cd67a850d36`, `bcc853cc45bb9fd0bd61b7c87866e460899d74de`, `e32e156b49937102bb031fe757a258ee8170475a`, `6b3ed3df0a7e453cfe4cbfe8e3f85018c29a5a75` and `3ed9b52d2fc6a05ba36dbee7a1e12e4a3973f3ec`.

---

## 2026-11-27 — DeepSpeed follow-up corrections

- Corrected all seven test subprocess patches to target the inherited implementation in the Transformers adapter module.
- Made DeepSpeed health checks report a missing executable before host incompatibility when the executable is absent.
- Corrected the registry deferred-count assertion to 16, consistent with 14 implemented drivers across 30 descriptors.
- Developer-reported first focused run (28 passed, 7 errors, 2 failures) was corrected. Follow-up local validation passed: 37/37 unittest tests, targeted Ruff and targeted compileall. Actual Linux CUDA model-backed inference remains unverified. Commits: `53e99a8a9518b499ac127e94754e21ca70727bb4`, `f60354ce1beefd8a70fb31bc14dfc3a059e5dece`, `b7e4a12a6d17a05698e6e2fd01e3745c4fa77f34`.

---

## 2026-11-27 — DeepSpeed test syntax correction

- Replaced invalid starred unpacking of context managers in the DeepSpeed host-mocking helper with a `contextlib.contextmanager` and updated all six call sites.
- Preserved both platform mocks and deterministic cleanup. Source commit: `c9eaabfaf25490cdfe68ef9816b0f04964ff1a23`.
- Developer-local unittest, Ruff and compileall rerun remains pending; no PASS is claimed.

---
## 2026-11-27 — DeepSpeed Phase-I single-GPU CUDA adapter (LOCAL VALIDATION PENDING)

- Added a DeepSpeed text-generation adapter using the documented deepspeed.init_inference() API, tensor parallel size one and kernel injection.
- Restricted support to local Safetensors causal-LM models on Linux x86_64 CUDA and GPT-2/GPT-Neo/GPT-J architectures; remote code, network model lookup, multi-GPU launch and training are not enabled.
- Reused the existing app-managed venv, local Safetensors model preflight and bounded subprocess cleanup; prompts are capped at 8192 tokens and must fit with requested output inside the model context window. Health checks require DeepSpeed/Transformers/Accelerate/PyTorch imports and CUDA availability but do not assert model readiness.
- Registered the adapter, added host-target and runtime regressions, and added Safetensors to the DeepSpeed catalog format metadata without changing the 30 catalog identities or UI.
- Developer-local unittest, Ruff and compileall are pending; no PASS is claimed. Real CUDA model-backed inference remains unverified. No package/model/Runtime provisioning was performed. Inventory: 14 implemented drivers and 16 fail-closed declarations.

---
## 2026-11-27 — TensorRT-LLM focused validation PASS

- Developer-reported focused unittest: 39/39 passed (20 TensorRT-LLM adapter tests plus bundled-registry regressions).
- Targeted Ruff: All checks passed!; targeted compileall: completed without diagnostics.
- This is focused macOS unit/regression, lint and syntax validation only. Real Linux x86_64 CUDA model-backed generation and operational acceptance remain unverified.
- The first run's stale deferred-state assertions and unused import were corrected before this successful rerun. No package, model or Runtime was downloaded or installed.

---

## 2026-11-27 — TensorRT-LLM Phase-I adapter (LOCAL VALIDATION PENDING)

- Added an offline TensorRT-LLM Python LLM API adapter for local safetensors text generation on Linux x86_64 CUDA; current upstream 1.2 uses the PyTorch backend and has removed the legacy TensorRT backend.
- Added strict local model/venv checks, offline loading, remote-code denial, telemetry opt-out, bounded generation/output/deadline and process-group cleanup.
- Registered the adapter and updated both Backend and Desktop catalog format metadata from the removed `tensorrt` format to `safetensors`; added adapter and registry regressions. Catalog identities and UI layout are unchanged.
- Developer-local unittest, Ruff and compileall are pending; no PASS is claimed. No package/model/engine provisioning was performed. Inventory: thirteen implemented drivers and 17 fail-closed declarations.

---

## 2026-11-27 — SGLang focused validation PASS

- Developer-local focused unittest: 31/31 passed.
- Targeted Ruff: all checks passed.
- Targeted compileall: completed without diagnostics.
- The prior timeout-test unawaited-coroutine warning did not recur.
- Real Linux x86_64 CUDA model-backed inference and operational acceptance remain unverified.

---

## 2026-11-27 — SGLang Phase-I offline CUDA adapter

- Added and registered an offline SGLang Engine text-generation driver restricted to local safetensors models on Linux x86_64 CUDA.
- Enforced app-managed venv, local-only model artifacts, trust_remote_code=False, bounded generation/GPU memory/deadline/output and owned process cleanup.
- Added adapter and registry regressions. Developer-local unittest, Ruff and compileall are pending; no PASS is claimed. No package/model provisioning was performed.
- Inventory: twelve implemented drivers and 18 fail-closed declarations across the unchanged 30-engine catalog.

---
## 2026-11-27 — vLLM Phase-I CUDA adapter

- Added and registered a vLLM offline text-generation driver restricted to local safetensors models on Linux x86_64 CUDA. Follow-up hardening maps timeout failures to the shared deadline category and requires an actual integer CUDA device count in health output.
- Enforced app-managed venv, offline local-only loading, trust_remote_code=False, safetensors-only weights, CUDA health probing, bounded generation/GPU memory/deadline and process-group cleanup.
- Added adapter and registry regressions, including timeout/cancellation process cleanup and preservation of an explicitly empty CUDA_VISIBLE_DEVICES mask. Developer-local unittest, Ruff and compileall are pending; no package/model provisioning was performed.
- Inventory: eleven implemented drivers and 19 fail-closed declarations across the unchanged 30-engine catalog.

---
- Transformers focused validation follow-up: 25/25 adapter/registry tests passed locally, Ruff reported All checks passed!, and compileall completed without diagnostics. Model-backed inference and operational acceptance remain unverified.

- Follow-up: health probing now verifies Accelerate, which is required by the adapter's low-memory model-loading path; regression fixture updated. Local validation remains pending.

## 2026-11-27 — Transformers Phase-I CPU adapter

- Added and registered a Transformers causal-LM driver restricted to local safetensors models, text generation and Linux x86_64 CPU.
- Enforced app-managed venv, offline local-only loading, trust_remote_code=False, safetensors-only weights, bounded generation and process cleanup.
- Added adapter and registry regressions; developer-local focused validation passed: 25/25 tests, targeted Ruff clean and targeted compileall clean. No package/model provisioning was performed.
- Inventory: ten implemented drivers and 20 fail-closed declarations across the unchanged 30-engine catalog.

---
## 2026-11-27 — MLC-LLM focused validation PASS

- Developer-local focused unittest: 23/23 passed, zero skipped; targeted Ruff returned All checks passed!; targeted compileall completed without diagnostics.
- This validates adapter/registry unit and regression behavior only. Real model-backed generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain open. No package or model was downloaded or installed.

---
## 2026-11-27 — MLC-LLM focused validation PASS

- Developer-local focused unittest: 23/23 passed, zero skipped; targeted Ruff returned `All checks passed!`; targeted compileall completed without diagnostics.
- This validates adapter/registry unit and regression behavior only. Real model-backed generation, model readiness, Runtime/package provisioning, Desktop integration and operational acceptance remain open. No package or model was downloaded or installed.

---
## 2026-11-27 — MLC-LLM Phase-I adapter

- Added a precompiled-model MLC-LLM adapter for local MLC model directories on Linux x86_64 CPU, using the documented `MLCEngine` Python API and explicit `model_lib`.
- Added app-managed venv, model config/library, offline execution, bounded generation, deadline/cancellation and process cleanup checks.
- Registered MLC-LLM in the unchanged 30-engine registry: nine source-specific drivers implemented, 21 declarations remain deferred.
- Added adapter and registry regression tests. Developer-local unittest, Ruff and compileall are pending; no PASS is claimed. No model compilation, Runtime/package installation or model download was performed.

---
## 2026-11-27 — Piper adapter focused validation PASS

- Developer-local focused unittest: 20/20 passed, zero skipped; targeted Ruff clean; targeted compileall completed without diagnostics. This is source/registry regression evidence only, not real model inference or operational acceptance. No Runtime/model was installed or downloaded.

---
## 2026-11-27 — Piper Phase-I TTS adapter

- Added a source-specific Piper adapter for local ONNX voices on Linux x86_64 CPU, using the documented Piper CLI stdin and WAV output contract.
- Added strict local model/config and executable validation, bounded text/speaker/deadline handling, serialized synthesis, WAV response validation and process cleanup on timeout/cancellation.
- Registered Piper in the shared 30-engine registry; implemented driver count is now eight and deferred declarations are 22.
- Added adapter and registry regression tests. Developer-local unittest, Ruff and compileall are pending; see `docs/history/VALIDATION_LOG.md`. No Runtime, package or voice was downloaded or installed.

---
## 2026-11-27 — Faster-Whisper focused Backend validation confirmed

- Developer-local macOS focused unittest suite passed: 20 tests run, 19 passed, and the opt-in pre-provisioned real-model transcription smoke was skipped because its interpreter/model/audio environment variables were not set.
- Targeted Ruff over the adapter, bundled registry and their tests passed with `All checks passed!`.
- This validates the focused source/regression suite and lint only; model-backed transcription, model readiness, provisioning, Desktop integration and operational acceptance remain open. Details: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Faster-Whisper interpreter isolation and lint corrections

- Tightened the managed interpreter contract: the Python executable must be located directly in a `bin` directory and the corresponding venv must contain a non-symlink `pyvenv.cfg`. This prevents a non-venv interpreter from passing because an unrelated ancestor happens to contain that file.
- Added/retained regression coverage for non-venv interpreter rejection without creating files outside the test's temporary directory.
- Corrected lazy-import ordering in the bundled adapter registry and combined nested unittest context managers to satisfy Ruff.
- Corrected the regression to assert the isolation exception at `_interpreter()` and separately verify that `health_check()` converts it into an unhealthy health result rather than propagating it.
- Developer-local pre-fix evidence: 20 focused tests, 18 passed, one failed because the test expected an exception from `health_check()`, one opt-in real-model smoke skipped; Ruff reported I001 and SIM117. Post-fix unittest and Ruff reruns are pending; no PASS is claimed.
## 2026-11-27 — ONNX Runtime GenAI model-root preflight hardening

- Require `genai_config.json`, `model.onnx` and `tokenizer.json` as root-level model files; nested files no longer satisfy the adapter's model contract.
- Parse the configuration and tokenizer metadata as JSON objects before dispatch, with 4 MiB / 64 MiB read limits.
- Added regression coverage for nested-only artifacts, malformed/non-object JSON and oversized configuration.
- Corrected the bundled adapter declaration comment from 25 to 24 deferred entries.
- Source commits: `2ef0b6dd42d38352f2fdf9d7a3c6e46131b2dcb4`, `1158baf44196ce6c4814af7f824cbe12dac2c342`, `e83fae4c2f6eb9f26ec9d45d845d9dbab2c5130c`, `14f03bff1fa86b9fa5789b86c43a37fb5f034eab`; test commits: `5368e55c0190d068fa6493ed6f98b31eb2aefe00`, `3c785347c1be722e6f7a6cf33f0424218d95a751`, `6bb85e5c80f207816669e1a245c2b016c46f2f6a`.
- Local unittest, Ruff, compileall and model-backed smoke remain pending; no PASS is claimed.

## 2026-11-27 — ONNX Runtime GenAI Phase-I driver

- Added an isolated `onnxruntime-genai` text-generation adapter with a dedicated `onnx-genai` model format.
- Declared only macOS arm64 / CPU based on upstream PyPI wheel evidence; no other host/backend/task is inferred.
- Added model-artifact validation, offline execution, bounded options/output/deadline, serialized generation and process cleanup.
- Registered the driver and added adapter/registry regression tests; corrected registry composition to exclude the deferred catalog declaration for the same runtime ID. The 30-entry Desktop catalog and UI are unchanged.
- Main-branch source commits include `d7f39cfdaba9bc7e1591c9aa34fd3faee9b8f2e5`, `ec896b055bbc698e9e6d0fe58feafcff65a27f86`, `1af5852e0e74c98c522b97bd274310b993c3eacb` and `588bc950ee59cb0003fd8b30da4627080bcb129d`; tests: `0984beebea8c4d5165502ddf5ca40a551751f10c`, `b731ec5e9f26e5ac5728053367ae188dca9c99e1`, `716d8ef9497ff3ffb7fd697d9afb4e14df0f3165`.
- Local tests, Ruff, compileall and real model-backed smoke are pending; no PASS is claimed.

## 2026-11-27 — Phase-I registry admission hardening

- Registry admission now requires `execution_ready` to be an actual boolean.
- Capability, supported-format/task and declared-format/task metadata must be unique tuples of normalized identifiers.
- Deferred declarations require a stable snake-case reason and cannot advertise executable formats, tasks or host targets; implemented adapters cannot carry a deferred reason.
- Added regression tests for invalid implementation states and contradictory/malformed metadata.
- Source commits: `833fc6aa7e84cbc1b8d150d4d1a09ea3c29996b2`, `ddd29b800872e1546b66b688eeb2e3b55f5f2ee5`, `1396479468e2bffa81b7926925eb26413e433667`.
- Test commits: `728edfc900d69dbec0bc71b59ec3afe11080682a`, `d99f0320c5c7e33de9cdc73f6f0da2e04ce17ce7`, `08d68d4246a25139a29921d4eece272d3c4f9241`.
- Local tests, Ruff and compileall have not been run in this environment; no PASS is claimed.

## 2026-11-27 — Phase I adapter-state separation (ADR-123)

- Added a stable `ADAPTER_NOT_IMPLEMENTED` failure category for catalogued projects that do not yet have a concrete inference driver.
- Added explicit `adapter_state` (`implemented` / `deferred`) and `deferred_reason` to registry descriptors.
- Changed the compatibility `execution_state` for deferred declarations to `adapter_not_implemented`; it no longer conflates missing driver implementation with Runtime installation.
- Preserved the five existing source-specific drivers and all 25 fail-closed declarations. No installation, acquisition, Desktop UI or catalog behavior was added.
- Added regression assertions for the 30-entry registry, 25 deferred states, fail-closed resolution and direct invocation.
- Local tests/lint/compile validation have not been run in this environment; no PASS is claimed.



## 2026-11-27 — Add pinned OpenVINO PyPI wheel metadata resolver

Added a read-only resolver for the pinned OpenVINO 2026.4.1, OpenVINO GenAI 2026.4.1.0 and OpenVINO Tokenizers 2026.4.1.0 wheels on macOS arm64 / CPython 3.11–3.14. It validates exact wheel tags, metadata and artifact origins, size bounds and SHA-256 metadata, and rejects missing, ambiguous or yanked wheels. The review endpoint remains non-installable and does not claim a complete dependency closure. Developer-local focused validation subsequently passed: 27/27 Backend tests, targeted Ruff clean and targeted compileall without diagnostics on commit `35c6ef354d3de17f9ddc1ff777577f70e4d23947`. Package byte verification, complete dependency closure, provisioning, activation and real inference remain open. See `docs/history/VALIDATION_LOG.md`.
## 2026-11-27 — Register and validate OpenVINO in the composed runtime adapter set

Developer-local feedback first found that the OpenVINO adapter was imported but omitted from the composition return tuple. Registered it and corrected the deferred declaration count comment in source commit `eea25ad3d7544a7feac244af1ce2bff2528c8517`. The developer then reran the focused suite on checkout `a12bade3f5f16d7d2b816822c3fc569888cc1953`: **16/16 tests passed**, targeted Ruff reported `All checks passed!`, and targeted compileall completed without diagnostics. Focused Backend source validation is PASS; real OpenVINO package/model provisioning, Desktop installation and inference smoke remain open. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Add OpenVINO GenAI CPU text-generation driver

Added a source-specific OpenVINO GenAI driver to the managed inference adapter composition for macOS arm64 CPU. It uses an app-managed Python venv, validates converted OpenVINO IR model artifacts, discovers installed devices through OpenVINO Core, and invokes LLMPipeline through a fixed offline subprocess with bounded inputs/output/deadline and cleanup, extracting text from the current DecodedResults.texts API. It accepts the existing managed inference route's default tuning payload and returns its completion/response contract. Added focused driver and registry tests. Only the OpenVINO model format and text-generation task are enabled; generic ONNX graphs and macOS GPU/NPU are not claimed. Local validation is pending; package/model provisioning, Desktop installation and real inference smoke are separate open gates. Evidence/commands: docs/history/VALIDATION_LOG.md.

---

## 2026-11-27 — Add isolated MLX-LM text-generation driver (FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

Added a source-specific MLX-LM driver and registered it in the managed adapter composition. It requires an app-managed Python venv, runs offline with a fixed Python entrypoint, supports only MLX text generation on macOS arm64 CPU, validates model-directory and generation inputs, bounds output/deadline and model file-count/size with process-group cleanup, and serializes generation to one in-flight process. Added focused driver and registry tests, and synchronized the stale Whisper registry assertions with its existing executable ASR driver. Developer-local focused validation passed: 13/13 tests, targeted Ruff clean and targeted compileall without diagnostics. Real isolated-environment/model smoke remains pending; no package installation or Desktop install action is claimed. Evidence/commands: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Batch 2 direct-upstream release review API: focused Backend validation PASS

Developer-local validation evidence now closes the focused Backend checks for the direct-upstream release review/acquisition API slice: **34/34 unittest tests passed**, targeted `compileall` completed without diagnostics, and the final targeted Ruff rerun reported `All checks passed!`. Ruff's four I001 import-order findings were resolved in three source-only commits: `ca17f9af`, `737176b8` and `50b921a9`. The test and compileall evidence predates those import-only corrections; no behavior changes were included in them. Desktop validation and operational Runtime installation/activation/inference remain separate open gates. Full evidence and scope: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-27 — Batch 2 Runtime Discovery import-order remediation

Developer-local Backend validation reported 34/34 focused tests passing and compileall clean, while Ruff identified four I001 import-order findings in the Runtime Discovery API and its tests. Corrected the API import order and three test-local import blocks directly on `main` (commits `ca17f9af8ad353384801f3a11005695b12e79dbf` and `737176b8b35fa43931f3d5e08977fc0d5a3b0384`). Post-fix Ruff rerun is pending; no complete validation PASS is claimed.

---

## 2026-11-26 — Provenance lint corrections

Corrected Ruff import ordering (I001) and removed the unnecessary quoted forward annotation (UP037) in `runtime_upstream_candidate.py`. Developer reported the focused 8-test suite, compileall and diff-check passing before this style-only correction; final Ruff rerun is pending.

---

## 2026-11-26 — Typed provenance for direct upstream Runtime downloads

Added `UpstreamRuntimeProvenance`, a frozen value object binding exact official repository/release/asset/target metadata to the downloaded byte count and SHA-256 evidence. It preserves the distinction between a publisher-declared digest match and a locally computed digest when the publisher supplies no digest. The deterministic fingerprint is not a signature, and the provenance always remains `upstream_release_metadata_only` / `installable=false`.

The provenance factory also re-opens and re-hashes the downloaded file, verifies its regular-file type and declared size, and rejects a mismatch between on-disk bytes and the download result's digest field.

This does not create a signed UMRP candidate, alter Registry schema, invoke consent or install/extract the archive. Developer reported all 8 focused tests passing, with compileall and diff-check clean before the subsequent Ruff-only correction; final Ruff rerun is pending.

---

## 2026-11-26 — Ollama official release acquisition: Windows x64 source slice (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS; OPERATIONAL ACCEPTANCE PENDING)

Added a source-specific Ollama branch to the existing OfficialGitHubRuntimeAcquirer. It admits only the exact official ollama/ollama repository and the standalone ollama-windows-amd64.zip asset for Windows x86_64. The resolver explicitly rejects macOS, Windows ARM64, OllamaSetup.exe, install scripts, and Ollama GPU-variant archives (ROCm/MLX); the download path repeats the same source/target/asset identity checks before writing bytes. The existing bounded download, restricted HTTPS redirect, exact size, local SHA-256 and publisher SHA-256 verification behavior is reused.

The target choice is grounded in the upstream v0.40.18 release asset list and official Windows documentation: the standalone ZIP is the integration/service package, while the EXE is the interactive installer and GPU variants have separate dependency requirements. The supported MYAGENT slice here is Windows x86_64 CPU only; no NVIDIA/AMD/MLX capability is inferred. macOS upstream publishes multiple distinct package forms and no architecture-specific asset identity in the inspected release metadata, so macOS acquisition remains fail-closed pending a separate app-bundle/DMG distribution contract.

**Important boundary:** this commit implements acquisition only. It does not extract or install the archive, create an UMRP candidate, publish an inactive Registry record, activate or probe a Runtime, add a Desktop acquisition action, or prove real inference. runtime_discovery.py continues to advertise only the already-registered llama.cpp Desktop acquisition action. No Runtime is claimed Installed, Active or Ready.

Source commits: d6992b29f8628fb713d651298d7c7cc45f206e70 (source adapter), b103a1e97ad3117964874180fed8d3825cec547c (focused regression tests), 0cfb64f14a39e081336365dec55d8882985e6cf4 (source formatting), 529f20919feada01b4bf91f4a4a00b1765f4fc72 (test formatting), b86c51f3350d369f2c8ebf6ea60667d60610225b (forged GPU-asset rejection test), ce69ddff7cc0181c2e3a57f034bf7faebf829471 (test formatting).

Developer-local Backend validation is pending. Required commands and exact scope are recorded in docs/history/VALIDATION_LOG.md.

---

## 2026-11-26 — Desktop Whisper acquisition repair validation

- Developer-local macOS focused Flutter tests passed **127/127** on `main` checkout `9961baa16c8bad854c80de38cdb3a9423d64fbe0`.
- Targeted analyzer completed with **83 info-level findings** and no warning/error diagnostics in the supplied output; findings remain in `native_inference_service.dart` and `native_inference_service_test.dart`. The repaired `native_inference_screen.dart` produced no reported diagnostics.
- Repository-root `git diff --check` completed without diagnostics. A Dart format check was not reported.
- This closes focused source-level test validation for the listed tests only. Real signed Runtime installation/activation and model-backed Whisper transcription remain separate open acceptance gates. Full evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Repair Desktop Whisper acquisition source after analyzer report

Reconstructed the damaged Native Inference screen package handoff after developer-local analyzer output identified an unterminated raw regular-expression literal and duplicate method declarations. The repaired flow validates the pinned 40-character revision, presents only downloadable verified Whisper candidates, requires explicit selection of one artifact, submits only that artifact as `whisper_cpp`, and refreshes the managed Whisper inventory after task completion. Existing Hugging Face access review and digest-backed Backend package-task boundaries remain in use.

Source commit: `e2162577033065eef5a5330d1821ad313f596dbe`. The developer had reported 127/127 focused tests passing on the pre-repair checkout, but analyzer failed; formatter, focused tests, analyzer and diff-check must be rerun against the repair before validation can be marked PASS.

---

## 2026-11-26 — Managed Whisper model acquisition handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Hugging Face model detail contract now identifies the exact official `ggerganov/whisper.cpp` repository only when its pinned source metadata declares `automatic_speech_recognition`. It exposes root-level `ggml-*.bin` artifacts with verified source size and SHA-256/Git SHA-1 metadata; unrelated repositories and nested lookalike files do not become Whisper packages. Desktop now lets the user explicitly choose one verified artifact, sends only that file through the existing `whisper_cpp` package task, and refreshes the managed Whisper inventory after digest-verified completion.

No new downloader, model store, Runtime installer, or implicit model choice was added. The existing pinned revision, Hugging Face metadata review, gated-access check, explicit download action, digest verification and managed completion marker remain in force.

Source commits: `7fbbb60b1ac6d526712588d8af8066c8cfc991f5`, `fcf63cb7445c392f836dff13cc5a5206ca30454e`, `ee18f04a878702cad68799d32db444802fc686c6`, `876332409d62ee4eb1fdf62cfd6a3aff92d82989`, `31a386822de2f1e9ca6930734e173d2feaf5c373`, `8a9935cf01a3e72fc7ca63e054fd86ee60b6840d`, `85784f79a657e606aa63d0edaac6888e40b843e8`, `9850e8862483396ddf7b8a0b84b751d0e17dac2c`, `1cd441846bfde9ee76159f493d9d281d29f9cd1f`, `2c1ce7d2e93a4912981f29b63641ae9053f37a81`, `08b2d72c8ca25ac2dd12c1c5cb8d716ecf780246`, `93d42ccc77d5f1a57e532ca792827157e17a3ad8`.

Developer-local Backend/Dart formatting, tests, analyzer and root diff-check are pending. Real model-backed ASR remains a separate operational acceptance gate.
## 2026-11-26 — Managed Runtime candidate review UI: focused Desktop validation PASS

- Developer-local macOS validation on `main` HEAD `cf2d6f6a761f58b308dcdcf20f69953fbf069d32`: focused Flutter regression suite **passed 128/128 tests**; targeted `flutter analyze` reported **No issues found** across 4 items; repository `git diff --check` completed without diagnostics.
- The six analyzer findings previously reported for `native_inference_screen.dart` are cleared in the analyzed scope.
- A standalone Dart format check was not reported and is not claimed. Real signed Runtime installation/activation and model-backed transcription remain open; the Whisper acquisition handoff is source-committed but awaits local validation.
- Full commands and evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Restore managed Runtime candidate review entry point

- Reconnected the existing source-aware signed Runtime candidate review method to the Native Inference screen. The action appears only when the selected model's compatibility result is installable; status and errors are now visible.
- Preserved the existing explicit approval/decline/defer, signed-candidate verification, install-operation tracking and separate activation lifecycle. No Backend trust or installer API changed.
- Removed the inert `_generating` tuning flag, braced the credential-refresh mounted guard, and corrected local-folder description interpolation.
- Source commits: `954c962a6f9e595c7993887c1ada5603a326e9b6`, `6b3c69aed6596e9a18e60b22c30212311195199a`.
- **Local validation pending:** targeted Dart formatting, focused Flutter tests and analyzer. The prior 6 analyzer findings are not considered resolved until the developer reruns the analyzer on this source.

---

## 2026-11-26 — Desktop Whisper focused validation report

- Developer-local macOS run on source HEAD `0a6078ec98f1bddf02d24579b1f9873a750bbc46`: the focused Flutter test command for `managed_whisper_asr_section_test.dart`, `native_inference_whisper_service_test.dart` and `native_inference_service_test.dart` **passed 125/125**.
- The corresponding targeted `flutter analyze` completed with **6 findings** (3 warnings and 3 info): two unused runtime-consent fields, one unused runtime-candidate review method, a field that could be final, an if statement needing braces, and string concatenation that should use interpolation. Analyzer-clean status is not claimed; these should be reviewed in a separate cleanup batch.
- Real Runtime installation/activation, Whisper model acquisition handoff, model-backed transcription smoke and Windows support remain unvalidated/open.
- Full developer-provided commands and evidence: `docs/history/DESKTOP_WHISPER_VALIDATION_2026-11-26.md`.

---

## 2026-11-26 — Whisper multipart test transport correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The transcription service correctly sends an `http.MultipartRequest` through `Client.send()`. The test previously used `MockClient`, whose handler receives a flattened `http.Request` after streaming, so asserting the original multipart type was invalid. Replaced that test transport with a focused `BaseClient` capture that inspects the multipart request before serialization while returning the expected streamed API response. Commit: `1b7e5db97d4a65d61ef037c2510e2de8b14cf369`. Local Flutter rerun remains pending; no PASS is claimed.

---

## 2026-11-26 — Whisper Desktop validation fixes (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Corrected the audio picker to use the `file_picker` v12 single-file API (`FilePicker.pickFile()`), matching the pinned dependency and existing Desktop usage.
- Initialized the native local-backend authentication channel in the Whisper service tests and asserted the bearer header for both inventory and multipart transcription requests.
- Developer-local validation reported two service-test failures caused by missing test authentication setup and one analyzer error from the removed `FilePicker.platform` API. The source fixes are committed; the focused rerun is still required. Existing analyzer warnings/info outside these fixes are not claimed resolved.
- Source commits: `5668d778db8f76ef557cebb31b94e41bd332295b`, `4c1399d0b74ec3dc4542ef6e66769e16b4399b90`, `642171bef2b3041cfcf15dfa6a1cd49c003867b5`.

---

## 2026-11-26 — Managed whisper.cpp Desktop ASR workflow (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Desktop Native Inference now has a dedicated Whisper ASR section backed by the existing authenticated Backend API and NativeInferenceService: verified model inventory refresh, explicit model/audio selection, exact active-Runtime gating, transcription dispatch and transcript/error rendering. It reuses existing UMRP Runtime activation and introduces no parallel installer or model store. At the time of this entry, the panel used only already-managed models; the later 2026-11-26 acquisition handoff entry supersedes that limitation with explicit verified GGML artifact selection and managed download.

Scope is the Desktop interaction layer only. Flutter format, focused widget tests, analyzer and real model-backed transcription smoke require developer-local validation. The Runtime's currently declared host remains macOS 15+ arm64 CPU.

---

## 2026-11-26 — whisper.cpp focused validation PASS

Developer-local macOS evidence on `main` through `7724182081005258b47ae250e35e8a5eb6674d95`: targeted Ruff passed (`All checks passed!`) and the focused unittest group passed **28/28**. The immediately preceding run also passed targeted compileall and root `git diff --check`. This closes the source-driver focused validation only; authenticated ASR dispatch, managed `.bin` model lifecycle, Runtime installation/activation and real transcription smoke remain outstanding. See `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — whisper.cpp lint correction

- Marked the adapter's immutable audio-suffix allowlist as `ClassVar[frozenset[str]]` to satisfy Ruff `RUF012` without changing runtime behavior.
- Developer-local focused tests passed **28/28** before this lint-only correction; compileall and root `git diff --check` passed. Ruff found one issue, corrected in commit `79cab3b8585fe791d7e279deae827eae6baf0d77` on `main`.
- Post-correction Ruff and focused test rerun are pending; no full Batch 2 or real runtime smoke is claimed.

---

## 2026-11-26 — Batch 2 first whisper.cpp ASR driver slice

- Added `WhisperCppManagedRuntimeInferenceAdapter` with a fixed-argument local CLI execution contract, bounded model/audio/result sizes, JSON response validation, bounded deadline, process-group cleanup and runtime version health probe.
- Registered the source-specific driver in the existing managed adapter registry. It supports only the explicit `whisper` + `automatic_speech_recognition` format/task contract and the currently pinned macOS arm64 CPU target.
- Kept Registry execution fail-closed (`execution_ready=False`) until authenticated ASR API dispatch, app-owned audio staging, managed Whisper model inventory/acquisition and exact active Runtime lease integration are complete.
- Added focused unit tests for the declared task/host, fixed CLI invocation, output parsing, invalid audio/model input and health probe.
- **Validation:** pending developer-local execution; no PASS or real ASR smoke is claimed.

---

## 2026-11-26 — Native inference Batch 1 shared lifecycle contract

- Added common adapter health and readiness result types, bounded registry health inspection and exact readiness evaluation. Runtime readiness is explicitly separate from model-specific readiness.
- Added stable adapter resolution/failure categories and reason-preserving resolution methods while retaining legacy `resolve()` behavior.
- Added a shared 1–1800 second deadline wrapper. Generic managed and managed Ollama generation accept optional `timeout_seconds` (default 600) and return HTTP 504 / `DEADLINE_EXCEEDED` on expiry.
- Preserved cancellation propagation so llama.cpp and other drivers can clean up owned work. Added a bounded llama.cpp version probe and an Ollama loopback health probe that does not start the service.
- Added focused tests for deadlines, caller cancellation, health/readiness separation, missing health probes, stable resolution reasons and Ollama deadline handling.
- **Validation:** developer-local macOS focused validation PASS against source HEAD `3f7c750abc6e719366514b009576a357a9e7fd4b`: 129 unittest tests passed; targeted Ruff reported `All checks passed!`; targeted compileall and repository-root `git diff --check` completed without diagnostics. Real runtime smoke and Windows execution remain unvalidated. Full evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Ollama managed native driver focused validation PASS

- Developer-local macOS validation passed on `main` HEAD `54592f873d87860024fbe0daa540486ca74eacf2`: targeted Ruff clean; the 10-module focused Backend unittest suite passed **156/156**; targeted compileall and repository-root `git diff --check` passed.
- The suite covers Ollama process lifecycle, symlinked-parent executable resolution, managed generation and API contracts, release composition, runtime activation and native inference regressions.
- This is source-level focused validation only. Real Ollama installation, signed acquisition, activation/recovery provisioning, model availability and live inference smoke remain unverified; Windows is not validated.
- Full commands and evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-26 — First source-specific bundled driver: Ollama (FOCUSED LOCAL VALIDATION PASS; OPERATIONAL SMOKE PENDING)

- Replaced Ollama's deferred declaration in app composition with a real source-specific native driver while keeping the existing single managed adapter registry.
- Added a MYAGENT-owned `ollama serve` process supervisor: fixed argv, filtered environment, loopback-only ephemeral port, bounded API version readiness check, exact active Runtime version binding, request concurrency limit, cancellation propagation and Backend shutdown cleanup.
- Added authenticated `POST /api/v1/native-inference/ollama/generate-managed`. It requires an active Ollama Runtime, exact host-target resolution and an execution lease. The model identifier is a validated Ollama tag; the adapter confirms it already exists in local model inventory and rejects cloud tags. It never pulls a model.
- Added host declarations for macOS 14+ arm64 (CPU/Metal) and x86_64 (CPU), plus Windows 10 22H2+ x86_64 (CPU). No other accelerator or task support is claimed.
- Release composition can select `MYAGENT_PRIMARY_RUNTIME_ID=ollama` before startup; default remains llama.cpp-cli.
- Ollama vision/embeddings, source release acquisition, installer/dependency closure, Desktop selection wiring and real local smoke remain open. No runtime, package, dependency or model was downloaded or installed.

Focused developer-local macOS source validation passed (Ollama-specific suite: 156 tests; subsequent Batch 1 regression suite: 129 tests; targeted Ruff, compileall and root diff-check passed). Real installed-runtime smoke, model availability, acquisition/activation integration and Windows execution remain pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-26 — Bundled adapter declaration registry local validation PASS

Developer-provided macOS validation against `ab3b2782575eca252369bd6cbbaf6275c13f100b` (`main`): **16/16 focused Backend tests passed**, targeted Ruff passed, compileall completed without diagnostics, the Desktop runtime catalog parsed as valid JSON, and root `git diff --check` passed. This validates the registry/declaration slice only; the 29 non-llama.cpp records remain non-executable declarations. No driver execution, Windows validation, installation or real inference is claimed.

## 2026-11-26 — Separate adapter metadata from implemented support

The deferred 29 project records now expose catalog formats/tasks only as declared metadata. The descriptor keeps implemented supported formats/tasks empty, the adapters return false from supports(), and registry resolution excludes them. This avoids presenting upstream catalog metadata as implemented runtime capability. Focused local validation remains pending.

## 2026-11-26 — Clarify deferred adapter metadata boundaries

The 29 project entries expose catalog formats/tasks only as declared metadata. They do not claim supported formats/tasks; supports() returns false and generation resolution excludes them until concrete native drivers and tests exist. No host compatibility or runtime readiness is claimed.

## 2026-11-26 — Register 29 deferred bundled runtime adapter declarations

Added app-owned registry declarations for the 29 non-llama.cpp projects in the fixed 30-entry Bundled inference catalog. Each declaration has a stable runtime ID, official upstream repository and the catalog's currently declared model formats/tasks. The Desktop catalog maps all 29 cards to those IDs. Adapter descriptors distinguish requires_installation_and_driver from the existing llama.cpp-cli driver; deferred adapters cannot be resolved for generation and return a stable fail-closed error if called directly. No host support, installability or executable availability is inferred. No download or installation is performed.

Source commits: d5e9ba8, 188f458, 707e90e, 24a4d5a, d67dd64, bd45929. Local validation pending.

## 2026-11-26 — Batch 1 native adapter host-target registry validation (DEVELOPER LOCAL PASS)

Developer-provided macOS validation against `main` HEAD `0b2fba0029d6740e90ecb94fac80696aa58199b1`:
- Focused unittest: **10 passed**.
- Targeted Ruff: **All checks passed**.
- Targeted compileall: **PASS**, no diagnostics.
- Root `git diff --check`: **PASS**, no diagnostics.

This validates only the host-target registry slice. It does not establish Windows host validation or close Batch 1; lifecycle health/readiness, failure taxonomy and cancellation remain subsequent work.

---
## 2026-11-26 — Batch 1 native adapter host-target registry foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added the typed exact native host tuple `(OS, architecture, ABI, backend)` to the managed inference adapter contract.
- Trusted adapter registration rejects malformed or duplicate host target declarations; descriptors expose only adapter-declared targets.
- Added exact `resolve_for_host()` matching across runtime identity, model format, task and host tuple. Missing declarations and mismatches fail closed.
- Preserved the existing `resolve()` behavior and llama.cpp adapter registration. No new runtime was registered and no platform support was inferred.
- Local developer validation remains pending; no test, analyzer or diff-check PASS is claimed.

Source commits: `f70f28dae37e8afe7862c4aa13641b4b9bc9cc44`, `4110678c6e0cde3492c77264ee20a5636c0d039d`, `647036b3c10246712e1003b25108db585c2da025`.

---
## 2026-11-26 — Define native adapter architecture for 30 bundled inference projects

- Added ADR-121 and the Native Inference Engine Contract extension for Windows + macOS native-local adapter implementation.
- Confirmed the Desktop catalog contains 30 upstream project identities while only `llama.cpp-cli` is currently registered as a managed inference adapter; the remaining 29 are not represented as implemented or ready.
- Established per-runtime host gating, trusted app-owned adapter identities, native process/in-process execution, capability and task separation, bounded lifecycle/cancellation, and preservation of the signed Runtime package/consent/install/activation boundaries.
- Added `docs/roadmap/BUNDLED_INFERENCE_ADAPTERS.md` with implementation batches and per-adapter acceptance gates.
- This is an architecture/documentation batch only. No new runtime adapter, installer, executable or inference capability was implemented. Developer-local tests were not run and no validation PASS is claimed.

---
## 2026-11-26 — Remove Signed Runtime Extensions Desktop panel

- Removed the standalone Signed Runtime Extensions ZIP package review, capability grants and revocation panel from the Desktop Native Inference screen.
- Deleted `desktop/lib/screens/runtime_extension_consent_section.dart` and removed its import/invocation from `native_inference_screen.dart`.
- Preserved the adjacent Divider and the separate UMRPM signed Runtime candidate review / approval / installation UI.
- Backend Extension trust, consent APIs/state, contracts and the existing Runtime Extension lifecycle were not changed.
- Developer-local focused test passed: `flutter test test/managed_runtime_inference_section_test.dart` (**3/3**). Root `git diff --check` passed.
- Targeted analyzer reported 3 warnings and 3 info-level lints; it is not claimed as clean. The warnings identify two unused Runtime consent fields and an unreferenced candidate-review method in `native_inference_screen.dart`.
- Source commits: `e9315f11f35733a663b09a8a2c562be7bcba3192` (screen), `7c81315f480b116e89f56c1c2019169174c58f22` (widget deletion).

## 2026-11-26 — Validate Bundled Runtime catalog loading correction

- Developer-local macOS validation against main source HEAD `380c7b180081291222d4891b03cabfc8c735517d`: service and widget tests passed, 6 total.
- Targeted Flutter analyzer passed with no issues across the catalog service, Bundled engines widget and both test files.
- `git diff --check` passed without diagnostics.
- Dart formatting was not included in the supplied output and is not claimed.
- This validation supersedes the PENDING status recorded for the catalog-loading/widget-test correction. It does not imply a full-project test or analyzer pass.

## 2026-11-26 — Isolate Bundled Runtime catalog loading from widget tests

- Extracted JSON asset loading and strict 30-entry schema validation into `RuntimeEngineCatalog`.
- Injected the catalog loader into `BundledInferenceEnginesSection`, retaining the production asset loader as the default.
- Updated widget tests to load the actual catalog once per test suite and inject the immutable parsed result into each widget instance.
- Added service tests for the packaged asset's 30 unique identities, exact llama.cpp managed mapping, non-installable catalog entries and malformed-document rejection.
- Developer-reported previous attempt: first widget test passed, three later tests could not observe the GridView; analyzer reported 3 warnings and 3 info-level lints; `git diff --check` passed. Revalidation after this correction is pending.
- Source commits: `b2a1566418dc642d6c6502469ed2c29186ff9f2f`, `d5054f377c884fd3c7406d404eec963dc8c84fc3`, `4b1427a6639bfe222163857293b0b6140698c4cf`, `f4c2b040e2431d4c90c6e555f0bbd5e7f3409a37`.

## 2026-11-26 — Fix Bundled Runtime widget-test synchronization

- Replaced `pumpAndSettle()` in the fixed-catalog widget tests with a bounded helper that waits for the catalog GridView to appear.
- This addresses timeouts caused by the section's indeterminate loading indicator continuously scheduling animation frames; production UI and loading behavior are unchanged.
- Developer-reported pre-fix run: 1 widget test passed, 3 timed out at `pumpAndSettle()`; `git diff --check` completed without diagnostics. Post-fix local validation remains pending.
- Source commit: `90d9519541d3f05634d6a7bf8ebbd121bfe42941`.


## 2026-11-26 — Move 30 official Runtime identities into Bundled inference engines

- Added the fixed 30-entry official Runtime identity catalog as a Desktop asset and registered it in `pubspec.yaml`.
- Reworked Bundled inference engines to render all 30 cards without a model-scoped search. Cards show Installed only for an exact managed Registry ID mapping; the current explicit mapping is `llama.cpp-cli` for llama.cpp.
- Every not-installed card shows an Install button. It is disabled until a source-specific managed installer is available; the llama.cpp upstream action remains acquisition-only and is not exposed as Install.
- Removed the Discovery Runtime Desktop section, its search/acquisition UI handoff, widget and obsolete widget test. Kept model compatibility, managed consent/installation/activation flows and Backend discovery APIs/contracts.
- Added widget regression coverage for the 30-card catalog, exact Registry matching, active state and disabled Install action.

Source commits: catalog `4028fc8142b964946345e52a85500ce32b1c099b`; asset registration `8172a3a9614dd7452f872dea33ea74efc47e82b0`; UI `7eb2a092da506869dc3d86e0165194194735c85c`; tests `e428d3f9639697f6d06b02c2fa4aa10c74d22f4a`; screen cleanup `b84d11c31ec55598022aaa07135652b6f774ae06`, `c5795cc1636c608e9a1690a94768b0f46227ed7a`; Discovery UI deletion `d9b77dc2c53393987c6b5d9df98ed75f25a7e498`, `712667cd66a73cbe2a20e0ba77d9509517564177`.

**Validation: PENDING.** Developer-local Flutter format, focused widget tests, targeted analyzer and root `git diff --check` are required. No local PASS is claimed.

## 2026-11-25 — Runtime Discovery expanded to 30 official upstream engines (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Expanded the existing app-owned `runtime_discovery_catalog.json` from 9 to 30 curated upstream Runtime project identities. Coverage now spans LLM execution, general model frameworks, ONNX, diffusion/image/video, speech, edge/mobile, serving and distributed inference. The existing model-scoped discovery API now defaults to and permits 30 results; the Desktop client requests 30; Backend and Desktop regressions assert the 30-entry catalog/grid. No new discovery architecture or parallel installer was introduced.

**Important lifecycle boundary:** all 30 records are official-project identity allowlist entries, not proof of release-artifact authenticity, host compatibility, installability or inference readiness. Only the pre-existing `ggml-org/llama.cpp` direct-acquisition adapter remains registered. The other 29 entries are displayed as discovery-only until their source-specific distribution adapters are connected to the existing managed consent/installer/Registry/lifecycle path. No Runtime installation behavior changed.

Source commits: catalog `674b10fa4c03ed93586d451e539241c7be8ca2d5`; Backend limit/service `20f5af4d61a70fbde132b3b3383feaccd7c12676`, `9aac3f8aca4fe30b5668eff99169a7f7b1837c92`, `b6205e6e604c596c2bf42ca6f8211af02336c9c9`; Desktop request `0e83085f1e5ac41020c18f9fff9aeefd1f561f03`; Backend regression `3f9a31ee058eb708cb372e6510fbd27b514bc03a`, follow-up `414c366e8d3fd95aa52c1b9f165bafa073acac4f`; Desktop grid regression `dd55a40c050541e38dacfa9cbf1093179d153346`; Desktop service regression `aaf493833600726ccd8577ef0205b8e789d446f4`; contract `c0afea7054e385a079dee309b14c46f723625f1e`; ADR `29b84fc1f792fe5ccad8c3b0ce744b57d283c40f`.

**Validation: PENDING on developer macOS.** Run the focused Backend Ruff/pytest/compileall commands, Desktop formatter/widget/service tests/analyzer and root `git diff --check` recorded in `docs/history/VALIDATION_LOG.md`. No local PASS is claimed.
## 2026-11-25 — Show official Runtime Discovery engines in a card grid

- Updated the existing Discovery Runtime section to render all source-verified official upstream Runtime records in a responsive card grid modeled on the Bundled inference engines cards.
- The grid displays upstream name, publisher, description, supported formats/tasks and the existing acquisition state. The llama.cpp download action remains available only when the existing Backend record explicitly reports acquisition support and still requires the existing consent dialog.
- Unverified community results and Runtime Extension descriptors remain visible in their separate discovery list; they are not promoted into the official grid.
- No Backend catalog, trust, compatibility, acquisition, installation or activation behavior changed.
- Added a widget regression covering the verified-only grid and retention of non-official discovery results. Developer-local Flutter tests/analyzer/format and root diff-check are pending.

## 2026-11-25 — Batch 06 integration validation passed

- Developer-local focused integration suite: **36 passed in 0.79s** across Debug acceptance, Release acceptance/preflight, Activation composition, and Backend lifespan tests.
- Targeted compileall and Ruff passed; root `git diff --check` passed.
- Operational Batch 06 acceptance remains open pending real signed Development trust/artifacts, acquisition/install, live probes, activation/recovery/rollback, and managed inference.

## 2026-11-25 — Batch 06 Debug rollback identity validation passed

- Developer-local Ruff check passed.
- Focused Batch 06 Debug acceptance tests passed: 10/10.
- Python compileall passed.
- The latest post-pull `git diff --check` remains to be rerun; the previous run passed before the fixture-only correction.
- This is focused harness validation, not real signed Runtime acquisition, installation, activation/recovery or managed inference acceptance.

## 2026-11-25 — Correct Batch 06 rollback identity test fixture

- Fixed two regression-test assertions that incorrectly referenced `self._Controller`; they now reference the module-level `_Controller` fixture class.
- Developer validation before this correction: Ruff, compileall and root diff-check passed; focused pytest reported 1 failed / 9 passed due solely to the fixture reference error.
- Correction commit: `edaa9ba0e37de41060660e05fd2f5cce50cc5cac`.
- Focused pytest and all validation commands must be rerun locally against the corrected commit; no post-fix PASS is claimed.

## 2026-11-25 — Strengthen Batch 06 Debug rollback identity verification

- Replaced the Debug acceptance harness's Runtime ID/version-only rollback comparison with a full installed `RuntimeRecord` identity comparison, including target, package digest, signed Manifest sequence/digest, candidate fingerprint, package directory and entrypoint.
- Extended the fresh Backend process recovery evidence to return the same exact active artifact identity, so the post-restart comparison no longer accepts a different artifact with the same Runtime ID/version.
- Added a regression where rollback retains the same ID/version but changes package digest and candidate fingerprint; the acceptance harness now rejects this false positive.
- Source commits: `1337c6ba8a14b80ce23982348c80a4fa3038fab5`, `b44ba53c83903684d55096cecf7ce3615271480d`, `c43de362968dfdebde2d2e6a75c260dba1035066`.
- Developer-local Ruff, focused pytest, compileall and root diff-check are pending. No validation PASS is claimed. The Debug harness still requires a genuine external Development trust config and explicitly provisioned replay checkpoint.

## 2026-11-25 — Add typed durable Runtime Extension model-adapter binding

- Added `RuntimeExtensionModelAdapterBinding` to the existing `RuntimeExtensionStateStore`, separate from custom-protocol bindings.
- Bound each record to exact Runtime candidate identity (including `candidate_fingerprint`), signed Extension identity, immutable ZIP package SHA-256, ABI, model format and task.
- Require an active Runtime record, matching signed declaration/support matrix and durable `inference.model_adapter` grant; capability/Extension revocation blocks new bindings.
- Added schema-v1 in-memory migration to schema v2, preserving existing protocol binding records.
- Added focused regression tests for persistence, authorization, candidate/declaration mismatch, inactive Runtime and migration.
- Source/test commits are listed in `docs/history/VALIDATION_LOG.md`. Developer-local Ruff, pytest, compileall and diff-check remain pending. No API binding or managed inference execution is claimed.

## 2026-11-25 — Recheck ADR-119 whitespace correction

- Developer confirmed the root `git diff --check 33d17882d276788a6653a43cd51c6e2f957c25c1..HEAD` completes without diagnostics after fast-forwarding to `356625a84c74299582609a13c8b7204466f83a34`.
- Local runtime/application data under `backend/data/` and `data/` remains uncommitted and intentionally untouched.

## 2026-11-25 — Define host-mediated Runtime Extension model-adapter ABI

- Added ADR-119 and the normative two-phase `prepare` / `finalize` contract for the signed `inference.model_adapter` capability.
- The Extension is explicitly a bounded pre/post-processing component around an existing trusted app-owned inference driver, not a native Runtime engine or process executor.
- Defined exact active Runtime candidate binding, separate model-adapter authorization, repeated consent/revocation/signature/digest checks, request-wide limits and activation lifecycle synchronization.
- Documentation-only batch. No production execution code, tests, or E2E behavior changed; developer-local validation remains pending.

## 2026-11-25 — Add signed Runtime Extension model-adapter capability

- Added the optional signed `model_adapter` declaration with ABI `myagent-model-adapter/1` and bounded supported-format/task lists; existing Extension Manifest v1 packages remain compatible.
- Added separate `inference.model_adapter` consent and Desktop review display; it is not conflated with `inference.custom_protocol`.
- Added Backend parser/API regression coverage, including approval persistence for the model-adapter package. This slice validates and records the declaration/grant only. Managed generation dispatch, Runtime binding and model execution remain pending; no new execution path is claimed.
- Source commits: `f9bf80e586efd7645321e18dc4730a4203d712c5`, `a962887e67d01d13e29d28af373cef2dbd12d7ea`, `7079824bdb4d5281dd69181fcea68dabfe2a2dfc`.
- Developer-reported macOS focused validation: Backend Ruff PASS, 61 focused pytest cases PASS, compileall PASS; Desktop Native Inference service tests 115/115 PASS; root git diff --check PASS. Targeted Flutter analyzer reported 73 info-level lints; exit status was not separately captured. A real managed Extension adapter invocation remains unimplemented.

## 2026-11-25 — Persist approved Runtime Extension packages by SHA-256

- Added a private immutable content-addressed store for exact signed Extension ZIP archives, written only after explicit approval of a supported capability (`inference.custom_protocol` or `inference.model_adapter`).
- Added digest-based bind/dispatch while retaining legacy package-base64 requests.
- Each use verifies the stored archive digest and re-runs signature, module-integrity, consent and revocation checks.
- Added store/API regression tests and updated ADR-114 plus the package-store contract.
- Source commits: `00d85dd184375a0c813d993c3f7acc32c2567f47`, `8dde1b158ecc03ad5083a4ea99d664d77ab975f3`, `9218c3d852d3e6b4bc0cceafe1026f3e55601970`.
- Developer reported Ruff PASS, 49 focused pytest cases PASS, and compileall PASS on macOS. Initial diff-check caught one extra blank line at EOF; corrected in a follow-up commit, with final diff-check rerun pending.

## 2026-11-25 — Debug local Backend Runtime trust handoff (SOURCE COMMITTED; MAC VALIDATION PENDING)

The local launcher previously started Uvicorn without binding the selected app bundle version and without consuming the documented external Development acquisition-config path. It now reads `CFBundleShortVersionString` from the exact selected `desktop.app`, and optionally accepts `MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH` through the existing Batch 06 bounded loader. The loader requires an external, regular, non-symlink file, strict bounded JSON, a valid acquisition schema and a `myagent-debug-*` Trust Domain; the config must also remain outside the selected app bundle. The launcher sets `MYAGENT_RUNTIME_DEBUG_MODE=1` and passes only the validated public trust document. With no explicit path, it clears inherited acquisition/debug variables and remains fail-closed. It never creates replay state or generates trust keys.

Source commits: loader `ff789263129ef6ad3ee0989eff0ed61feaa30403`; regression `c99af93cd0b1b6ade8177a728746889866cd7d42`; launcher `34369773dfe869ceb4326f650fe927963d402a0b`; shell escaping correction `572a39093ec1520b40d8cf932ffa412dfdbe8535`; final launcher correction `71c8261fb4be5f4962796cba091d50040d44280b`.

**Validation status: PENDING on developer macOS.** No config, key, manifest, artifact, replay checkpoint, installation, activation or inference was created by this source change. T6 remains OPEN. The developer must supply a real Development public trust config and keep its matching private signing key outside the repository/app bundle, then explicitly provision the sequence-zero replay checkpoint using the existing harness. See the Native Inference Runtime Checklist.

## 2026-11-25 — Native macOS arm64 CPU llama.cpp archive created

- Developer-reported native CMake configure, all **331/331** Ninja steps and CMake install succeeded; all enabled tools and helper libraries were installed.
- Builder created a 77-entry TAR.GZ (22,490,805 bytes; unpacked 66,528,009 bytes) for `darwin/arm64/metal`, with `bin/llama-cli` entrypoint.
- Builder-reported SHA-256: `fccead52c56ee345ef37e345bcfb9ba63b77bc98ca231a53e8a3568ebc81e958`.
- Independent audit, independently captured digest, extraction and CLI version/help smoke checks remain pending. This is not runtime trust or release approval.

## 2026-11-25 — llama.cpp builder unit tests pass on macOS

- Developer reported all 5 focused builder tests passing after normalizing temporary paths with `Path.resolve()`.
- Real native macOS arm64 CPU build, archive audit, digest capture and CLI smoke checks are still pending.
- No runtime trust or T6 operational acceptance is implied.

## 2026-11-25 — Make llama.cpp builder test path assertion macOS-portable

- Developer-reported focused test result on the previous revision: 4 passed, 1 failed because macOS exposes the same temporary directory through `/private/var/...` and `/var/...` path spellings.
- Changed the test to compare resolved `Path` values rather than raw path strings.
- Test commit: `416e1f46ef579a44c564fc0c1858bac41b3dd459`.
- Updated test has not yet been rerun locally; native build, archive and audit remain pending.

## 2026-11-25 — Build all enabled llama.cpp tools before install

- The second native build passed all 277 Ninja steps but install failed because the enabled Tools tree expected the unbuilt `libllama-batched-bench-impl.dylib`. The preceding five focused unit tests passed; no archive/audit/digest/CLI smoke output was produced.
- Updated the builder to build the complete default target set with Tests and Examples disabled and Tools/Server enabled, so every enabled tool install dependency is built before CMake install.
- Added regression coverage for the unrestricted build and explicit build-scope report; clarified the runbook.
- Commits: builder `44428518e5c04c73d265f2316e9e77c0e216ecec`; test `3f2d22a6709f0718d6255ccf95cef33f826b7d6e`; runbook `9caf7dd13350d07e1c3c1940b18b313c0c9dc2b8`; validation record `13ecfbb4b1d8e291ca3e55041929bb4b633b978a`.
- Local validation of this latest correction is pending. No build or release PASS is claimed.

## 2026-11-25 — Fix llama.cpp native build install configuration

- Disabled optional examples and explicitly enabled tools in the native llama.cpp CMake configuration. The builder builds `llama-cli` and `llama-server`; CMake install no longer expects unbuilt example executables such as `llama-batched`.
- Added regression assertions for the CMake flags and emitted build report.
- Updated the native macOS runbook to use a fresh build/output path after a partial failed build and to set the Backend import path explicitly.
- Developer-reported previous native build compiled and linked all 277 Ninja steps, then failed during install because `llama-batched` had not been built. No archive/audit/digest/CLI smoke evidence exists.
- Source commits: builder `62e528d8bc8c5ae5ac4163c678ebfcbd334345f6`; test `fa897cc4e31f70aacaf373090620868ab5e90748`; runbook `9bf17e066926e4a7c4b8d0bab7b530cc100952ba`.
- Local focused tests and a fresh native rebuild are pending. No validation PASS or release approval is claimed.

## 2026-11-24 — T5 Desktop native-only discovery regression correction

- Removed stale Homebrew/package-manager wording from Runtime Discovery cards. Catalog records are discovery-only and cannot authorize installation; managed installation remains gated by a trusted signed UMRP v2 candidate and explicit consent.
- Updated widget regressions to assert source-specific discovery-only explanations and the absence of an Extension install action, replacing obsolete “Install unavailable” text expectations.
- Developer-reported pre-correction validation: Native Inference service tests **115 PASS**; Discovery widget tests **2 FAIL** due to stale text assertions; analyzer reported **82 info-level findings** and no warning/error diagnostics in the supplied output (exit code not captured).
- Source commits: UI `b05619909d0a3db58d67b91f8287868bf6f23296`; tests `9be3dbd3893f0862a81e8d59a320ae4ce5d99924`. Post-correction local revalidation is pending.

## 2026-11-24 — T5 source-aware exact signed Candidate binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Candidate review now accepts the exact Unified Model Inventory source selector and reuses the T3 compatibility boundary; no client path or package metadata is accepted.
- Review sessions are created only for exact signed-catalog candidate identities matching manifest sequence/digest, runtime ID/version/target/fingerprint and both installable + registered adapter facts; the exact model source selector/task is retained server-side and rechecked at approval time.
- Desktop sends and verifies source kind/model/revision/artifact/task; stale source responses and approval scopes are rejected.
- Added Backend API and Desktop service regressions for exact source binding, non-installable candidates, source drift, invalid selectors and decision-time model compatibility and signed Manifest identity drift.
- Reused existing signed Manifest v2, dependency closure, probe policy, one-time consent and UMRP install lifecycle. Extension discovery remains unverified until real publisher signatures and release trust are provisioned; Ollama daemon payloads remain non-installable through managed UMRP.
- Source commits: 3c1adf4896e7bf698be450c92d7888f4ab52c1f0, c6f57f26e87d88f6b4b0a9b6a0fc7bf85cc10b8d, 749e4dba8252a59ca85a7b8b62256b83068eb6e0, 5ebcddda661ad504c71a0d90d728f1b16a85fa9f, 0c3a83f9654eb899695f0c4e7b135cddd19c9430, a6fb287a89a48712cb213ad13f60ea98cfe82b36, 242df0e848fdaa59f4e63240e10fc1af21a89326, 5bce7f56de7891466ec364085997722f23adcd4e, d8c2b9bcb0673d9541dcc22b5ebf3777429683d5, 489174d032e7d6efb8e1794ccab0f694ff069dd5, 89f35cde475b29c7c0fc074b0959ddd032139440, e137cf96898b9f326f98bb6579b06ae49c57cb7c, e39972e7c497fd17874b8786639a63bd0fbcf32c, 558770664bab249cbba09caa17f788b96982f427, aad23fc4f4466d924ad672e0fa90ede2c33c7708. ADR-117: `5620a3726fad8bacada3547ad364c745caf9082d`. Local Ruff, unittest, compileall, Flutter tests/analyzer and root diff-check remain pending. No T5 PASS or real install is claimed.

## 2026-11-24 — T4 Unified Discovery Desktop focused validation PASS

- Developer-reported local validation against source commit `44a77db7b6783ed914f5f6caced080b5f3c38064`: Discovery widget suite **10/10 PASS** and Native Inference service suite **112/112 PASS**.
- Targeted Desktop analyzer reported **78 info-level lints, 0 warnings and 0 errors**.
- Repository-root `git diff --check` completed without diagnostics.
- The formatter's local rewrite was reverted; `discovery_runtime_section.dart` has no remaining local diff. Formatting is not an acceptance gate for T4.
- T4 is accepted for the focused Desktop Unified Discovery rendering/composition scope. This does not claim full-app/E2E, managed installation, activation, readiness or live inference acceptance.

## 2026-11-24 — T4 Discovery UI regression follow-up

- Made the discovery result heading reflect the records rendered: legacy-only results use “Upstream Runtime results”; Extension-backed unified results use “Unified Runtime results”.
- Corrected the Extension discovery explanation to use the canonical “signed UMRMP candidate binding” terminology.
- Developer-reported validation on the preceding source: Native Inference service tests 112/112 passed; Discovery widget tests had 2 wording/heading assertion failures; targeted analyzer reported 78 info-level findings and zero errors/warnings.
- Follow-up source commit: `44a77db7b6783ed914f5f6caced080b5f3c38064`. Revalidation after pulling it is pending; T4 remains open.

## 2026-11-24 — T4 Unified Discovery Desktop rendering repair

- Repaired the Unified Runtime result-card block in `desktop/lib/screens/discovery_runtime_section.dart`: 22 literal escaped-newline sequences had broken Dart syntax and generated cascading analyzer errors.
- Preserved the shared legacy + Runtime Extension results list, explicit discovery provenance, separate trust/compatibility display, and the fail-closed non-installable Extension state.
- Inspected existing regressions for unified merge/provenance, Legacy fallback on Extension discovery outage, and Extension UI provenance/non-installability.
- Commits: `9d1fc062b21cae4f09c88d6d268ad63d79a8d637`, `c86d2dd26bad9c9303ab7efc6f15290af372d206`.
- Local Dart formatting, focused Flutter tests, targeted analyzer and `git diff --check` remain pending. This source repair is not a T4 validation PASS.


---

## 2026-11-24 — T3 source-aware Compatibility-backed Runtime Recommendation

- Extended the model-runtime compatibility API to re-resolve exact Hugging Face/Ollama/local-file source identity from Unified Model Inventory while retaining legacy managed-model callers.
- Compatibility uses approved-root bounded inspection, explicit/canonical task metadata, measured host target and only freshly verified signed Manifest v2 runtime profiles.
- Added four explicit recommendation outcomes: compatible, incompatible, unknown and requirements-incomplete. Ollama daemon-owned payloads remain unknown for UMRP-managed recommendations; no file path or installable candidate is fabricated.
- Kept adapter availability, installability, trust, installation, activation and readiness separate.
- Desktop now forwards source identity, displays recommendation status/reason, and leaves candidate review/install gated on an exact installable signed candidate.
- Added Backend API, Desktop service and widget regressions. Source implementation is on `main`; developer-local validation is pending.

## 2026-11-24 — T2 source-aware model handoff validation accepted

- Developer-local Desktop formatting passed; the focused Native Inference service suite passed **109/109**.
- Targeted Desktop analyzer reported **83 info-level lints, 0 errors and 0 warnings**.
- Backend Ruff passed; the focused Runtime Discovery + Model Inventory suite passed **30/30**; targeted compileall passed.
- Repository-root `git diff --check` passed in both reported invocations.
- T2 is accepted for the source-aware Downloaded Models → Runtime Discovery handoff only. T3 compatibility-backed recommendation is next; installation and inference lifecycle acceptance remain separate.
- Tested source baseline: `cb3f35e0384deabe881092f539fd168e27b3eb2d`.

## 2026-11-24 — T2 Desktop validation follow-up

- Developer-reported focused Desktop service tests passed **109/109** on the revision before the two follow-up fixes.
- The formatter dry-run identified the service and service test as needing formatting; no files were rewritten because `--output=none` was specified.
- Targeted analyzer exposed two errors: a stale reference to the child section's private search controller and use of the removed `FilePicker.platform` API.
- Fixed the discovery refresh to use an empty query in commit `0acf2679c193b1bd8a99e1039bd39d928d4e16ee`.
- Migrated Extension ZIP selection to `FilePicker.pickFile()` in commit `e3705aaa15834a65bdcdf71e841da37b223d88d6`.
- Revalidation after these fixes and Backend T2 validation remain pending; the earlier 109-test result does not validate the follow-up commits.

## 2026-11-24 — Restore Desktop Native Inference service and reapply source-aware T2 client (LOCAL VALIDATION PENDING)

- Identified healthy historical baseline `67fd1792452106a8abf9e1ab9c0177cb677a24f3`; the later service file had a truncated Extension consent method and repeated method blocks.
- Rebuilt `desktop/lib/services/native_inference_service.dart` from the healthy baseline instead of deleting arbitrary duplicate fragments.
- Reapplied source-aware Runtime Discovery parameters and validation: required source kind; optional revision (maximum 71 characters), artifact ID and canonical task; exact response identity checks.
- Restored the Runtime Extension consent service API used by the current Desktop screen and tests.
- Added regressions for canonical task forwarding and rejection of a response with a different source kind.
- Commits: `d69438cb4a16edd9b8ab4dc14bc7f1254b008646`, `5fdea0e7dad1a533ea7358a4c9b7402126ca6eab`; formatting follow-up: `bce28a91013a25ef9735a73c720e33048abce0bd`.
- Flutter tests, analyzer, formatting and `git diff --check` have not yet been run locally; no PASS is claimed.

## 2026-11-24 — Unified Hugging Face and Ollama Model Inventory (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

- Added a typed, source-aware inventory contract separating provider identity, storage ownership, model metadata, inspection state and lifecycle facts.
- Added stable Hugging Face repository/revision/artifact identities and Ollama name/tag identities, optionally bound to syntactically valid provider-reported SHA-256 digests.
- Added authenticated-surface-compatible read-only `GET /api/v1/native-inference/models/inventory` aggregation of managed models and local Ollama daemon models; Ollama unavailability no longer hides managed inventory.
- Preserved legacy `/models` and `/ollama/models` endpoints. No task or architecture is inferred from Ollama family/name metadata; no inference/readiness is enabled.
- Added contract and API regression tests plus `docs/protocols/UNIFIED_MODEL_INVENTORY_CONTRACT.md`.
- Existing compatibility and Desktop consumers remain unchanged and are scheduled for T2/T3.
- Developer-local Ruff, focused unittest, compileall and `git diff --check` are pending; no validation PASS is claimed.

## 2026-11-24 — Connect Host Collector to Runtime Extension Discovery and Resolver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `RuntimeExtensionDiscoveryService` to collect measured local host facts through the existing `SystemProfiler`, map them into `HostCapabilityInventory`, and evaluate discovered descriptor target/dependency/requirement plans.
- Added authenticated `GET /api/v1/runtime-extensions/discovery`; blocking host profiling and connector discovery run off the event loop.
- Composed an app-owned `RuntimeSourceConnectorRegistry` and a pre-startup registration hook for trusted-core connectors.
- Added regression coverage for measured host facts, requirement resolution, explicit unverified/non-installable status, API behavior and route registration.
- No connector is registered by default. This batch does not claim official network connectors, descriptor signature verification, UMRMP Manifest v2 mapping, installation, activation or inference.
- Developer-local Ruff, unittest and compileall validation are pending.

## 2026-11-24 — Runtime Extension resolution Batch 2 focused validation PASS

- Developer-reported targeted Ruff check passed: `All checks passed!`.
- `tests.test_runtime_extension_resolution` passed **13/13**.
- Targeted `compileall -q` completed without diagnostics.
- Confirms the test import-order correction on the corrected main revision. This is focused validation of the pure host-capability mapping function; live host collection/API wiring and broader Extension/UMRMP lifecycle acceptance remain open.


## 2026-11-24 — Runtime Extension resolution test import-order correction (SOURCE COMMITTED; LOCAL REVALIDATION PENDING)

- Developer-local validation of the host-inventory mapper reported one Ruff I001 import-order issue; the focused resolution suite passed **13/13**, and targeted `compileall` completed without diagnostics on the pre-correction revision.
- Corrected the import order in `tests/test_runtime_extension_resolution.py` only. No runtime behavior changed.
- Correction commit: `b7ee93dd021d8665cd03a78ee388dd9ec4a2b89c`.
- Re-run targeted Ruff, unittest and compileall on the corrected HEAD. The earlier test/compile results do not validate the correction.

## 2026-11-24 — Runtime Extension host-inventory mapping foundation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added `build_host_capability_inventory()` to translate measured `SystemProfile` values into the existing `HostCapabilityInventory` contract.
- Normalizes OS/CPU aliases and exposes measured RAM, storage and GPU-memory values in bytes and GiB, plus a bounded GPU device label.
- ABI and accelerator/backend remain explicit inputs; the mapper does not infer Metal/CUDA or ABI from OS/CPU. Unknown measurements are omitted so required descriptor constraints remain unsatisfied rather than guessed.
- Added regression tests for macOS alias normalization, measured values and unsupported architectures.
- This is a mapping primitive, not yet a live collector or an application/API wiring milestone. Descriptor discovery, trust verification, install-plan execution and UMRMP mapping remain open.
- Source commits: `f1a29a75d3325d0fff950906f9fa919947424039`, `a073f457ada1b8a0ba137f9f4c6cc5ec1714e877`, `7988caa4f60607482f193aac197bf3ebb57d5766`.
- Local Ruff, focused unittest and compileall are pending; no validation PASS is claimed.

## 2026-11-24 — Runtime Extension release/API focused Backend validation PASS

- Developer locally confirmed Ruff clean for the six targeted Backend source/test paths.
- Focused Runtime Extension release, API, runtime, host and Wasmtime sandbox suite: **57/57 tests passed**.
- Targeted `compileall` completed without diagnostics.
- Evidence applies to source commit `fe39ca8a4e07ff4be13a699eb82b47a45e46d932`; it is focused validation only and does not imply full Backend/Desktop or end-to-end Extension acceptance.

## 2026-11-24 — Runtime Extension release/API lint correction (SOURCE UPDATED; LOCAL REVALIDATION PENDING)

- Corrected Ruff UP035 by importing `Mapping` from `collections.abc` rather than `typing`.
- Corrected Ruff I001 by formatting the Runtime Extension API test import block according to Ruff/isort ordering.
- These are import-only changes; no runtime behavior or API contract is intentionally changed.
- Developer-provided pre-correction evidence: focused Backend suite 57/57 PASS and targeted compileall completed without diagnostics; Ruff reported the two findings above.
- Revalidation of Ruff, the focused unittest suite and compileall on the corrected HEAD remains pending. No corrected-HEAD validation PASS is claimed.

## 2026-11-24 — Durable Runtime Extension authorization and protocol dispatch (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Persisted Extension consent decisions, permanent Extension revocations and package-scoped capability revocations in a bounded Application State Root document with cross-process locking and atomic durable publication.
- Bound capability grants to exact Extension ID/version/publisher/signing-key ID/module SHA-256 and bound protocol registrations to exact installed Runtime ID/version/target.
- Connected a signed Extension protocol dispatcher to the managed Runtime Registry and the app-owned inference protocol dispatch registry. Invocation requires the exact Runtime to be active and re-verifies the manifest signature and module digest before sandbox execution.
- Added an explicit FastAPI composition hook that uses the validated managed Application State Root and requires a release-composed Extension Host; it does not create trust roots or auto-enable Extensions.
- Added focused source regression tests for persistence/restart, consent decline, revocation, identity drift, inactive Runtime rejection and protocol dispatch registration.
- Source commits: 47882611dc7bf0bab1cc4572f20c4fec398cdde2, cd415134a16fc470930e2f511a0b5c7ab2998c24 and 05fc6cadf5f876a7b6a6a9481ac33927a65acac7.
- Developer-local Ruff, unit tests and compileall are pending; no local validation PASS or complete Batch 3 acceptance is claimed.

## 2026-11-24 — In-app official Homebrew Runtime installation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a source-specific Backend installer for the exact Homebrew core formula IDs: llama.cpp, Ollama, whisper.cpp and OpenVINO.
- The installer revalidates formula identity against the official Homebrew Formula API and requires the `homebrew/core` tap; clients cannot submit formula names, URLs, paths or commands.
- Installation is invoked with a fixed argument vector through a bounded Homebrew executable path; no shell command is constructed by MYAGENT.
- Connected macOS Homebrew discovery results to a user-confirmed Install action in Discovery Runtime.
- The result is explicitly system-managed and remains `managed_runtime_registered=false`, `active=false`, and `ready=false`. No model compatibility or inference readiness is inferred.
- Backend and Desktop validation remain pending. This first adapter does not yet cover Windows/Linux, direct GitHub release packages, UMRMP-managed registration/activation or other discovered engines.
- Source commits: `8df3f98968b829a167783bb5eace4a3e0ccd5559`, `f7795b42783975d8e41ef5a8fb9af0f2fa5713a8`, `0163ec4a50dd4891117e0a18b5cdfa704b7d3e71`, `99668aecbd0c670a33cea6a424b9a2c89362dd38`, `8ddead648b353c6a4e648648f151405e07986601`.

## 2026-11-24 — Reuse the existing UMRMP install path from macOS Debug (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a Debug-only external acquisition-config handoff through the existing macOS Runner. Debug accepts only a bounded regular non-symlink config outside the app bundle with a `myagent-debug-` trust-domain prefix; Release continues to use only its bundled trust resource.
- Enforced Development Trust Domain isolation in the existing Backend candidate provider and removed duplicate acquisition-context parsing from the approved-install path.
- Exposed local acquisition prerequisite status (validated config + already-provisioned replay checkpoint) through the existing Native Inference status API. The status check does not fetch a manifest or provision state.
- Corrected Desktop status copy so managed acquisition is not described as disabled by design when its prerequisites are configured.
- Reused the existing consent API, operation manager, v2 downloader/installer, Registry and activation lifecycle. No parallel installer or alternate installation API was added.
- Actual install still requires a real signed Development manifest, host-targeted immutable artifacts, dependency closure, model compatibility and signed probe policies. Local Runner XCTest, Backend tests, Ruff, Flutter tests/analyzer and real Debug install remain pending.

## 2026-11-23 — Universal Runtime Discovery Desktop focused validation

- Developer-reported focused Flutter tests passed **108/108** across the native inference service and Runtime Discovery widget suites.
- Targeted Flutter analysis reported **62 info-level diagnostics and zero warning/error diagnostics**; no analyzer errors remain in the three inspected files.
- The widget-test viewport and duplicate Ollama project/vendor label expectations were corrected in commit `88b83f02b3615fb0e0b69ffe679a5e985430b0e6`.
- This is focused Desktop validation only; universal runtime installation and full managed inference acceptance remain open.



### Universal Runtime Discovery Ruff whitespace correction (2026-11-24)

Developer-provided Ruff `--select I --diff` output identified the remaining I001 cause precisely: one excess blank line after the third-party `httpx` import. The source now removes only that blank line. Focused tests previously passed 10/10; Ruff recheck after this correction is pending.
## 2026-11-23 — Universal Runtime Discovery source implementation (LOCAL VALIDATION PENDING)

- Added authenticated read-only Backend Runtime Discovery API with managed model ID revalidation and bounded model context.
- Added GitHub public repository search, exact upstream project recognition, and official Homebrew formula metadata lookup for llama.cpp, Ollama, whisper.cpp and OpenVINO.
- Connected Downloaded Models → Discovery Runtime search; task-unknown models can still browse upstream Runtime projects.
- Kept all upstream results non-installable until a MYAGENT installer adapter and signed immutable package candidate exist.
- Added Backend and Desktop regression source for unknown-task discovery, official/unverified source distinction, and read-only installation gating.
- Local Backend/Flutter tests and analyzer are pending. This does not implement universal Runtime installation.

## 2026-11-23 — Independent Runtime Storage focused validation correction

Developer-reported first focused run on the preceding source HEAD:
- Backend focused unittest command: **FAIL** — 52 tests, 25 errors and 3 failures.
- Main common cause for 25 installer errors: Runtime Manifest v2 installer compared the lexical parent path with its resolved parent, rejecting macOS temporary paths exposed through the `/var` alias.
- Other failures: packaged executable precedence over explicit executable was not preserved; the new legacy-pointer fallback regression fixture wrote literal backslash-n characters instead of line terminators; the application-state symlink error was normalized to the wrong public error code.
- Ruff on the listed eight Backend files: **FAIL**, 6 findings (UP037, BLE001, two I001, two SIM rules).

Corrective source commit: `58e6597a711f5ab947b53ce4a4a56425aa581c59`.
Changes: canonicalize existing root ancestors while retaining final-component symlink/type checks; restore bundled executable precedence with managed Runtime fallback; catch only the typed storage configuration error; preserve the specific application-state symlink error; correct the fallback fixture; and resolve all six reported Ruff findings.

**Revalidation is pending.** The original failing command and Ruff command must be rerun on the new HEAD. No PASS is claimed. macOS sandbox access to an external Runtime volume and actual signed Runtime installation remain separate acceptance gates.

## 2026-11-23 — Runtime root bootstrap and validation fixture follow-up

Follow-up source commits:
- `99299ae91dfd64c7f6cacad6ed2398769038d696` — packaged Runtime bootstrap retains the independently configured managed Runtime root as fallback while preserving bundled-executable precedence; Runtime-root environment overrides now fail closed instead of silently ignoring UI configuration.
- `51c7f3b1f83a9f3e4d32d7648f9dbf31de68bb3d` — isolates storage API test configuration from the developer's real per-user storage settings and covers the Runtime-root environment override.

These are source/test changes only. Developer-local Backend and Desktop validation remain pending. Packaged macOS access to an external Runtime volume still requires a real sandbox acceptance check; no permission grant is inferred from path configuration.

## 2026-11-23 — Independent Model and Runtime Storage roots

- Separated configurable Model Storage and Runtime Storage paths while preserving Application State Root for registry, consent and replay state.
- Added backward-compatible optional `model_root` and `runtime_root` settings in `storage.json`; legacy defaults remain unchanged when keys are absent.
- Added a dedicated storage-location API and Runtime Storage controls under System & Inference Engines; Model Storage remains on its own page.
- Allowed signed Runtime installation/recovery under an independent Runtime root and removed the fixed Runtime-root override from the packaged macOS launcher.
- Storage changes do not migrate or delete existing files. Developer-local validation and macOS sandboxed external-volume acceptance are pending.

## 2026-11-23 — Local package and loose-folder inventory

- Normalized imported local package and loose-folder discovery states under schema version 2.
- Added bounded depth/file-count/aggregate-size traversal for loose model folders.
- Added API regression coverage; local validation pending.

## 2026-11-23 — UMRMP Batches 09–13 implementation source update

- Expanded managed model inventory discovery for Safetensors and known unsupported ONNX artifacts; normalized schema-v2 inspection/discovery states.
- Kept compatible runtime profiles visible when installation prerequisites are absent, with candidate-level installability reason codes.
- Exposed explicit inference adapter descriptors and preserved the sole evidenced managed vertical (llama.cpp-cli / GGUF / text_generation).
- Connected Desktop inventory and Discovery Runtime candidate-specific installability, adapter availability and lifecycle status.
- Added Batch 09–13 acceptance matrix and local validation runbook. Real managed runtime install/activation E2E remains open until a signed host-targeted artifact is configured and validated.

## 2026-11-23 — Remove duplicate comma blocking Dart parsing (SOURCE FIX COMMITTED; REVALIDATION PENDING)

Developer-local validation on the preceding UI commit reported 107 focused Flutter tests passing, but Dart formatting and targeted analysis both failed to parse `desktop/lib/screens/native_inference_screen.dart` at line 2125 due to an accidental duplicate comma (`},,`).

Source correction:
- Commit `be510b3a081f400e93367c6a0ffd573a3a9660a7` removes the duplicate comma only. No runtime detection, model-card layout, navigation or lifecycle behavior is changed.

**Validation status:** the 107 passing tests are useful evidence for the test suite but do not override the parse failure, and do not establish validation of this correction. Re-run Dart format, focused Flutter tests and targeted Flutter analyze against this commit. The three analyzer infos previously reported are non-error lints; confirm the parse error is gone. UI visual approval and Batches 09–13 remain blocked pending revalidation and explicit visual review.
 
---

## 2026-11-23 — Place Downloaded Models runtime status beside task label (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Downloaded Models card now places its runtime indicator or **Install engine** action directly beside the task-specialty chip beneath the model name. The separate lower-card **Inference engine: ...** line and its bottom-row install action are removed. The task/runtime row uses a wrapping layout so narrow cards can move the action to a second line without horizontal overflow.

Runtime recognition is deliberately evidence-based:
- A managed runtime badge is shown only when the model declares a runtime ID that exactly matches an entry in the installed managed-runtime inventory; the badge includes the runtime icon and compact runtime name, with the exact ID/version available in its tooltip.
- Ollama-managed model entries retain their explicit Ollama badge.
- Models without a recognized installed runtime show **Install engine** in the header row and retain the model-specific handoff to System & Inference Engines.
- MLX image preparation and auxiliary projector behavior remain distinct; this UI change does not infer a runtime from a filename or claim model readiness.

Source commit: `2027e940674ce379138cb188696ee3a7c2236736`.

**Validation pending:** Dart formatting, focused Flutter tests, targeted analyzer and narrow-width visual inspection must be run locally against this commit. No local PASS is claimed. UI Preview approval and Batches 09–13 remain blocked until validation and explicit visual approval.
 
---

## 2026-11-23 — Remove direct Add to chat action from Downloaded Models (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer clarified the product's Provider lifecycle: downloaded local models are discovered through **Providers → Add local AI Providers**; the user explicitly adds one to **Active Providers** there; Active Providers are then surfaced in Chat's **Add Models** picker. Downloaded Models is not an alternate Provider-registration or direct-to-chat workflow.

Source change:
- Commit `eaf96c40e39f531d1b27a19f070c0be23564820f` removes the **Add to chat** action and its direct ProviderDefinitionService create/enable path from Downloaded Models cards, along with the now-unused per-card loading/added state.
- The card retains the model-scoped runtime handoff, with the button label changed from ambiguous **Install** to **Install engine**.
- Provider discovery, explicit admission/activation in Providers, and Chat's Add Models selection flow are not modified.

**Validation pending:** this source change has not yet been run through local Dart formatting, Flutter tests, analyzer or manual UI review. Verify Downloaded Models exposes only the appropriate runtime action (or the existing Ollama-managed status) and that the Providers → Add local AI Providers → Active Providers → Chat Add Models flow remains intact. UI Preview approval and Batches 09–13 remain blocked.
 
---

## 2026-11-23 — Compact Downloaded Models runtime action (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Developer-reported UI layout failure: the Downloaded Models card action row overflowed horizontally (114 px, with additional 18 px cases) at a card content width of 227 px. The long **Install inference engine** outlined button was the primary width pressure.

Source fix:
- Commit `80865d900c37c45f05031b7e022becb80cd8fa62` changes the action to a compact `TextButton.icon` labeled **Install**, preserving its stable key and model-specific navigation callback.
- The trailing action area in the shared model-card compatibility row now uses a loose `Flexible`, allowing its internal `Wrap` to receive bounded width and wrap the Install / Add to chat actions instead of forcing horizontal overflow.
- No model handoff, runtime discovery, install consent or lifecycle behavior changed.

**Validation pending:** no local formatter, Flutter test, analyzer or manual UI verification is claimed for this commit. Re-run the focused Desktop checks and inspect Downloaded Models at narrow card widths; confirm there are no horizontal or vertical RenderFlex overflows. UI Preview approval and Batches 09–13 remain blocked.
 
---

## 2026-11-23 — Fix System & Inference Engines navigation reference (SOURCE FIX COMMITTED; REVALIDATION PENDING)

Developer-local validation on the preceding UI revision:
- `dart format --output=none --set-exit-if-changed`: clean after formatting the three changed Dart files (0 files changed on the dry run).
- Focused Flutter tests: **107 passed**.
- `flutter analyze`: **1 error, 1 warning, 12 info**. The error was an obsolete call to undefined `_runtimeManagementPage()`; the warning was the newly renamed `_systemAndInferenceEnginesPage` method being unused. The method declaration and navigation call were inconsistent.

Corrective source commit:
- `c1913cb3dd38579cd1b2fd6ede405a73a6a426a3` — update the navigation switch to call `_systemAndInferenceEnginesPage()`. This removes the undefined-method reference and makes the renamed page reachable from the existing navigation route.

**Validation status:** the 107 passing tests and clean formatter result apply to the pre-fix revision, not this corrective commit. The analyzer and focused tests must be rerun on the new HEAD. No local tests have been run by the assistant. UI approval and Batches 09–13 remain blocked pending clean revalidation and visual review.

---

## 2026-11-23 — Remove redundant Runtime model selector; use Downloaded Models handoff (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The redundant **Select a model** card, downloaded-model dropdown and manually editable task field have been removed from **System & Inference Engines**. Model context now enters this page only through the model-specific **Install inference engine** action in **Downloaded Models**; that handoff preserves the model ID and trusted task metadata and immediately checks compatibility when the task is known. Discovery Runtime no longer offers a second model-selection workflow. If the page is opened without a model context, it shows a concise empty state and an **Open Downloaded Models** action. If task metadata is missing, discovery remains unavailable with an explicit reason; the UI does not ask the user to invent or manually type a task.

The page flow is now ordered: **Discovery Runtime → Review & approve installation** (only after exact candidates are returned) → installed-runtime activation/status and **Bundled Inference Engines**. Installation progress remains operation-backed. No Backend API, trust, consent, install, activation, rollback or inference semantics changed.
Local-import handoff is also preserved: when exactly one imported model is identified, its model identity is carried into Discovery Runtime and compatibility is checked automatically only when the imported metadata contains a task.

Source commits:
- `2898fe7d4862d981493f83692f6374d6d133f1c6` — remove model/task selector and retain Downloaded Models handoff.
- `89a512a4a11d07d79ddcb5bb63de9733961e1ceb` — add Discovery Runtime empty state and navigation action.
- `1cddfc8d6885eaad55ea2fab9f1227cd8e6ae755` — add empty-state widget regression.
- `2856118ffc6edf7d5d39ad90c6494161ec68549c` — preserve local-import handoff and automatically check compatibility when trusted task metadata exists.
- `4214b2313606ce32e197d580762ca8d525527739` — cover missing task metadata and keep compatibility discovery disabled without it.

**Validation:** no local Dart formatting, Flutter tests, analyzer or manual UI verification has been run for these commits. Previous local test results predate this revision and do not validate it. Developer-local validation and visual review are pending; Batches 09–13 remain blocked pending explicit UI approval.

---

## 2026-11-23 — Consolidate Runtime installation entry point

- Made Discovery Runtime the single entry point for model-scoped engine discovery and installation.
- Reduced the Runtime Management card to model/task context; removed duplicate compatibility and candidate-review actions.
- Removed the separate External Runtime Review & Consent heading and duplicate Review candidates button. Exact signed-candidate approval now appears as a follow-up to the Discovery Runtime Install action.
- Preserved separate installed-runtime activation/rollback and bundled-engine status; no Backend lifecycle or trust semantics changed.
- Source commits: `dbccccdee78e9a353982dc0ee9d0b5d1bfca84ca`, `24a0912372dcb12bc6b9efd833c117753ca310e9`, `7362e28295d16369f70681cd8ec1492476c82ae4`. Local validation pending.

---

## 2026-11-23 — Align Discovery Runtime widget test with production scrolling

- The second local test run passed Dart formatting but exposed a root-column overflow because the test fixture constrained the widget to the finite Scaffold body height.
- Production places the Runtime section inside a `SingleChildScrollView`; the test fixture now mirrors that structure.
- Test commit: `b601bf4cf222972f05e75f69b25205139a60db14`. Focused test rerun remains pending.

---

## 2026-11-23 — Fix Discovery Runtime candidate-card vertical overflow

- Developer-local widget tests exposed vertical RenderFlex overflow in candidate cards at the preview grid's constrained height.
- Increased the candidate grid main-axis extent from 210 to 260 logical pixels so the candidate details and Install action fit without clipping/overflow.
- Source commit: `e111068354c4cc1aed2681e6bcfae5bd7f883fe2`. Local rerun and formatter validation are pending.

---

## 2026-11-23 — Discovery Runtime preview task-label rendering

- Simplified task-label interpolation in the Discovery Runtime widget to keep the selected task / unknown-task presentation explicit.
- Source commit: `e2b2b34e471a698bd74f889a3a6868f808dd7e8b`. Local validation remains pending.

---

## 2026-11-23 — Guard installed runtime ACTIVE badge by exact identity

- Installed managed-runtime cards now display ACTIVE only when both runtime ID and version exactly match the active-runtime pointer. Missing identity fields remain Installed/unknown rather than being incorrectly marked Active.
- Source commit: `7d9aab37678edb07da017c4422a30a91d1c5faa0`. Local validation remains pending.

---

## 2026-11-23 — Discovery Runtime UI Preview source implementation

- Added model-scoped Discovery Runtime candidate cards and a search field that filters the current model compatibility response. Global upstream runtime catalog search remains unconnected and is explicitly disclosed.
- Downloaded Models cards now show known engine identity/status and route missing-engine models through **Install inference engine** to System & Inference Engines with model context.
- Runtime selector now covers unique non-projector Downloaded Models entries. Install uses existing exact signed-candidate review and explicit consent; operation progress remains backend-sourced.
- Installed managed-runtime cards are reconciled from the actual installed inventory under Bundled Inference Engines; Installed and Active are distinguished. Bundled manifest trust/readiness values were not changed.
- Added focused Discovery Runtime widget tests. No local formatting, Flutter test or analyzer result is claimed; developer-local validation and explicit UI approval remain pending. Batch 09–13 remain blocked.
- Source commits: `23e7a05ad457ee765985939841a71118a266c6fb`, `f28e3a16b54213a99e959aae35850fba60f2f68b`, `bf8efb14d799dd19bdd623062546b7e0a916fc3e`, `fb7956e74f251cac70da5acd72f3403d46a96481`, `a678c36f09d5d7fd8ce67da37879433084115acd`, `031ad2b7b01bfea463ed51b856065fa2520632fd`.

---

## 2026-11-23 — Specify Discovery Runtime model-to-engine UI

- Each Downloaded Models card must identify its inference engine and offer **Install inference engine** when no matching engine is discovered.
- The action opens System & Inference Engines with the selected model context; the new **Discovery Runtime** section shows the recommended engine in a Bundled-Inference-Engine-style card with a bottom Install action, plus user-driven runtime search.
- Only installed and inventory-confirmed engines may join Bundled Inference Engines. Discovery, compatibility, trust, installability, installation, activation, health and readiness remain distinct. Preview-only controls must never fake installation or progress.
- Detailed requirements and acceptance checklist: `docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md` Section 10. Documentation commits: `38c3cd9`, `1841a8a`. UI implementation has not yet been made; UI Preview Gate remains pending.

---

## 2026-11-23 — UMRMP Batches 09–13 implementation plan and UI-first approval gate

- Recorded the detailed five-batch implementation contract in `docs/roadmap/UMRMP_BATCH_09_13_IMPLEMENTATION_PLAN.md`, including source areas to re-audit, ordered scope, security invariants, per-batch exit criteria and a durable progress ledger.
- Added a mandatory UI Preview Gate before Batch 09: present the full model-scoped compatibility and engine download/install/activation/health/rollback flow, including honest non-installable and failure states, and wait for the developer's explicit approval before implementing backend/runtime logic.
- Updated both project context files so future sessions resume from this exact sequence and do not restart the audit or silently skip the approval gate.
- Documentation commits: `5af85de7dd2054295dc8122a7a13c303171465a6`, `8b7a487197e271a3e874e90fe34c1e3d97eb63a8`, `9f2a7889b3b585e8dc82f4462e066b1789afa792`.
- **No UI or runtime implementation is included in these commits.** UI Preview Gate and Batches 09–13 remain NOT STARTED; developer approval is required before Batch 09. No local tests are claimed.

---

## 2026-11-23 — Separate Local AI Setup hardware tuning and Runtime management destinations

- Split Local AI Setup into a dedicated **Hardware & Model Tuning** page and a **System & Inference Engines** page.
- Moved OS/device specifications and the existing hardware tuning controls to Hardware & Model Tuning.
- Grouped Runtime status, Bundled Inference Engines, model compatibility/review, managed installation, activation and rollback under System & Inference Engines; removed the redundant standalone Runtime Management navigation item.
- Preserved Model Storage, Discovery Models and Downloaded Models as independent destinations; Runtime handoffs now open System & Inference Engines.
- Source commits: `47faa5ada8d4383982164ed95622c0df8a0f1aa9`, `c393636f3890034a531e3e4cebb7d992730f2188`.
- Local formatting, focused Flutter tests, analyzer and manual UI verification are pending. This is not UMRMP lifecycle acceptance.

---

## 2026-11-22 — UMRMP Runtime Management UI: focused Flutter validation (PARTIAL PASS; DEVELOPER-REPORTED)

- Developer-reported `flutter test test/native_inference_service_test.dart` from `desktop/`: **89 passed**.
- `flutter analyze --no-fatal-infos lib/screens/native_inference_screen.dart` completed with 14 info-level lints and no reported errors/fatal infos.
- `dart format --set-exit-if-changed lib/screens/native_inference_screen.dart` reformatted one file; a clean rerun and commit status of that local formatting diff remain unverified.
- This is focused service-test/analyzer evidence only; it does not establish full Desktop regression or end-to-end UMRMP Runtime lifecycle acceptance.

## 2026-11-22 — Batch 06 Debug acceptance validated-config snapshot binding (SOURCE + REGRESSION + LOCAL VALIDATION PASS)

- Removed a config-path reopen after validation in the Debug acceptance harness. The exact bytes parsed and checked for the isolated Development Trust Domain are now reused by the current-process provider and the fresh Backend child process.
- Added a regression asserting that fresh-process recovery receives the same validated config snapshot.
- Source/test commits: `0a818003c260dd5e22c1ca5f56037bd860d72716`, `394666a27a201e426e0da9c5086ef78c01aaca2e`.
- Developer-reported macOS validation from `backend/`: **35 passed in 0.76s**; targeted compileall completed without reported errors; Ruff **All checks passed!**; `git diff --check` clean.
- Operational trust/replay provisioning and real Runtime lifecycle acceptance remain unverified. Batch 06 remains OPEN.

## 2026-11-22 — Batch 06 Debug acceptance CLI import bootstrap (SOURCE + REGRESSION COMMITTED; TARGETED LOCAL VALIDATION PASS)

- Fixed direct execution of `backend/scripts/runtime_batch06_debug_acceptance.py`: the script now explicitly adds the canonical `backend/` directory to `sys.path` before importing `agent.*`, so its documented path-based CLI invocation does not depend on the launcher's incidental import path.
- Added a regression that launches the script by absolute path from an unrelated working directory and verifies `--help` exits successfully, exercising imports in the same execution mode used by the documented commands.
- Source commit: `f0d6f317b3abd91fcc137e4b8fa461b087e95448`; regression commit: `594b52989628c7f762761267f872077d73d99fae`.
- Developer-reported pre-fix focused suite: 34 passed; compileall, Ruff and `git diff --check` passed. Both real CLI operations failed before execution with `ModuleNotFoundError: No module named 'agent'`. Post-fix developer-local validation passed: 35 targeted tests; compileall, Ruff and `git diff --check` also passed. This validates the code/test slice only, not the real Development trust/replay/artifact lifecycle. Operational acceptance remains pending and Batch 06 remains OPEN.

## 2026-11-22 — UMRMP Batch 06 Debug acceptance harness (SOURCE + TESTS COMMITTED; LOCAL VALIDATION PENDING)

- Added `backend/scripts/runtime_batch06_debug_acceptance.py` as a separate Debug-only harness; Release preflight and Release acceptance scripts remain unchanged.
- The harness accepts only an external public-key trust configuration with a `myagent-debug-` trust-domain prefix, explicitly provisions a non-overwriting sequence-zero replay checkpoint, composes the existing Runtime Provider / Activation Controller / signed probe-policy path, verifies exact active-identity rollback, and validates recovery through a fresh Python process running the actual FastAPI Backend lifespan; the fresh Backend's recovered active identity must equal the exact identity restored by rollback. The Release-only bundled-config preflight now explicitly rejects `myagent-debug-*` trust domains, preventing the Debug trust configuration from being accepted as a Release trust configuration through that gate.
- Added focused tests for trust-domain isolation, repository-external configuration, explicit/non-overwriting replay provisioning, exact rollback and fresh Backend lifespan invocation.
- Source commits: `a4151f3c16408f75341d30dff1ca370e43b7bfa0`, `e04dc6c997c47eecc466077c17897084e1d69d84`, `771fd2839a5f821863b6c01ff019d87559bb7292`, `6d69e58ff195e9f4f6630e4ced3187d12d61e924`, `758399f8c1b479a34bebb659540edfbd27d61c5d`, `7e86eaa16f4ebdbb04832d0643badf50a6d7434d`; test commits: `b287fbc9d8f8b488af6013f0d8c8e39003e420a2`, `c667b495004f8195cd7e76abd4178248aee30f66`, `3df979325dea0756373a215f08c68cf8569920ae`, `c2c7fb9fb588bb0dc700ef7e3b2d3b4817c13c29`, `2c2f94b62df38312bda6a1a7e37a14bc43e66a3d`, `4065bcca41571a236a1b2e9d0aecb0642df61ffe`.
- Local pytest, compileall, Ruff and diff validation have **not yet been run**. Real signed Development manifest/artifacts/probe policies and installed Runtime lifecycle acceptance are also pending. Do not infer a PASS from source commits or mocked unit tests.
- Batch 06 remains OPEN. Usage and exact local commands: `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`.

---

## 2026-11-22 — ADR-106: Batch 06 Debug acceptance separated from Production security readiness

- Chose the existing developer Debug Backend as the Batch 06 acceptance target; no Desktop Release build, signed app bundle or notarization is required for this Debug lifecycle acceptance.
- Preserved all six UMRMP Batch 06 outputs and their existing architectural boundaries. Closure still requires real signed Development Runtime artifacts/probe policies, explicit Development replay checkpoint provisioning, actual Health/Capability probes, activation, exact rollback and fresh-process recovery.
- Debug is not a security bypass: signature, freshness/replay, candidate/dependency binding, hash, path, signed probe policy and bounded process-supervision checks remain mandatory. Development trust is isolated from Production trust.
- ADR-104 remains a separate Production release/security blocker: macOS hard per-process memory isolation is unsupported and is not claimed. Windows-native validation remains deferred under ADR-105.
- ADR-066 bundled-engine inference is separate from UMRMP Batch 06; Text/Image/Video model integration and E2E acceptance remain Batch 08.
- This commit records an architecture/scope decision only. No implementation, Debug acceptance, Production readiness or Batch 06 closure is claimed. See ADR-106 and docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md.

---
## 2026-11-22 — Batch 06 closure-scope decision

- Windows-native Job Object acceptance is now tracked as a separate platform-specific follow-up; it is not a blocker for closing the macOS-scoped Batch 06 acceptance. No Windows-native PASS is claimed from macOS-skipped tests.
- Batch 06 remains OPEN for non-Windows release acceptance: reviewed production trust/configuration and signed Runtime/probe artifacts, sequence-zero replay provisioning, actual signed macOS app-bundle preflight, packaged Runtime activation/health/rollback and fresh-process recovery, and real bundled-engine inference.
- The release-signing contract currently identifies production trust roots, approved endpoints, immutable Runtime builds and target-specific archives as not yet supplied. The harness code and focused unit tests do not constitute those release operations.
- Scope and outstanding gates: `docs/roadmap/NATIVE_INFERENCE_RUNTIME_CHECKLIST.md`.

---
## 2026-11-22 — Batch 06 packaged entrypoint / preflight / acceptance compileall re-validation (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- After the three Ruff-driven corrections recorded immediately below, the developer reran the targeted compile check from `backend/`:
  ```sh
  .venv/bin/python -m compileall -q packaged_entrypoint.py scripts/runtime_batch06_preflight.py scripts/runtime_batch06_acceptance.py agent/inference/runtime_probe_windows.py tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py
  ```
- The command completed and returned to the shell prompt with no output or reported error. Record as **compileall PASS** for the nine listed source/test paths on the developer's macOS environment.
- Combined focused evidence remains: **31 passed, 5 skipped, 4 subtests passed** across the two pytest runs; targeted Ruff PASS; `git diff --check` completed without reported errors; this post-correction compileall PASS.
- This does not convert the five skipped tests into Windows-native evidence and does not establish production trust/replay/probe provisioning, packaged restart/recovery, actual Runtime artifacts or real inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Batch 06 packaged entrypoint / preflight / acceptance focused validation (LOCAL PASS — macOS; DEVELOPER-REPORTED)

- Corrected the Ruff import-order issue in `backend/scripts/runtime_batch06_acceptance.py`, replaced explicit stdout/stderr PIPE capture with `capture_output=True` in the codesign preflight subprocess call while retaining `stdin=DEVNULL`, timeout and error handling, and removed an unused local binding in the acceptance regression.
- Code commits on `main`: `f4991e082f2daf74155640a2f096cae7c09638ae`, `387ec12603aeecdcc9cfbd9ea861a4a809600634`, `860af8592c6e798ca1a5a8b3030d8a89777377c3`.
- Developer-reported local commands from `backend/`:
  - `.venv/bin/pytest -q tests/test_packaged_entrypoint.py tests/test_runtime_batch06_preflight.py tests/test_runtime_batch06_acceptance.py` — **17 passed in 0.17s**.
  - `.venv/bin/pytest -q tests/test_runtime_probe_runner.py tests/test_runtime_probe_windows.py` — **14 passed, 5 skipped, 4 subtests passed in 2.14s**.
  - Targeted `.venv/bin/ruff check ...` over the nine affected source/test paths — **All checks passed!**
  - `git diff --check` — completed with no reported errors.
- Aggregate evidence: **31 passed, 5 skipped, 4 subtests passed** across the two pytest commands; Ruff and diff checks passed. The five skipped tests are not Windows-native acceptance evidence.
- This is focused local validation only. It does not establish Windows-native Job Object behavior, production trust/replay/probe provisioning, packaged restart/recovery, actual Runtime artifacts or real inference. **Batch 06 remains OPEN.**
- `compileall` was not rerun after these three Ruff corrections; do not infer a post-correction compileall result from the earlier run.

---

## 2026-11-22 — Batch 06 release startup composition integration (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Gap addressed:** Runtime activation composition previously depended on an external release launcher calling configure_release_runtime_activation() before Backend lifespan. The ordinary lifespan path did not compose a controller, so startup recovery remained not_configured even when release-owned trust/replay inputs were present.

**Implementation:** RuntimeConsentCandidateProvider.activation_target() now resolves the exact local host target using the same SystemProfiler/Metal capability logic as signed catalog resolution. It first requires the validated app-state storage, release acquisition configuration and an already-existing replay checkpoint; it does not fetch a manifest, create trust/replay state or provision directories. Backend lifespan now attempts release composition before setting the lifecycle-started guard, then runs the existing fail-closed startup recovery before serving requests. Missing/invalid release inputs leave the controller unset, mark activation recovery failed and keep lifecycle APIs unavailable without preventing unrelated Backend startup. A controller injected by a release launcher remains supported.

**Source/test commits on main:** bc960d11834b94e1df109ee4bf0bdc649a28cae9; 549952ed007fee15ede0deefe4620bb91f3bd5bb; ccc0ddc0a8972822a90637cd78b4c436b7c44cb0; 53186e71acf0d1507fd2d8b0bf09e3e359318b69; 5a5835a15e8d37912a156311f6084fdb997d5eb1; 13e411fb7575d892118d91ac74a315f86ce63f8d; 2fc20b0a66b7de4f6ff29b00490e277e3a9894f0.

**Required developer-local validation from backend/:**
- .venv/bin/pytest -q tests/test_runtime_activation*.py tests/test_runtime_probe_callbacks.py tests/test_runtime_consent_provider.py tests/test_main_lifespan.py
- .venv/bin/python -m compileall -q main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py
- .venv/bin/ruff check main.py agent/inference/runtime_consent_provider.py agent/inference/runtime_activation_composition.py agent/inference/runtime_activation_startup.py tests/test_runtime_activation_composition.py tests/test_main_lifespan.py

**Status:** SOURCE COMMITTED; local pytest/compileall/Ruff validation pending. No signed release configuration, trust anchor, replay checkpoint, actual Runtime artifact, Windows host or packaged inference result is fabricated or claimed. Batch 06 remains OPEN pending those external acceptance gates.

---

## 2026-11-22 — Batch 06 Runtime Probe timeout normalization

- Hardened direct `RuntimeProbeRunner.run()` timeout validation: non-finite values and float-conversion failures (including oversized integers) now raise the stable `RuntimeProbeExecutionError` instead of leaking conversion exceptions; the normalized finite timeout is used throughout execution.
- Source: `a115ed678554d5f4db9c0b8931b23c2ac07152d6`; regression: `a018774f9f0519ad1c7ebc1e78f807a282201a13`; fixture correction: `e30227d81d4df6fd299c9cd66b068f3a8ed15ae0`.
- Developer-reported focused macOS validation: 14 passed, 5 skipped, 4 subtests passed; targeted compileall and Ruff passed. Windows-native and full Batch 06 acceptance remain open. See `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 signed Probe argument policy validation

- Developer-reported callback suite: **18 passed, 11 subtests passed in 3.36s**; targeted compileall completed without reported errors.
- Ruff initially found one `I001` import-formatting issue in the test module. Fixed in `521c79d5ef4785f7b0b87da7fa24ae79aa343d22`; Ruff rerun remains pending.
- Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 validate signed probe arguments at policy boundary (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- `RuntimeProbePolicy` now independently rejects malformed or oversized health/capability argument vectors at construction: count, per-argument and aggregate UTF-8 limits, NUL and invalid UTF-8.
- The bounded process runner continues to validate the same inputs again before process creation.
- Source commits: `5f0e38150e28f34bd0f208f80eff468a0837af46`, `07f9b6179468d1ab364ae37a589203000b888d33`; tests: `702856bae6872bc4aaa80fe91360027a1e539a03`, `7a2386b0822ef7f4e3609f891070927ccbe7bf5a`, `42515a00cb8118d0528302b86b80ecb22dc184f8`.
- Local pytest, compileall and Ruff validation are pending. The prior callback-suite PASS predates these commits and does not validate them.

---

## 2026-11-22 — Batch 06 Runtime Probe callback regression re-validation

- Developer-reported focused macOS run from `backend/`: callback suite **17 passed, 6 subtests passed in 2.64s**; targeted compileall completed without reported errors; targeted Ruff returned **All checks passed!**.
- This supersedes the prior 14-test callback-suite result for the current checked-out source state. It does not establish Windows-native, release trust/probe provisioning, packaged Runtime, or real-inference acceptance. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 Runtime Probe nested package-path symlink rejection

- Closed a path-validation gap for nested RuntimeRecord.package_directory values: callback resolution now checks each component from the canonical Runtime Root across both the package-directory and entrypoint portions, not just the final package-root component and entrypoint descendants.
- Added a regression for a symlinked parent directory that redirects a nested package path while the final package directory itself is not a symlink.
- Source: 006a2f42fbb403e43408824feb829b795eb42551; regression: 0457e632ee53a258b14cc15838ad353b6f543761.
- Developer-reported focused macOS validation: 14 passed, 2 subtests passed; targeted compileall and Ruff passed. Concurrent path-replacement races and Windows-native, signed release-policy, packaged Runtime and real-inference gates remain open.

---

## 2026-11-22 — Batch 06 reject symlinked intermediate Runtime path components (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

**Scope:** Runtime Activation path resolution and the independent probe-callback resolver now inspect every component between the managed Runtime Root and the entrypoint. Any symlinked package directory or intermediate entrypoint directory is rejected, even when its resolved destination remains inside the Runtime Root. This closes the gap where checking only the final file and final resolved containment could accept an internal directory symlink.

**Source commits:** Activation `e18aff2a1035bdc84905c8734e5bed7581e86cea`; probe callbacks `2c7256fa966f3af14e50e6a32c4b74f1f8790262`.
**Regression commits:** Activation `c848e683f0160e451ba9551598eeee743ce33b87`; probe callbacks `f705aabd66c9de7278005dd0d2e6b340bd2c5865`.

**Required developer-local validation from `backend/`:**
- `.venv/bin/pytest -q tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/python -m compileall -q agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`
- `.venv/bin/ruff check agent/inference/runtime_activation.py agent/inference/runtime_probe_callbacks.py tests/test_runtime_activation.py tests/test_runtime_probe_callbacks.py`

**Developer-reported focused macOS validation: PASS** — 37 pytest tests and 2 subtests passed in 3.04s; targeted `compileall` completed without reported errors; targeted Ruff returned `All checks passed!`. Exact commands and evidence boundary are recorded in `docs/history/VALIDATION_LOG.md`. Concurrent path-replacement races, general external-writer protection, signed release bootstrap, Windows-native acceptance, packaged Runtime acceptance and real inference remain outside this validation. Batch 06 remains OPEN.

---

## 2026-11-22 — Batch 06 POSIX Runtime Probe descendant cleanup

- POSIX probe supervision now terminates the complete process group immediately after the primary probe exits, rather than waiting for EOF from pipes that a descendant may keep open. This preserves the primary exit code and prevents a successful probe from being misclassified as a timeout.
- Added a regression where a descendant ignores SIGTERM and retains stdout/stderr handles.
- Source: `ec4f61d64e76df7577bba3df64711f06b01109e1`; test: `7280ef1418a60d8f41ca56380016c670c60af37f`. Developer-reported macOS validation: 13 passed, 5 skipped; targeted compileall and Ruff passed. Windows-native tests remain unvalidated on a Windows host.
- Updated the Runtime Probe contract/checklist to reflect the existing Windows Job Object process-tree supervisor and its still-pending native acceptance. No aggregate process-tree quota or OS sandbox is claimed.

---

## 2026-11-22 — Batch 06 Registry/Activation regression correction (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

**Developer-reported rerun from `backend/` against main commit `fe0adbfbde0a332de45b2ba957f46013136c2306`:**
- `.venv/bin/pytest -q tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, 45 passed, 11 subtests passed in 0.35s.
- `.venv/bin/python -m compileall -q agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, completed without reported errors.
- `.venv/bin/ruff check agent/inference/runtime_registry.py agent/inference/runtime_activation.py tests/test_runtime_registry.py tests/test_runtime_activation.py` — **PASS**, `All checks passed!`.

This confirms the corrected fsync-count regression expectation and the combined Registry/Activation test scope on the developer's macOS environment. It does not validate the complete Backend suite, Windows-native behavior, real Runtime binaries, production Release Bootstrap, packaged lifecycle, or model inference. **Batch 06 remains OPEN.**

---

## 2026-11-22 — Correct activation rollback fsync regression expectation

- Updated the pointer-directory fsync failure regression to expect three runtime-directory fsync attempts. Registry reconciliation is idempotent when the previous activation is already synchronized, so it correctly avoids a fourth registry write/fsync.
- No production code changed. Combined Registry/Activation pytest must be rerun; see docs/history/VALIDATION_LOG.md.

## 2026-11-22 — Fix malformed Registry synchronization regression fixture

- Replaced accidentally committed literal newline escapes in the Registry dependency-closure test with actual Python source newlines.
- No production code changed. Combined Registry/Activation pytest, compileall and Ruff validation are pending developer rerun; see docs/history/VALIDATION_LOG.md.

## 2026-11-22 — Batch 06: atomic activation-closure Registry synchronization (SOURCE COMMITTED; VALIDATION PENDING)

- Added `ManagedRuntimeRegistry.synchronize_active` to validate exact installed records and publish all affected active flags with one atomic inventory replacement.
- Activation and recovery now use this batch operation rather than per-record Registry writes. Added focused Registry and activation integration regressions.
- Local pytest, compileall and Ruff validation are pending; exact commands and source commit series are in `docs/history/VALIDATION_LOG.md`.
- This does not combine active-pointer and Registry files into one atomic transaction or close Batch 06.

## 2026-11-22 — Validate activation process-crash recovery regressions

- Developer-reported local macOS validation for `backend/tests/test_runtime_activation.py`: **22 passed in 0.30s**.
- Targeted `compileall` completed successfully; targeted Ruff returned **`All checks passed!`**.
- This confirms only the focused activation test module and its compile/lint checks. Packaged production acceptance and the remaining Batch 06 gates are still open. Evidence: `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06 activation recovery across process restart

- Added real child-process crash regressions before active-pointer commit (after backup publication) and after active-pointer commit (before Registry synchronization).
- The restarted parent constructs a fresh activation manager, runs recovery and verifies that the previous or newly committed activation is retained as appropriate and Registry active flags converge.
- Production behavior is unchanged. Focused local pytest, compileall and Ruff validation are pending; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-22 — Batch 06: POSIX package-tree durability focused validation passed

- Developer-reported macOS validation: **62 tests + 11 subtests passed in 0.52s** across Runtime Manifest v2 Installer, Runtime Registry and Runtime Activation.
- Targeted `compileall` completed without reported errors, targeted Ruff returned `All checks passed!`, and `git diff --check` was clean.
- This supersedes the earlier 59-test report for the same combined scope and includes the package-tree durability regressions. The assistant did not execute the local commands.
- Windows-native behavior, general filesystem power-loss guarantees, production release inputs and packaged Batch 06 acceptance remain open. Exact evidence: `docs/history/VALIDATION_LOG.md`; decision: ADR-103.

---
## 2026-11-22 — Batch 06: durable POSIX runtime package publication (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

- The installer now fsyncs every regular extracted package file and each directory bottom-up before publication on POSIX, rejecting unexpected symlinks, special files and multiply-linked files during the durability walk.
- After staging-to-final rename, it fsyncs the staging parent and managed runtime root before publishing registry records.
- If either post-rename directory fsync fails, it raises `runtime_package_publication_sync_failed` and preserves the final directory plus ownership marker for bounded reconciliation on the next explicit install.
- Windows behavior is unchanged; no Windows package-tree durability claim is made.
- Source: `7d559b985166fe12a65114da5237715f16f7019c`; regression tests: `461a7bf8a6f823c9049fc91ee4bd6a9f3297177d`. Local validation pending; exact commands: `docs/history/VALIDATION_LOG.md`. See ADR-103.

---

## 2026-11-22 — Batch 06: harden durable runtime registry publication (FOCUSED LOCAL VALIDATION PASS — macOS; DEVELOPER-REPORTED)

- Added POSIX application-state directory fsync after atomic managed-runtime registry replacement.
- If that fsync fails after replacement, the registry verifies the visible payload and attempts to restore the exact previous registry bytes (or remove a newly created file), followed by another directory fsync.
- If recovery is ambiguous, the installer preserves newly published package directories and ownership markers for the next explicit bounded reconciliation instead of deleting potentially referenced package data.
- Added registry and installer regressions for successful restoration, failed restoration, and preservation/reconciliation of owned package directories.
- Source commits: `f2b82cf5a144b505cc2ee42e14de586a1a50f6ad`, `a4886e40875a0e5bf81d4880542e33caa28c9d74`; tests: `919a71760242460eaadb9f94d53fb36560fc82cd`, `a9369f33c17711d78a31d063e9583168a95d6c66`; import-order correction: `3837673333c791f8c934366dd93dfbfdf859b323`; exception-classification correction: `ab29cc14791c073617476d9deff8ee6ff9a9652b`.
- Earlier developer-reported focused local macOS validation: **59 pytest tests + 11 subtests passed in 0.49s**. This is superseded by the newer 62-test combined installer/registry/activation run recorded at the top of `docs/history/VALIDATION_LOG.md`; targeted compileall, Ruff and `git diff --check` also passed in that newer run.
- This is focused POSIX registry/installer/activation validation only. It does not establish package-tree power-loss durability, arbitrary external-writer safety, Windows directory durability or full Batch 06 completion. See ADR-102.

---

## 2026-11-22 — Darwin Runtime Probe resource-limit correction validated

- Developer-reported macOS focused validation passed for `tests/test_runtime_probe_runner.py` and `tests/test_runtime_probe_windows.py`: **12 passed, 5 skipped in 2.56s**.
- Targeted `compileall` completed without reported errors; targeted Ruff returned **`All checks passed!`**.
- The corrected bootstrap applies CPU-time limits on Darwin and does not attempt the unsupported RLIMIT_AS operation. Non-Darwin POSIX address-space enforcement remains. Windows-native Job Object integration is among the skipped/unexecuted coverage and still requires a Windows host.
- macOS hard per-process memory isolation remains unsupported in this slice. This focused PASS does not establish packaged acceptance or complete UMRMP Batch 06. Exact commands/evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-22 — Correct Darwin Runtime Probe resource-limit handling (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- Developer-reported focused run exposed five pytest failures because macOS rejects the attempted RLIMIT_AS update in the bootstrap; the failed bootstrap prevented probes from reaching their entrypoints, cascading into exit-code, timeout and output-cap failures.
- Updated the POSIX bootstrap to apply the CPU limit on Darwin but apply RLIMIT_AS only on non-Darwin POSIX platforms. Lower inherited soft/hard limits are preserved.
- Updated the POSIX regression to assert CPU inheritance on all POSIX systems and address-space inheritance only where that mechanism is supported. Removed the Ruff-reported redundant local import.
- This correction does **not** provide a hard per-process memory cap on macOS. Darwin memory isolation remains open; Windows Job Object memory enforcement is unchanged.
- Source commit: 46fa1a2c3b0655af06de68779993eafcd4b6b2f0; regression commits: 42a1f2e6afd03d3bc28a4df2474938a86472a877 and ea1c7b25b8129a122d36a3f964abbb228e36919d (consolidated import cleanup).
- Corrected developer-reported macOS validation passed: **12 tests passed, 5 skipped**, targeted compileall completed without reported errors and Ruff returned `All checks passed!`. The skipped Windows-native tests remain unvalidated on a Windows host; Darwin hard per-process memory isolation remains unsupported.

---

## 2026-11-22 — Batch 06 per-process Runtime Probe resource ceilings (FOCUSED LOCAL VALIDATION PASS — macOS; WINDOWS-NATIVE ACCEPTANCE PENDING)

- Added a trusted POSIX bootstrap that applies RLIMIT_CPU and RLIMIT_AS before execve of the validated runtime entrypoint. The bootstrap respects lower inherited hard limits and does not use preexec_fn.
- Added Windows Job Object per-process CPU-time and committed-memory limits before resuming the suspended child.
- The code-owned ceilings are at most 30 CPU seconds (bounded by the signed probe timeout) and 512 MiB per process. POSIX virtual address-space and Windows committed-memory accounting are distinct platform metrics.
- Added regressions for POSIX inherited limits, Windows Job Object limit configuration and Windows dispatch. No manifest schema, release policy input, activation semantics or ADR-066 boundary changed.
- Source commits: 9d785302b4de59f1205eda513ac700a7f2dd2ac4, 47a897effedd4b8f2f3b70f1072181b775e54710, 2f8b0ff86e6734a63ec6ca9a3b6dc15b63b80f9b, 8ba81aa771edaeb5a1c903d43ec202650e7cc76b; test commits: 41b09a355c0de783ff8eb0025a3433555722594c, 6b509995187612f5cf44c4ffe22fd8e672af731d, 9cc7f072dbfa229f3f80510b2b7b4eca7a7b15c4, 941daaa8485f74ffcd9b7da1d5326f0baf6d8284, e5908ca46f87b0635ad83a8e6f3a96d8cb8c2f2d.
- Developer-reported corrected macOS validation passed: **12 tests passed, 5 skipped**, targeted compileall completed without reported errors, and Ruff returned `All checks passed!`. The skipped Windows-native tests remain unvalidated on a Windows host. This does not claim an OS sandbox, aggregate process-tree quotas, packaged runtime acceptance or completion of Batch 06.

---

## 2026-11-22 — Batch 06: enforce signed probe-policy freshness (FOCUSED LOCAL VALIDATION PASS)

- Removed the unbounded-lifetime policy-object cache from TrustedRuntimeProbePolicyResolver; each health/capability resolution now consults the trusted provider.
- The provider remains the sole owner of the bounded verified-manifest cache and enforces expiry plus installed-record sequence/digest matching. Provider failure or missing policy remains fail-closed.
- Added regressions for repeated lookup, provider rejection after an earlier successful lookup, and re-evaluation of missing policy. No manifest schema or candidate identity changed.
- Source commit: 876087e30380ca6931ba956e1fb234b034d4bfa4; tests: 5f2ac10da99aa6577924ecbb24a2beb7fa24ea3e. Developer-reported local validation: **31 passed, 2 subtests passed in 2.73s**, targeted compileall clean, Ruff **`All checks passed!`**; see docs/history/VALIDATION_LOG.md.

---

## 2026-11-21 — Batch 06: recover ambiguous active-pointer commit failures (FOCUSED LOCAL VALIDATION PASS)

- Activation restores the pre-activation pointer and reconciles registry flags when pointer publication reports an error after a possible atomic replace; failed recovery clears active flags best-effort and reports `runtime_activation_commit_recovery_failed`.
- Final developer-local rerun against source commit `0ee94f2b152a935e28776f727cbe1bab5044a1d4`: focused pytest **46 passed, 4 subtests passed in 0.67s**; targeted compileall completed without reported errors; targeted Ruff **`All checks passed!`**. Exact commands and evidence: `docs/history/VALIDATION_LOG.md`.
- This is a focused macOS automated-validation PASS only. It does not claim general power-loss durability, external-writer safety, Windows-native acceptance, packaged production acceptance or completion of Batch 06.

---
## 2026-11-21 — Batch 06: persist active-pointer deactivation (FOCUSED LOCAL VALIDATION PASS)

- Centralized POSIX runtime-directory fsync for atomic pointer writes and now also fsyncs the directory after removing an existing active pointer during deactivation/recovery.
- A directory-fsync failure is surfaced as `runtime_activation_state_write_failed`; recovery reconciles registry flags to inactive and fails closed rather than reporting successful deactivation.
- Added POSIX regressions for the successful fsync path and fsync failure handling. Developer-reported local validation: **45 pytest tests + 4 subtests passed in 0.81s**; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. Exact commands: `docs/history/VALIDATION_LOG.md`.
- This closes the missing directory-entry durability step for pointer removal only. It does not claim general power-loss durability, Windows-native acceptance or completion of Batch 06.

---
## 2026-11-21 — Batch 06: preclaim runtime staging ownership before directory creation (FOCUSED LOCAL VALIDATION PASS)

- Changed staging creation to allocate a cryptographically unique name, create and fsync its exact adjacent ownership sidecar, and only then create the private staging directory.
- Explicit-install recovery now removes valid marker-only claims left by a crash before mkdir as well as marked abandoned directories; unknown/unmarked entries and symlinks remain preserved.
- Added crash-window, handled-mkdir-failure, oversized-marker-preservation and recovery-capacity regressions; recovery enumeration is capped at 8,192 direct children and marker size is checked before reading. Developer-reported focused validation passed: **96 pytest tests + 15 subtests**, targeted compileall and Ruff; see `docs/history/VALIDATION_LOG.md`.
- This closes only the previous staging ownership-claim process-crash interval. Power-loss durability, external writers, final-directory/registry reconciliation boundaries, managed inference routing and packaged production acceptance remain separate.

## 2026-11-21 — Batch 06: installer publication reconciliation validation (FOCUSED PASS)

- Final test-only Ruff correction for two nested context-manager pairs: `e0364bebad5917fddfccadc8ce0011773cda5eb4`.
- User-reported focused validation: **92 pytest tests + 15 subtests passed in 1.90s**, targeted compileall completed without errors, and Ruff returned `All checks passed!`.
- This validates the focused installer/registry/activation regression scope only. Batch 06 and packaged production acceptance remain incomplete; unresolved crash and durability boundaries remain documented in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — Batch 06: reconcile interrupted runtime package publication (FOCUSED LOCAL VALIDATION PASS)

- Added a private package-local ownership marker before each new staging directory is renamed to its immutable final directory.
- On the next explicit install, under the installer lock followed by the shared runtime transaction lock, exact registry matches preserve committed packages and clear stale markers; owned directories with no registry identity/path reference are removed. Conflicting references fail closed; unknown or malformed markers and unrelated entries are preserved.
- Marker cleanup after registry publication is recoverable if the process exits before cleanup.
- Added crash-window regressions for interruption after directory rename but before registry publication, interruption after registry publication, activation after commit, and unknown-marker preservation.
- Source commits: c10198d48c301e5859dea2c8f433179b6d98318d, 58726743426e232716521397b3b66feeee13b41f, c49039b4cbebdccadd2bd7282ab89906d68dd02c, 0ad5660cb25e1f4f7739472e12687c62b830352b, 0d81dcc2f286ab1bf1cfb5567560e8cf18ae1bd6, 31c1ae4890c8b10a26a26078e58cb37c1b0da66d; tests: 5a6304525a98508e4ffd3264cddc7878c6fc8de4, f50acf9fa2b38149598142df7c6c0f76d6f7a767, 2915cbdafe9febb12726231fd1b9236e032d117c, 9b6374ff2c2304f5a1a68a7e9e0a3744806ecab7. Developer-reported focused validation for the related installer/registry/activation suite passed: 92 pytest tests + 15 subtests, targeted compileall and Ruff; see docs/history/VALIDATION_LOG.md.
- The staging-directory/sidecar creation window, power-loss durability, external writers, managed inference routing and packaged acceptance remain outside this slice.

---

## 2026-11-21 — Batch 06: ownership-marked abandoned runtime staging recovery (FOCUSED LOCAL VALIDATION PASS)

- Runtime installer now marks each newly created extraction staging directory with a private adjacent ownership sidecar.
- On the next explicit install, while holding the installer lifecycle lock, only staging directories with the exact MYAGENT marker are recovered and removed. Unmarked directories, malformed/unknown markers, symlinks and unrelated entries are preserved.
- Normal success/failure cleanup removes the staging directory and its ownership marker.
- Added regressions for removal of abandoned marked staging and preservation of unmarked/unknown entries.
- Post-correction developer-reported local validation passed: 87 pytest tests + 15 subtests; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. Exact commands and evidence: docs/history/VALIDATION_LOG.md.
- At the time of this earlier slice, it did not recover the marker-creation crash window or a crash after immutable final-directory rename but before registry publication. The marker-creation gap is superseded by the later preclaimed-staging entry above. It does not enable startup cleanup, production trust/replay, activation or inference routing.

---
## 2026-11-21 — Batch 06 runtime lifecycle recovery prerequisite

- Runtime activation status, activate and rollback API operations now require a configured controller and a successful startup recovery result (`active`, `rolled_back` or `deactivated`).
- Missing, unconfigured, not-run, failed or unknown recovery state fails closed with HTTP 503; controller injection alone no longer permits lifecycle API access.
- Backend app state now initializes recovery status explicitly as `not_configured`.
- Added API regressions covering all three lifecycle endpoints and nonterminal/missing recovery states.
- Rollback and rollback-availability now reject boolean backup schema versions; added recovery, rollback and controller-status regressions.
- Developer-reported focused local validation passed: 49 pytest tests + 7 subtests, targeted compileall clean and Ruff `All checks passed!`. This does not establish full Batch 06 or packaged production acceptance. See `docs/history/VALIDATION_LOG.md`.
- Source commits: API gate `df185f78bb75cd883e89fe2b51b7b0abde926ba6`, Backend initialization `f15af7e36cfd212cd7f5e638279adca89d26df7f`, API tests `2ffbf99fa673679d87480f0f15cf2f70af068678` and `376b0c4c6be0ac0d25351f5f72a89c1684879260`, terminal-state validation `421707ba85465a22ba7aba5ba06d65f7898d693f`.

---

## 2026-11-21 — Batch 06: managed runtime startup recovery gate (FOCUSED LOCAL VALIDATION PASS)

- Extracted lifespan recovery orchestration into `runtime_activation_startup.py`; synchronous recovery runs off the event loop.
- Recovery accepts only `active`, `rolled_back` or `deactivated`. Missing method, exception and unexpected return values mark recovery failed and preserve the existing API 503 fail-closed gate.
- Normal startup without explicit release composition records `not_configured`; this does not imply runtime readiness.
- Added startup lifecycle tests and an API regression for invalid recovery results.
- Source commits: `e522c1541489e50df2fcba04b77cb47eea17f239`, `ca1e8152e2c2cc21b65366d171e4351feb5345c5`, `534c47fde577d5186cf1ca4e1b410ff23f90cbac`, `246685c807de12e63dbfb78370e19fea6f50ba4b`, `f3c63ab35abdca515cf93b478c423542b55610a7`.
- Developer-reported broader lifecycle-recovery validation passed: 49 pytest tests + 7 subtests, targeted compileall clean and Ruff `All checks passed!`; see `docs/history/VALIDATION_LOG.md`. This is a focused slice only.

---

## 2026-11-21 — Batch 06: fail-closed runtime recovery snapshot handling (VALIDATION PENDING)

- Hardened recovery so only a schema-v1, structurally valid, installed and healthy previous activation can be restored.
- Corrupt/unsupported backup snapshots and unhealthy previous packages now fall back to deactivation rather than aborting before registry reconciliation.
- If pointer repair/removal fails (including symlink rejection), registry active flags are cleared before the error is propagated.
- Added regressions for corrupt backup JSON, unsupported schema, unhealthy previous runtime and symlinked active pointer.
- Source commits: `5bd5acc6fc9d75e5d34787587124d0b13bc18942`, `11f43d7bf498aa7effd97d5aa55b248ca6934af9`, `5547b5b2cc7d1c5ebe60309381cc0654319cf31a`, `d2d13a6eacf8f49e7f8ec77b51ea7f707dcd32d7`.
- User-reported focused local validation passed (2026-11-21): 37 pytest tests passed in 0.74s across activation/controller/composition/API; targeted compileall completed without errors; targeted Ruff returned `All checks passed!`. This is not full Batch 06 acceptance; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — Batch 06: exact-artifact runtime probe callbacks (FOCUSED LOCAL VALIDATION PASS)

- Added a release-owned probe policy model bound to the complete installed artifact identity: runtime/version/target, package SHA-256, manifest sequence/digest and candidate fingerprint.
- Added callbacks that map an executable path to exactly one managed registry record, require a matching release policy, and invoke the bounded POSIX runner with explicit health/capability arguments, timeout and environment.
- Health evidence requires exit code 0. Capability evidence requires a unique, bounded JSON string array of capability identifiers; malformed/nonzero/missing/drifted policy results fail closed.
- Added focused tests for policy binding, registry executable resolution, health status, capability JSON validation and nonzero probe failures.
- No llama.cpp flags or capability mappings are guessed. This is not yet wired into release startup and does not provide Windows process supervision, OS sandboxing, packaged probe policy or inference routing.
- Source commits: adapter `160dc73942fa3de7207d23297570d01a7f8cb6d9`, typing/import refinement `5682d7bff173c1b4ea4553809aacfd36f78a6666`, tests `a38c32b2288100eee2a65efd3825c626d499a330`, exports `b4e9a4957fc7934fd9f825ed04906ac0e7edea0b`, test import order `092d4d5743367d0e212cb9f3084e0114b6d61006`.
- Developer-reported local validation for the signed-manifest probe-policy integration: pytest **104 passed, 38 subtests passed in 5.46s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** after correction commit `5b3be23a455bd6651cf4bc5b90ebadb98055aed0`. The test fixture timeout was raised to 10 seconds before the successful pytest rerun. This is a focused slice only; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — Batch 06: bounded runtime probe process runner (FOCUSED LOCAL VALIDATION PASS)

- Added a POSIX-only, shell-free runtime probe process runner with package-root executable containment, explicit environment allowlist, bounded arguments, 30-second maximum timeout, 64 KiB per-stream output limits enforced during streaming, and a two-process concurrency ceiling.
- Timeout/output overflow triggers process-group termination. Nonzero exit status is returned as structured probe evidence; the runner does not invent command arguments or capability mappings.
- Added focused tests for success, nonzero exit, timeout, output overflow, path/symlink rejection, invalid arguments/environment, timeout policy and capacity exhaustion.
- Source commits: runner `59ccdd9d82cba92f128348e1c4a23235d5260265`, cleanup hardening `b5314176a19293e222034e0e40578b4297b30036`, environment allowlist `68d71a11457bc9bdb1da24cc390ef5ddfeca59c9`, nonblocking read handling `3d02d4100ddc78b7c8f789e6aa194b0cdf46cbf1`, invalid-Unicode input validation `96f647ad94f753c4ef05a460669dfb657ec83519`; tests `0bf5ac214da676eba70323b034013df4b48dbe6`, import cleanup `b37a0b979b203015cd3d70d12d283cd6794050a6`, invalid-Unicode regressions `be6c9f46da892ee458d6a49f7d8951b35c820ee9`.
- Developer-reported local validation on 2026-11-21: focused pytest **9 passed in 1.75s**, targeted compileall completed without errors, and targeted Ruff returned **All checks passed!** This validates only the runner slice. NUL-byte validation was corrected in commit `f295a596beaedaab5c5d8ead1ecb805f35544e89`. The runner is not yet wired as a default activation callback and does not establish Windows support, OS sandboxing, CPU/memory quotas, production probe policy, packaged activation or inference routing.

---

## 2026-11-21 — Batch 06: installer and activation publication transaction serialization (FOCUSED LOCAL VALIDATION PASS)

- Final user-reported local validation: **73 pytest tests passed, 11 subtests passed in 1.86s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!**.
- Corrected the remaining test-fixture timezone reference and Ruff findings, including the final import spacing in tests/test_runtime_manifest_v2_installer.py.
- Final test-only correction commit: 46d598eccc07e65c35dce16acd2ed59613e72dca; preceding corrections are recorded in Validation Log.
- This closes the focused automated validation for installer/activation lock serialization only. Concrete probes, crash recovery for interrupted installation, packaged release acceptance and managed inference routing remain open.

---

## 2026-11-21 — Batch 06: serialize runtime installer and activation publication transactions (FOCUSED LOCAL VALIDATION PASS)

- Added a dedicated cross-process installer lock to serialize use of candidate-bound resumable archive/sidecar paths and staging across cooperating Backend installers.
- Installer download and extraction use only the install lock; final immutable version-directory publication, registry reconciliation, atomic `register_many`, and failure cleanup also acquire the shared runtime transaction lock used by activation and registry mutation. Activation is not blocked by network download.
- Added process-level tests for independent lock domains, recursive installer-lock rejection, and installer tests proving download does not hold the activation lock while final registry publication does. Progress callbacks remain outside the short activation transaction lock.
- The install lock rejects same-thread recursive installation attempts. An initial developer-reported pytest run passed **73 tests / 11 subtests** and compileall completed without errors; Ruff found four test-only findings, corrected in `ef42e7ae55dd2c8c5d0efb166ac2b68b45eb21c6` and `32cbb4c7c0de545b612ef079dfc025f27e39ef3e`. The subsequent pytest rerun exposed a remaining `timezone.utc` reference (8 failures during shared test setup, 65 tests and 11 subtests passed); corrected to `UTC` in `4daabdd8ed60f4004ca2401e523f7b015179d6fe`. Final focused pytest, compileall and Ruff rerun passed; exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`. This does not implement crash recovery for interrupted installation or concrete runtime probes.

---
## 2026-11-21 — Batch 06 cross-process activation and registry transaction locking (VALIDATION PENDING)

- Added an application-state-root-scoped advisory file lock shared by registry mutations and activation, rollback, recovery and status transactions.
- The lock serializes cooperating Backend processes and threads, is reentrant within a thread, and rejects symlinked, non-regular or multiply-linked lock files. Read-only registry construction/listing remains non-provisioning.
- Added a spawned-process exclusion test and registry lock-file lifecycle assertions.
- Source commits: lock primitive `6931f6c2fafdf833b0d61002d1a061ac3ac6373c`, byte initialization `1a09933f02abf293ddda79a7e88d9ecafa2d352b`, import corrections `b3be69ffc521a1b514ceb1fc4fa1625b8b24f345` and `06bc132d2283f339a26857476d8c62da3d8b880e`, registry `93439eeef42a959e8448d780d5ff14c035175e34` / import ordering `d72f83d37a89b2fae66e6f811f87161de4372daf`, activation manager `7d6b4468c702adeafa4f32104e12183154b0596f`, controller `df8830070a2e83cd3bad349214dc933cb85f870a`, tests `1f3f62659edf203377caf44b399d5a37132a98d8` and `73be612604a73d4bacfd300a1fdde533706f616a`.
- **Focused local automated validation: PASS (developer-reported).** After corrections `1c8419f638d173637fe49619df7a6eb4bf085bae`, `3f3d94c87eb983637369f0866c26108f39670a10`, and `2dfd1449997c891adbee14dbcc8808a7091eab55`, pytest passed **68 tests / 11 subtests**, targeted compileall completed without errors, and Ruff returned **All checks passed!** This does not implement concrete release-owned probes or change ADR-066 inference routing; full Batch 06 and packaged acceptance remain open.

## 2026-11-21 — UMRMP Batch 06: Bound capability probe evidence (FOCUSED LOCAL VALIDATION PASS)

- Added the v2 manifest maximum of 64 capability identifiers and identifier-grammar validation for probe results and signed required-capability inputs.
- Malformed, oversized and duplicate required capability evidence fails before active-pointer publication.
- Source commits: manager `924d2768e997c9eb84c79de333bea302abbc2c2a`, hardening `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`; tests `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- User-reported focused validation: **60 passed, 11 subtests passed**, compileall completed without errors, Ruff **All checks passed!**
- This validates capability evidence bounds only; concrete release probes, execution timeout/isolation and packaged inference remain open.



- Added a 64-item bound and signed-manifest identifier grammar validation for runtime capability probe results and required-capability inputs.
- Duplicate required capability IDs and malformed/oversized evidence fail before active-pointer publication.
- Commits: `924d2768e997c9eb84c79de333bea302abbc2c2a`, `ff885ca0d7a5cd6d892d55f4d46dad8c81ca5a35`, `e76bd8f0a5366958a809429487ef0d95d1653224`, `7d3fd8ef9c3d29dffafdcd452c84c18103c66972`.
- Focused local validation is pending; no concrete platform probe or runtime readiness is claimed.


## 2026-11-21 — Batch 06 explicit release activation composition hook (FOCUSED LOCAL VALIDATION PASS)

- Added runtime_activation_composition.py to build the exact closure resolver, manager and controller over one shared ManagedRuntimeRegistry and the consent provider's trust-verified candidate lookup.
- Added RuntimeConsentCandidateProvider.activation_storage(), which validates release configuration and opens only the existing replay checkpoint without fetching a manifest or creating state.
- Exposed configure_release_runtime_activation() in main.py for release bootstrap before lifespan startup. It requires explicit host target and release-owned bounded non-shell health/capability callbacks; no defaults or CLI semantics are inferred.
- The hook refuses late configuration and controller replacement. Ordinary startup remains controller-disabled; startup recovery runs only for an explicitly injected controller. ADR-066 app-bundle inference isolation is unchanged.
- Added composition tests for no-network construction, shared registry/provider wiring, fail-closed missing release configuration, required probes and lifecycle guards.
- Source commits: composition 970b0c4361b5d40f970089ac64ec2a97394f33fe; provider accessor d6e0e2e9a14bad30600a2c4770a93164afdd76ff; main hook 9db699b8feada4d62f2cb33713cdae320a513587; lifecycle guard 58de6e38a984490975a8c22820fed17eb7da5b03; tests 7d82e67d9196d04814e42904c154ffb34b4e50d9 and 08e07eaef4d8f314cf0a20b238ecd57924ebd0a6; final lint/import fixes f9ad009f312134c550b27417733d8e1d7216ff79, 5b7fb0e01b8fd816801a9ea8aaa132b17e70c1a7, af3f07c0e0df6ce815ae1cfe0830118183413aee, ea33164572714e9fb5479f6a2c4638c1dceb0da5, 55cc42ea6551f29ae5d0aa298fcbee656a3d3f99.
- User-reported focused Backend validation: **56 passed, 11 subtests passed in 0.79s**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** See docs/history/VALIDATION_LOG.md.

## 2026-11-21 — Batch 06 trusted candidate lookup bridge (FOCUSED LOCAL VALIDATION PASS)

- Added `RuntimeConsentCandidateProvider.resolve_trusted_candidate(runtime_id, version)` as the exact signed-catalog lookup seam required by `InstalledRuntimeClosureResolver`.
- Candidate lookup reuses the consent provider's current release configuration, existing replay checkpoint and signed-manifest/catalog verification path; it requires an exact runtime/version and complete review metadata. Missing configuration/checkpoint and unavailable candidates fail closed.
- Factored current trusted-catalog loading for review and activation lookup. No startup network activity, replay provisioning, runtime activation, executable probing or inference routing was enabled.
- Added focused tests for exact candidate selection, absent candidates, invalid identity and missing release configuration.
- Commits: implementation `6ca496acbac1372afe73b11d0a28d58e56709c5f`; Ruff cleanup `448ed0e4916257fb41f39eefa2565a4b3d60bfe2`; test import ordering `9ddfb12819437d163eb7bd237629973d41b549e3`; tests `aeecc99ac672b871b0bc94ed966ea357a1d27140`.
- User-reported focused Backend validation: 41 tests + 11 subtests passed, targeted compileall completed without errors and targeted Ruff returned `All checks passed!` after correction commit `94b71f6d467f47605714cba8261576949adb6946`. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-21 — Batch 06 routing-boundary regression lint corrections

- Corrected the test import ordering and ensured the managed active-pointer fixture is valid and newline-terminated, so the regression genuinely tests a competing managed executable.
- Annotated `RuntimeRegistry.SUPPORTED_PLATFORMS` as `ClassVar[set[str]]` to satisfy Ruff RUF012.
- User-reported post-fix validation: `tests/test_runtime_bootstrap.py` **8 passed**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** See `docs/history/VALIDATION_LOG.md`.
- Commits: `163b44c2da68729684b0cc3d0fd254fa73859fda`, `499b6389e5b16c82b3ddf3ea389766da8f19485a`.

---
## 2026-11-21 — Batch 06: Protect bundled inference routing from managed activation

- Added a regression test proving that a Desktop-launched app with `MYAGENT_APP_BUNDLE_PATH` configured always resolves the llama.cpp executable from the signed app bundle, even when a different explicit executable and a managed `active-runtime.json` are present.
- This preserves ADR-066's bundle-only macOS execution boundary. Managed activation remains a separate lifecycle state and cannot silently replace the packaged inference engine in the app-bundle launch path.
- Source commit: `0ee61b8483141d9cf392975e79b3f1b9a41f5d70`. Focused local pytest (8 passed), compileall and Ruff all passed; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-21 — UMRMP Batch 06: Serialize Activation Controller Lifecycle Snapshots (FOCUSED LOCAL VALIDATION PASS)

- Serialized controller status, activation, rollback and recovery operations. Status reads installed inventory, active identity, rollback availability and recovery marker under the same transaction lock used by activation/recovery, preventing mixed snapshots during lifecycle transitions.
- Added a threaded regression proving status waits while the activation transaction lock is held.
- User-reported local validation: **30 tests passed, 11 subtests passed**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!**
- Source commits: controller `efe64095e3cd9b7726bcce35f41e7273c91fd38d`; import ordering `13563d285c1a8a9ba65c71b885ecc1c574c29481`; regression `606c27243e92baec4d1c919de16c3ef5fd153dd8`. See `docs/history/VALIDATION_LOG.md`.

---

- Serialized controller status, activation, rollback and recovery operations. Status now reads installed inventory, active identity, rollback availability and recovery status under the same transaction lock used by activation/recovery, preventing mixed snapshots during a lifecycle transition.
- Added a threaded regression proving status waits while the activation transaction lock is held.
- Source commits: controller `efe64095e3cd9b7726bcce35f41e7273c91fd38d`; import ordering `13563d285c1a8a9ba65c71b885ecc1c574c29481`; regression `606c27243e92baec4d1c919de16c3ef5fd153dd8`.
- Focused Backend tests, compileall and Ruff are pending developer-local validation. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-21 — UMRMP Batch 06: Exact Installed-Closure Resolver & Activation Controller (FOCUSED LOCAL VALIDATION PASS)

- Added `InstalledRuntimeClosureResolver` to map a trusted candidate's dependency-first closure to exact installed records by target, package digest, manifest identity, candidate fingerprint and entrypoint.
- Added `RuntimeActivationController` to compose exact closure resolution with activation, rollback and recovery. Required capabilities are derived from signed package metadata.
- User-reported focused tests passed: 29 tests + 11 subtests; targeted compileall completed without errors.
- Ruff initially identified one `I001` import-order issue in `test_runtime_activation_controller.py`; corrected in commit `d0eb00d3050f5eb58fbc40500dc7c434851802d0`. User reran the targeted Ruff command and reported `All checks passed!`.
- Focused local validation is PASS for 29 tests + 11 subtests, targeted compileall and targeted Ruff. Trusted-candidate lookup and bounded non-shell health/capability probes remain release-owned injection points; the controller is not wired by default. See `docs/history/VALIDATION_LOG.md`.

---
## 2026-11-21 — UMRMP Batch 06: Activation API, Startup Recovery Hook & Desktop Controls (FOCUSED LOCAL AUTOMATED VALIDATION PASS)

- Added authenticated Backend endpoints for activation status, exact runtime ID/version activation and explicit rollback. Client payloads cannot supply executable paths, probe callbacks, command arguments or capability policy; responses expose only bounded installed/active runtime identities.
- Startup now calls recover() only when a release-owned controller is injected. Recovery failure is logged and blocks activation lifecycle API operations. The controller is deliberately unset by default.
- Desktop now reads the installed-runtime inventory and exposes explicit Activate and Roll back confirmations through authenticated service calls. Controls remain hidden when no release-owned controller is configured.
- Added Backend API and Desktop service regression coverage. User-reported local validation: Backend 44 passed + 11 subtests, compileall and Ruff pass; Desktop 89 tests pass; scoped analyzer has 39 info-level lints and no warnings/errors. See docs/history/VALIDATION_LOG.md. Release-owned dependency-closure resolver, bounded health/capability probes, inference routing, packaged platform acceptance and real model inference remain open.

---

## 2026-11-21 — UMRMP Batch 06: Runtime Activation, Health Check, Rollback & Recovery (FOCUSED LOCAL AUTOMATED VALIDATION PASS; PRODUCTION INTEGRATION OPEN)

- Added registry-backed `RuntimeActivationManager` for complete installed dependency closures.
- Activation validates contained package/entrypoint paths and requires health plus capability probes before writing the active pointer.
- Added durable last-known-good pointer snapshot, atomic pointer replacement, registry active-flag reconciliation, explicit rollback and explicit recovery from corrupt/unhealthy/mismatched pointer state.
- Added focused tests for activation, capability mismatch, health failure, rollback, unhealthy-current recovery and corrupt-pointer recovery.
- Developer-reported local validation after syncing through `28f11af4d8cd0ec9a785e93181f2d7139f03df48`: **35 tests passed, 11 subtests passed**; targeted compileall completed without errors; targeted Ruff reported `All checks passed!`.
- Corrected macOS canonical-path test expectations and Ruff findings in commits `b9cdc1fb1ac92b70fc5cb699f410e9ef2e88c641`, `19262eb388e884dd8853d57fbd1abbaaba262305`, `4bb8192c03fc74b7a4045b423c6430a0bf010f7f`, `273df86d0c36df2e6ede280db54a481e11b98e21`.
- **Status: PASS for focused local automated validation only.** Production probe composition, activation API/Desktop wiring, startup recovery invocation, packaged platform validation and real inference smoke test remain open.
- Contract: `docs/protocols/RUNTIME_ACTIVATION_ROLLBACK_CONTRACT.md`; UMRMP: `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`; ADR-097.


---

## 2026-11-21 — UMRMP Batch 05: Runtime Downloader & Secure Installer (FOCUSED AUTOMATED VALIDATION PASS; PACKAGED ACCEPTANCE PENDING)

- Implemented resumable candidate-bound HTTPS download, exact size/SHA-256 verification, secure bounded archive extraction, dependency-first installation, immutable version directories and atomic inactive registry publication.
- Approval now triggers fresh signed-manifest/replay/candidate validation and one-time approval consumption before installation. Decline/Defer remain non-installing; Desktop validates installed-but-inactive results.
- User-reported local validation: Backend **52/52 tests PASS**, Ruff and compileall PASS; Desktop focused tests **85/85 PASS**. Analyzer completed with no errors/warnings and 96 info-level lints using `flutter analyze --no-fatal-infos`. Formatter validation was not run.
- Focused local automated scope is validated. Packaged acquisition remains pending release-owned trust configuration and replay checkpoint provisioning. Activation, health-check, rollback and inference enablement remain Batch 06 scope.
- Contracts: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`, `docs/protocols/UNIFIED_MODEL_RUNTIME_MANAGEMENT_CONTRACT.md`, `docs/protocols/RUNTIME_INSTALL_CONSENT_API_CONTRACT.md`; ADR-096.

## 2026-11-21 — UMRMP Batch 03: Trusted Runtime Catalog & Package Resolution (VALIDATED)

- Added a pure Backend resolver over already trust-verified Runtime Manifest v2 objects. It filters exact OS/architecture/backend/ABI targets, minimum app version and explicit capabilities.
- Candidates pin exact semantic versions and carry dependency-first required closures. Every dependency is independently checked against minimum app version and required capabilities; multiple signed versions remain separately pinned; missing or mismatched dependencies, duplicate identities, ambiguous roots and cycles fail closed.
- Candidate fingerprints bind signed manifest sequence/digest and package artifact, entrypoint, resource, dependency, capability, license and provenance metadata. Incomplete review metadata remains visible but not review-ready.
- Added focused tests, public exports, ADR-094 and `docs/protocols/TRUSTED_RUNTIME_CATALOG_CONTRACT.md`.
- Commits: resolver `678706c1a9e045c0dbef2cf1e71ae4b968c19c22`; tests `adadc0ae3f2dfd78c0745e6e8049ea626cc55d2e` and fixture correction `9afab3e248aa3989891a14ffc2d8fe9034859891`; exports `c80d5fd09317d00822b113e3fc3ad698de7cc6bf`; contract `38e67561d3b5454fc1a9a7efdb621622605d281f`.
- User-reported local validation: 44/44 focused tests PASS, targeted compileall PASS and targeted Ruff PASS. No install/API/Desktop/activation wiring or runtime acquisition was enabled; see `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — UMRMP Batch 02: Model Inspection & Runtime Compatibility

- Added engine-neutral `ModelRuntimeInspector` using approved-root inspection and bounded GGUF metadata parsing; task is an explicit input and unknown architecture/task states fail closed.
- Added immutable model capability requirements, declarative runtime capability profiles, and exact OS/architecture/backend/ABI + format/architecture/task/capability matching with structured rejection reasons.
- Safetensors and ONNX remain unsupported pending bounded metadata parsers. No runtime selection, installation, activation, execution, or app integration is enabled.
- Source/test commits: `474ab982d0c6cfbfbd9ecf276b25609c1bd00e97`, `4cc7f3957987042d6a533d374257692a10b1287b`, `c8903d86816812a5b03f594cf85fbbefebd44ee9`, regex correction `4b584993aa616f589b4c3565dbc83596c8d4b090`.
- Contract and architecture commits: `63f07c279d6e1898030d6ea32a60deba3ad7a3f9`, `c4717c55f9b10cfeb925bfd9bdc1f053bc24649c`, `22cd735295fd4f789ee9b93ec67e8ea463295399`, `6c5a5bcd8d8fb13f7f2577e2b6975f9d3af2ee4b`.
- Follow-up hardening commits: `712544a14b73e06d734d21e8f5bc704361936862`, `9882215e29aa0cfc29fb78f6811c039d996da7bd`, `a9f95ad7cbf92fd4e06b4567e58d4b9db8f2cbd4`, `e317da76cf707da9b08d55a921f2b7b17013ec0e`, `3e90d3162e2d2b14d7027a214a570d7d3b2b0ae0`, `6bec3a546edacb66fda132ef61167f75dcb61ebc`, `29b7f8b73995d0be33f8cfed243a1a5479505c43`, `c2f3ff72dc24d3cbcc481954f29848c5fe5d360c`.
- Developer-reported local validation: **20/20 focused tests PASS**, **46/46 adjacent regression tests PASS**, compileall completed without errors, and Ruff returned **All checks passed!** after the committed lint fixes. Batch 02's focused automated scope is validated; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Inline Chat message copy and edit/regenerate (FOCUSED AUTOMATED VALIDATION PASS)

- Added Copy under user and assistant text and inline Edit with Send/Cancel under eligible user turns.
- Editing truncates the persisted transcript at the selected user message, removes every later turn, and regenerates through the existing model-selection path using the retained prefix.
- Backend tests 8/8; Desktop focused tests 74/74; formatter check PASS. Analyzer reports seven info-level lints only, with no errors or warnings. Manual macOS acceptance remains pending.
- Attachment-backed and Computer Use-linked ranges are guarded to avoid losing source inputs or repeating operations. See `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.


- Added Copy under user and assistant text and inline Edit with Send/Cancel under eligible user turns.
- Editing truncates the persisted transcript at the selected user message, removes every later turn, and regenerates through the existing model-selection path using the retained prefix.
- Attachment-backed and Computer Use-linked ranges are guarded to avoid losing source inputs or repeating operations. See `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md` and `docs/history/VALIDATION_LOG.md`.

## 2026-11-20 — Guard source-less image-edit handoff

- A structured edit handoff without a valid source image now returns localized guidance instead of displaying internal routing metadata. Commit: 2e3a265dc1af89e5b8c0f0e4a73c676b99a4287d. Validation pending.

## 2026-11-20 — Image handoff prompt wiring correction

- Attached the internal image-task handoff instruction to the ordinary local text-model inference prompt. Computer Use session registration remains unchanged. Corrected test envelope fixtures to use real line breaks. Commits: 2a6069f884edc8c8745b12a5eef4832df3dbb649 and 4262d83abf60b83a465407668cee569c0f7680ab. Local validation remains pending.

## 2026-11-20 — Recover image-generation intent after text-model routing (FOCUSED AUTOMATED VALIDATION PASS)

- Expanded Persian generation intent to recognize delivery requests such as «یک تصویر ... به من بده», without treating generic «توضیح بده» requests as generation.
- Added strict text-model handoff: only an exact internal envelope with an allowed image task and byte-for-byte original prompt may transfer to the exact image model already selected by the user. Intermediate text response is not shown; the original Chat turn is not duplicated.
- No automatic model selection/substitution, cloud fallback, provider fan-out or retry. Computer Use and text-file disclosure are excluded; edit requires a valid source image.
- Formatter check passed with 0 changed files; image-task policy tests passed **14/14**; related Chat model-router, Composer and Native Inference tests passed **98/98**; scoped analyzer reported `No issues found!`.
- Real local-model marker compliance and end-to-end image generation/edit handoff remain pending. See docs/protocols/MULTIMODAL_CHAT_CONTRACT.md Section 3.3.

## 2026-11-20 — Conversation-wide RTL/LTR alignment focused validation PASS

- Fresh isolated-worktree validation: Dart formatter check **PASS** (0 changed files), conversation timeline Widget tests **22/22 PASS**.
- Scoped analyzer reports no errors or warnings; three info-level `prefer_interpolation_to_compose_strings` lints remain at lines 949, 969 and 1568.
- The source syntax repair is validated. Manual macOS visual acceptance across Persian/English conversations and wide/narrow windows remains pending.

## 2026-11-20 — RTL/LTR source syntax repair (REVALIDATION PENDING)

- Corrected literal escaped newline sequences in the conversation direction declarations in `desktop/lib/widgets/conversation_timeline.dart`.
- Repair commit: `292808883c168438f541fd8bd25feefd3a704750`.
- Formatter, focused Widget tests and analyzer must be rerun from latest main before acceptance.

## 2026-11-20 — Conversation-wide RTL/LTR alignment (SOURCE COMMITTED; VALIDATION PENDING)

- Chat direction is inferred from user-authored message script and applied consistently to all turns, text, user image attachments and generated images; the image-generation placeholder stays centered.
- Persian RTL and English LTR regression tests added. Formatter, focused tests and analyzer remain pending.

## 2026-11-20 — Particle animation formatting and focused tests (PASS)

- Both Dart files formatted; formatter verification reports **0 changed files**.
- Focused Widget suite passed **20/20** after formatting.
- Analyzer has no errors/warnings; three info-level style lints remain.
- Manual macOS visual/performance acceptance remains pending.

## 2026-11-20 — Particle animation focused validation (PARTIAL PASS)

- Fresh isolated worktree: focused Widget suite passed **20/20**; analyzer found no errors/warnings and three info-level style lints.
- Formatter check still reports two Dart files require formatting. Formatting and post-format revalidation remain pending.
- Manual macOS visual/performance acceptance remains pending.

## 2026-11-20 — Image particle alignment test correction (REVALIDATION PENDING)

- User validation exposed a one-logical-pixel mismatch in the test expectation for the final image's left alignment (actual offset 13, expected 12). Corrected the regression assertion; production layout was not changed.
- Test correction commit: `e5d7248ddbfe1a4790e5c2a4658d19b90dfbd45f`. Focused tests must be rerun; no PASS is claimed yet.

## 2026-11-20 — Particle painter source repair

- User validation exposed a truncated orphaned glass-light painter fragment and missing explicit `PointMode` import. Removed the legacy fragment and added `import 'dart:ui' show PointMode;`.
- Repair commit: `91337a9ba74818b6eeb1e2074b7fc3a23fea4a03`. Revalidation is pending; the preceding focused Flutter test run failed to compile and is not a PASS.

## 2026-11-20 — Image-generation particle morph animation and centered loading frame

- Replaced the frosted-glass drifting light with a Flutter CustomPainter implementation modeled on the supplied HTML reference: 2,000 particles transition among a sphere, torus, wave sheet and trefoil knot, with continuous 3D rotation, perspective projection and shifting blue/violet/cyan hues.
- The loading placeholder is horizontally centered in the conversation pane. The completed generated image retains the existing left-aligned transcript layout. Both states use the same 1:1 frame geometry, now capped at 380 logical pixels to match the HTML reference; Save-on-hover remains unchanged.
- Desktop source commits: `766fb705ae439980244738b070e8ddaf07385a8a`, `f036fd1793d01140260c1f696cb483e0e6c4ebb7`, `978685765bd4a769cebf3c48d96a5c7ea14cf553`, `d951cc61098c486d712cd14daf651ccbee92bd27`, `89a76391240d6636344feb4b11452a63e211c888`, `83079de7bcb8d406635fd28ab1384963aa54b00c`, `32886cf4238f791a69516b2165ce2631b526880c`, `d5599065d5ecf6b3eb789821e6eb910b66f02d80`; Widget test commit: `d11845b5f281424deac844c6a580790a8d64db7b`.
- Formatter, focused Widget tests, scoped analyzer, macOS rendering/performance and manual visual acceptance are pending. No validation PASS is claimed.

## 2026-11-20 — Lazy Chat conversation persistence
- Follow-up type-safety correction: explicitly reject a null create response before reading/binding its conversation map. Desktop commit: `b4f0b927892ce08e74a50f691737fb450c176208`.


- App startup and New Chat no longer create empty Backend conversations. They reset to an ephemeral Composer draft; the first valid submitted operation creates and binds the conversation ID.
- Backend History listing excludes empty conversation records without deleting legacy files. Added a store regression test for this visibility rule.
- Desktop commits: `d1aaef53c33759bf029d2ed0a1e065ea5842889d`, `640b866119aaae5e77fe445750087b7c9d466493`. Backend commit: `29b7a7aacda33922d618a6fc8fba049ba9eede54`. Test commit: `5e0f8237457b119ee78c8b5ea1f7253eb83f9857`. Contract: `docs/protocols/CHAT_CONVERSATION_LIFECYCLE_CONTRACT.md`; ADR-091.

## 2026-11-20 — Correct attachment/prompt adjacency regression assertion

- Flutter reported equal adjacent layout boundaries for the pending attachment and prompt TextField (`453.0`), so the regression test's strict `<` assertion was incorrect. Changed both checks to `<=`; containment within the black prompt surface remains asserted.
- Formatter and scoped analyzer passed in the developer run; the focused widget suite must be rerun against test correction commit `f9eeff66157ff67bec05741dd5d87be52a3bd0f8`. Validation remains pending.

## 2026-11-20 — Place selected attachments inside the prompt input surface (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Moved pending image previews and other-file filename chips into the black prompt-input surface, directly above the prompt TextField. The prompt editor remains available below the attachment; the surrounding glass frame no longer hosts the selected-file preview.
- Added Widget regression coverage for image and non-image placement and prompt-field continuity. Source: `bdfa0d60603027bbd3e6cc410f62bcd114f33a2c`; test: `7e8694657d92e41495b4f5b5d8f13b5339aa707c`. Local validation is pending; see `docs/history/VALIDATION_LOG.md`.
## 2026-11-20 — Generated Chat image presentation and Save As (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Generated/edit result images render directly in the Chat timeline without the assistant message bubble or the “Image generated. Save it to keep it in your local image library” instruction.
- The Save icon is an overlay at the image's upper-right corner, hidden until pointer hover. It opens the native save dialog and exports the original PNG/JPEG/WebP bytes to the user-selected path. Cancelling the dialog leaves the transient asset unchanged; no filesystem path is written into Chat history.
- This is a file export, not an implicit save into the managed Chat image library. The existing backend asset ownership/retention contract is unchanged.
- Source commits: desktop/lib/main.dart 754e0cb093adc56a3de2e74d28a81ba96e55d3d0 and callback cleanup ee830566e9eb06c770326d85e955ec11aef8382b; desktop/lib/widgets/conversation_timeline.dart 7eb6d2116e5d7415387bbc27c3bf199f5563715e, key correction 867d25d55dd6fbd51470c0252971b1bf01722bdc, FilePicker API correction f7926da0b566982b762ffdb211bc2d74d5423067 and legacy diagnostic visibility correction c1890a450513154d594c7bc0c3d8f9f8f45c7bff and small-preview hover hit-area correction b6ca4a590a605fc005ac32d28830cf76959a4bb2; timeline regression test 008fa63d60e3ee62dfba8baa691f213f65106607 and legacy-message fixture correction 23d7433373f756e4d3000ad3fff12532492a5954.
- Validation: PENDING. From desktop/, run flutter test test/widgets/conversation_timeline_test.dart, dart format --output=none --set-exit-if-changed lib/main.dart lib/widgets/conversation_timeline.dart test/widgets/conversation_timeline_test.dart, and flutter analyze lib/main.dart lib/widgets/conversation_timeline.dart. Then verify on macOS that hover reveals the icon and Save As writes the image to the chosen location.

---

## 2026-11-20 — MLX image-generation RAM-gate removal validation PASS

- Developer-local focused Backend validation after the Ruff correction: 12/12 unit tests passed; targeted `compileall` completed without errors; targeted Ruff returned `All checks passed!`.
- Validation log: `docs/history/VALIDATION_LOG.md`. Actual MLX-Gen/FLUX activation and generation/editing on the target Mac remain pending.

## 2026-11-20 — Remove fixed MLX image-generation RAM admission threshold

- Removed the hard 8 GiB available-RAM rejection from MLX-Gen activation, generation and editing. Available RAM remains reported for diagnostics but no longer blocks the request.
- Existing safety/resource controls remain: Apple Silicon and Metal checks, pinned runtime/model integrity and capability verification, one generation at a time, bounded dimensions, process timeout/cancellation and temporary-output cleanup.
- Low-memory generation may now fail inside MLX/Metal due to allocation pressure or OOM; this change does not guarantee that a selected model fits in physical memory.
- Source commit: d5430797e8fff15d0519b0be16d491326a1ef9dc. Local Backend tests, compileall and Ruff are pending.

## 2026-11-20 — Image-generation prompt intent precedence correction (FOCUSED VALIDATION PASS)

- Corrected the edit-intent matcher that misclassified `make a car picture` as image editing because the generic verb `make` was matched before the noun `picture`.
- Generation prompts such as `make a car picture`, `Create an image of a car` and `Draw a red sports car picture` now resolve to generation even when an earlier source image exists in the conversation.
- Explicit edit instructions and contextual follow-up edits with a source image remain supported.
- Source commits: classifier `a42a3b7bc0559be463ef69027c9fe2d203fda125`; regression tests `dcc80397b6697b4ce191055f22e6bb4878c9b396`.
- Developer-local validation: dedicated policy tests **12/12 PASS**; combined four-target Flutter suite **110/110 PASS**; scoped analyzer **No issues found!**. Actual MLX-Gen/FLUX runtime generation, editing, asset lifecycle and macOS visual QA remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Chat image-edit intent and source-image continuity correction (FOCUSED VALIDATION PASS)

- Chat now recognizes named-object color-change instructions (for example, `change color M to gold`) as image-edit intent instead of falling through to ordinary text/vision response handling.
- If the current prompt has no new image attachment or explicitly selected source asset, edit dispatch can reuse the latest preceding user-authored Chat message containing valid image bytes and an `image/*` media type. Assistant messages and invalid payloads are not eligible source images.
- The existing exact local image-model selection, native Edit endpoint and ChatAssetManager transient asset ownership remain the execution boundary; this change does not claim that the MLX-Gen runtime has been activated or that a real edit has succeeded.
- Source commits: policy/source lookup `cf5d3b8a6c67a7884af8fe0430c5f804bdae86df`; Chat dispatch `79105a77ff35c37cb0093af687ea3b61427cf8d`; regression tests `c7af2491a2086f24993f41bb257061fcaf9a476a`; regex correction `41506a5af6438347c878b82338673baba00b36fb`.
- Developer-local validation: dedicated policy suite **11/11 PASS**; combined four-target Flutter suite **109/109 PASS**; scoped analyzer **No issues found!**. Full FLUX runtime activation, real edit and asset lifecycle remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Focused MLX-Gen Image Provider Desktop validation PASS

- Developer-local targeted Flutter suite passed **98/98 tests** across Chat model routing, Active Providers panel and NativeInferenceService tests.
- Dart formatting was applied to seven targeted Desktop files; the repeated check-only formatter command passed with **0 files changed**.
- Scoped Flutter analyzer completed with **0 errors and 38 info-level style lints**; this is not a zero-issue analyzer result.
- Focused Backend validation remains 15/15 tests, compileall and Ruff PASS. Real Apple Silicon MLX-Gen activation, Generate/Edit, asset lifecycle and macOS visual QA remain pending. Evidence: `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Developer-local Backend validation PASS

- Developer ran the focused MLX-Gen image Provider Backend suite locally: 15/15 unittest cases passed; `compileall` completed without errors; Ruff reported “All checks passed!”.
- Desktop Flutter tests, Dart formatting check and Flutter analyzer remain pending. Apple Silicon runtime generation/editing and asset lifecycle acceptance are still separate gates.
- Validation evidence is recorded in `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-20 — Active Image Provider interaction polish (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The Add Image Provider dialog now excludes already-registered models, preventing duplicate-add conflicts. Toggling a selected image Provider refreshes its runtime verification detail.
- Source commits: `136ed072b428ab516db435ee3742aa3455257dcb`, `8d7708d1a50d00d8fd02d71c323cceba53844329`, `6381be37057f087d86b8e690821f1d9ceb4696a8`.
- Local Backend/Flutter validation remains pending.

---

## 2026-11-20 — Typed Provider identity validation hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The persisted image Provider store now validates the deterministic Provider ID and LocalModelRef-compatible model ID grammar before loading or saving records. Invalid registry identities fail closed.
- Source commit: `e98792452a67149f22a34198564d7c2f5463c6b1`. Local Backend and Desktop validation remain pending.

---

## 2026-11-20 — Final fingerprint-state inventory hardening (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Chat inventory now marks an image Provider executable only when the stored enabled state, exact current runtime/model fingerprints and VERIFIED capability-registry evidence all match.
- Active Providers can inspect disabled image Providers; the panel displays whether runtime evidence is currently verified or requires revalidation.
- Desktop service tests cover image Provider list/add/enable/remove; Provider panel and Chat specialty Widget tests cover status and selection presentation.
- Latest source commits: inventory evidence check `0ea334c7fd00310415daa1526e45f47f59eb53dd`; Desktop service client `cf2f8bbe8a76349ded162b8a05219fdeb09538b2`; Active Providers detail/status `b81993fe319b6c1fce78431073d9807416e6328c`; provider panel interaction `a7906d2ad13a14c0e0c707e99389143ab3665411`; Native service lifecycle tests `9d49f8b7d4f21778f8acc55d44bda80d4a8c05bf`; Provider panel tests `83b79816fad6fcc38216c9a43a84be8cba69e52c`; Chat model test `15bb557d2fec8da13ff1251debb203061cfbd278`.
- Local validation remains pending; no PASS is claimed.

---

## 2026-11-20 — Image Provider execution-time enforcement and Desktop lifecycle coverage (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Generate/Edit now check an existing typed Provider record at execution time. Disabled Providers cannot continue running after first capability verification; only the declared first-generation probe is allowed while a new Provider is disabled.
- Existing Provider execution requires exact runtime/model fingerprints. Stale fingerprint bindings are rejected; they are never silently rebound. Inventory exposes runtime verification only when enabled state, exact fingerprints and VERIFIED capability evidence agree.
- Added Backend tests for disabled-provider execution and fingerprint mismatch, plus Desktop service tests for list/add/enable/remove and a Provider panel Widget test for Enable/Remove actions.
- Follow-up source commits: Backend execution guard `a4a5ef925f4efdd624d4adbaa2291861fd8b53d5`; Backend execution tests `7da451c8103592ba2dc4c81face6df37fa0ccc1b`; Desktop Provider service repair `dcfd055b557559b2ea15da2ce3b1413f8e3b54a6`; Desktop Provider panel completion `f4dccf8603914f339c0202211e702f505b4e6862`; Desktop Provider UI/runtime status `b81993fe319b6c1fce78431073d9807416e6328c`; Desktop service tests `9d49f8b7d4f21778f8acc55d44bda80d4a8c05bf`; Provider panel tests `83b79816fad6fcc38216c9a43a84be8cba69e52c`.
- Local validation remains pending; no PASS is claimed.

---

## 2026-11-20 — Typed MLX-Gen Image Generation Provider lifecycle (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a persistent, typed image Provider registry separate from generic ProviderRegistry/ProviderFactory. It stores model/runtime identity, pinned revision and exact fingerprints without storing arbitrary model paths.
- Added authenticated add/list/enable/disable/remove endpoints. Provider creation requires a downloaded pinned artifact and matching live activation; new records start disabled. Enabling requires VERIFIED capability evidence for the same runtime/model fingerprint pair.
- Active Providers now exposes a dedicated MLX-Gen add flow and enable/disable/remove actions. These actions never route through generic HTTP/Ollama and removal never deletes model artifacts.
- Chat Add Model displays Image Generation Provider state and keeps its assignment independent from Text and Vision. Removing the Chat model chip does not disable the Active Provider. Disabled verified image Providers are excluded from executable Chat selection; declared first-generation verification remains available.
- Generate/Edit continue to use the existing MLX-Gen adapter, fingerprint checks and ChatAssetManager asset lifecycle.
- Source commits: Backend store `0735b98fdc311dde64b36e2df72c30d6a4ad9035`; Backend API final correction `044bdbb71445f37e791b0385c07adffe70fcb76c`; Backend tests `c005f5a946354c68af7b79a77410e0fdff26c132`, `ce3aa6b0c94c4be95333614ffe562b2dd987cdb1`; Desktop Provider service `23827bc58aa580857856ae10e7ccb34249e81de6`; Active Providers panel `ef61452895955159e79a6f9d5f5b5c5b4f841657`; Chat inventory `4688510c5ca51812dae9b245d0eba6bfd97dd982`; Chat picker `7c0a9cda6c16194b4fd98eb11276d9acdc26e168`; Widget regression `15bb557d2fec8da13ff1251debb203061cfbd278`.
- Local Backend/Flutter validation, formatter/analyzer and real Apple Silicon runtime acceptance remain pending. No PASS is claimed.

---

## 2026-11-20 — Recognize FLUX.2 Klein Diffusers folder structure (FOCUSED BACKEND VALIDATION PASS)

- Local image-folder discovery accepts the exact FLUX.2 Klein Diffusers layout (`model_index.json` + `transformer/config.json`) alongside the existing root-`config.json` layout. It validates the declared pipeline/transformer classes and requires non-empty safetensors weights.
- A follow-up fix removed the premature root-`config.json` precondition that prevented Diffusers-layout validation from running. Source commit: `720b07e656ab848091826c7c7c6b7bc61b3a2116`.
- Developer-local focused Backend suite passed **24/24 tests**; targeted compileall completed without errors; targeted Ruff returned **All checks passed!** See `docs/history/VALIDATION_LOG.md`.
- Discovery remains metadata-only: the candidate stays runtime-unverified and generation-disabled until the pinned MLX-Gen capability probe succeeds. Actual model inventory response, activation, image generation/editing and asset lifecycle remain unverified.

## 2026-11-20 — Local Provider specialty inventory validation

- Resolved the lazy-sidebar viewport test issue. The focused Provider panel Widget suite now passes 11/11 after the test scrolls back to the Image specialty before selecting it. Three touched Desktop files were formatted; the formatter verification reports zero changes. Scoped analyzer completed with two non-blocking info-level curly-brace style findings.

## 2026-11-20 — Specialty inventory Widget viewport regression follow-up

- The first test correction scrolled down to the Unclassified item but left the ListView at the bottom; the test then attempted to tap the Image specialty while it was off-screen. Updated the test to scroll back to the top before selecting the Image specialty and its inventory item.
- Follow-up test correction commit: `81b29ca56b85b6a8ea05fadbde1310840a3b9072`. Developer-local rerun is pending.

## 2026-11-20 — Scroll specialty inventory in unclassified-model Widget regression

- Corrected the local Provider specialty Widget test to scroll its specialty ListView before tapping the final Unclassified local models item. The UI correctly virtualizes off-screen ListView children; the prior test attempted to find an item before it had been built.
- Test correction commit: `72477562ecb9232bb399a1edbf85f03f115d4111`. Developer-local rerun is pending.

## 2026-11-20 — Preserve specialty metadata for imported local packages

- Corrected read-only specialty annotation so imported package inventory rows, which are identified by `package_id`, receive the same `detected_capabilities` metadata as manually copied folders identified by `model_id`.
- No Provider registration or runtime activation behavior changed. Ruff import-section spacing was normalized in the same source correction.
- Source commit: `9110ea80424ae6c750c056a355b69dd343086838`. Developer-local rerun is pending.

## 2026-11-19 — Unified local-model inventory validation corrections

- Corrected the manually copied model-folder regression to compare canonical resolved paths on macOS.
- Fixed the new Local Provider reconciliation module's module-docstring/import separation and removed the obsolete standalone image-model inventory section after the UI was unified.
- Source/test commits: 693b63766d3d3a7e8acebb2b728a5c06bf9d8fa7, 7cd655c0ae3b5ce08b85f444b59ba8c8482a29e6, a2319d07f9a8eb68f5ce8c7cfd087d45d39b5a53.
- Developer-reported initial focused Flutter test passed 10/10. Backend suite had 85/86 passing; the path assertion was corrected. Ruff reported 26 findings and Dart formatter reported three files needing formatting. Post-correction validation remains pending; no clean lint/format or complete Backend PASS is claimed.

## 2026-11-19 — Refresh downloaded image-model inventory when opening Chat Add Model

- Fixed stale image-model inventory in the Chat picker: Add Model now refreshes Providers and the downloaded local image-generation inventory before constructing the selection dialog, then passes the newly returned image-model list into the dialog.
- Added a Widget regression for the refresh callback and visibility of a refreshed FLUX-like folder model in Image generation & editing. The test harness uses a desktop-sized viewport so the specialty sidebar item is in the dialog's visible hit-test area.
- Developer-local command `flutter test test/screens/agent_home_provider_selector_test.dart` passed **12/12 tests** on commit `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`.
- Production source commit: `65ead926220af8958b57e4bf95298d0e478191e4`; regression/harness commits: `00faf76ae6c0b6af2fda7b6d041adc3039c4580e`, `71e504615d3a1e15ad92cca974ba43a6f7b8b974`, `9c9f76a616228a52f90b920b55d15fad438e3c3e`, `c266c3d51ba283062e4307897d7d5fa9e5fb538f` and `4b4ff5f06c3c3859cb7912c338894ac87d2784c7`.
- This PASS validates the focused Widget flow with a controlled fake inventory only. Actual Backend discovery of the user's FLUX folder, MLX-Gen capability activation, real generation/editing, asset save/reload and broader Desktop validation remain pending.

## 2026-11-19 — Focused Chat model/provider Flutter regression validation

- Corrected the Vision Widget regression to scope specialty-label matching to the Vision sidebar and to verify the selected-model rail's vertical position below the Composer frame, matching the actual sibling layout. The stale Composer expectation for a non-existent `chat-image-generate` control was removed in the preceding test correction.
- Developer-local four-target Flutter suite passed **93/93 tests** on `7e1791e6787eae9843f3aa75110c55ba76a46b29`.
- Scoped analyzer has 27 info-level lints (no errors/warnings); the formatter check still reports six files needing formatting. Full Desktop and real FLUX runtime acceptance remain pending.

## 2026-11-19 — Local image-folder Backend validation passes

- Developer-local focused Backend suite: **22/22 tests passed** across local image-folder discovery, MLX-Gen adapter and image-generation API tests.
- Targeted Python `compileall` completed without reported errors; targeted Ruff returned **`All checks passed!`** after the final import-spacing correction (`9db50ea6231425221a3e2855a4d968c2040e4d16`).
- Flutter validation and real Apple Silicon FLUX runtime activation/generation/editing remain separate pending gates.

## 2026-11-19 — Correct remaining Ruff I001 separator

- Removed the extra empty line between the local image-folder module's final import and `_FOLDER_ID`, matching Ruff's reported expected diff. The developer's latest run had 22/22 focused tests pass and compileall complete without reported errors, while Ruff still failed `I001`; post-correction Ruff confirmation is pending.

## 2026-11-19 — Normalize final local image-folder import spacing

- Normalized the final blank-line layout around the `__future__`, standard-library and project imports, and module constants following Ruff `I001` feedback. Local Ruff confirmation remains pending.

## 2026-11-19 — Isolate canonical-path alias test fixture and refine Ruff import layout

- Fixed the macOS canonical-path alias regression fixture to allocate its symlink parent with a dedicated temporary directory, preventing collisions with stale or concurrent `/parent-alias` entries and ensuring cleanup.
- Adjusted import-section spacing in the local image-folder resolver after Ruff continued to report `I001`. The developer's preceding run had 21/22 tests pass with the canonical-alias fixture error; Ruff remained failing. Post-correction local rerun is pending.

## 2026-11-19 — Correct local image-folder Python import grouping

- Added the required blank-line separation between the `__future__` import section and standard-library imports in `backend/agent/inference/local_image_folder.py` to address Ruff `I001`.
- Developer-reported focused Backend validation immediately before this correction passed 22/22 tests and targeted `compileall`; Ruff still reported `I001`. Post-correction Ruff and regression rerun remain pending.

## 2026-11-19 — Canonical managed model-root path correction

- Fixed local image-folder discovery and activation to operate on the resolved canonical managed model root while preserving the configured path's safe parent-directory aliases (notably macOS `/var` to `/private/var`).
- Added regression coverage for discovery and activation through a parent-path alias. The model-root directory itself and model folders/files remain protected against symlink traversal.
- This corrects the developer-reported initial focused test failure; local rerun and Ruff confirmation are pending.

## 2026-11-19 — Activate manually managed MLX image model folders

- Chat → Add Model → Image generation & editing now lists eligible direct-child model folders copied into the configured managed model root, as well as completed Hugging Face image packages.
- Backend resolves a deterministic folder identity inside the canonical model root, validates a JSON-object `config.json` and non-empty safetensors weights, and requires an explicit MLX-Gen text-to-image capability probe.
- Generate and Edit revalidate the same inventory fingerprint. Existing Hugging Face model activation remains backward-compatible. GGUF Text/Vision Provider discovery is unchanged.
- Discovery and activation do not move, rewrite or delete model files. Arbitrary formats are not implied to be supported.
- Backend/Flutter local validation and real Apple Silicon FLUX activation, generation and editing remain pending. See ADR-089 and `docs/history/VALIDATION_LOG.md`.

## 2026-11-19 — Discover manually copied model folders

- Added read-only discovery of direct model directories under the configured managed model root and display them in Downloaded Models with a runtime-unverified status.
- Added a Downloaded Models refresh control. Discovery does not import, modify, hash, activate or enable generation for copied folders; symlinks are not followed and file scanning is capped at 20,000 entries.
- Backend/API, Desktop and regression source commits: `11ffc6ee21d20eb1158695a4271aeeec20334b4d`, `76a5a8f239347f5a20ad4d641106a7f6e09b490e`, `f99fc8406e37608080001906e9387dfe45f9a9b7`, `cd8969bb7e3e1c269a6da0ee1506bb75ea9d376b`, `1802b6bd9f950056154885eff90cf99e12ac4ca5`, `1992138d45f76047ac79373f18ae71a001f392bc`, `572f9d7ac1ece9526f652d734d65757eae782fbb`.
- Local validation and manual FLUX folder visibility verification remain pending.

---

## 2026-11-20 — Correct MLX image output byte-limit lookup

- Fixed Generate and Edit to use the canonical MAX_IMAGE_BYTES constant from agent.inference.image_input instead of a nonexistent ChatAssetManager class attribute.
- Existing byte-limit enforcement, WebP fallback and ChatAssetManager quotas are unchanged.
- Source commit: 53e971f84ac9f060ebfa80e209f6764ddbc302a. Focused local validation and real generation retry are pending.

## 2026-11-20 — MLX image output-size correction focused validation

- Developer-reported focused Backend suite passed 35/35 tests; targeted compileall completed without reported errors and Ruff returned All checks passed! after source commit 53e971f84ac9f060ebfa80e209f6764ddbc302a.

## 2026-12-04 — CU-I.1 focused validation rerun

Developer-reported focused Backend pytest: **101 passed, 1 AnyIO deprecation warning**; targeted compileall completed without diagnostics. Ruff reduced to one I001 import-order finding, corrected in source commit `35d6243c`. Final Ruff and post-correction pytest/compileall reruns are pending; no final post-correction PASS is claimed.
## 2026-12-04 — ADR-080 CU-I.3 OpenAI structured-output source wiring

- Added explicit trusted computer_use_tool_mode; native remains default and structured output is restricted to OpenAI Chat Completions.
- Bound mode through trusted capability profile and Session lease; AgentContainer selects a decoder scoped to the exact negotiated Tool set.
- Added immutable strict JSON-Schema response_format transport projection and DynamicHTTPProvider enforcement without native tools.
- Structured responses normalize to the existing ProviderToolCall/ProviderToolIntent and Request-bound ingress/admission path; no fallback or new execution authority.
- Added focused regression tests. Developer-local pytest/Ruff/compileall and live Provider acceptance remain pending.

## 2026-12-04 — CU-I.3 structured-output regression fixture and Ruff corrections

- Corrected the OpenAI structured-output transport regression fixtures to satisfy the closed versioned JSON-Schema envelope, including the required non-empty `intent.anyOf`; the explicit Provider-mode mismatch test now reaches the runtime mode guard.
- Corrected reported Ruff findings across Provider Tool adapter/capability/response-adapter/HTTP source and focused tests. Retained the cross-version `Z` timestamp normalization with a targeted lint suppression.
- Developer-reported pre-correction focused pytest: 119 passed, 2 failed, 42 subtests passed; compileall completed without diagnostics; Ruff reported 18 findings. Post-correction local reruns are pending.

## 2026-12-04 — CU-I.3 final import-order follow-up

- Developer-reported focused pytest: **121 passed, 42 subtests passed**, with one non-failing AnyIO deprecation warning.
- Developer-reported `python -m compileall -q .`: no diagnostics.
- Ruff identified three remaining `I001` findings in Provider Tool adapter, capability and response-adapter modules. Their standard-library import blocks were reordered on main.
- Re-run Ruff, focused pytest and compileall on the latest main HEAD; no post-import-fix PASS is claimed.


## 2026-12-04 — ADR-080 CU-I.3 focused local validation PASS

Developer-reported macOS/Python 3.14 validation against current `main` source HEAD `f20b6ff27399c913c969890351569ee5645e2494`:
- Focused CU-I.3/provider regression pytest selection: **121 passed, 42 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.82s).
- Targeted Ruff: **All checks passed!**
- `python -m compileall -q .` from `backend/`: completed without diagnostics.

This closes the focused local regression/lint/compile gates for the CU-I.3 source-wired structured-output route. The AnyIO warning originates in the installed AnyIO pytest plugin and did not fail the run. This is not live Provider compatibility or remote-call evidence, and does not close CU-I.4 mediator orchestration, CU-I.5 fallback/continuation, Desktop integration/disclosure, or full ADR-080/CU-H acceptance. No automatic fallback or new execution authority is implied.


## 2026-12-04 — ADR-080 CU-I.4 mediator profile foundation

- Added trusted opt-in mediator configuration resolution and immutable, separately fingerprinted mediator identity.
- Added fail-closed checks for Provider eligibility, supported text protocol/runtime, exact model, configuration revision, primary Session identity and configured credential availability.
- Added focused mediator profile regression tests.
- No mediator request dispatch, Tool intent admission/execution, approval, primary continuation or automatic fallback was added.
- Developer-reported focused validation: 132 pytest tests and 48 subtests passed; targeted Ruff passed; Backend compileall completed without diagnostics (one non-failing AnyIO deprecation warning). Live mediator dispatch/orchestration remains unvalidated.

## 2026-12-04 — ADR-080 CU-I.5 mediator orchestration source

Added bounded protocol-specific mediator transport, minimal Task/Tool projection, strict one-intent response parsing, backend-generated mediator provenance, durable Request-fenced one-shot attempt claims, and Request-bound admission integration through ProviderBridge/RequestWorker. Regression tests added. Local pytest/Ruff/compileall validation pending; no PASS or live Provider acceptance claimed.


## 2026-12-05 — ADR-080 CU-I.5 mediator transport lint correction

- Added the missing `json` import required by the bounded mediator response decoder.
- Consolidated the asynchronous HTTP client/stream context managers without changing streaming limits or the one-shot/no-retry transport.
- Corrected the decoded non-object JSON response to raise `TypeError`.
- Documented the intentional ProviderBridge fail-closed exception boundary and added a focused mocked streaming transport regression.
- Local Ruff, focused pytest and compileall have not been run in this environment; revalidation remains pending. No live Provider acceptance or full CU-I completion is implied.


## 2026-12-05 — ADR-080 CU-I.5 targeted lint correction

- Applied the two Ruff import-formatting corrections reported by the developer in the mediator orchestrator and ProviderBridge.
- Developer reran the complete eight-file targeted Ruff selection: **All checks passed!**
- The import-only source correction was committed and pushed as `8c51481094cb2d16ab6d73007882858f93c99a8d`.
- Earlier focused pytest (83 passed, 11 subtests) and compileall evidence is retained with its pre-final-import-fix scope in `docs/history/VALIDATION_LOG.md`; neither was rerun after the final import-only changes. Live Provider and integrated ADR-080 acceptance remain open.


## 2026-12-05 — ADR-080 CU-I.5 focused validation completed

- Developer reran focused CU-I.5 pytest after the final import-only source corrections: **83 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.69s).
- Ruff on HTTP transport and ProviderBridge with `--fix`: **All checks passed!**
- Full eight-file targeted Ruff selection: **All checks passed!**
- Targeted Backend compileall completed without diagnostics.
- This closes the focused local pytest/lint/compile gates for the reported CU-I.5 source state. Live Provider compatibility, CU-I.6, Desktop integration/disclosure and full ADR-080/CU-H acceptance remain open. See `docs/history/VALIDATION_LOG.md` for exact commands and evidence scope.


## 2026-12-04 — ADR-080 CU-I.6 primary Tool Result continuation (SOURCE COMMITTED; VALIDATION PENDING)

- Added a durable Session claim before relaying a successful read-only Tool Result to the exact primary Provider. The claim binds Request/Session/interaction/Tool Call, Tool Result digest and primary Provider/Model/fingerprint.
- RequestWorker now checks the exact primary identity, enforces a serialized Tool Result bound, and revalidates identity before preparing the continuation through the existing ProviderBridge path.
- Added lifecycle and RequestWorker regression source for durable claim, duplicate prevention and primary identity drift.
- Local pytest/Ruff/compileall have not been run. CU-I.6 is source-implemented, not validation PASS. CU-I.7 Desktop disclosure and full ADR-080/CU-H acceptance remain open.


## 2026-12-04 — ADR-080 CU-I.6 focused local validation completed

- Developer-reported focused pytest: **85 passed, 11 subtests passed**, with one non-failing AnyIO `PytestRemovedIn10Warning` (0.70s).
- Targeted four-file Ruff selection: **All checks passed!**
- Targeted compileall for Session domain, Provider Tool interaction lifecycle and RequestWorker completed without diagnostics.
- Ruff's `--fix` removed one redundant blank line in `session_domain.py`; the formatting-only change was committed and pushed as `1fcbdb980b82c0bb1a837f410d5f9257af35c980`.
- Focused local CU-I.6 pytest/lint/compile gates are PASS for the developer-reported source state. Live Provider acceptance, CU-I.7 Desktop disclosure/integration and full ADR-080/CU-H acceptance remain open. Exact commands and evidence scope are in `docs/history/VALIDATION_LOG.md`.


## 2026-12-04 — ADR-080 CU-I.7 Desktop controls (SOURCE COMMITTED; VALIDATION PENDING)

- Added a dedicated Settings → Computer Use Tool Calling screen and navigation entry.
- Added a closed Desktop eligibility policy for enabled text-capable primary and mediator Providers using exact configured model IDs and reviewed API/Ollama protocols.
- Added explicit default-off mediator opt-in and exact distinct Provider/Model selection, persisted through the existing primary Provider `computer_use_mediator` configuration object with a new revision.
- Added focused policy and widget regression source. Local Dart format, Flutter tests and analyzer have not been run.
- Route precedence is disclosed, but active per-interaction route and unavailable-reason diagnostics remain open pending a Request-bound Backend → Desktop diagnostic contract. CU-I.7 is partial; no validation or live acceptance PASS is claimed.


## 2026-12-05 — CU-I.7 first Flutter run findings and source corrections

- Developer-reported pre-fix Widget test failed because `SwitchListTile` was inside a decorated panel without its own Material surface; the resulting Flutter assertion prevented the opt-in key from appearing.
- Replaced both deprecated `DropdownButtonFormField.value` arguments with `initialValue`.
- Wrapped the mediator switch in a transparent Material surface and strengthened the Widget fixture to assert the exact provider-definition list endpoint/query.
- Corrective commits: `46a1a5b5069e6440aa409d2eb95a349713a128dc`, `767d4133cf533326ed3fe3bd34aec84f3baa4a39`. Local post-fix Dart format, Flutter tests and analyzer remain pending; no PASS is claimed.


## 2026-12-05 — CU-I.7 Backend targeted Ruff revalidation

Developer-reported targeted Ruff rerun from `backend/` reports **All checks passed!** after the obsolete noqa correction. This closes the Backend targeted Ruff gate; focused pytest (53 passed, 8 subtests) and compileall results were reported from before the comment-only correction. Desktop Task Execution Viewer validation and integrated/live CU-I.7 / full ADR-080 acceptance remain open. Validation evidence: `docs/history/VALIDATION_LOG.md`. Validation Log commit: `f18bf020e25c5a0cd3dcdafecfcc6854868bbde8`.

## 2026-12-05 — Diffusers Desktop duplicate-tail correction and focused validation

- Removed the duplicated 1,614-line tail from `desktop/lib/services/native_inference_service.dart`, which had re-declared service methods and prevented Dart compilation. Follow-up inspection found no duplicate static method declarations and removed the remaining dangling duplicate doc-comment tail.
- Source correction committed on `main`: `65576f6db070a9ba459b20cf1008e025ab2b4c02`.
- Developer-reported focused Flutter tests: **150 passed** for `native_inference_service_test.dart` and `bundled_inference_engines_section_test.dart`.
- Targeted `flutter analyze` completed with **86 info-level findings** and no error-/warning-level diagnostics in the supplied output. These are informational lints, not an analyzer-clean result.
- Dart format validation was not included and remains pending. This focused validation does not establish signed XPC Worker capability acceptance or end-to-end Diffusers installation; the backend install gate remains fail-closed pending macOS XPC acceptance.



## 2026-12-05 — CU-GGUF-1 Legacy Operation / new Task boundary (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

New Composer Computer Use Task submission now performs an independent fail-closed eligibility check at `_sendComputerUseTaskPrompt`, in addition to the model-selection projection. Local GGUF remains ineligible for new Task-level Tool transport, including when a GGUF Provider is mislabeled with the Ollama protocol. Persisted Operation continuation is separate: the new binding policy accepts an existing Local GGUF Operation only when its immutable Provider ID and model ID match the configured Provider ID and GGUF model-path basename. The shared Operation service/runner, approval, digest, Action admission and Backend execution boundaries remain unchanged. GGUF continuation remains text-only; no Tool adapter, fallback or new execution capability is added.

Focused regression source covers new-Task GGUF rejection (including protocol spoofing), exact persisted GGUF Provider/model binding, and rejection of changed or missing identities. Developer-local Flutter tests, formatter, analyzer and `git diff --check` have NOT been run in this environment. CU-GGUF-1 is SOURCE IMPLEMENTED — VALIDATION PENDING, not PASS. See `docs/desktop/CU_GGUF_1_LEGACY_TASK_BOUNDARY.md`.


## 2026-12-06 — Offline Runtime Runner relay pipe draining (SOURCE IMPLEMENTED; VALIDATION PENDING)

The Runner now drains helper stdout and stderr concurrently while the helper process is running. This removes the prior wait-before-read pipe deadlock condition. Captured output remains bounded to 1 KiB stdout and 4 KiB stderr; bytes beyond either cap trigger helper termination while the pipes continue to drain/discard. The drain phase has a bounded post-exit wait and fails closed if EOF is not observed. RunnerTests adds inclusive-boundary and negative-size regression coverage for the output limits. This is a relay transport hardening prerequisite only: it does not yet move Backend wheel staging, runtime-output collection, or cleanup out of direct App Group filesystem access. XPC execution/install gates remain unchanged and disabled. macOS XCTest/build validation is pending.


## 2026-12-06 — CU-GGUF.2 focused local validation recorded

Developer-reported macOS/Python 3.14 local validation for the new native GGUF Computer Use API boundary and process cleanup regression: **10 pytest tests + 5 subtests passed**, targeted Ruff passed, and targeted compileall completed without diagnostics. One non-failing AnyIO pytest deprecation warning was emitted. This closes the focused regression/lint/compile gates for this batch only; full Backend, live llama-server/real-GGUF, and end-to-end Computer Use acceptance remain open. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-06 — CU-GGUF.2 cancellation-resilient process cleanup

The GGUF Computer Use inference service now shields child-process termination/escalation/reaping from repeated request cancellation. Added a regression for a second cancellation during graceful shutdown and verified intended original cancellation propagation. Source committed; developer-local pytest, Ruff and compileall are pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-06 — DRX-01.1 Runner streaming relay source

Implemented the Runner side of the bounded streaming transport: four-byte big-endian request framing, bounded header parsing, 64 KiB payload forwarding, exact declared wheelhouse byte-count enforcement, command-specific input bounds, direct bounded stdout streaming, and concurrent bounded stderr draining. Existing fixed Helper command allowlist, Team ID/App Group checks, Helper signature verification, exact stage ID validation and timeout/termination behavior are retained. Added focused Runner XCTest source for frame parsing and stream bounds. The Helper and Backend protocol adapters are subsequent DRX-01 tasks; end-to-end transfer is not yet operational. Local macOS build and Runner XCTest are pending; no PASS is claimed.


## 2026-12-06 — CU-GGUF.2 bounded response streaming and local validation

Completion responses are now consumed through HTTPX streaming and capped at 8 KiB before JSON parsing; an oversized chunk is rejected without reading the remainder. Invalid UTF-8/JSON maps to the stable invalid-response error. Developer-reported macOS focused validation: **12 pytest tests and 5 subtests passed**, targeted Ruff passed, and targeted compileall completed without diagnostics. One non-failing AnyIO CallSpec2 deprecation warning remains. Full Backend and live llama-server/real-GGUF acceptance remain open. See docs/history/VALIDATION_LOG.md.


## 2026-12-06 — CU-GGUF.2 private Unix-domain transport

Removed the ephemeral TCP port probe and its port-squatting/TOCTOU window. The Computer Use adapter now gives llama-server a unique socket path inside a private temporary directory and connects through HTTPX's Unix-domain-socket transport. The directory is retained through child termination/reaping and cleaned afterward. Focused regression source verifies transport binding, no TCP --port argument, and cleanup. Source is committed; local pytest/Ruff/compileall and real bundled llama-server UDS compatibility validation are pending.


## 2026-12-06 — DRX-01.4 focused regression source

Added regression coverage for truncated Runtime Output framing, streamed file digest mismatch and trailing bytes, including fail-closed error assertions and request-owned temporary output cleanup. Existing Backend and Runner tests cover successful stream paths, App Group isolation, bounded framing/inventory, helper failure/discard, manifest/path validation, timeout and cancellation. Test fixture escaping was corrected in a follow-up commit. Source is committed on `main`; local focused unittest/Ruff/compileall validation is pending and no PASS is claimed.

## 2026-12-06 — DRX-01.4 Backend regression validation

- Developer-reported macOS focused Backend validation passed: **21 unittest tests**, targeted Ruff **All checks passed!**, and targeted compileall completed without diagnostics.
- The passing regression selection includes truncated output framing, streamed file digest mismatch, trailing bytes, and temporary-output cleanup.
- Signed Runner/Helper/XPC end-to-end streaming and real Diffusers installation remain separate, unvalidated runtime acceptance gates.

## 2026-12-06 — DRX-01.5 contract/docs and delivery synchronization

- Synchronized the DRX-01 contract with the implemented Runner → Helper → XPC bounded stream and Backend-owned Runtime Output reconstruction/cleanup behavior.
- Added the DRX-01 data-ownership and transport boundary to `docs/02_SYSTEM_ARCHITECTURE.md`, and refreshed the project context records.
- Recorded developer-reported Backend validation (**21 unittest tests**, Ruff passed, compileall without diagnostics) in `docs/history/VALIDATION_LOG.md`; Runner scheme/XCTest evidence remains separately scoped.
- DRX-01.5 is documentation/delivery completion, not a new runtime capability. Signed live XPC transfer and real Diffusers installation remain unvalidated acceptance gates.

## 2026-12-06 — CU-GGUF.2 opt-in bounded llama-server diagnostics

- Added an opt-in diagnostic mode for the real-runtime acceptance test. It drains llama-server stderr continuously and retains only an 8 KiB in-memory tail; the pinned llama.cpp build is asked to emit error-level messages only.
- The normal production path remains unchanged: no diagnostic flag, no stderr pipe, and no diagnostic text in the public error contract.
- The live test reports the bounded server log tail alongside the stable inference failure reason. A regression verifies continuous stderr draining, the 8 KiB tail bound, and that production inference leaves stderr capture disabled. Local regression/Ruff/compileall validation is pending; no live completion PASS is claimed.


## 2026-12-06 — CU-GGUF.2 API-key binding regression

- Added a focused inference-service regression asserting the generated per-process API key meets its minimum length and is reused exactly in the HTTP Bearer Authorization header.
- Developer-reported local pytest: **9 passed**; one non-failing AnyIO deprecation warning.
- Validation is limited to mocked unit coverage. Live authentication, UDS, strict-schema enforcement and real Gemma 3 completion remain open under ADR-138.


## 2026-12-06 — Diffusers XPC helper diagnostics regression validation

- Added bounded Runner/Helper stderr diagnostic reduction: only recognized fixed tokens map to allowlisted error codes; arbitrary paths and free-form stderr are not exposed.
- Corrected the diagnostic regression fixture to use actual newline bytes.
- Developer-reported macOS focused validation: **22 unittest tests passed** in 7.124s.
- This is Backend adapter unit-test evidence only; live XPC Worker installation, Diffusers/Torch imports, MPS inference and image generation remain unvalidated.


## 2026-12-06 — Diffusers XPC helper diagnostics lint/compile validation

- Developer-reported targeted Ruff check passed (`All checks passed!`) for the XPC stage adapter and its tests.
- Targeted `compileall` completed without diagnostics.
- Combined with the 22-test focused unittest PASS, this closes the focused Backend adapter unit/lint/compile gate only; live XPC Worker installation, imports, MPS inference and image generation remain unvalidated.


## 2026-12-06 — Computer Use Provider ID compatibility fix

Aligned trusted Provider capability profile validation with the Provider API's 100-character ID limit. Provider IDs retain the lowercase canonical character set; adapter IDs retain their separate 64-character bound. Added regression coverage for observed long GGUF IDs and boundary/rejection cases. Existing Provider IDs, Session destination identity, fingerprints, runtime configuration and inference engines are unchanged. Local validation and live Debug Desktop retest are pending.

## 2026-12-06 — Diffusers Desktop local offline bundle selection

- Replaced the Diffusers card's primary PyPI acquisition action with a local release-bundle ZIP picker.
- Added authenticated Desktop service support for the existing offline-bundle review API, including local SHA-256 calculation and strict validation of the returned candidate identity and fail-closed status.
- Added candidate presentation for offline bundle digest/size and explicit security/isolation blockers.
- Added focused service and Widget regression tests for exact archive digest binding, rejection of install-authority escalation, local selection routing, and the locked offline candidate state.

Source commit: `3ca8b59cb230687f280453c154ce2c02a0031e2f`. Local formatter, focused Flutter tests and analyzer have not yet been run. This is not a real installation.



## 2026-12-08 — Complete Hugging Face model downloads

- Discovery package downloads now use the complete pinned repository file inventory, and the Backend rejects incomplete or truncated file lists before starting a package task. Whisper remains an explicitly selected single-artifact workflow.
- Added a verified package_complete marker field and a **Complete Download** action for legacy Hugging Face downloaded model cards.
- Package completion can extend an existing verified subset manifest, preserves and revalidates already downloaded files, downloads only missing files, and atomically publishes the complete marker.
- Added Backend regression coverage for weight-only request rejection and verified subset-manifest completion. Hugging Face metadata review now reuses the bounded pinned metadata response within a package request instead of fetching the full repository listing once per file.

Source and test commit: fe9a1b4d03bac2957613d7dbf7d0edd3368fe073 and 31b6b7afd9dd27365a2456610b53abe5993c13ae. Local validation remains pending.


### Follow-up corrections — 2026-12-08

- Rebuilt the Desktop screen patch from the exact original blob to preserve the existing screen and keep the completion action bounded to managed Hugging Face packages.
- Kept completion-task and pinned-detail failures visible in Downloaded Models.
- Enabled credential-backed metadata review for gated Hugging Face repositories and mapped 401/403 responses to actionable authentication/access-denied codes.
- Added a regression test that verifies the stored token is passed as a bearer header to the pinned model metadata request.

Final source correction commits: 180d6e9d19584470b80253c1c347e6252c94c766, 7d69563d4ac4a9ccf96a9bca4858283f1f47a964, e64e1fea413863ce955aa819c6221a0536d813d6, 43be53db0b4d1740c6c948c9d5692621ede0e562. Local validation remains pending.


### Hugging Face package completion regression fixes — 2026-12-08

- Fixed a Python syntax error in pinned Hugging Face metadata review that prevented package-download API tests from importing the review service.
- Allowed legacy verified-subset manifests with empty model metadata to be extended to the complete pinned package; nonempty prior metadata remains required to match.
- Added the developer-reported pre-fix test results and explicit post-fix revalidation-pending status to the validation log.

Source commits: `33800d0f1ea95cdbe08a0086424f4ff1f3c5cf05`, `6c2cc340490ce442411b37fb1a5d09dee7c14d9c`. Post-fix local tests are pending.

## 2026-12-08

- Fixed the Settings Hub layout to support constrained macOS window heights through vertical scrolling instead of overflowing its `Column`.
- Local Flutter validation remains pending.


## 2026-12-08 — Computer Use trusted-handler rejection diagnostics (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The trusted Tool consumer now preserves a bounded allowlist of non-sensitive error codes emitted by the read-only `observe_application` handler. The handler uses a typed `TrustedToolHandlerError` base; arbitrary exception text, runtime details and unknown codes remain hidden behind the existing generic fail-closed rejection. Tool admission, authorization, session fencing, handler dispatch and execution permissions are unchanged. Regression coverage verifies allowlisted-code preservation and rejection of arbitrary text.

Source commits: `87c6bf111040956ea98eb0462130a65cecb2718c`, `b793a62c5da392b79d2bfa23c71392403e65852a`. Test commit: `e9cc2434c96f01e937e6855ec634df430855af31`. Local unittest, Ruff and compileall have not been run; no PASS is claimed. Live Debug Desktop retest remains pending.


## 2026-12-08 — Computer Use lint corrections (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Resolved Ruff import-order/import-source findings in the trusted Computer Use handler and consumer. ISO-8601 UTC `Z` deadlines retain explicit suffix normalization without broad string replacement. The broad consumer exception boundary remains intentionally fail-closed for unexpected handler failures and is explicitly documented for Ruff; no exception text is exposed. Local pytest, Ruff and compileall have not yet been rerun after these corrections.


A follow-up source review removed a duplicate import introduced during the Ruff cleanup. Final local lint/test verification is still pending.

## 2026-12-08

- Fixed localized application launch routing for known names such as Persian `ماشین حساب`: Semantic Layer resolves the trusted alias to `com.apple.calculator`; macOS launches by bundle identifier and verifies by bundle identity.
- Unknown application names remain untouched and continue through the existing name-based launch route. Added semantic and adapter regression coverage. Local validation and live macOS retest are pending.


## 2026-12-08 — Backend startup reconciliation macOS validation corrections

- Corrected Backend startup import ordering and narrowed the installed-application catalog refresh exception boundary to expected operational exceptions.
- Corrected the stable-diffusion.cpp startup reconciliation test to compare the canonical resolved executable path on macOS.
- Developer-local first run reported 2 Ruff findings and 1 failure in 82 unittests; compileall completed without diagnostics. Post-correction rerun remains pending. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-08 — Final Backend startup import-order correction

- Split the `api.task` imports in `backend/main.py` into Ruff-requested groups after the developer's second local run reported one remaining I001 finding. That run also reported 82 focused unittests passing and compileall completing without diagnostics. Ruff and the focused suite must be rerun after this import-only correction; see `docs/history/VALIDATION_LOG.md`.


## 2026-12-08 — Nested managed Wan model package path validation correction

The developer-provided managed-model inventory showed both Wan 2.2 GGUF files under a repository package directory inside the configured model store. The video-generation API previously required the selected GGUF file's immediate parent to equal the model-store root, incorrectly rejecting valid nested package artifacts as `VIDEO_MODEL_UNAVAILABLE`. The API now accepts a resolved regular file at any depth beneath the managed model root while continuing to reject paths outside the root, symlinked model files, and symlinked model roots. It does not move, redownload, or modify model artifacts. Regression tests cover nested package acceptance, outside-root rejection, and symlink rejection.

Source commit: `adee8d11209159f8fef0508a4e7a59ab9dac2157`; test commit: `2dc0bfbe0d9445c0f86927cd9e24b57901dc7cd0`. Developer-local Ruff, focused unittest, compileall, Backend restart, and live Wan generation validation are pending. This change only clears the model-path gate; VAE/UMT5 availability, active Runtime, CLI capability probe, and actual inference remain independent gates.


## 2026-12-08 — Installed application catalog lint follow-up (SOURCE CORRECTED; LOCAL REVALIDATION PENDING)

Developer-reported focused Backend unittest run passed **123 tests** and compileall completed without diagnostics. The same run reported 25 Ruff findings across application intent, macOS adapter, local refresh API and focused tests. The findings were reviewed individually rather than applying unsafe autofixes: imports were normalized; the external-observer/background-refresh broad catches remain fail-closed and now carry scoped BLE001 suppressions; ISO timestamps retain explicit terminal-Z UTC handling through a dedicated parser; UTC timestamps use the Python 3.11+ datetime.UTC constant; invalid helper output now raises TypeError; deliberately explicit intent/action guards retain their structure; and nested test contexts were combined.

Correction commits: 50a31e76861aa6c1f15b9d285bf1d7e8a877ec96, c06afe727309fdd2f6ef4b833d04863f5f1f3112, 1aca8a6e870b008377f9d3c7a1319666c7e67b55, 987bc710d6384153170164372c9b1d8dba3df9df, 947cadbc23b46e1c2b8f5e983dc74af01e3fc929, 6fc641714011ca076a3b26f5a49bd9cf838bca76, 432fd1bb1389fc9d2999c0ae19f3ba4884be8cfa, b12708a153d98e093618271a194c7194c9258563.

The 123-test and compileall evidence predates these lint corrections. Post-correction Ruff, unittest and compileall reruns are required; no post-correction PASS is claimed.


## 2026-12-08 — Installed application catalog Ruff follow-up (LOCAL REVALIDATION PENDING)

The developer reran the focused Backend checks after the previous lint cleanup. The 123-test unittest suite passed and compileall completed without diagnostics. Ruff then reported three remaining findings: one import-order issue in application_intent.py and two stale datetime.now(timezone.utc) references in macos_adapter.py after the UTC import had been normalized. Both source findings were corrected in commits f05ce95db8e9f5e73301b1480a56983f91ab0804 and 16ca31f117e61b1593b0f3a60a67e3a85edd0894. The 123-test and compileall results predate these two final edits; rerun Ruff, the focused unittest suite and compileall before recording a final PASS. No post-edit validation is claimed.


## 2026-12-09 — Final application intent import-order correction

The developer reran the focused Backend checks after the previous source update: Ruff reported one remaining I001 import-order finding in application_intent.py; the focused unittest suite passed **123 tests**, and compileall completed without diagnostics. The import block was corrected in commit 4e08907443cfd12e16ab10d1fa3af704f9059449. The 123-test and compileall evidence predates this final import-only edit. A final Ruff rerun is still required; no post-edit lint PASS is claimed.
## 2026-12-09 — VG-02.1 preflight test finder correction

Corrected the prompt-preview widget test to find the nested `SelectableText` inside the keyed `Container`, rather than casting the keyed wrapper itself. Source/test commit: `038809565f8fb1f528d4c7d2bdfdb9bf7216c725`. Developer's initial focused Flutter run had 3 tests pass and 1 fail; targeted analyzer reported two info-level diagnostics. Test rerun and local acceptance remain pending.
### VG-02.1 analyzer follow-up

Added an explicit mounted guard after asynchronous conversation creation and replaced the optional video asset map conditional with a null-aware map entry. Source commit: `756f986ec525693554d4980ba1c1a165cf4710a1`. Local analyzer and widget-test reruns remain pending.
### VG-02.1 focused Flutter validation update — 2026-12-09

Developer-reported rerun after the prompt finder and analyzer corrections: preflight widget tests **4 passed** and targeted Flutter analyzer **No issues found**. This closes the focused test/analyzer gates. Dart format and macOS Debug end-to-end UI acceptance remain pending.

### 2026-12-09
- Corrected the final Ruff `I001` import-order finding in `backend/agent/computer_use/application_intent.py`; formatting-only, with no runtime behavior change.

### 2026-12-09
- Adjusted the `application_intent.py` import block to match Ruff's explicit suggested grouping; formatting-only.

### 2026-12-09
- Matched the `application_intent.py` import block to Ruff's latest explicit grouping suggestion; formatting-only.

### 2026-12-09 — VG-02.2 resolution dropdown layout follow-up
Set the resolution preset `DropdownButtonFormField` to expand within its available width and strengthened the widget-test mount helper to fail immediately on captured layout exceptions. The developer's preceding local run had 30 Backend tests passing but all five Flutter widget tests failing on a 25 px horizontal overflow. Post-fix local Flutter validation is pending; no PASS is claimed. Commits: `d6b65d0c4feb853d153758d109e0a3848e822079`, `5ddac99a6fd296b925095767a995af2d1a49ca28`.


## 2026-12-09 — VG-02.5 focused local validation evidence
- Developer-local Backend Ruff passed, all 62 focused Backend unittests passed, and targeted compileall completed without diagnostics.
- Developer-local Desktop preflight widget suite passed **6/6**.
- Targeted Flutter analyzer reported **97 info-level diagnostics** and no warning/error diagnostics in the supplied output; six are deprecated dropdown `value` usages in the preflight dialog. Analyzer is not recorded as clean.
- Repository diff-check from `7f67dad7ecba5f2018f56dbecbeec033cd50cd7c` to HEAD completed without diagnostics.
- Dart format and macOS Debug/runtime acceptance remain pending. VG-02.5 remains partial because CPU-core reservation and per-stage placement are open.


## 2026-12-09 — VG-02.5 CPU thread-budget source slice

- Added a configurable soft inference-thread budget based on macOS physical-core telemetry and the managed CLI `--threads N` option.
- Added strict `MYAGENT_VIDEO_RESERVED_CPU_CORES` configuration (default 1; range 0–64), conservative one-thread fallback for unavailable topology, and a managed Runtime help-probe requirement for `--threads`.
- Per-stage CPU/GPU placement, Metal activation, real model inference and hardware qualification remain open. Local Backend validation for this source slice is pending.
- Source commits: `0150a817`, `4a8c3fb0`, `1f0f175c`, `3f4a0088`.


## 2026-12-09 — VG-02.5 typed stage resource planner foundation

Added `backend/agent/inference/video_resource_planner.py` and focused regression tests. The pure planner models CPU/Metal/ANE stage preferences, explicit qualification, host RAM reserve and backend memory budgets; unknown/unqualified accelerators fail closed. This does not activate Metal/ANE or connect stage dispatch to the current monolithic CPU Wan adapter. Local Ruff, unittest, compileall and diff-check are pending.

### VG-02.5 — Strict video stage plan structure

- Reject empty stage plans, duplicate stages and non-canonical stage order in the typed video resource planner.
- Reject invalid resource snapshot types before planning.
- Add focused regression coverage. Live stage dispatch remains unimplemented; local validation pending.

### VG-02.5 — Active-generation thermal protection

- Monitor explicit macOS thermal constraints while video inference is running.
- Cancel only after repeated constrained samples; unknown/malformed telemetry resets the streak and does not independently cancel.
- Publish monitor policy and add cancellation/telemetry-gap regression tests. Local validation pending.

### 2026-12-09 — VG-02.5 planner fixture correction verified
- Reordered the fallback-planning test fixture to match canonical pipeline stage order and adjusted its expected CPU thread allocation.
- Developer-local combined scheduler/planner regression suite passed: 30/30 tests.
- This confirms the fixture correction without weakening the planner's fail-closed stage-order validation. Live stage dispatch and hardware/model acceptance remain open.


## 2026-12-09 — CU-J.0 focused validation report and lint follow-up

- Developer-reported macOS focused pytest selection passed **58 tests** across the Operation contract, Operation API and Provider Tool definition suites.
- Targeted compileall and `git diff --check` completed without diagnostics.
- Initial Ruff reported four findings (UP035, UP037, I001 and SIM117); all four were corrected in source/test commits `e8925d49f52968874d5a277985e0ce3a6448a975` and `f2d00b5205585681be3aad16ac4a9b4390e3120b`.
- The 58-test and compile/diff results predate those corrections. Post-correction local rerun is pending; no final validation PASS is claimed. One non-failing AnyIO pytest deprecation warning was observed.


### 2026-12-09 — CU-J.0 final Ruff import-order follow-up
- Developer-local focused pytest passed **58/58**; targeted compileall and repository-root diff-check completed without diagnostics.
- Ruff identified one remaining `I001` import-order issue in `operation_models.py`; corrected by moving `collections.abc.Mapping` before `dataclasses.dataclass`.
- Correction commit: `c65f347d87b8e2e10b8a61d2b5d9777d29872951`. Final Ruff rerun after this lint-only edit remains pending; no full validation PASS is claimed.


## 2026-12-09 — CU-J.0 focused local validation closed

Developer-local macOS validation is now complete for the focused CU-J.0 Python slice: targeted Ruff **All checks passed**, focused pytest **58/58 passed**, targeted compileall and repository-root diff-check completed without diagnostics. One non-failing AnyIO deprecation warning appeared during pytest. Live macOS TCC/ScreenCaptureKit/Provider acceptance remains a separate later gate. CU-J.0 is closed; CU-J.1 is unblocked.


## 2026-12-09 — CU-J.1 Backend one-shot Visual Evidence lifecycle

- Added an atomic, bounded Operation-bound capture-attempt claim to the canonical VisualEvidenceStore. The claim is consumed for every consented native-capture outcome, including failure/unavailable/timeout/cancel, not just successful image uploads.
- Repeated claims fail closed; claim identity binds Operation, approval, Request, Conversation, digest and application. Claims expire within the Operation deadline (maximum 900 seconds) and are released by request/operation cleanup.
- The per-Operation observation API consumes the claim before accepting a capture result. Existing image byte/pixel/entry/aggregate/TTL limits, API Vision consent and AX/Visual independent lifecycle remain unchanged.
- Added store and API regressions for failed-attempt consumption, duplicate rejection, cleanup and repeated observation.
- Source commits: a488aeeb420c80daf7fb9dd6fefef64e7671cb44, 48e80bf0297d50ce44a5f139da6bae1dbea9f468, 33e891ab36f21fa24c8623f32a197d8a68fe7ada. Test commits: e114b499ff436cdd3a50a9e6dd0f8825fadfeec2, a4a0b287c95b120ebd0619625e46cead4af9e66a.
- Developer-local pytest/Ruff/compileall/diff-check pending; no PASS claimed. Live macOS TCC/ScreenCaptureKit and Provider Vision acceptance remain open.


- Follow-up hardening: `VisualEvidenceStore.put` requires the exact matching capture-attempt claim and atomically consumes its single upload allowance, preventing direct unclaimed and concurrent duplicate uploads. Source commit: `1791e54d8fbef47e6e0da638a32a4fa69c73f216`; regression commits: `e0f4dc22d279fe0eddf1ef8fd9f7602fff00e4eb`, `0b97fc33b350ac260ae19f93ffcb945b7d8b9b51`. Local validation remains pending.


- Hardened visual observation consent validation: exact authenticated Desktop source, Operation/Request/Conversation, approved proposal digest, application, one-shot/one-frame mode and strict retention bounds are required before claim consumption. Added a cross-Operation consent rejection regression. Source commits: c4967494be02cd77591e96aa4d0ed006fc50250b, 8bf330fa59b87e4ae63f4a4f2b3199ce93f13cdc; tests: 0912eda5eecb56f472ef565e8a8d6b7b145ed942, 92027e0190f8eb2e2ebdbbd6b22c5b13c23caf17, 424da28573de9c3af6dbb766b7065a1e13501b99. Local validation pending.


- CU-J.1 local validation follow-up (2026-12-10): developer-reported focused pytest 46 passed / 15 subtests passed and targeted compileall without diagnostics; Ruff found one I001 import-spacing issue, fixed in `backend/api/computer_use_approvals.py` (commit `577a1b10d46f2f49613b6b051609c4a8a5cfc491`). The reported validation-log trailing-whitespace line is clean in current main. Post-correction local rerun remains pending; no post-fix PASS is claimed.
 
## 2026-12-10 — VG-02.A Model-Agnostic Execution Contract

Added the Backend's typed, engine-neutral video execution contract and focused regression suite. The contract binds canonical model identity and exact Runtime/host selection, constrains local artifact references and scalar parameters, requires bounded media results with exact provenance, and dispatches once through an application-owned driver allowlist with deadline/cancellation semantics. Existing production adapter dispatch is unchanged. Local validation is pending; no acceptance PASS is claimed.


## 2026-12-10 — CU-J.2 one-shot local OCR attempt

- Bound the single local OCR invocation to the exact Operation-owned VisualEvidenceStore entry and exact approval/Request/Conversation/digest/application/evidence reference.
- Consume the claim atomically before starting the Apple Vision helper; failed, timed-out or cancelled attempts remain consumed. The claim expires and is cleared with the existing evidence entry.
- Reject duplicate OCR route calls before spawning another process. No second registry or new screenshot store was introduced.
- Added store and API regressions for exact-owner claim and duplicate rejection; amended the Computer Use Session contract (§7.5).
- Local Backend validation and non-sensitive macOS OCR runtime smoke test remain pending; no PASS is claimed.

**CU-J.2 follow-up:** moved the atomic claim ahead of evidence-byte retrieval so duplicate calls do not copy image bytes or start a helper; added an eight-way concurrent claim regression proving only one caller can acquire the attempt. Commits: `65b314a4e9537ce9265c37cfef12e4f55a7beaee`, `03d52ba4ad63d38cd2082d31eae43a8d0b6c4136`, `cf963cbc8ea47ef0644247ec47db6f4680836503`. Local validation remains pending.


## 2026-12-10 — CU-J.2 Desktop OCR response contract validation

- Desktop now validates the full local OCR projection before using it: schema/trust/status, truncation consistency, exact line/text join, 32 KiB total text, 256-line/256-character limits, confidence range and normalized geometry.
- Added Flutter regressions for oversized text and out-of-bounds OCR geometry.
- Local formatter, focused Flutter test, analyzer and full-suite rerun are pending; no PASS is claimed.


**CU-J.2 joined-text budget alignment:** Backend now counts newline separators in the 32 KiB OCR projection budget, matching the Desktop client. Added a 256-line near-budget regression. Local Backend validation remains pending.


## 2026-12-10 — CU-J.2 Backend validation corrections

- Kept the duplicate local-OCR API request inside the same test patch context, so the regression exercises the atomic one-shot rejection instead of falling through to unmocked stores.
- Corrected the VisualEvidenceStore test import ordering reported by Ruff.
- Removed two trailing-whitespace findings from the VG-02.E roadmap surfaced by the developer's root diff-check.
- Developer-local pytest reported 89 passed / 1 failed / 25 subtests passed before these fixes; compileall completed without diagnostics. Post-fix local rerun is pending; no PASS is claimed.
- Commits: `76b1d094656739dfabc9a9ef488618fa28d9b862`, `d7f7a79921f97324c4b2dc800d2e3cf7be367f0e`, `5a6b67ec7ef182787a3f3c3407ac91386aa82a29`.


## 2026-12-10 — CU-J.2 Backend test syntax correction

- Corrected the indentation error introduced while keeping the duplicate local-OCR API request within the test's mock context.
- Both first and repeated requests now run under the same patched stores/helper; assertions run after the patch context.
- Developer-local pytest stopped during collection with `IndentationError`; no tests executed in that attempt. Post-fix local rerun remains pending.
- Commit: `7e23593f20af129043d7f33cd84b7c56c888be7c`.


## 2026-12-10 — CU-J.2 Backend focused validation PASS

- Developer-local focused pytest passed **90 tests and 25 subtests** on revision `b23608f1e6d26adb9ebedf3380be9f7703a12c90`.
- Targeted Ruff reported **All checks passed!**; targeted compileall and repository-root diff-check completed without diagnostics.
- Pytest emitted one non-failing AnyIO `PytestRemovedIn10Warning` for the `CallSpec2` alias.
- This accepts the focused Backend source/regression slice only. CU-J.2 remains partial pending non-sensitive macOS Apple Vision runtime smoke and end-to-end Desktop/Backend integration acceptance.


## 2026-12-10 — VG-02 Desktop preflight dialog validation checkpoint

- Developer-local macOS focused preflight-dialog Widget tests passed (5 tests); native inference service tests passed (141 tests) on pulled revision `29c85d3e079ee961693044de6e747ac1ec8f2ab5`.
- `flutter analyze` completed with 179 info-level findings and no warning/error-severity findings. Eight deprecated DropdownButtonFormField `value` usages are localized to the preflight dialog; cleanup is tracked separately rather than mixed into the layout fix.
- Conversation timeline regression test, formatter verification and full Desktop suite remain unreported. This is a focused validation checkpoint, not full Desktop acceptance.

## 2026-12-10 — VG-02 Desktop conversation video progress semantics regression (LOCAL TEST FAILURE; FIX PENDING)

Developer-local macOS run after pulling `b45cb0806` reported `conversation_timeline_test.dart` failure in `shows the video wave and live percentage in the conversation`: `find.bySemanticsLabel('Video generation progress 48 percent.')` found no node. The production `_ImageGenerationPlaceholder` already wraps the frame in `Semantics(label: ...)`. The test now enables semantics with `tester.ensureSemantics()` before pumping and disposes the handle at teardown. Test correction committed as `e9bce27eeda97ef07cbd8c2a9f41cc8c97764b48`; focused rerun remains pending. The same command's `dart format --output=none --set-exit-if-changed` reported six files as changed; because output mode is `none`, this indicates formatting differences were detected, not that the files were rewritten. The check therefore failed its clean-format gate.

The pull also revealed an accidental truncation of `docs/history/CHANGELOG.md` from its prior 713,100-character content to 1,125 characters. The complete parent version is being restored before further project work. This is a documentation integrity correction, not a product-code change.

## 2026-12-10 — Video progress accessibility semantics correction (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- The first test-only correction that enabled the semantics owner did not resolve the macOS widget failure.
- The video/image generation frame now creates an explicit semantics container and excludes decorative child semantics, exposing the progress description as a single stable accessibility node.
- Source commit: `86da189bd55db4d7c1be025cf0b83064dd2b5cf2`.
- Focused conversation timeline widget test rerun is pending; no validation PASS is claimed.

## 2026-12-11 — Remove Managed Runtime compatibility screen

- Removed the Managed Runtime compatibility and managed-runtime inference panels from System & Inference Engines.
- Removed the obsolete managed-runtime inference section widget and its widget test.
- Stopped model download/import flows from automatically invoking model-scoped runtime compatibility.
- Restored the Downloaded Models Install engine action to exact Bundled engine focus, targeted scroll and orange neon card highlight. Unknown mappings fail without guessing.
- Standalone Bundled engine review/install flows are preserved.
- Source commits: `96ec68f4a1e46725952f7af2dc5b440eb349e090`, `cf9683bd83f4724d980731826ba19e1b586281a5`, `ecd8a120d4d6ed6f84e733073a69d462c951cba1`, `0996b20b14b42e226da941dc22ab0a82f565ef79`, `57edc211fcdedda3ae23fad4effc9aa3ea03e4a5`.


## 2026-12-11 — Downloaded-model engine resolution correction

- Centralized downloaded model → bundled engine resolution in RuntimeEngineCatalog.runtimeIdForDownloadedModel.
- A null required_engine_id no longer blocks inspection/source metadata fallback; nested inspection.format/task/architecture is now considered.
- Unique format mappings remain deterministic; unresolved GGUF only falls back when explicit task or recognized model-family evidence exists. Bare GGUF is not guessed as llama.cpp.
- Added regression tests for nested GGUF metadata, Wan architecture, bare-GGUF fail-closed behavior and unique Whisper mapping.
- Existing engine-card focus/scroll/highlight behavior is preserved.
- Source commits: aac63fb0877753345c3e2808458ddd568d4ac7bd, 24d055b5ac440bcc2197ab9f104064555223e251, 1055ba43f3fb5e4b638c0ba19509ce18e6117071, 599fd4bf2fc519d1e717f8c12d64c9ecd2660717, f3513ef33851de6b29036b5bef63ef056f44d145.


Additional regression commit: cb371b5fca846f404ead0f0d5df294d9a28fcb71 adds a positive GGUF family-name resolution case for a Llama repository identity.


Additional fail-closed regression: 7dd679b4460efee13bf3700693177f5ea3468ce9 prevents unsupported diffusion GGUF families (including Flux/SDXL/Qwen-Image) from falling through to llama.cpp; f55f4fe517ad017c75d045e0826b66755a9174a9 covers that behavior in the catalog tests.


## 2026-12-11 — Engine resolution reports why it failed

- Backend inventory entries now carry engine_resolution (status, engine_id, reason_code, message, evidence); required_engine_id is unchanged.
- engine_requirement uses the inspection envelope when files are not listable and recognizes more config.json architectures and Sentence-Transformers packages.
- Desktop Install engine trusts the Backend resolution, verifies the engine exists in the bundled catalog and shows the exact reason instead of the generic message. Legacy heuristics remain only for older Backends.
- Source commit: 35d127abef786f958f4e5a54f29517a36180fed0.


## 2026-12-11 — Silent online fallback for engine selection

- New POST /models/engine-resolution/online: re-runs the deterministic resolver with the model's pinned Hugging Face metadata and declared base model; repository identity comes from the Backend inventory only.
- HuggingFaceMetadataReviewService gained fetch_engine_evidence (shared bounded fetch, sanitized output); review behavior unchanged.
- Desktop Install engine calls it silently only when local resolution fails. No UI/UX change.
- Source commit: f260a081a9525d324871f42333d9f94fcacc0533.

## 2026-12-11 — UVG Batch B Driver Architecture focused local validation PASS

- Developer-local macOS validation was reported on exact source HEAD `2cf1121af137112ac90bffe63bab61897b9a936d`.
- Focused unittest suite: **24/24 passed** across execution contract, cross-model acceptance and runtime observability.
- Targeted Ruff: **All checks passed!**
- Targeted compileall: completed without diagnostics.
- Repository-root diff-check from baseline `43956e4888e8cc1ac91fc9e28033635933755d43` to HEAD: completed without diagnostics.
- This closes the focused Batch B Backend validation gate only. Production Driver composition, route migration, real inference and new family qualification remain outside this batch.



## 2026-12-11 — CU-J trusted observation authorization regression validated locally

Developer-reported macOS validation on pulled HEAD `b5150fa93dcaf25d8d8d4ab303130296419fb389`: all 12 focused Backend unittests passed; targeted Ruff passed; targeted compileall and repository diff-check completed without diagnostics. This validates the focused authorization regression only, not end-to-end Desktop Computer Use, OCR, or provider/model inference.


## 2026-12-12 — ComfyUI ecosystem integration architecture (ADR-146)

- Defined a general ComfyUI workflow integration target for compatible image and video models, including workflows requiring admitted Custom Nodes.
- Added a normative contract for local API lifecycle, capability discovery, typed workflow compilation, immutable extension provenance, explicit-consent isolated installation, execution bounds and output provenance.
- Superseded the UVG-08 blocked decision as the forward product direction without claiming new ComfyUI execution support.
- No production code or tests changed; implementation and developer-local validation remain pending.


## 2026-12-12 — ComfyUI upstream API and node-loading audit

- Recorded the upstream prompt/queue/history/object-info/system-stats/interrupt/WebSocket API surfaces.
- Documented the Custom Node whitelist startup behavior and the prestartup-script execution risk; node packages with such scripts remain blocked by default pending separate review.
- No implementation or test changes; local validation remains pending.


## 2026-12-12 — ADR-146 ComfyUI read-only API discovery source increment

- Added a bounded read-only ComfyUI API client for numeric loopback endpoints and fixed metadata GET routes.
- Added strict node-inventory projection and focused regression source for endpoint, schema, response-size, redirect and lifecycle boundaries.
- No ComfyUI process lifecycle, workflow execution, Custom Node installation or image/video Driver was enabled. Existing T2I/Wan/CogVideoX paths remain unchanged.
- Developer-local validation pending; no PASS claimed.


## 2026-12-12 — ADR-146 ComfyUI typed workflow compiler source increment

- Extended node discovery with required/optional socket types.
- Added typed workflow specification, immutable node admission records, socket/link/task/output/cycle validation and deterministic package-bound graph fingerprinting.
- Added managed artifact references for path-bearing inputs; raw caller paths and URL-like literal inputs are rejected.
- Added focused compiler and API schema regression source.
- Compiler is not wired to node admission/install, process lifecycle, workflow submission, output inspection or image/video Driver. Local validation pending; no PASS claimed.


### ComfyUI compiler managed-path boundary hardening

- Added an application-issued `output_prefix` reference kind and rejected URI/path-scheme literals after whitespace normalization.
- Added focused source regression. Local validation remains pending.


### ComfyUI workflow scalar socket validation

- Enforced scalar value types against admitted ComfyUI socket types and required managed references for path-bearing STRING inputs.
- Documented that min/max/step/default/COMBO option metadata is not yet pinned and server-side prompt validation remains mandatory.
- Focused test source added; local validation pending.


## 2026-12-12 — ADR-146 ComfyUI managed artifact resolver source increment

Added the filesystem-backed ComfyUI managed artifact resolver, fixed model/input/output namespace checks, no-follow descriptor traversal, regular-file/size/SHA-256 verification, bounded typed reference maps and artifact fingerprint binding in the workflow compiler. Added focused adversarial filesystem tests and updated compiler tests to require the typed resolver result. The trusted artifact inventory source and production process/Driver composition remain future work; no new ComfyUI execution capability is enabled. Developer-local validation is pending.

Compiler follow-up: exact workflow-used and resolver-supplied reference-key sets must match; unused and unresolved references fail closed. Commits: `b1feb6462b065416fb38c2e1a138194cea786396`, `01f617e0d689697452f93fcd121b76818a063a29`.


### ComfyUI managed artifact hard-link rejection

Reject file-backed managed artifacts with multiple hard links and recheck link count after hashing; add a focused regression. Source commit: `1f201cc29c118b91109a3578c733839e8c9c3215`. Local validation pending.


ComfyUI hard-link regression fixture follow-up: added the required `os` import for the `os.link` test setup. Source/test commit: `5be32a9849d2ea3222d4202c2d97bdf8eaec70f1`. Local validation remains pending.


### ComfyUI UMRP Runtime/node-set identity binding — local validation passed

The deterministic Runtime-to-approved-node-set identity binding and its focused tests are locally validated on `e561e6ead7c8399bfa78b86da35a98c293edc857`: 92 ComfyUI tests pass, Ruff passes, compileall and repository-root diff-check complete without diagnostics. This does not enable consent/API integration, package acquisition or installation, Runtime activation, process isolation, Custom Node execution, ComfyUI video workflows or Driver registration; `VIDEO_DRIVER_NOT_REGISTERED` remains.


### ComfyUI pre-install UMRP node-package plan binding (SOURCE COMMITTED; VALIDATION PENDING)

Added `ComfyUINodePackageSetPlan` to resolve the exact recursively approved node-package closure before package files exist locally. The plan fingerprints catalog identity/revision, requested roots and every package identity; post-install verifier output can be checked against the exact plan. Added `ComfyUIRuntimeNodeSetPlanBinding` to bind the plan to a trust-verified signed ComfyUI Runtime candidate. This closes the distinction between pre-install consent identity and post-install measured inventory identity at the pure-domain level only. The compiler-admission resolver now reuses the same recursive closure plan and requires exact transitive dependency inventory. No acquisition, consent, operation, package publication, activation, process launch or Python execution was added. Focused local validation is pending.


## 2026-12-12 — ComfyUI isolation proof harness scope refined

Refined the next Batch F source boundary to a test-only fixture running under the actual signed Release ComfyUI XPC sandbox. The acceptance matrix now explicitly distinguishes kernel sandbox denial from timeout/refusal, covers AF_UNIX positive control, IPv4/IPv6 TCP, UDP/DNS/raw sockets, child/grandchild egress, inherited descriptors, exact filesystem/bookmark scope and lifecycle cleanup. No source or Xcode target changed; production host remains fail-closed and ComfyUI video remains `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-12 — ComfyUI isolation evidence gate source added

Added a RunnerTests-only pure Swift evidence evaluator and focused tests defining fail-closed acceptance for the future signed-Release sandbox proof. This is not a process-launch or syscall harness and provides no macOS isolation evidence. Actual signed XPC sandbox execution remains the next blocker; production host stays disabled and video remains `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-12 — Harden ComfyUI isolation evidence classification

Require sandbox-violation attribution in addition to syscall EPERM/EACCES and validate network client/server entitlement observations independently. No runtime isolation capability is implied.

## 2026-12-12 — ComfyUI isolation evidence evaluator XCTest validation

Developer-reported local Xcode test run on `ee930f4733ec435a57ef491ae7b62d166ae1c230` completed with **TEST SUCCEEDED**. `RunnerTests` and all seven `ComfyUIIsolationEvidenceTests` passed, including fail-closed identity/entitlement classification and rejection of ambiguous probe outcomes. This validates the evidence-shape evaluator and existing protocol regressions only; it is not a signed-Release sandbox experiment or OS isolation qualification. The ComfyUI XPC service remains fail-closed, Custom Node execution remains disabled, and video remains `VIDEO_DRIVER_NOT_REGISTERED`.

## 2026-12-12 — ComfyUI isolation harness execution-path blocker

- Audited the shared Xcode scheme and target wiring after the evidence evaluator's local XCTest PASS.
- Confirmed RunnerTests is hosted by Runner and the shared TestAction selects Debug; the ComfyUI XPC service has no test-only probe entry point.
- Recorded why the existing evidence evaluator is not an OS isolation harness and why a Runner-hosted test, generally callable production diagnostic API, or copied unverified entitlement profile cannot satisfy the signed Release sandbox gate.
- No source/Xcode/entitlement changes or sandbox probes were made. Host launch remains fail-closed; `VIDEO_DRIVER_NOT_REGISTERED` remains unchanged. See protocol §11.12.2.


## 2026-12-12 — Batch F XPC isolation harness execution-path design review

- Identified a candidate test path using the existing ComfyUIHostService target and actual Release configuration/entitlement file, with a compile-time-only fixed probe method enabled solely for a dedicated test invocation.
- RunnerTests will orchestrate a launchd-managed XPC connection; the XPC service itself must execute syscall probes.
- Require signed-entitlement and identity comparison against a separately built production Release archive. The test executable is not byte-identical to production and must never be shipped; only effective sandbox-profile/service-identity equivalence is claimed.
- Updated protocol §11.12.3 with the implementation boundary and acceptance sequence.
- Design/documentation only: no source, Xcode scheme, build setting, entitlement or test changed; no local Xcode or OS isolation validation was run. All capabilities remain fail-closed and ComfyUI video remains VIDEO_DRIVER_NOT_REGISTERED.


## 2026-12-12 — Batch F first same-target Release XPC probe slice

- Added `COMFYUI_ISOLATION_PROBE`-gated XPC protocol/service/client code in the existing ComfyUIHostService target. The no-argument method returns the service's PID and Security.framework signing identity and performs one fixed AF_UNIX socketpair positive-control round-trip inside the XPC service.
- Added a dedicated shared Release test scheme and `desktop/macos/scripts/run_comfyui_isolation_tests.sh` to run the XPC smoke test, build an ordinary production Release archive without the compile condition, compare signed entitlements/designated requirement/Team+Bundle identity/XPC Info.plist fields, and assert the production service executable omits the test-only selector.
- No separate service target, copied entitlement, App Group, network entitlement or production XPC API was added. Existing launch/cancel/stop and capability fields remain fail-closed.
- Local macOS Xcode, XPC launch, XCTest and codesign/archive comparison are pending. This is not proof of network egress denial, filesystem/bookmark scope, sandbox violation attribution, child inheritance or cleanup. ComfyUI video remains `VIDEO_DRIVER_NOT_REGISTERED`.


## 2026-12-12 — Release XPC comparison script hardening

- The macOS isolation script now compares resolved Release service signing/entitlement/Team/Info.plist/bundle/deployment/Swift build settings between test and production invocations.
- Designated-requirement comparison filters the requirement expression, avoiding false differences from executable path metadata.
- Local macOS execution remains pending.


## 2026-12-12 — AF_UNIX positive-control failure-path hardening

- The test-only socketpair probe now attempts its blocking read only after the one-byte write succeeds, preventing an unexpected write failure from hanging the XPC smoke test.
- Source-only correction; local macOS validation remains pending.


## 2026-12-12 — Production Archive probe-flag exclusion hardening

- The isolation script explicitly clears `SWIFT_ACTIVE_COMPILATION_CONDITIONS` for production Release build-setting inspection and Archive, preventing inherited compile flags from leaking the test-only XPC selector into the production artifact.
- The production executable selector scan remains an independent fail-closed check. Local macOS execution remains pending.


## 2026-12-12 — XPC comparison script shell continuation correction

- Corrected shell line continuations in the production build-settings and Archive commands.
- The production Archive invocation explicitly clears `SWIFT_ACTIVE_COMPILATION_CONDITIONS`; local execution remains pending.


## 2026-12-12 — Release XPC probe Security.framework Swift type correction

- Fixed the developer-reported Release compile error by explicitly converting the `SecCode` from `SecCodeCopySelf` into `SecStaticCode` with `SecCodeCopyStaticCode` before calling `SecCodeCopySigningInformation`.
- Both conversion and signing-information calls are checked; missing code/signing metadata still returns no probe evidence.
- The first local run failed before XPC launch/tests/archive comparison. The corrected source requires a fresh local run; no validation PASS or isolation qualification is claimed.

## 2026-12-13 — Preserve the pinned managed CPython download cache

- Moved the archive cache out of the packaging directory recreated on each Xcode build.
- Preserved exact size and SHA-256 checks; added fail-closed cache-path checks, unique temporary downloads and atomic publication.
- macOS/Xcode validation remains pending; no XPC readiness or execution capability is implied.

## 2026-12-13 — Rebuild probe-enabled Release XPC outside XCTest signing

- The isolation orchestration now rebuilds the probe-enabled Runner Release app after XCTest, outside the test action, before comparing signed XPC entitlements with the Production Archive.
- This avoids treating XCTest-injected filesystem and testmanagerd entitlements as the service target's declared signing configuration.
- The XCTest live probe remains only an identity/AF_UNIX smoke test; filesystem isolation is not qualified by it. Local rerun remains pending.


## 2026-12-13 — Correct nested XPC Info.plist key lookup

- Preserved PlistBuddy's colon-delimited nested dictionary path for `XPCService:ServiceType`; removed the invalid colon-to-dot conversion.
- Added an explicit success marker after the test and production XPC Info.plist metadata comparisons.
- Developer-reported XCTest and archive succeeded, but the orchestration stopped at this plist lookup. Full signature metadata comparison and isolation qualification remain pending a fresh local run.


## 2026-12-13 — Clean Release ComfyUI IPv4 TCP sandbox probe (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a compile-time-only Runner launch mode that invokes the existing fixed XPC probe from a clean probe-enabled Release app, outside XCTest's nested-service entitlement injection.
- Added a fixed loopback IPv4 TCP connect attempt in the XPC service and typed socket/connect errno evidence.
- Added an unsandboxed active-listener positive control, an assertion that the service never reaches that listener, and a unified-log check correlating the network sandbox denial to the independently verified XPC PID.
- Removed the live service invocation from XCTest; XCTest remains for unit/regression coverage only.
- The script still builds a normal production Archive without the probe compile condition and compares signed service entitlements/identity. Local macOS execution of this new harness is pending; no network-isolation PASS is claimed.


## 2026-12-13 — Correct sandbox-reporting log attribution query (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Developer v6 run passed XCTest and the probe-enabled Release build; the live XPC PID/peer-PID matched, socket creation succeeded, `connect()` returned `EPERM`, and the positive-control listener received no service connection.
- The run correctly failed closed because the script did not find a PID-correlated `network-outbound` sandbox record. No network denial PASS is claimed.
- Updated the harness to query `com.apple.sandbox.reporting` with info/debug records enabled, correlate the denial by exact PID, and print bounded diagnostics on failure. A fresh local macOS run is required.


### Batch F — IPv4 TCP sandbox attribution v7 investigation checkpoint (2026-12-13)

- Developer-reported v7 run passed XCTest and the probe-enabled Release build, but failed the network-isolation gate: XPC service/peer PID was 41767, connect() returned EPERM, and the listener saw no service connection.
- The sandbox log contained only myagent-backend(41768) deny file-read-data ...openssl.cnf; its structured processID is 0 (kernel logger), and the message PID/operation do not match the XPC service's PID/network operation.
- A post-run ps found neither process because both had exited; no process lineage can be inferred.
- Keep exact service-PID network-outbound correlation fail-closed. Investigate why myagent-backend appears during probe startup and obtain independent service syscall attribution. No entitlement or production capability changes; VIDEO_DRIVER_NOT_REGISTERED remains.


### Batch F — live sandbox log capture (SOURCE COMMITTED; VALIDATION PENDING)

- Start a live com.apple.sandbox.reporting log stream before the short-lived clean Release XPC probe; also retain the post-run persisted log query.
- Combine both outputs while preserving exact XPC service PID plus network-outbound correlation. Cleanup terminates the stream on failure.
- This is a diagnostic capture improvement only. v7's myagent-backend file-read event is not accepted as XPC network-denial evidence. Local validation pending; production remains fail-closed.


### Batch F — bounded retry for transient Apple secure-timestamp failures (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- v8 failed while signing a managed CPython dylib with "The timestamp service is not available"; v9 passed Release XCTest but failed while re-sealing OfflineRuntimeService.xpc with "A timestamp was expected but was not found."
- A manual copy-only test later succeeded with and without --timestamp using the same Apple Development identity. The identity itself is therefore not shown to be invalid.
- Added three bounded attempts (2/4-second delays) only for the two recognized timestamp-service errors. Release signatures still require secure timestamps; there is no no-timestamp fallback and unrelated signing errors are not retried.
- The exact error has been discussed by Apple Developer Technical Support as a timestamp-server incident; see https://developer.apple.com/forums/thread/654794.
- Source commits: 2983bd2352849e2883ba0de8bdd6badb213429dc and 5fd160e5dc1eb05030d94e6d4c0f10e877ff4ab3. Local shell syntax and macOS build validation are pending. This does not qualify network isolation or change ComfyUI capabilities; Custom Node execution remains disabled and VIDEO_DRIVER_NOT_REGISTERED remains unchanged.

## 2026-12-13 — ADR-144 Batch F universal ComfyUI scope clarified

The forward Batch F requirement is one managed, model-family-neutral ComfyUI engine covering compatible image and video model families. The earlier UVG-08 blocked decision is retained as historical implementation evidence, not the forward product scope. Family onboarding uses exact model manifests, versioned MYAGENT workflow templates, reviewed node-package closures and Runtime/host/output contracts; it does not require a bespoke engine or a hard-coded family-name allowlist per model. The Trusted Local ComfyUI MVP may defer OS sandbox qualification but retains UMRMP consent, package provenance, bounded execution, exact artifact verification and output validation. This is a documentation/scope correction only; no Driver, Runtime lifecycle, production catalog, Provider/API/Chat route or inference capability is enabled by this commit.


## 2026-12-13 — Fix ComfyUI supervisor test fixture initialization order

The developer's 159-test run exposed 15 setup errors because the test fixture instantiated ComfyUIProcessLaunchSpec before creating the required managed data-root namespace directories. The fixture now creates models/input/output first, then constructs the immutable launch spec. Runtime validation remains strict and unchanged. Local rerun is pending.


## 2026-12-13 — Batch F deterministic ComfyUI process launch plan

- Added an immutable launch-plan compiler mapping the exact Runtime entrypoint and managed data namespaces to fixed ComfyUI CLI arguments.
- Bound loopback address/port and Runtime, package-set, filesystem-scope and execution-mode identities; no shell or caller-supplied argument list is accepted.
- Added deterministic extra-model-path configuration using JSON serialization (valid YAML subset) and the standard ComfyUI model-category paths.
- Custom Node execution is rejected until the UMRP-approved inert package closure has a separately verified activation/materialization path.
- The compiler does not launch a process or prove isolation. Native XPC Host and model-backed image/video inference remain unavailable; local validation is pending.


## 2026-12-13 — Batch F atomic ComfyUI model-path config materialization

- Bound the managed ComfyUI data root into the immutable process launch plan.
- Added a writer for the compiler-generated extra-model-path YAML-subset config, with a fixed in-root destination, bounded JSON validation, directory-relative no-follow checks, exclusive mode-0600 temporary file, fsync and atomic rename.
- Symlink/non-regular destinations are rejected; plans without extra model roots do not write a file.
- This does not start ComfyUI or establish process isolation. Local validation is pending.


## 2026-12-13 — ComfyUI config writer lint correction

- Normalized the config writer's pathlib import form after developer-reported Ruff I001; local rerun pending.


- Follow-up: removed the config writer's pathlib import and used os.PathLike return annotation after Ruff continued reporting I001; local rerun pending.

## 2026-12-13 — ComfyUI config-writer validation completed

Developer-reported local validation now passes: targeted Ruff reports `All checks passed!`, the focused ComfyUI suite reports 170 tests OK, and targeted compileall completes without diagnostics. This closes the config-writer's prior local-validation-pending note. No process Host, Runtime launch, model-backed image/video inference, OS isolation qualification or production Driver capability is implied.


## 2026-12-13 — Batch F versioned Host launch-plan wire contract (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added bounded schema-v2 serialization from immutable ComfyUI LaunchPlan to the native XPC request format.
- Bound executable, argument vector, working directory, loopback endpoint, data root, Runtime/node/filesystem fingerprints, execution mode, package IDs and optional generated model-path config.
- Added matching Swift decoding/validation with fixed ComfyUI CLI and loopback constraints; increased the request ceiling to 128 KiB for bounded base64 config transport.
- The service remains fail-closed after decoding. This is a transport-contract increment, not a process-launch or Trusted Local capability.

## 2026-12-13 — Batch F Swift schema-v2 test fixture correction (LOCAL VALIDATION PENDING)

- Updated RunnerTests to construct the complete schema-v2 ComfyUI launch request.
- Added regression coverage rejecting a CLI port that does not match the loopback endpoint.
- The previous Python validation (174 focused tests, Ruff, compileall and diff-check) remains valid for the Backend transport code; the reported Xcode run failed at Swift test compilation before executing XCTest.


## 2026-12-13 — Batch F schema-v2 native XPC contract validation

- Developer-reported macOS Xcode action: **TEST SUCCEEDED**; all listed RunnerTests and ComfyUIIsolationEvidenceTests passed.
- Confirms the Swift schema-v2 launch DTO, fixed argv/endpoint consistency, bounded payload decoding and current fail-closed capability behavior.
- Does not validate real ComfyUI process launch, readiness, cancellation/reaping, Trusted Local execution, model-backed image/video inference or production Driver readiness. The Host remains fail-closed.


## 2026-12-13 — Batch F: separate Trusted Local Host capability posture

- Bumped the native ComfyUI Host capability response to schema v2.
- Added a Trusted Local capability distinct from strict sandboxed process-launch qualification; contradictory sandbox claims are rejected.
- Kept the production service fail-closed with both execution postures disabled. Added Swift regression coverage; local Xcode validation pending. Source commit: `e26717870a6680f305a676d382c20c96d243f3e0`.


## 2026-12-13 — Fix ComfyUI fail-closed capability schema mismatch

- Corrected the default fail-closed capability response to schema v2, matching the DTO validator and XPC client.
- Kept helper identity, sandbox, network, filesystem, process launch and Trusted Local capabilities disabled.
- User-reported XCTest failure identified the mismatch; local rerun is pending.


- **Batch F / ComfyUI:** recorded developer-reported macOS XCTest PASS for the schema-v2 fail-closed capability contract and ComfyUI isolation-evidence evaluator. This does not enable native process launch or model inference.

## 2026-12-13 — ADR-144 universal ComfyUI video Driver bridge (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added one application-owned `ComfyUIVideoDriver` adapter for the existing `VideoGenerationExecutionRegistry`. Its descriptor uses explicit wildcard matching for model architecture, artifact format, workflow mode, managed artifact roles and scalar parameter names; task and host target remain constrained. The adapter starts through an injected ComfyUI supervisor readiness callback, resolves model/artifact records through an app-owned inventory callback, and delegates family compatibility to `ComfyUIWorkflowExecutionService.execute_compatible()`. The existing versioned template catalog, package-closure verifier, live node inventory, managed-artifact resolver, typed compiler, bounded execution API and video-output inspector remain the authorities.

The adapter accepts exactly one inspected video output because the current `VideoExecutionResult` contract is single-payload. It binds output metadata, workflow/catalog/package fingerprints, Driver ID, host target, model identity and artifact fingerprint into the returned result. No model-family name allowlist or caller workflow JSON was added.

This is the reusable Driver implementation slice, not a claim that every ComfyUI model is inherently compatible. A model becomes executable only when a reviewed versioned template, required node-package closure, managed artifact records and a functioning ComfyUI Host are present. The current native XPC Host still advertises no launch capability and production template catalogs remain unpopulated; production registration and model-backed qualification remain pending. Developer-local tests, Ruff, compileall and root diff-check are pending.


## 2026-12-13 — ADR-144 Batch F Driver composition validation PASS

Developer-reported local validation: 187 ComfyUI tests passed; the focused composition, universal Driver and process-supervisor suites passed (5, 8 and 15 tests respectively); targeted Ruff was rerun after correcting the import-order finding and reports **All checks passed!** Targeted compileall and root diff-check previously completed without diagnostics. This accepts the Python Driver-composition slice only. Native XPC process launch, Trusted Local/sandboxed Host qualification, production model/template/package catalogs and model-backed inference remain unavailable.


## 2026-12-13 — Trusted Local ComfyUI process host implementation (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added `ComfyUILocalProcessHost` as a direct local-process implementation for the explicit `trusted_local` posture. It starts the configured ComfyUI Python executable with the compiled fixed argv, waits for `/system_stats`, tracks the child process handle and process-incarnation token, and supports terminate/kill/reap. Its capability report explicitly states that no OS sandbox, network-egress restriction, filesystem-scope enforcement, or Custom Node support is provided. It does not enable sandboxed mode or Custom Nodes. This is an ordinary local user process and is not an isolation boundary. The app still needs release configuration to construct the Runtime launch spec, workflow catalog and execution service before the universal Driver can be registered. Developer-local tests and Ruff are pending.


## 2026-12-13 — Trusted Local ComfyUI process host validation

- Developer-local focused validation passed: 5 local-host tests, 15 supervisor tests and all 192 `test_comfyui_*.py` tests.
- Targeted Ruff passed and targeted compileall completed without diagnostics.
- Closed the previously pending local-host fixture/lint correction.
- This is Python contract/regression evidence only; app bootstrap, real installed Runtime launch, production model/workflow catalogs and model-backed generation remain outstanding. Trusted Local does not provide OS sandbox, network-egress or filesystem isolation.


## 2026-12-13 — ADR-144 Trusted Local composition validation accepted

Developer-reported local validation on `d04726222229327458891f9846980cdf630ee556`: 8 local-process-host tests and all 198 ComfyUI tests passed; targeted Ruff passed; targeted compileall completed without diagnostics. This closes the reported async process-mock fixture and two lint findings. It accepts Python host/composition regression coverage only; actual installed ComfyUI inference, populated model/template/package catalogs, API/provider dispatch and output delivery remain outstanding. Trusted Local makes no OS isolation claims.


## 2026-12-13 — ADR-144 ComfyUI Provider/API/Chat bridge

Backend and Desktop source now include a typed ComfyUI T2V Provider/API/Chat bridge over the existing universal video Driver registry. The API derives candidates from canonical managed inventory, requires explicit ComfyUI Driver registration and release-owned request/readiness callbacks, binds readiness to model/Runtime fingerprints, and delivers a provenance-checked transient Chat asset. Desktop resolves readiness/preflight and dispatches text_to_video through the same progress lifecycle.

This is not a production-ready ComfyUI integration: the app hook remains opt-in, exact Runtime/catalog/resolver inputs are not populated, and real process launch plus model-backed inference are not demonstrated. Local Backend/Dart validation and static checks remain pending. Trusted Local provides no OS sandbox, egress restriction or filesystem isolation.


## 2026-12-13 — Desktop ComfyUI Provider registration source increment

The Add Local AI Providers flow now recognizes pinned Hugging Face Safetensors video artifacts with a declared video task and architecture as ComfyUI Driver candidates. Explicit user registration calls the ComfyUI Provider API with repository:revision identity and Driver ID only; it does not transmit model paths or automatically register downloaded models. Existing GGUF/Wan component handling is unchanged. Backend request/readiness callbacks and production Runtime/workflow/node-package catalogs remain opt-in prerequisites. Flutter validation is pending.



## 2026-12-14 — User-owned ComfyUI process binding and Product startup composition

- Generalized the bounded ComfyUI execution client to accept a verified process-binding predicate while retaining compatibility with the MYAGENT-owned supervisor path.
- Added a Trusted Local attachment that pins a selected same-user PID, process start identity and exact `127.0.0.1:<port>` listener; it probes `/system_stats` and revalidates the binding before transport operations.
- Backend startup now auto-composes the native image/video Product service only when explicit PID, port and Trusted Local acknowledgement environment values are configured.
- The attached process remains user-owned; MYAGENT does not launch or terminate it. No sandbox, network-egress denial or filesystem confinement is claimed.
- Local validation is pending. Desktop settings/UI for process selection and model-backed image/video inference remain open.



The authenticated `GET /api/v1/comfyui-workflows/status` endpoint also reports whether the native Product service is available and returns the Trusted Local Custom Node execution disclosure for user-owned process attachments. Desktop consumption of this status remains pending.




## 2026-12-14 — User-owned ComfyUI process attachment validation PASS

Developer-reported local validation on `2de76e991e4c0239d5e07885e88d856965dfbddb`: 229 ComfyUI tests passed; all focused Product API, process-binding, startup-composition and execution-client suites passed; targeted Ruff passed; compileall and repository diff-check completed without diagnostics. This validates the Backend Python attachment/composition slice only. Desktop settings/status integration, actual model-backed Image/Video inference, end-to-end dispatch and OS isolation remain outstanding. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Desktop ComfyUI Product readiness surface (SOURCE COMMITTED; FLUTTER VALIDATION PENDING)

- Added an authenticated Desktop status client for `GET /api/v1/comfyui-workflows/status` with bounded request timeout and strict response-shape validation.
- Added Settings → ComfyUI Workflows to display Backend availability, supported image/video tasks, execution mode, process lifecycle and Trusted Local Custom Node risk disclosure.
- Added focused widget tests for unavailable state, Trusted Local disclosure and explicit status refresh.
- This is readiness/status integration only. Desktop native graph dispatch, output presentation, PID selection and model-backed inference remain open. No arbitrary endpoint or PID is accepted from the UI.


### Desktop ComfyUI readiness follow-up — 2026-12-14 (validation pending)

- Made authentication headers injectable at the status-service boundary for isolated tests; production continues using the native short-lived LocalBackendAuth token.
- Changed the status page body to a vertical scroll view to support constrained desktop/test viewports.
- Initial Flutter tests exposed both issues; corrective tests and source are committed, but validation must be rerun.




### Desktop ComfyUI readiness follow-up — 2026-12-14

- Follow-up validation passed all three readiness-screen widget tests and Flutter analysis reported no issues.
- One service test still failed because it did not inject the test auth-header provider; commit `7c466e70989e5b226e94c1f85ae77cc9d934a386` fixes the remaining test setup.
- Dart formatting changed four files locally but those formatter changes were not included in the GitHub source checkpoint. Service tests and formatting require another local rerun; no Flutter validation PASS is claimed.




### Desktop ComfyUI readiness validation update — 2026-12-14

- Both focused Flutter test files now pass (3 service tests and 3 screen widget tests).
- Flutter analysis reports no issues across the five readiness files.
- Formatting check still identifies four files; formatting was not applied because the command used `--output=none`. Full readiness validation remains pending formatting cleanup.



## 2026-12-14 — Batch G Desktop native ComfyUI workflow validation

- Developer-local Flutter validation passed: 8 workflow-service tests and 5 workflow-screen widget tests.
- Targeted Flutter analysis reported no issues; repository-range `git diff --check` completed without diagnostics.
- The widget-test harness now scrolls controls into view before interactions (commit `ede29fdbfdd2b80576d87731297f0ed820a59958`).
- This validates the focused Desktop import/dispatch UI slice only; real model-backed ComfyUI inference, inline media preview/export and full Chat asset publication remain open.

### ComfyUI native workflow output presentation — 2026-12-14

- Added authenticated request/conversation-bound image and video asset retrieval to the Desktop workflow service, with task-specific ID/MIME validation and bounded streaming.
- Added image preview plus explicit image/video export from the ComfyUI workflow screen; exported video is handed to the system player.
- Output bytes remain transient and are not automatically persisted or published into Chat.
- Source is committed; developer-local Flutter validation is pending.

### ComfyUI native workflow output presentation — validation accepted (2026-12-14)

- Developer-local service tests: 11 passed.
- Developer-local workflow-screen tests: 6 passed.
- Targeted Flutter analyze: no issues found.
- Repository `git diff --check`: no diagnostics.
- The focused asset retrieval, image preview and explicit image/video export slice is accepted. Video is handed to the system player; inline video playback and Chat transcript publication remain unimplemented.
- Real model-backed image/video inference and model-family qualification remain open.

### ComfyUI Chat transcript publication — focused validation accepted (2026-12-14)

- User-run Flutter tests passed: workflow service 11, workflow screen 7, Conversation Timeline 31.
- Targeted Flutter Analyze reported 13 info-level lints only; zero errors and zero warnings. No formatting gate was required.
- Fixed missing `;` on the `task_service.dart` import in commit `69b2bac1c324279257222e310ec2eefa005479cd`.
- Focused transcript publication and multi-video rendering integration is accepted. Real model-backed inference and model-family qualification remain open; no `git diff --check` result was supplied for this follow-up.

## 2026-12-14 — Batch G Conversation Timeline inline video playback (SOURCE COMMITTED; VALIDATION PENDING)

Generated Chat video assets now have an inline player with play/pause and scrubbing controls. The player uses a temporary file only while its widget is mounted and removes that file on disposal; it does not autoplay or create persistent Workspace assets. Explicit Save / Open remains available as a fallback for unsupported codecs. Local Flutter validation is pending. This change targets the current macOS Desktop app and does not qualify model-backed inference or other desktop operating systems.


## 2026-12-14 — Batch G: Desktop-selected ComfyUI process attachment

- Added authenticated `POST /api/v1/comfyui-workflows/attach` with strict PID/port/consent validation, same-user process binding and ComfyUI API readiness verification.
- Serialized attachment with workflow admission; reject reattachment and attachment during an active workflow.
- Added Desktop PID/port inputs and mandatory Trusted Local consent before enabling attachment; refresh status after successful verification.
- Preserved user ownership of the ComfyUI process and explicit disclosure that arbitrary Custom Nodes execute with the user's privileges without OS sandbox, egress denial or filesystem confinement.
- Local Backend/Flutter validation and repository diff-check are pending.

### ComfyUI process attachment consent tile — 2026-12-14

- Developer-local Backend validation passed: 233 ComfyUI tests, targeted Ruff and compileall.
- Desktop workflow service tests passed (13); targeted analyze found no issues and repository diff-check emitted no diagnostics.
- Three workflow-screen widget tests exposed a Flutter Material/ink assertion for the Trusted Local CheckboxListTile inside the decorated panel.
- Commit `eb4dffe6e2d49189f758d855a33d9db1003fc8e3` adds a transparent Material surface around that tile. Screen widget rerun remains pending; this slice is not yet accepted.


## 2026-12-14 — Batch G ComfyUI native video metadata envelope alignment

- Removed the legacy 1280px, 24 FPS, 121-frame and 121-second constraints from the user-owned native ComfyUI video publication path.
- Aligned transient Chat video metadata validation with the shared bounded output-inspection envelope: up to 16,384px dimensions, 240 FPS, 1,000,000 frames and six hours.
- Preserved fractional frame rates through asset metadata and generation profiles.
- Retained request/conversation ownership, AVI/MP4 signature checks, per-asset and aggregate byte quotas, and the existing bounded video inspector.
- Added Backend regressions for 4K fractional-rate metadata and native ComfyUI publication.
- Source commits: 80fdc2c378ad8b62b4afc9f7867d6bdcf0abf6d6, 2e0d9248626a4d3c6b8a31a78926b1a675e193eb, 2707c031824ff1cd5b6adcebfdf6b4dec0e9f1a1, e6adbed067982b4d89e2e48cea78e544da28a592.
- Developer-local Backend validation is pending; no inference or model-family qualification is claimed.


Native ComfyUI video API regression fixture follow-up: commit d3e0bbfe3678b8db4a099a06cc361f8b74fffdb6 now uses an actual MP4 ftyp signature in its byte fixture. Local Backend validation remains pending.


ComfyUI native video metadata follow-up: transient metadata now rejects non-finite and overflowing numeric values through a safe numeric validator. Added a regression for extremely large integer FPS. Source commits: 1885bca4a0031320d91abf6aadeb3bd36009bd37, ab8099040b391d56755a6330af7de208f35a18b3 and df47da539b54fd7bb3eef30cd5bb3b3c17fc78b5. Local validation remains pending.

## 2026-12-14 — Batch G native ComfyUI execution idempotency

- Bound each native workflow `request_id` to a deterministic fingerprint of the task, graph, output-node IDs, conversation and timeout.
- Exact retries of completed requests replay the cached response and asset references without repeating ComfyUI inference or transient asset creation.
- Conflicting payload reuse, active duplicates and failed/cancelled terminal request reuse fail with explicit HTTP 409 responses.
- Kept the ledger process-local and bounded to 64 entries, with six-hour request-ID tombstones and successful response replay limited to the shortest transient Chat asset TTL (currently 15 minutes); expired results are rejected instead of replaying stale asset references. No durable or distributed exactly-once guarantee is claimed.
- Added Backend and Desktop regression coverage for successful response replay, expired asset references and conflicting request-ID reuse. Desktop accepts the replay's HTTP 200 response. Local validation is pending.


### Batch G native ComfyUI API task cancellation — local validation accepted (2026-12-14)

- Developer-local Backend focused API suite: 15 tests passed.
- Developer-local ComfyUI wildcard suite: 238 tests passed (the focused suite is included in this count).
- Targeted Ruff passed; targeted compileall and repository-range `git diff --check` completed without diagnostics.
- The earlier SyntaxError in the cancellation regression fixture is retained as historical failure evidence; the corrected `asyncio.run()` fixture passed this rerun.
- Accepted scope is API request-task cancellation cleanup and its regression/static checks. Live ComfyUI runtime, model-backed inference and Image/Video model-family qualification remain unverified.
## 2026-12-14 — Correct third-party import grouping after Ruff rerun

- Developer reran Ruff after the first style correction; I001 remained because a blank line still separated `import uvicorn` from FastAPI imports.
- Corrected the import block so third-party imports form one contiguous group. Source commit: `6079ed9c0ab9ee373382578973d9707bb5e687c4`.
- Developer's root `git diff --check` remained clean.
- Ruff rerun against the latest source is pending. No new test or Ruff PASS is claimed.


### Batch G Uvicorn TCP disconnect regression — post-import-fix static validation (2026-12-14)

- Developer reran targeted Ruff after the final import grouping correction: all checks passed.
- Repository-root diff-check against `00785fdcfba9c9a63df42383e2192970aebae260..HEAD` completed without diagnostics.
- Exact local HEAD SHA was not supplied. The 18 focused / 241 wildcard test PASS remains tied to the pre-style-fix source; no post-style-fix test rerun is claimed. See `docs/history/VALIDATION_LOG.md`.


### Batch G Uvicorn TCP disconnect regression — local validation accepted (2026-12-14)

- Developer reran the focused Backend API suite after the final import correction: **18 tests passed**.
- Developer reran the ComfyUI wildcard suite: **241 tests passed** (the focused API tests are included in this count).
- Targeted Ruff passed and repository-root diff-check emitted no diagnostics in the post-correction validation sequence.
- The Uvicorn loopback regression uses a fake execution client; it validates transport disconnect propagation and cancellation signalling, not Flutter-originated disconnect or live ComfyUI inference cancellation. No model-family qualification is claimed. Exact local HEAD SHA was not supplied. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-14 — Batch G inline video player staging lifecycle hardening

- Stop temporary video staging when the Conversation Timeline player has been disposed, including checks after directory creation and byte writes.
- Add injectable directory/controller factories and a widget regression proving no native controller is created after disposal and the temporary directory is removed.
- Source: `e0b039fe209a91fdadbc9f05f418384fb3250b20`; regression: `c75aecd975013d4aa5e63952980b3175e7563881`.
- Local Flutter test/analyze and repository diff-check are pending. The existing `desktop/pubspec.lock` is stale for the newly declared `video_player` dependency; regenerate it with `flutter pub get` rather than editing package resolutions manually.


Implementation follow-up: source formatting commit `55afe67ea49e8d8965acf62af464aebabb107dac` and stronger test synchronization commit `c3f221ca7cab94402405e3085f55abd86bc00413` are also on `main`. The regression now asserts the delayed directory factory was actually entered before disposing the player, preventing a false-positive test that could otherwise skip the staging path.


## 2026-12-14 — Batch G inline video staging regression: first developer-local validation (FAILED; correction committed, rerun pending)

Developer-reported `flutter pub get` completed successfully. `flutter test test/widgets/conversation_timeline_test.dart` reached the new `removes staged video directory when player is disposed before setup` regression but failed at the final filesystem assertion: the temporary directory still existed. The targeted `flutter analyze` completed with 12 info-level `unnecessary_underscores` lints and no reported errors/warnings; `git diff --check 2e47d0d1241e2fd7db5969d5eb6f08edc88c6177..HEAD` emitted no diagnostics. The test failure is retained as evidence. The test now explicitly pumps the fake-async continuation after completing the delayed directory future before waiting for real filesystem cleanup (test commit `5be52c5ff11aa65d7090484c117119e18490490d`). This is a test synchronization correction, not yet validated. Re-run the focused widget suite and analyzer. `flutter pub get` output alone does not establish that the generated `desktop/pubspec.lock` has been committed to `main`; confirm with `git status --short` and `git diff -- desktop/pubspec.lock`, then commit the actual generated lockfile if changed.


## 2026-12-14 — Batch G inline video staging cleanup regression: deterministic cleanup seam (LOCAL VALIDATION PENDING)

The second developer-local run again failed the final temporary-directory existence assertion after all 31 preceding Conversation Timeline tests passed. The previous pump-only correction did not resolve the fake-async/filesystem timing issue. The cleanup path now accepts an injectable `ConversationVideoTemporaryDirectoryCleanup`; production continues to use asynchronous `Directory.exists`/`Directory.delete`, while the widget regression injects synchronous deletion and asserts that the post-dispose cleanup branch was invoked exactly once, no controller was constructed, and the directory no longer exists. Source commit `851a6f6c10b656b5bbcb6566fc87dff927e9edcd`; regression commit `83f107c5458f0456fccf236cb112148e99545d4c`. This correction has not yet been run locally. The two failed runs remain recorded and are not overwritten. Developer-reported analyzer output contained 12 info-level `unnecessary_underscores` lints and no errors; diff-check emitted no diagnostics. `flutter pub get` changed the local `desktop/pubspec.lock`, but the developer's output does not include its diff/content, and the GitHub `main` lockfile still lacks `video_player`; do not commit an inferred lockfile. The working tree also contains numerous unrelated backend data/artifacts and generated macOS files; preserve them and stage only explicitly reviewed files.


## 2026-12-14 — Batch G Conversation Timeline inline video staging cleanup regression validated

- Developer-local focused Conversation Timeline widget suite passed **32/32**, including deterministic cleanup after player disposal before setup.
- Targeted Flutter analysis completed with 12 info-level `unnecessary_underscores` findings and no reported errors or warnings.
- Repository-range `git diff --check` emitted no diagnostics.
- No `desktop/pubspec.lock` diff was reported by the developer.
- This validates the widget-level staging cleanup regression only; broader ComfyUI runtime and model-family qualification remain open.


## 2026-12-14 — Desktop video_player dependency lock synchronized

- Applied the developer-generated `flutter pub get` lockfile delta for `video_player 2.14.1` and its platform packages.
- Updated the locked SDK minimums to Dart 3.13.0 and Flutter 3.47.0, matching the generated lockfile output.
- Dependency resolution completed with `Got dependencies!`; 27 newer package versions remain incompatible with current constraints and were not upgraded.
- Commit: `f4d8d7d5fdf19381904ca3fa2ec2e05f3dcee087`.


## 2026-12-14 — Batch G Desktop native output-node reference validation

- Desktop now rejects selected native ComfyUI output-node IDs that are not present in the imported workflow graph before making an HTTP request.
- Added a regression proving invalid references raise `ArgumentError` and dispatch zero requests.
- Added braces to three existing `mounted`-guarded screen error updates; no publication behavior changed.
- Developer-local validation: service tests **18/18**, screen tests **15/15**, formatter **3 files / 0 changed**, targeted analyzer **No issues found**, repository-range diff-check **no diagnostics**.
- Implementation: `d644e7969ae6d9078b997b8a2e348350e8474535`; regression: `02aa504b7fa7cd53bfbbca42d7f2924abca9c8da`; test formatting: `e31fdb5d4efaa3dc3960faf6afaeab9b90dbae50`; analyzer cleanup: `e4678431e1a3beccc02deeca41fc59e42e2b2005`.
- This does not establish live ComfyUI inference or universal model-family compatibility.


## 2026-12-15 — Batch G Desktop native output asset-reference uniqueness

Desktop now rejects a native ComfyUI execution response that repeats a transient asset_id across output entries, preventing duplicate publication references while preserving support for multiple distinct outputs. Added a regression for repeated asset identity and removed an unnecessary cast found during analyzer validation. Developer-reported local validation passed 19 workflow-service tests and 15 workflow-screen tests; formatter check reported 2 files / 0 changed and targeted Flutter analysis reported no issues. See docs/history/VALIDATION_LOG.md.

Source commits: 91b25e982a799a2d0f3c991b5011d5dfe86895ea, e0cd6e2b5efd9ddc641cbad19d95ac0d017f232f, 308da287a8961cc5bb7f9d5cf48f606ac6b56417.

## 2026-12-15 — Batch G native ComfyUI TCP disconnect cancellation regression

- Added a loopback TCP/Uvicorn integration regression that disconnects the HTTP client after fake native workflow execution starts.
- Asserted execution-task cancellation and terminal progress state `cancelled` / `client_disconnected`; bounded waiting prevents a race with parent-coroutine state publication.
- Corrected third-party import grouping for Ruff.
- Developer-reported local validation: focused Product API tests **28/28**, wildcard ComfyUI tests **251/251**, Ruff passed, compileall completed without diagnostics, Ruff format check **2 files already formatted**, and repository diff-check emitted no diagnostics. Focused test count overlaps the wildcard suite.
- Source commits: `0ee7730f89f36c7d74f465337c7dbcdc1186ea75`, `f4b44445e7e1ff374405069b09626faf0eb2f5f9`.
- This validates Backend disconnect propagation using a fake execution client; it does not establish interruption of real ComfyUI inference or universal model-family compatibility. See `docs/history/VALIDATION_LOG.md`.


## 2026-12-15 — Batch G inline video setup-failure fallback regression

- Added a Conversation Timeline widget regression for inline video-controller setup failure after temporary bytes are staged.
- The regression asserts the fallback message, retained Save / Open action and exactly-once staging-directory cleanup.
- Source/test commit: `526f0e2f7194b2e82f56d565848c1592545c7045`.
- Local Flutter test, format, analyzer and repository diff-check are pending; no PASS is claimed.


### Inline video fallback regression follow-up

- First local run exposed a `pumpAndSettle` timeout due to continuously animated Timeline widgets and 12 `unnecessary_underscores` analyzer infos in callback parameters.
- Replaced global settling with a bounded pump and normalized unused callback parameter names to `_`.
- Fix commit: `ba50b4f5959b5129d89c3b9035e4a78381b0ed4c`.
- Focused tests, formatter and analyzer remain pending rerun; the first attempt was not a passing suite.


## 2026-12-15 — Conversation Timeline inline video setup-failure test synchronization

- Recorded the developer-local failure where the new fallback assertion ran before the inline controller setup/cleanup path was observably complete; targeted analyzer was clean.
- Replaced the test's fixed delay with explicit controller-factory and cleanup Completer synchronization and an exactly-once factory assertion.
- Test-only commit: `83647f5d8290ca1a9920a5937da555d14902ef9f`. Focused Flutter rerun remains pending; no PASS is claimed.


## 2026-12-15 — Desktop inline video staging writer injection

- Added an optional `ConversationVideoFileWriter` seam to the inline Conversation Timeline video player. With no injection, production continues to use flushed asynchronous `File.writeAsBytes`; tests can supply a deterministic writer.
- Updated the setup-failure regression to write a real staged file synchronously, then exercise the throwing controller factory and cleanup fallback without fake-async filesystem waits.
- Source commit `eb0b29199abd637eb22883a361d2f31f43a25600`; test commit `addc4f947842d626b80ad89ea94fbbb8c8570892`. Local validation pending.


## 2026-12-15 — Batch G Desktop Trusted Local stale-binding recovery (DEVELOPER LOCAL VALIDATION PASS)

- Desktop distinguishes a lost Trusted Local ComfyUI process binding from an unconfigured Product.
- A verified-to-lost binding transition clears the previous Trusted Local acknowledgement; reattachment requires fresh explicit consent.
- Service and screen regressions cover lost/unknown binding state and the consent/reattach cycle.
- Developer-local validation: **37/37** focused service/screen tests passed; targeted Flutter analyze reported no issues; Dart formatter check reported **4 files / 0 changed**; repository-root `git diff --check` emitted no diagnostics.
- The initial screen-test run failed with `StateError: Bad state: No element`; after restoring the affected test file from `origin/main`, the rerun passed 37/37. Final format and diff checks followed the restoration.
- This is Desktop UI/service evidence only; live ComfyUI inference and OS isolation are not qualified.

## 2026-12-15 — Batch G native ComfyUI Product API regression validation

- Developer-local focused Backend Product API suite passed **33/33** tests.
- Targeted Ruff passed; compileall completed without diagnostics; Ruff format check reported **2 files already formatted**; repository `git diff --check` completed without diagnostics.
- Pytest emitted one non-failing AnyIO plugin deprecation warning for `_pytest.python.CallSpec2`.
- This validates the focused Backend Product API regression boundary only; live ComfyUI inference, external process cancellation and universal model-family compatibility remain unqualified.
- Full command and result: `docs/history/VALIDATION_LOG.md`.



## 2026-12-15 — Trusted Local ComfyUI binding recovery and detach validation

- Backend focused Product API suite passed **33/33**, including verified/lost process binding, stale reattachment, active-execution guard and user-owned detach regressions.
- Targeted Ruff, compileall, two-file format check and repository-root diff-check passed; one non-failing AnyIO pytest-plugin deprecation warning was emitted.
- Desktop focused service/screen suites passed **37/37**, including fresh Trusted Local consent after binding loss and detach UI behavior; targeted analyzer, four-file formatter stability and repository diff-check passed.
- The initial Desktop screen-test failure (StateError: Bad state: No element) was corrected by restoring the affected test file from origin/main before the passing rerun.
- Detach closes only MYAGENT's client and leaves the user-owned ComfyUI process running. This does not qualify live inference or universal model-family compatibility. See docs/history/VALIDATION_LOG.md.

 
## 2026-12-15 — Batch G Trusted Local ComfyUI binding recovery and detach validated

- Accepted Backend process-binding and detach regressions: **33/33** focused Product API tests passed; targeted Ruff, compileall, two-file Ruff format check (**2 already formatted**) and repository diff-check passed.
- Accepted Desktop stale-binding recovery, renewed Trusted Local consent and detach UI: **37/37** focused service/screen tests passed; targeted analyzer reported no issues, four-file formatter check reported **0 changed**, and repository diff-check passed.
- The initial Desktop screen-test failure and corrected rerun remain preserved in docs/history/VALIDATION_LOG.md.
- Detach closes only MYAGENT's client; it does not terminate or cancel the user-owned ComfyUI process. Live inference and universal model-family compatibility remain unqualified.
- See ADR-144 Product protocol, Backend/Desktop Testing and Validation Log.

## 2026-12-15 — UVG-09 unknown Provider readiness fallback correction

- Preserved `driver_id: null` when an unknown video Provider's model is absent from the current inventory; readiness now returns `VIDEO_MODEL_UNAVAILABLE` without guessing CogVideoX.
- Added a regression test for the missing-inventory case.
- Source commits: API correction `7a7006643f80e924a3a836a52447357d48883ace`; test `f6a3174cdbfdffacc9a46727b0ecab7290b0bd66`.
- Developer-local validation: **50/50** Provider API tests passed; targeted Ruff passed; compileall and repository-root `git diff --check` completed without diagnostics.
- This is a narrow UVG-09 fallback correction. Generic Driver-owned readiness, UVG-10, production Runtime qualification and real model-backed inference remain open. See `docs/history/VALIDATION_LOG.md`.



## 2026-12-15 — UVG-09 persisted Driver readiness fallback validated

- Provider readiness now reports a structured blocked state for an explicitly persisted Driver ID that is not registered, preserving the ID and returning `VIDEO_DRIVER_NOT_REGISTERED`.
- Developer-local validation passed **80/80** focused Backend tests across Provider API, execution registry, CogVideoX and Wan Driver suites; targeted Ruff passed; compileall and repository-root `git diff --check` completed without diagnostics.
- Validated source HEAD: `f062e3c6f3957f67423f82ce241ee9e107da422d`.
- This is a response-compatibility correction, not a generic readiness implementation or runtime qualification. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-15 — UVG-09 generic Driver readiness invariant hardening

- Generic readiness rejects contradictory states where Runtime is ready without Package readiness, or the overall Driver is blocked while Runtime is marked ready.
- Added regression coverage for the contradictory readiness response.
- Developer-local validation: **86/86** focused Backend tests passed; targeted Ruff passed; compileall and repository-root `git diff --check` completed without diagnostics. Validated source HEAD: `bbb5eb7a9f70976f1f4dc70023e845004378847b`.
- This is readiness-contract hardening only. Production Driver-owned readiness, unified generation API/Chat dispatch and Batch G closure remain open. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-15 — UVG-10 Chat Provider Driver admission guard (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Chat no longer treats a null or unrecognized persisted `driver_id` as the legacy Wan Driver. A small policy gate admits only the currently wired Chat execution IDs (Wan, CogVideoX and the separately composed Managed ComfyUI Driver); null/blank IDs return `VIDEO_DRIVER_UNAVAILABLE`, and unknown persisted IDs return `VIDEO_DRIVER_NOT_REGISTERED` before preflight or generation dispatch. The policy has focused unit tests. Source commits: `ea265ce902eb74ffad5ce0fa0556905130c032d6`, `efb3186fe485ab3210d54a3d1434bc6088d12a1e`, `24ca68302da621dd684ce44725805da70249591d`, `9e84d6c77f5a4ffa9792474fd348758d94ba0bbb`. Desktop local test/analyzer validation is pending. This is a fail-closed Chat admission correction, not the family-neutral generation API or full UVG-10 completion.


## 2026-12-16 — Computer Use observation-scope regression validation

- Developer-local focused Computer Use regression suite passed **163/163** tests; targeted Ruff passed on the nine listed Backend files.
- This validates the observation-scope/admission regression slice only. Live TextEdit typing, OCR end-to-end integration and the separate `MODEL_FILE_UNAVAILABLE` inference issue remain unverified/open. See `docs/history/VALIDATION_LOG.md`.

## 2026-12-16 — Batch G Driver-owned Product Runtime resolution validation PASS

Wan and CogVideoX Product Drivers now provide the Runtime-resolution hook consumed by the generic execution registry. The registry validates the incoming ready model resolution against the exact Driver descriptor (task, architecture, artifact format, mode and required artifact roles), delegates Runtime resolution to that Driver, and validates returned Driver identity, host target and ready/blocked result shape. The Product API no longer reads the Runtime compatibility resolver directly for these family paths. Developer-local validation at source HEAD `f896da42e8f5402beb711d677f729c16c5e4df2c`: **129/129** focused Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. This is contract/test integration, not real inference or universal compatibility qualification. See Validation Log and ADR-144.


## 2026-12-16 — Batch G Registry-owned Product generation lifecycle validation PASS

The managed Wan and CogVideoX API paths now invoke the generic registry lifecycle entry point, which sequences Driver-owned request construction, registered execution and Driver-owned Product finalization, returning a validated execution bundle. Developer-local validation at source HEAD `53791a3ec44bf969c019b057ccfe66d5df91d516`: **129/129** focused Backend tests passed; scoped Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. Expected negative-path parameter-validation logs did not fail the suite.

The API retains preflight identity resolution, progress/disconnect monitoring, Wan output transcoding and transient asset registration. Native ComfyUI remains isolated from the managed Product route. Real model-backed inference, production Runtime/model/accelerator qualification, universal compatibility and actual inference cancellation remain unqualified; Batch G remains open. See `docs/history/VALIDATION_LOG.md` and ADR-144.


## 2026-12-16 — Batch G Product-service request-task lifecycle

- Added and composed `VideoGenerationProductService` as the application-owned lifecycle boundary for managed Product request tasks.
- Wan/CogVideoX request execution and Wan transcoding now share disconnect polling plus cancellation/reaping; the API preserves the existing HTTP 499 cancellation response. Native ComfyUI remains on its independent lifecycle path.
- Focused developer-local validation: **102 passed, 1 non-failing AnyIO deprecation warning, 34 subtests passed**; Ruff, targeted compileall and repository-root `git diff --check` passed.
- Validation is limited to MYAGENT's awaited Driver/client coroutine. It does not prove that a remote Runtime or external inference process stopped. Remaining API callback inversion and Product orchestration ownership gaps keep Batch G open. See `docs/history/VALIDATION_LOG.md` and ADR-144.


## 2026-12-16 — CU-J.3 focused test-fixture lint consistency

- Applied the existing Python 3.10 compatibility rationale to the remaining `timezone.utc` test timestamp flagged by Ruff UP017; no production behavior changed.
- Developer-local evidence on the preceding source HEAD: **47/47 focused tests passed**, 7 subtests passed, compileall and Swift typecheck completed without diagnostics, and repository diff-check was clean. Ruff found one UP017 finding; rerun after the fixture-only correction is pending.
- CU-J.3 remains partial pending rerun and live macOS Retina/multi-display acceptance. See `docs/history/VALIDATION_LOG.md` and the CU-J roadmap.


## 2026-12-16 — Batch G Product-service dispatch

- Added application-service ownership of managed Product dispatch through `VideoGenerationProductService.execute_generation`.
- Routed the managed Wan and CogVideoX generation tasks through the application service instead of invoking the execution registry directly from the API.
- Added service dispatch and invalid-binding regression coverage.
- Preserved API-owned preflight, progress/disconnect handling, Wan transcoding and transient asset registration; Native ComfyUI remains independent.
- Developer-reported focused validation: 104 passed, 34 subtests passed; Ruff, compileall and `git diff --check` passed. One non-failing AnyIO pytest-plugin deprecation warning remains.
- Remaining Batch G gap: legacy callback inversion in generic `POST /generate/driver` composition. This increment does not establish real model-backed inference or external inference-process cancellation.


## 2026-12-16 — CU-J.3 geometry-hardening validation checkpoint

- At local HEAD `bab46b258669573fba1ba82820fc864bc18211bf`, focused resolver/native-input pytest passed **47 tests and 11 subtests** (one non-failing AnyIO/Pytest deprecation warning).
- Scoped Ruff passed; targeted Python compileall, Swift typecheck and repository-root `git diff --check` completed without diagnostics.
- Live macOS Retina/multi-display coordinate-dispatch and full Desktop↔Backend acceptance remain open; CU-J.3 remains partial.


## 2026-12-16 — Batch G generic Product dispatch service

- Added `VideoGenerationProductService.execute_registered_product` as the application-service boundary for generic registered Product dispatch.
- Routed generic `POST /generate/driver` through the Product service rather than calling the registry's generic Product dispatch directly from the API handler.
- Added regression coverage for successful service delegation and invalid dispatch bindings.
- Developer-reported focused local validation: **106 passed, 1 non-failing AnyIO deprecation warning, 34 subtests passed**; Ruff, targeted compileall and repository-root `git diff --check` passed. Exact command and source HEAD are recorded in `docs/history/VALIDATION_LOG.md`.
- Remaining Batch G gap: legacy callback inversion through `main.py` and `VideoGenerationExecutionComposition`. This increment does not establish real model-backed inference or external inference-process cancellation.

## 2026-12-16 — Batch G managed Video Product dispatch integration

- Updated the generic CogVideoX Product API regression to register its Product orchestrator through `VideoGenerationProductService`, matching the current application-service ownership boundary; the shared Wan fixture already uses this service.
- Confirmed the focused Product-service/API/composition/contract validation: 106 passed, 1 non-failing AnyIO deprecation warning, 34 subtests passed; Ruff, targeted compileall and repository-root diff-check passed.
- This is a focused integration-validation checkpoint, not Batch G closure. Generic callback inversion and remaining orchestration ownership migration remain open; no real inference or external-process cancellation qualification is implied.



## 2026-12-16 — CU-J.4 focused validation checkpoint

- Developer-reported local validation at HEAD `05a98536f13f3b6df1f0634fe56674313ea5ff4b`: the eight scoped Ruff files passed; focused descriptor-builder/admission/execution/native-input pytest suites reported **99 passed, 7 subtests passed**, with one non-failing AnyIO `CallSpec2` deprecation warning.
- Repository-root `git diff --check` was clean. The targeted `TRY004` suppression for the missing trusted text resolver's configuration error is accepted by Ruff.
- CU-J.4 remains **PARTIAL**. Live macOS/TCC action acceptance and full Desktop↔Backend end-to-end validation are still required; this focused suite does not establish host-level acceptance.


## 2026-12-16 — Batch G Product executor registration ownership

- Moved managed Wan/CogVideoX Product executor registration to application-scoped `VideoGenerationProductService` and the shared registry.
- Added Product registration startup sealing and a regression for rejecting late registration.
- Preserved API preflight/progress/finalization behavior and Native ComfyUI separation.
- Local validation pending; Batch G remains partial.


## 2026-12-16 — Batch G Product Driver-owned executor binding (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Replaced free-standing Wan/CogVideoX orchestration callbacks in `main.py` with each exact registered Driver instance's bound `execute_product` method.
- `VideoGenerationProductService.register_product_driver` now requires both the strict payload builder and async Product executor to be methods bound to the same registered Driver instance; foreign-instance and free-standing executor injection fail closed.
- Extended the optional Product Driver protocol and added regressions for successful Driver-bound dispatch, unbound payload builders, cross-instance executor injection, and post-startup registration sealing. API composition tests now exercise the Driver-owned entrypoints.
- The family orchestration module, HTTP preflight/progress/cancellation adapters, Wan transcoding, transient Chat asset registration, and Native ComfyUI path remain behaviorally unchanged. The family methods delegate to the existing orchestration implementation; this increment removes composition callback inversion but does not yet remove FastAPI types from the orchestration module.
- Local pytest/Ruff/compileall/diff-check could not be run from this GitHub-connected environment; a local clone attempt was blocked by unavailable DNS. No validation PASS is claimed. Batch G remains PARTIAL.



## 2026-12-16 — Batch G legacy video endpoint Driver-binding guard

- Hardened legacy Wan/CogVideoX endpoint dispatch against Provider Driver drift: a non-null persisted Driver ID must match the route-selected registered Driver.
- Added regression coverage confirming the request fails with `VIDEO_PROVIDER_DRIVER_CHANGED` before Product executor dispatch.
- Preserved explicit legacy null-Driver compatibility. Local validation pending; see `docs/history/VALIDATION_LOG.md`.


## 2026-12-16 — Batch G fail-closed Product dependency binding

- Wan and CogVideoX Product Driver entrypoints now require the typed Product request context and non-null application-composed dependency bundle.
- Removed the implicit module-global dependency fallback from both Driver entrypoints.
- Missing or untyped composition capabilities fail closed with `VIDEO_PRODUCT_DEPENDENCIES_UNAVAILABLE` before orchestration.
- Added one focused regression to each Driver test module.
- Local pytest/Ruff/compileall/diff-check are pending; no validation PASS is claimed. Batch G remains partial.

## 2026-12-16 — Batch G Product parameter contract regression correction

- Added a validated registry projection for Driver-owned public Product parameter names, separate from low-level execution descriptor parameter names.
- Wan now declares profile and output-format Product fields explicitly, restoring the correct request split and preserving profile validation errors.
- Moved CogVideoX frame-sequence cross-field validation to Product orchestration so its stable typed error is retained.
- Updated manually composed Wan and CogVideoX API regression fixtures to bind Product executors through VideoGenerationProductService.
- Added regression coverage for Product parameter-name override/fallback and actual Wan Product field preservation. Developer-local re-run remains pending.


## 2026-12-16 — Batch G Product parameter-boundary correction validated

- Added the registry projection for Driver-owned public Product parameter names, distinct from low-level execution descriptor parameters; Wan profile and output-format fields are preserved through the API boundary.
- Kept CogVideoX frame-sequence validation at the Product/API boundary, preserving the typed invalid-frame response before Provider lookup.
- Completed the managed Product response schema with the Driver identity and aligned the regression tests with the orchestration ownership boundary.
- Developer-local focused validation at `e6372833076da3bac39b2f88d07a48a48bce3017`: **127 passed, 34 subtests passed**, one non-failing AnyIO deprecation warning; scoped Ruff passed, targeted compileall and repository-root `git diff --check` emitted no diagnostics.
- This validates the named focused Backend slice only. Real model-backed inference, production Runtime/model/accelerator qualification, external inference-process cancellation and universal compatibility remain unproven; Batch G remains open.


## 2026-12-16 — Batch G explicit Product request capability boundary

- Replaced implicit application-state access in managed Wan/CogVideoX Product orchestration with explicit execution-registry and progress-store capabilities on `VideoGenerationProductRequestContext`.
- Removed module-global fallback Product dependencies; Driver entrypoints require application-composed dependencies.
- API composition captures service and asset-manager adapters outside the transport-neutral context.
- Added context contract regressions. Local pytest/Ruff/compileall/diff-check are pending; Batch G remains PARTIAL.


## 2026-12-16 — Developer-local verification follow-up

- Focused Product regression pytest: **128 passed, 34 subtests passed**, one non-failing AnyIO deprecation warning at `f285e94106945fcababbd03a55e8864508e8e119`.
- Targeted compileall and repository-root `git diff --check`: no diagnostics.
- Ruff found one `I001` import-order issue; corrected in `abc23becb8dec23ebe23b215f5f02b3be6c7ceff`. Ruff rerun is pending; Batch G remains PARTIAL.


## 2026-12-16 — Batch G Managed ComfyUI Product lifecycle service integration

- Managed ComfyUI video API progress admission now uses the shared application Product service instead of route-local pruning/eviction.
- Duplicate Request IDs and capacity exhaustion fail closed with the existing HTTP 409/429 mapping; active records are never evicted to make room.
- Managed ComfyUI execution-task waiting now uses the shared disconnect/cancel/reap service and retains HTTP 499 behavior.
- Added API regressions for duplicate active request preservation and 64-active-record capacity exhaustion.
- Implementation/test commit: `d3c017a907c4cba0f24d3cc17f1f72cd75b5c93c`.
- Developer-local pytest/Ruff/compileall/diff-check are pending. Native ComfyUI user-owned workflow remains separate; no external inference-process termination or real model inference qualification is claimed. Batch G remains PARTIAL.


## 2026-12-16 — Batch G Managed ComfyUI lifecycle integration locally validated

- Developer confirmed local checkout SHA `7a522cc1a9c62ba315c72db50db9c979d563425e` after fast-forward pull of `origin/main`.
- Focused ComfyUI/Product/API pytest: **93 passed, 51 subtests passed**; one non-failing AnyIO `CallSpec2` deprecation warning.
- Scoped Ruff: **All checks passed!**; targeted compileall and repository-root `git diff --check` completed without diagnostics.
- This validates the Managed ComfyUI Product lifecycle service integration only. Batch G remains PARTIAL; remaining output/asset lifecycle ownership, external process cancellation, Desktop Chat, real inference and production Runtime/hardware qualification are not established.


## 2026-12-16 — Batch G Managed ComfyUI output finalization moved to Driver

- Added the ComfyUI Driver's bounded, provenance-aware `VideoGenerationProductResult` finalizer.
- The execution registry now revalidates the exact registered Driver identity before Product finalization and retains request/result provenance checks.
- Removed duplicate ComfyUI output provenance/profile construction from the API route; API still publishes the request-owned transient Chat asset.
- Added Driver finalization, invalid-output and changed-registration regressions. Native user-owned ComfyUI is unchanged.
- Source/test commits: `d4f2c34b2bf9b4ac7ca2fc4c75626639a2b104a0`, `c93cac30fd03b7379b285deebd0714078842148c`. Local validation pending; Batch G remains PARTIAL.


## 2026-12-16 — Batch G ComfyUI finalization test import correction

- Fixed the two newly added Driver finalization tests by importing VideoGenerationExecutionRegistry and VideoGenerationProductResult from the existing execution contract module.
- The developer-reported pytest failure and Ruff F821 findings were both limited to these missing test imports; no production implementation change was needed.
- Corrected-checkout local pytest, Ruff, compileall and repository-root diff-check remain pending. Batch G remains PARTIAL.


## 2026-12-16 — Batch G ComfyUI finalization reason-code assertions

- Corrected two test assertions to inspect `RuntimeInferenceError.reason_code` rather than regex-match the exception string, which intentionally remains the stable category `RESPONSE_INVALID`.
- The asserted reason codes remain `COMFYUI_VIDEO_OUTPUT_PROVENANCE_INVALID` and `VIDEO_DRIVER_REGISTRATION_CHANGED`.
- Production implementation and exception taxonomy are unchanged. Local pytest/Ruff/compileall/diff-check after this test-only correction remain pending. Batch G remains PARTIAL.


## 2026-12-18 — ComfyUI bundled Runtime / ADR-144 integration tasks registered

- Added Batch CUI-6 (CUI-601–CUI-607) to `myagent.comfyui-bundled-runtime-installation.v1`.
- Scope covers shared Managed Runtime Registry identity, production Runtime Resolver wiring, reuse of the ADR-144 Driver Registry, Application Composition Root registration, independent Runtime/process/API/model/workflow/node readiness, end-to-end integration tests and ADR-147 user-owned environment compatibility.
- This records planned integration only. No CUI-6 implementation, image/video capability activation or local validation is claimed. Existing security and qualification blockers remain fail-closed.
- Contract commit: `6b0c263cb696e663210909c423f2d5ff6cc07260`.


## 2026-12-18 — CUI-104 dependency closure re-audit (BLOCKED)

- Rechecked pinned ComfyUI 0.46.4 upstream metadata and current `main` state.
- Confirmed `requires-python >=3.10` is only a minimum; Pylint's `py-version=3.12` is not runtime support evidence.
- Confirmed `requirements.txt` mixes pinned, ranged and unpinned dependencies and does not constitute a complete transitive target-specific wheel lock. ComfyUI Manager remains separately scoped.
- GPL-3.0 source license is confirmed; dependency SBOM/license notices remain outstanding.
- No official target or CPython ABI is approved. CUI-104 remains BLOCKED pending explicit target/hardware selection and reproducible offline wheel closure. No code/tests or local PASS claims.
- Audit report commit: `c2bdecba82592aef943f0a06b5cde9ca40095ba0`; contract gate commit: `226241fb0ee0d00ec09e903927cca8f3a63c2e3b`.


## 2026-12-18 — CUI-104 Diffusers wheelhouse reuse audit

- Inspected the existing Diffusers wheelhouse builder, contract and supply-chain audit tool.
- Recorded that these tools are pinned to Diffusers requirements and CPython 3.14.6+/cp314; direct reuse for ComfyUI CPython 3.13 is invalid.
- Documented reusable engineering patterns without approving Diffusers-specific code or policy for ComfyUI.
- No ComfyUI resolver, wheelhouse, lockfile, SBOM, installation or local test was run. CUI-104 remains BLOCKED / IN PROGRESS.

## 2026-12-18 — ComfyUI target-host resolver bootstrap

Added a ComfyUI-specific macOS ARM64 dependency-resolution evidence collector and focused regression tests. It verifies the pinned upstream checkout and requirements digest, restricts resolution to CPython 3.12/3.13 on macOS 15+, uses an explicit stable PyPI profile with pip dry-run/binary-only controls, preserves the pip report and host/marker/tag evidence, and fails closed for the unresolved nightly source. No local tests or target-host resolution have been run; this is not a wheelhouse, lock, SBOM, offline installer, trusted release, or Runtime activation.

### CUI-104 resolver diagnostic hardening

Resolver subprocess failures now emit bounded diagnostics with URL credentials redacted; a regression test covers credential non-disclosure. This does not change the pending local-validation or target-host qualification status.

### Developer validation feedback and Ruff remediation

The developer confirmed 10 focused resolver tests passed at the initial implementation SHA, while Ruff identified import/context-manager lint findings and formatting differences. The resolver and test files were corrected on main. These remediation commits have not yet been rerun locally; lint/format acceptance remains pending.


## 2026-12-18 — CUI-104 resolver test import-order correction

- Corrected the remaining Ruff `I001` import-order finding in `backend/tests/test_resolve_comfyui_macos_dependencies.py`.
- Commit: `d04294f566cfc12096b6e23b206bbfbb5abcb372`.
- Developer rerun at the corrected HEAD is pending. The previous 10-test PASS and formatting/compileall/diff-check evidence apply to `bf24375299b67c55c4c3c0a672af6f819edcc781`, not this new commit.
- CUI-104 remains BLOCKED / IN PROGRESS; no dependency closure or target qualification is claimed.


## 2026-12-18 — Second resolver import-order adjustment

- Reordered the resolver test imports after the developer's second report of Ruff `I001`.
- Commit: `82c6cd7f1dffc2de3077f2b0cf75bd88b36cf25a`.
- Local rerun at the new HEAD is pending; prior test/format/compileall/diff-check results apply only to `77710b59bc18962cc337c7b2682f0e81de0c1d74`.

## 2026-12-18 — CUI-104 resolver import-order follow-up

- Recorded developer validation at `a241c9fe74e843e676ce4690c5295162a77e7b3b`: 10 focused tests passed, Ruff format passed, compileall and diff-check emitted no diagnostics, but Ruff check still reported one `I001`.
- Applied Ruff's explicit import-order arrangement in test-only commit `8dca3b29b174f83a82b3cc6921fee0020ebe355e`.
- Rerun at the corrected HEAD is pending; no lint acceptance is claimed. CUI-104 remains BLOCKED / IN PROGRESS.


## 2026-12-18 — CUI-104 resolver Ruff import grouping

Adjusted the ComfyUI macOS dependency resolver test's standard-library import grouping to match Ruff's explicit `I001` fix suggestion. Commit: `24e2cd167b3fc0336c85a755c961399afa0584d4`. Local rerun on this commit is pending; no lint acceptance is claimed.


## 2026-12-18 — CUI-104 Ruff import grouping adjustment

Removed the unintended blank line splitting standard-library imports in the ComfyUI resolver tests; first-party imports remain a separate group. Commit: `afed948126efd7d3b27fc7074632b634c4e72cde`. Local validation on the corrected revision is pending.

### Fixed — ComfyUI resolver test import spacing

Applied the exact one-line whitespace correction emitted by Ruff's `I001 --fix --diff` for `backend/tests/test_resolve_comfyui_macos_dependencies.py`. Developer rerun on the corrected main HEAD is pending.

### Validated — ComfyUI resolver focused checks

Developer-local validation at `0b18374875203026778ee1670321867a34a86025`: scoped Ruff passed, both files passed Ruff format check, focused tests passed (10; one non-failing AnyIO deprecation warning), targeted compileall and repository-root diff-check emitted no diagnostics. This validates only the resolver code/test slice; target dependency closure and offline Runtime qualification remain blocked.

## 2026-12-18 — ComfyUI CUI-104 dual-ABI resolution evidence

- Collected successful target-host stable-PyPI dry-run resolution evidence on macOS ARM64 for CPython 3.12.16 and 3.13.18; both resolve the same 87 package names, versions and Requires-Dist metadata.
- Confirmed 16 ABI-specific wheel filename/hash differences; no package-set or version differences.
- Retained CPython 3.13 as primary candidate and 3.12 as fallback/comparison, not as a final ABI lock.
- No wheel bytes, offline wheelhouse, independent closure audit, SBOM, offline installation, ComfyUI startup or MPS qualification is claimed. PyTorch stable-vs-nightly source approval remains open; CUI-104 remains BLOCKED / IN PROGRESS.


## 2026-12-18 — ComfyUI CUI-104 dual-ABI target resolution checkpoint

- Recorded successful stable-PyPI dry-run resolver runs on physical macOS ARM64 for CPython 3.12.16 and 3.13.18; both returned exit code 0 and 87 resolved distributions.
- Developer comparison found identical package names, versions and Requires-Dist metadata, with 16 ABI-specific wheel filename/hash differences.
- Retained CPython 3.13 as primary candidate and CPython 3.12 as comparison/fallback; no final ABI lock was made.
- Resolution evidence is not a lock or verified wheelhouse. PyTorch stable-vs-nightly provenance, wheel-byte verification, complete closure, SBOM/license audit, offline installation, startup/API and MPS remain open. CUI-104 remains BLOCKED / IN PROGRESS and CUI-1 remains PARTIAL.


## 2026-12-18 — ComfyUI CUI-104 metadata dependency-closure audit tool

- Added a ComfyUI-specific post-resolution auditor and regression tests for target-bound PEP 508 closure, extras, version constraints and package reachability.
- Bound the audit to the exact pinned ComfyUI 0.46.4 source and its 28 direct Core Runtime roots.
- No local tests were run or claimed. This metadata-only gate does not download/verify wheel bytes or produce a lockfile, wheelhouse, SBOM or installable runtime. CUI-104 remains BLOCKED.


### CUI-104 auditor hardening follow-up (2026-12-18)

- Bound the metadata closure audit to the exact CPython SOABI and packaging version; added malformed-resolver and ABI-substitution regressions.
- No local validation has been reported. CUI-104 remains BLOCKED.


## 2026-12-18 — ComfyUI CUI-104 audit fixture correction

- Fixed synthetic resolver evidence fixtures to honor exact and minimum versions from the pinned 28 root requirements.
- Applied Ruff formatting and import-order corrections to the auditor and tests.
- Initial developer validation was 5 failed / 7 passed plus Ruff findings; post-fix validation is pending and no PASS is claimed.


## 2026-12-18 — ComfyUI CUI-104 dual-ABI marker explanation

- Inspected the exact Requires-Dist metadata for aiohttp==3.14.5, aiosignal==1.4.0 and httpx2==2.18.1.
- Confirmed all three typing-extensions requirements are guarded by python_version < "3.13": active on CPython 3.12.16 and inactive on CPython 3.13.18.
- The three edges present only in the CPython 3.12 metadata graph are expected PEP 508 marker behavior; the previous unresolved explanation is closed.
- No change to CUI-104 acceptance: wheel-byte verification, lock/wheelhouse, SBOM/license, offline install, startup/API, MPS, PyTorch source decision and publisher trust remain open. CUI-104 remains BLOCKED.


## 2026-12-18 — ComfyUI target wheel acquisition implementation

- Added a consent-gated target-host wheel acquirer that revalidates the exact closure audit, cross-checks PyPI release metadata against resolver artifact identity, downloads inert wheel bytes, verifies actual sizes/SHA-256, and atomically publishes private quarantine storage.
- Added focused regression tests for successful verification, tampered bytes, cleanup, consent and evidence/audit binding.
- Local validation is pending. No PASS, wheelhouse artifact, publisher authentication, installability or offline installation is claimed.


## 2026-12-18 — ComfyUI wheel acquisition timeout adjustment

- Increased the per-request HTTP timeout default to 300 seconds, with a configurable CLI option and a 600-second maximum; the overall acquisition deadline remains one hour.
- Added regression coverage for accepted and rejected timeout values.
- Recorded the developer's independent `av==19.1.0` transfer/hash diagnostic (20,143,144 bytes, exact SHA-256, 55.7 seconds). The diagnostic did not persist a wheelhouse.
- Local validation of the code/test commits is pending. No acquisition-complete or installability claim is made; CUI-104 remains BLOCKED.

## 2026-12-18 — ComfyUI wheel acquisition focused validation

- Developer-local validation at exact HEAD `094d09d42df12f28f0644dca954c2c78347930e8`: Ruff check/format, focused pytest (6 passed, 5 subtests), compileall and diff-check all passed.
- One non-failing AnyIO pytest deprecation warning remains.
- 215 local untracked runtime/generated paths were left untouched.
- This validates only the focused code/test slice. Full wheelhouse acquisition, offline installation, SBOM/license, startup/API, MPS and publisher trust remain outstanding; CUI-104 remains BLOCKED.

## 2026-12-18 — ComfyUI wheel acquisition checkpoint/resume

- Added a private checkpoint whose identity binds the exact resolver evidence digest, closure-audit fingerprint, target and package inventory.
- Added an exclusive flock to prevent concurrent acquisition for the same input.
- Wheels are downloaded to temporary files and promoted only after size/SHA-256 verification; retry rechecks PyPI metadata and rehashes existing files before reuse.
- Interrupted partial files are discarded; verified wheels survive cancellation/network failure. Symlink/special/extra files and inventory mismatches fail closed.
- Added regression coverage for cancellation after the first wheel and resuming without downloading the verified wheel again; updated digest-mismatch expectation for retained empty checkpoint.
- Local validation of this increment is pending. This does not produce a final wheelhouse, lockfile, SBOM, publisher authentication or installable runtime; CUI-104 remains BLOCKED.

## 2026-12-18 — ComfyUI unsigned offline bundle trust model

Accepted ADR-148 and amended the ComfyUI installation contract to permit a user-selected portable bundle without an MYAGENT signature. Publisher authentication is explicitly false; exact archive/artifact SHA-256 checks, strict archive validation, candidate-bound one-time consent and network-disabled installation remain required. Added the dedicated `comfyui_offline_bundle` Runtime Registry source kind without changing Diffusers' `offline_bundle` policy, plus Registry round-trip and rejection regressions. This is a partial implementation increment only: verifier, candidate/consent, installer, API and Desktop wiring remain outstanding; local validation is pending and no installability claim is made.

## 2026-12-18 — ComfyUI unsigned offline bundle verifier increment

Added a standalone strict verifier for the unsigned ComfyUI portable bundle contract, with exact manifest schema, archive/artifact integrity checks, ZIP safety limits, deterministic fingerprint and explicit unverified-publisher status. Added focused regression coverage. The verifier is not yet wired into consent or installation; local validation is pending and ComfyUI remains non-installable.

## 2026-12-18 — ComfyUI unsigned verifier ZIP hardening

Corrected the unsigned verifier manifest-parser source and expanded its regression suite with symlink-member and encrypted-member rejection cases. Local validation remains pending; ComfyUI is not installable.
\n\n## 2026-12-19 — ComfyUI offline installer core-layout preflight\n\n- Hardened source extraction to require `requirements.txt`, `main.py`, `nodes.py` and the `comfy/` package directory before environment creation or dependency installation.\n- Added a negative regression for missing core source files and expanded the valid install fixture.\n- Commits: `633435b32e43ea296bac531ed32138f8c2a34fb6` (implementation), `9390c5fbe0b2651493282220567a239d5659712e` (tests).\n- Local pytest/Ruff/compileall are pending; no PASS is claimed. CUI-104 and runtime qualification remain incomplete.\n

## 2026-12-19 — ComfyUI source ZIP extraction hardening (validation pending)

- Replaced source ZIP `extractall()` with preflighted, bounded streaming extraction and exclusive file creation.
- Rejects traversal, absolute/backslash paths, encrypted/symlink/special members, duplicate and case-fold collisions, file/directory conflicts, and excessive compression/expanded sizes.
- Added regressions for symlink entries and case-insensitive path collisions; retained required source-layout and install-entrypoint tests.
- Implementation commits: `c0d1144921d3dd17b13eb043bfd0d949a58f6ad9`, `e07e99be41a41c4c67f0420202ee1725cda5c691`, `c15de49d05113ac1e2ffedc6f2a0355109d4cc77`; test commit: `d431d3947c0ac198f82d76fb298b51faf8249bdc`.
- Local validation remains pending; no PASS is claimed. Runtime readiness and CUI-104 remain blocked.


## 2026-12-19 — ComfyUI offline install dependency/MPS postconditions (validation pending)

- Added post-install `pip check` against the offline-created venv.
- Added Torch/TorchVision import and MPS built/available probe before runtime publication; a failed probe aborts publication.
- Expanded the install regression to assert both postconditions are invoked.
- Implementation commit: `6b5555ce18a1ea7879f9d5e85e313706f1733a01`; test commit: `4c115d5591fa2854a558c4a435cc374ed0a395d1`.
- Local validation and physical Apple Silicon installation remain pending; no PASS is claimed.


- Added a negative install regression proving MPS qualification failure prevents runtime publication; corrected test fixture newline escaping. Test commits: `6c1f3b64fa7fb92953bb4d84fc3640b375a52842`, `430564a4a16fcee7d66d0739453aea2338abbeb4`.

## 2026-12-19 — Repair Desktop Dart parser breakage (VALIDATION PENDING)

- Restored the truncated SHA-256 validation and method boundary for `installComfyUIOfflineBundle`.
- Reconstructed malformed ComfyUI unsigned-bundle and Diffusers offline-review method boundaries across duplicated service sections. These syntax defects caused the broad downstream Dart parser/type-resolution cascade reported in the macOS build log.
- The ComfyUI archive path, regular-file, size, digest, source identity and fail-closed review checks remain enforced.
- Flutter analyze, Desktop tests and the macOS build have not been run locally; no PASS is claimed. Re-run the developer-local build to identify any independent remaining diagnostics.

## 2026-12-19 — Runtime service duplicate cleanup (VALIDATION PENDING)

- Removed repeated copies of Desktop runtime-service method blocks and retained one declaration per method; the file had multiple duplicate declarations in the same class.
- Repaired the truncated ComfyUI upstream-commit, bundle-fingerprint and candidate-fingerprint validation expressions and restored the Diffusers review method boundary.
- Structural source scan now finds no duplicate static method declarations, unterminated `RegExp(r'...')` lines, or orphaned `).hasMatch(...)` fragments. This is not a substitute for Dart analysis.
- Developer-local `flutter analyze`, Desktop tests and macOS build remain pending; no PASS is claimed.

### Desktop analyzer follow-up
- Restored the shared 64-character SHA-256 validation pattern used by native inference request and runtime-integrity checks.
- Replaced the missing post-install inventory refresh call with the existing `_refreshRuntimeActivationStatus()` lifecycle method, which refreshes installed runtimes and activation state.
- The reported `flutter analyze` run had three compile errors before this patch. A fresh local analyzer/test/macOS build run is still required; no validation PASS is claimed.

## 2026-12-19 — ComfyUI official upstream resolver correction

Updated the direct ComfyUI offline bundle downloader from the legacy `comfyanonymous/ComfyUI` API/codeload URLs to the official `Comfy-Org/ComfyUI` repository. The generated bundle identity and installer validation now agree on the canonical repository. Added focused regression coverage. Local validation and real acquisition/install remain pending.

## 2026-12-19 — ComfyUI direct-upstream lint cleanup

Removed unused imports, modernized the `Callable` import, and clarified the MPS probe string construction in the ComfyUI direct offline installer and its tests. Local Ruff revalidation is pending.


## 2026-12-19 — ComfyUI direct-upstream Ruff import-order follow-up

- Corrected the remaining Ruff `I001` finding by ordering `collections.abc.Callable` before `pathlib` imports.
- Developer reported focused pytest **6 passed** and compileall success; Ruff revalidation after this import-only correction is pending.
- CUI-104 remains BLOCKED; no real ComfyUI runtime install/readiness is claimed.


## 2026-12-19 — ComfyUI direct-upstream focused validation passed

- Developer confirmed Ruff clean, focused pytest **6 passed**, and compileall success after the import-order correction on `main`.
- One non-failing AnyIO/pytest deprecation warning remains.
- Runtime acquisition/install and MPS qualification are still outstanding; CUI-104 remains BLOCKED.
