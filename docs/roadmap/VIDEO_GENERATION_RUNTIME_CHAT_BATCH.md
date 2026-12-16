## 2026-12-10 — VG-02.E exact model/artifact manifest regression expansion (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Strengthened `backend/tests/test_video_cross_model_acceptance.py`: fixture drivers now match the full canonical model identity (including revision and fingerprint) and exact sorted artifact role/SHA-256 manifest before dispatch. Wan fixture inputs represent primary model, VAE and UMT5 text encoder as distinct artifacts; CogVideoX uses a separate primary-model fixture. Negative regressions reject model revision drift, model fingerprint drift, a missing Wan sidecar and a mismatched sidecar digest without invoking the driver.

Source/test commits: `1894ab2ffa07764155a8561ab747f50c584c51c1`, `523176324e57fec8b8957c9a000fd8b583ca6e97`. The previous 22-test/Ruff/compileall evidence predates this expansion. Rerun targeted Ruff, the three focused unittest modules (expected 23 tests), targeted compileall and repository-root diff-check. Real model, visual and hardware acceptance remain open.

---

## 2026-12-10 — VG-02.E Cross-Model Acceptance (CONTRACT MATRIX COMMITTED; LOCAL VALIDATION PENDING)

The VG-02.E bounded acceptance matrix and regression test are registered. Distinct Wan 2.2 TI2V and CogVideoX T2V fixture identities are exercised through the VG-02.A execution registry and VG-02.C benchmark ledger, including exact model/Runtime/artifact/host matching, one-shot dispatch, provenance and cross-host comparison rejection. The fixture matrix is not real model inference.

Candidate boundaries, real-host evidence requirements and the prohibition on cross-host performance ranking are defined in `docs/roadmap/VG-02E_CROSS_MODEL_ACCEPTANCE.md` and `docs/protocols/VIDEO_CROSS_MODEL_ACCEPTANCE_CONTRACT.md`. Wan remains macOS arm64 CPU with its existing Chat route; CogVideoX remains Linux x86_64 CUDA and lacks production Chat asset integration; ComfyUI remains T2I-only. Local Ruff, focused unittests, compileall and root diff-check are pending. Real model, visual and hardware acceptance remain open.

Regression: `backend/tests/test_video_cross_model_acceptance.py`.

---

## 2026-12-09 — VG-02.5 resource-monitor completion race hardening (SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION PENDING)

Hardened VideoGenerationScheduler._run_with_memory_guard: if an operation and an in-flight memory/thermal monitor complete in the same event-loop wait result, the scheduler now awaits monitor outcomes first. A sustained-resource-pressure exception cannot be masked by a simultaneous successful operation result; an unexpectedly normal monitor exit is also treated as a lifecycle failure. Added a focused regression for the memory-pressure race.

Source commit: 86525f08706fe5173a6426f399f0dbe783d67251; regression commit: a0ce859b7c2a5ccfe4b69eb959c94b19cb7e6125.

Required developer-local validation after pulling latest main: targeted Ruff, python -m unittest tests.test_video_generation_scheduler, targeted compileall and repository-root diff-check. No local PASS is claimed yet. This is a scheduler lifecycle correction, not stage independence or accelerator enablement.

## 2026-12-09 — VG-02.5 cancellation regression focused validation complete

Developer-reported macOS checks are now complete for this focused adapter slice: Ruff PASS, 12 adapter unittests PASS, targeted compileall PASS, and repository-root `git diff --check 9a127fb60f16e0c8d114c7f351d3589a26e69603..HEAD` PASS (no diagnostics). The exact local HEAD SHA was not supplied. This closes only the adapter cancellation/process-cleanup regression validation. The runtime remains a single-process serial CLI; independent stage execution, durable stage artifact handoff, real Wan inference/output inspection, Metal/ANE qualification and hardware resource/thermal acceptance remain open.

## 2026-12-09 — VG-02.5 cancellation regression local validation

Developer-reported macOS validation: Ruff PASS; focused adapter suite PASS (12 tests); targeted compileall PASS. The first root diff-check attempt was inconclusive because the base SHA was mistyped. Re-run with `9a127fb60f16e0c8d114c7f351d3589a26e69603` as recorded in the Validation Log. The lifecycle regression is locally validated; independent stage execution and durable artifact handoff remain blocked on an engine with source-supported stage-level entry points.

## 2026-12-09 — VG-02.5 generation cancellation cleanup regression (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added an adapter regression that cancels an active CLI generation and verifies both process exit and request-scoped temporary-directory cleanup. This covers the currently declared `generation_process_group` cancellation boundary without changing runtime behavior. Focused local Ruff, adapter unittests, compileall and root diff-check are pending.

**Independent-stage blocker remains:** the pinned managed CLI is invoked once with `-M vid_gen`; `--backend` and `--params-backend` only assign modules (`diffusion`, `te`, `vae`) within that invocation. There is no source-backed per-stage invocation or durable intermediate artifact contract in this adapter. Do not introduce a pseudo-orchestrator by repeatedly launching the monolithic CLI. Next work must begin only after an engine interface with stage-level entry points is selected and its input/output artifacts can be inspected and validated.

## 2026-12-09 — VG-02.5 execution-topology capability contract validated (LOCAL FOCUSED VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

Developer-reported macOS validation on the pulled main passed: ruff check api/video_generation.py tests/test_video_generation_api.py; python -m unittest tests.test_video_generation_api (25 tests, OK); targeted compileall; and repository-root git diff --check 8bf330fa5..HEAD. This closes the focused API contract validation gate. It does not implement or validate independent stage processes, durable artifact handoff, real Wan inference, Metal/ANE, or thermal/memory acceptance.

**Next implementation gate remains:** prove a supported engine invocation for each independent stage; specify immutable, validated stage input/output artifacts with bounded storage and ownership; then implement per-stage process lifecycle, cancellation and aggregate resource admission. No stage independence may be inferred from CLI module flags.

## 2026-12-09 — VG-02.5 execution topology exposed by capability API (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The typed video capabilities response now declares the actual execution topology: `single_process_serial_cli`, independent stage processes disabled, durable stage-artifact handoff disabled, and cancellation scoped to the generation process group. This is a machine-readable guard against confusing existing `--backend`/`--params-backend` module assignments with independent stage execution. A focused API regression asserts the exact values. No runtime scheduling behavior, process isolation, artifact persistence, concurrency, or accelerator eligibility changes. Local Ruff, focused API unittest, compileall and root diff-check remain pending.

**Next implementation gate:** before enabling independent stages, establish that the selected engine exposes a supported invocation per stage; define immutable stage input/output artifact contracts and bounded ownership/cleanup; then implement per-stage process lifecycle, cancellation and aggregate resource admission. Do not emulate this with repeated monolithic CLI invocations or claim stage independence without engine-level support.

---

## 2026-12-09 — VG-02.5 adapter regression matrix validated (LOCAL FOCUSED VALIDATION PASS; RUNTIME ACCEPTANCE OPEN)

Developer-reported macOS validation on `0b97fc33b`: focused adapter Ruff, 11 adapter unittests, targeted compileall and repository-root diff-check all passed. The timeout warning is an expected negative-path test. Adapter-side CPU-only enforcement and malformed-plan rejection are now locally validated. This does not close real Wan inference/output inspection, independently scheduled stage processes, Metal/ANE qualification, or M-series thermal/memory benchmarks.

## 2026-12-09 — VG-02.5 adapter regression matrix expansion (SOURCE COMMITTED; LOCAL RERUN PENDING)

Adapter qualification regressions now cover Metal and ANE attempts at all six stages mapped by the current CLI adapter: model load, text encoding, latent initialization, denoising, frame decode and video encoding. Additional cases verify that malformed/noncanonical stage-plan containers, missing stages, reordered stages and duplicate stages fail before CLI launch. This strengthens the existing CPU-only boundary; it does not enable independent stage processes, Metal, ANE or real model inference. The developer's immediately preceding 10-test/Ruff PASS applies to the prior commit; rerun the expanded focused suite on the new main revision.

## 2026-12-09 — VG-02.5 adapter-side CPU-only enforcement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The stable-diffusion.cpp video adapter now rejects caller-supplied Metal and ANE plans independently of the scheduler. The active managed executable remains CPU-only; plan data alone is not trusted Runtime qualification. Regression coverage targets both model parameter residency and denoising placement. This closes a fail-open adapter boundary without enabling accelerator execution. Local Ruff, focused Backend unittests, compileall and root diff-check are pending. A future Metal route still requires a trusted Metal Runtime/build/model qualification contract and model-backed execution evidence.

---

## 2026-12-09 — VG-02.5 scheduler-integrated CPU stage placement (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The typed stage planner is now connected to the live video request path. After queue admission and thermal admission, the scheduler takes a second fresh host-memory sample immediately before building the canonical plan for model load, text encoding, latent initialization, denoising, frame decode and video encoding, then passes that plan to the adapter. The current admitted Runtime qualifies CPU only. Stage-to-CLI mapping is: model-load residency -> `--params-backend`; text encoding -> `te`; latent initialization and denoising -> `diffusion`; frame decode -> `vae`; host video encoding remains CPU. The adapter now emits explicit module assignments `--backend diffusion=cpu,te=cpu,vae=cpu` and `--params-backend diffusion=cpu,te=cpu,vae=cpu`.

CPU stages without calibrated per-stage working-set measurements are allowed only under the existing scheduler host-memory reserve/monitor. A non-CPU route requires both explicit runtime qualification and a measured stage-memory estimate; the planner does not infer either from device enumeration. The exact managed CLI's bounded install/startup probe now requires `--backend` and `--params-backend` (both documented by the pinned `master-1202-825c96f` upstream revision). The adapter omits `--auto-fit` because explicit parameter-backend assignments disable it in this CLI.

This is module-level placement inside one monolithic CLI process, not independently scheduled stage processes or parallel execution. Metal remains unqualified and disabled; ANE remains unimplemented. Upscale remains unsupported. Local Ruff, focused unittests, compileall and diff-check are pending; no PASS is claimed.

## 2026-12-09 — VG-02.5 developer validation feedback

The first developer-local run at 15eb730cf found two Ruff issues and two failing thermal parser tests (62 tests total). Root causes were import grouping and test fixtures containing literal backslash-n text instead of newline separators. Corrections were committed directly to main: a82e748c (UP035), fb99a2a8 (API import order), 14a4dc0a (thermal fixtures), and 83b95ac7 (scheduler import order). Developer-local rerun is pending; no PASS is claimed.

## 2026-12-09 — VG-02.5 resource-aware scheduling and thermal policy (PARTIAL SOURCE IMPLEMENTATION; CPU THREAD BUDGET ADDED; LOCAL VALIDATION PENDING; STAGE PLACEMENT OPEN)

A bounded VG-02.5 source slice is implemented directly on main; configurable soft CPU-thread budgeting and CPU module-level stage placement are now implemented. Independent stage execution and GPU placement remain unavailable on the admitted Runtime. The full work package remains partial. The Chat preflight exposes Balanced, Performance and Quiet; Desktop passes the selected strict resource_profile to the Backend; the typed effective profile and request-owned video asset retain the selection.

Backend owns one application-scoped scheduler. It serializes generation (maximum one active CLI process), rejects duplicate queued/active request IDs, bounds waiters, enforces queue deadlines, rechecks available physical RAM before launch, and applies profile-specific generation deadlines. Balanced reserves max(2 GiB, 25% total RAM), Performance max(1 GiB, 10%), and Quiet max(3 GiB, 40%). Quiet launches the fixed CLI through /usr/bin/nice -n 10. Performance does not increase OS priority or activate GPU/Metal.

macOS thermal telemetry uses a bounded fixed pmset -g therm probe. Only explicit CPU/Scheduler limits below 100 count as constrained; the scheduler rechecks after three seconds and defers new work only when the constrained signal persists. Unsupported/malformed telemetry remains unknown. Cancellation propagates through the scheduler to the adapter-owned process group and temporary directory cleanup.

**Current resource guard:** after the pre-launch admission check, the scheduler samples host-wide available RAM every five seconds during generation. Two consecutive valid samples below the selected profile's existing reserve cancel the request through the adapter's process-group cleanup path; a healthy sample resets the pressure counter. Missing or malformed in-flight samples are logged and do not independently trigger cancellation. The capability response publishes the interval and consecutive-sample threshold. This is host-wide available-memory protection, not per-process RSS accounting or a guarantee against sudden memory exhaustion.

**CPU thread budget (source committed; local validation pending):** the scheduler reads the physical core count using fixed macOS `sysctl -n hw.physicalcpu`, subtracts `MYAGENT_VIDEO_RESERVED_CPU_CORES` (default `1`, bounded `0..64`), clamps to at least one inference thread, and passes the result through the adapter as `--threads N`. The bounded Runtime install/startup `--help` probe now requires `--threads`. If CPU topology is unavailable or invalid, execution uses one thread. This is a soft thread cap, not OS affinity or a hard reservation.

**Remaining boundaries:** CPU module-level placement is now connected to the typed planner and the exact CLI option surface is required by install/startup probes. The adapter remains one CPU-targeted serial process; independently scheduled stages, measured per-stage working sets, Metal/GPU execution and ANE remain open. Memory reserves remain generic host-headroom heuristics, not exact model-fit guarantees. Local validation of the latest stage-plan integration is pending.

CPU thread-budget source commits: `0150a817`, `4a8c3fb0`, `1f0f175c`, `3f4a0088`, `6522fc75`. Local validation is pending.

Source commits: scheduler 44994a47f17d3836957fba22df1f938d62f9ba5a, 530a602c0404577557bb540b5ac5274adc8853c0, 1eae62aaa1935a50a09b676e47f928eaa8213cae, 00dce68effa257d9938b4a94c560ee1325472d56 and 429aeea6bbfabe52871677ff9d4ee254024191d4; profiler f6357497ed7cfc21fd0cd4d60310a3a470e70cbe and ced87e8be790b38817071810bc5f7d926b4ba938 and 0c65f29a5bf0c40edbbebc04084a1d4d8dbbd757; adapter d8d38a0cfb1aeaf490e29097eb3b94510c522c55; API ca2524e285585200fe0843b519b7982dbc0e2a0e and 9514334691b6110096270bf3f8e6d6b81b6046f0 and d54451819749bedc2f60a3b68930579560bea8f0; Desktop main c2122af7899d046f6b8b73803baf80f124164118, service a7886bc4bbf1ff41f28e76e614978815f0b69dc9 and 898324c3bb388755dd1c1a8f85005b0998c9a1a2, preflight f6e2bf9f414a5617935ed59383891644aec5285d, 5c472cb3d83f83b8fad55c9efd58e1645c8544d1 and dec12a421e9f4d042f0293202675855eb69eb012. Regression commits include API 7746008b4bd409db113571a80734e43bece60806, scheduler d3a26f3e564e3c9472aa44112c5aabf41988ef4b, 3e8aeafd924746bbc5306904007381a7676c1561, 8bf3349341a80175491470624b0349d14766c4a0 and 0ad7a99f11e80af6852ffd08ac27b6721ae78594, profiler 6650470528d171c42213fdfa5ecf043c50dddbe5 and 059a24c52da3ac5cbde1aeac9f655a309f382545 and adapter 94a6a9c4e072d4c499a1a533a872647a787fa8e4; Desktop Widget test f544028b65229308fed5ee7ba5814bec24edc7ce.

**Developer-local validation checkpoint (2026-12-09):** targeted Backend Ruff passed, 62 focused Backend unittests passed and targeted compileall completed without diagnostics. Desktop preflight widget tests passed 6/6. Targeted Flutter analyze reported 97 info-level diagnostics (no warning/error diagnostics shown); six are deprecated dropdown value usages in the preflight dialog, so analyzer is not clean. Repository diff-check completed without diagnostics. Dart format and macOS Debug integration remain pending. Real M-series memory/thermal benchmarks and real model-backed video generation remain separate acceptance gates.

---

## 2026-12-09 — VG-02.3 typed Backend contract (IMPLEMENTED; FOCUSED LOCAL VALIDATION PASS)

The typed video-generation request/response contract, strict request bounds, managed Runtime active/inactive/unavailable capability state and request-owned task cancellation cleanup are implemented on `main`. Developer-local validation on `c0bb7076f5567ca0553b688799ecdce4c53baf75` passed: targeted Ruff clean; **41 focused Backend unittests passed** across the API, profile, stable-diffusion.cpp adapter and Chat asset manager; targeted compileall clean; repository-root diff-check clean. The suite emitted a non-failing `Wan video generation exceeded its 1s deadline` diagnostic; no real model inference is established by this unit suite. Full E2E, real Wan generation and hardware/device qualification remain deferred until every VG-02 work package is implemented. Exact commands and evidence are recorded in `docs/history/VALIDATION_LOG.md`.

## 2026-12-08 — Wan 2.2 Chat video-generation source slice (IMPLEMENTED; LOCAL VALIDATION PENDING)

The existing stable-diffusion.cpp Wan 2.2 T2V adapter is now wired to a local Chat generation API. Backend validates the enabled exact Video Provider/model, requires an active macOS arm64 CPU Runtime, resolves the managed executable beneath the Runtime root, resolves the exact managed GGUF model and discovered VAE/UMT5 components, and calls the fixed-argument adapter. The output is registered as a request/conversation-owned transient AVI asset with bounded memory quota and one-hour expiry; Desktop retrieves the bytes through the authenticated local API.

Chat now has an explicit Video Generation Composer mode and exact enabled/ready Video Provider selector. A successful response is represented in the transcript with a video asset marker and rendered as a video result card. The card can save the AVI and open it through the system's default video player.

Scope and limitations: text-to-video only; AVI output; external system player rather than embedded playback; transient in-memory asset only (no durable video library/save lifecycle); no image-to-video input path. Provider visibility requires an enabled Provider, complete components and an active compatible Runtime. No model-backed generation has been run in this source-edit session.

Validation: NOT RUN. Focused Backend tests, Ruff, compileall, Flutter format/tests/analyzer and repository-root git diff --check remain pending. No PASS is claimed. See the latest entry in docs/history/VALIDATION_LOG.md.

## 2026-12-07 — stable-diffusion.cpp managed macOS release installation

Source implementation committed; local validation pending. The Bundled inference engines card now has a standalone Runtime review/install path for stable-diffusion.cpp on macOS arm64 CPU. Backend resolves the official leejet/stable-diffusion.cpp GitHub Release, obtains one-time candidate-bound consent, downloads the exact macOS arm64 ZIP, validates archive structure and the unique arm64 sd-cli executable, then runs the bounded shell-free `sd-cli --help` health/Wan-option probe and atomically publishes the exact release as Active. The official macOS CI build is universal arm64/x86_64 but CPU-compatible: it does not set -DSD_METAL=ON, and upstream CMake defaults SD_METAL to OFF on Apple platforms.

Trust is upstream release metadata only. GitHub publisher SHA-256 is checked when supplied; a local SHA-256 alone is not publisher authentication. Engine installation does not download model weights or prove model compatibility, model loading, readiness, or a working video inference. The CLI probe validates only process startup and the option surface required by the adapter.

## 2026-11-30 — Diffusers wheelhouse audit host/marker binding (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The macOS arm64 / CPython 3.14 wheelhouse audit now verifies that the audit process itself is running on the exact target host recorded by the builder report: Darwin, arm64, CPython 3.14.6+, and macOS 15+. It rejects a report whose target OS, architecture, Python implementation/minor/full version or macOS version differs from the actual audit process. This is required because wheel-tag selection and PEP 508 environment-marker evaluation use the running interpreter; a caller-supplied target JSON alone must not be treated as proof of the marker environment.

The generated supply-chain report now records the target and `target_host_verified=true`. This does not authenticate the publisher, approve licenses/native dependencies, sign the archive or make the candidate installable.

Scope: `backend/scripts/audit_diffusers_macos_wheelhouse.py`, `backend/tests/test_audit_diffusers_macos_wheelhouse.py`.
Regression source covers exact target acceptance, cross-platform marker-environment rejection and the minimum Python patch version.
Validation: NOT RUN in this source-edit session. Developer-local focused audit/builder tests, targeted Ruff, compileall and repository-root `git diff --check` are required. No PASS is claimed.

## 2026-11-30 — Diffusers signed wheelhouse install-time smoke gate (SOURCE + REGRESSION TEST COMMITTED; LOCAL VALIDATION PENDING)

The generic signed Runtime Manifest v2 CPython wheelhouse installer now performs a Diffusers-specific post-install smoke before publishing the Runtime record. In the private staging venv it imports the selected Diffusers/Transformers/Accelerate stack and CogVideoXPipeline, requires the target accelerator to be available (MPS on macOS or CUDA on Linux), then exercises diffusers.utils.export_to_video with two synthetic frames and validates a bounded regular MP4 output. It does not download model weights, contact an index, or activate the Runtime. Failure aborts publication and the existing staging cleanup path removes the uncommitted environment.

The install progress checkpoints now include the added smoke stages. Non-Diffusers Python wheelhouse installs retain the generic offline pip check and exact-version checks.

Regression source covers the MPS import/accelerator command, offline video-export command, output validation/cleanup, and unsupported host rejection. No local tests, Ruff, compileall or diff-check were executed in this source-edit session; validation remains pending developer-local execution. This smoke proves package/import/export and accelerator availability only, not model-weight compatibility, actual CogVideoX inference, memory sufficiency, or production activation/readiness.

Scope: backend/agent/inference/runtime_manifest_v2_installer.py, backend/tests/test_runtime_python_wheelhouse_installer.py.
Implementation commits: 139cbd006e73785cc3c69d013768f210651ffd5f, 2960eecf92954eb2636bde4fd08c24b008b610dd, 1be550afb13a9cb59fa9ab86c3819652c4c13da7, 1f986c806d594be1d4761551ce13fcbd0ee0bb07.

# VG-01 — Model-Agnostic Video Generation Runtime and Chat Integration

**Status:** BACKEND + DESKTOP TARGET-REVIEW SOURCE VALIDATION PASS; SIGNED RELEASE ADMISSION, OFFLINE INSTALLATION AND VIDEO EXECUTION OPEN  
**Decision:** ADR-124  
**Normative contract:** docs/protocols/VIDEO_GENERATION_RUNTIME_AND_CHAT_CONTRACT.md  
**Target branch:** main  
**Validation owner:** developer-local macOS environment; maintainer supplies commands and fixes source from reported evidence

## 2026-11-30 — Diffusers macOS arm64 / CPython 3.14 root dependency candidates audited (TRANSITIVE LOCK AND ARTIFACT NOT BUILT)

Added the dedicated audit `docs/roadmap/DIFFUSERS_MACOS_ARM64_CP314_DEPENDENCY_AUDIT.md`. Official release metadata supports this candidate root set for a target-host solve: `torch==2.15.0`, `diffusers==0.43.0`, `transformers==5.24.1`, `accelerate==1.16.0`, and conditional `torchvision==0.29.2`. PyTorch 2.15 supports CPython 3.11–3.15 and requires macOS 15+ for MPS; its CPython 3.14 arm64 wheel exists but PyPI reports no provenance. TorchVision 0.29.2 has a universal macOS arm64 wheel, excludes Python 3.14.1 (not the reported 3.14.6), is ABI-compatible with torch 2.15, but PyPI reports no provenance. Accelerate 1.16.0 also has no PyPI provenance. Diffusers 0.43.0 and Transformers 5.24.1 report PyPI provenance.

These are root pins only, **not a dependency lock**. No transitive dependency graph, native-library closure, wheelhouse, SBOM, offline install, signed manifest or MPS pipeline smoke has been produced. The exact solve and wheelhouse build must run on the target macOS arm64 CPython 3.14 host; the existing manifest-draft builder validates against the build host's supported tags. Do not alter the empty acquisition config, invent signing/trust values, or enable macOS CogVideoX execution. The existing MYAGENT CogVideoX adapter remains Linux/CUDA-only.

## Goal

## VG-01.2 — Diffusers macOS package-install target (SOURCE + FOCUSED LOCAL VALIDATION PASS)

- Extend the existing signed-candidate installability gate to admit `darwin/arm64/metal/macos-arm64` for Diffusers, while retaining `linux/x86_64/cuda/generic`.
- The macOS tuple is Apple Silicon + positively detected Metal only. Exact CPython minor and wheel-tag compatibility, signed complete dependency closure, provenance, license/SBOM and signed probes remain mandatory.
- The generic Manifest v2 wheelhouse installer, one-time consent, durable install operation and inactive Registry publication are reused unchanged.
- This is package review/installation eligibility only. The current CogVideoX adapter remains Linux/CUDA-only; no MPS inference, activation/readiness or video Chat delivery is claimed.
- Developer-reported local validation on macOS 27.2.1 / arm64 / CPython 3.14.6 passed: 70 focused Backend unittests across the consent provider, Manifest contract and Python wheelhouse installer; targeted Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics. The exact tested Git SHA was not supplied.
- This closes source validation only. Next: freeze and audit the exact PyTorch/Diffusers macOS wheelhouse and complete dependency closure, then obtain provenance, license/SBOM, signed probes and release trust/replay evidence. No real installation, activation/readiness or MPS video execution is established.
- **Desktop follow-up (source + local validation PASS):** fixed both the standalone Diffusers review affordance and the post-review signed-candidate filter so the UI accepts both Linux x86_64 CUDA and Apple Silicon macOS arm64 Metal. Candidate filtering remains exact to installable signed Manifest v2 Diffusers packages; the status message identifies the current target. Intel macOS, CPU fallback, Linux CPU and Windows remain rejected. Added a pure target-policy helper and positive/negative regression tests. Commits: `dc75f64d`, `08f87fd0`, `e8a848b4`, `28ff7023`, `e54bbf9a`, `d6219dec`. Developer-local Flutter policy tests (4/4), targeted Flutter analyze and repository diff-check passed; Dart format was not run and was not required. This closes the Desktop source-validation slice, not signed package release admission or runtime execution.



Deliver local video generation in ordinary MYAGENT Chat for every model whose exact architecture, artifacts, Runtime adapter, host target and generation mode are verified. Wan 2.2 is one model candidate, not the product boundary.


## Cross-platform Runtime installation principle (VG-01 acceptance rule)

Runtime installers must be hardware-family-agnostic rather than tailored to the developer's current device. For each engine, maintain an explicit, versioned compatibility matrix covering the exact upstream engine/dependency release, OS version, CPU architecture, ABI, accelerator/backend and required system dependencies. At installation time, discover the host and select the matching engine build and complete pinned dependency closure through the same generic resolver/installer path.

For macOS, this means admitting every Mac generation and architecture that the exact upstream stack supports (for example Apple Silicon M1/M2/M3/M4 and later where the same supported package target applies; Intel only where still supported). It does not mean promising support for every Mac or every model. Unsupported/unknown tuples fail closed. A new hardware generation should normally be supported by compatibility data/catalog updates, not a device-specific installer implementation. Hardware discovery does not replace package provenance, review, consent, verification or managed activation gates.

This rule applies to Diffusers/PyTorch, ComfyUI, stable-diffusion.cpp and any future Runtime candidate. In particular, Diffusers must not be implemented as an M4-only installer; its supported Mac matrix must be derived from the exact PyTorch, Diffusers and pipeline dependency versions admitted for that release.

## Initial implementation — hardware-family-neutral host target (2026-11-29)

- Clarified `PlatformTarget` as an OS/CPU/backend/ABI family identity; hardware product names and generation numbers are not target dimensions.
- Added regression coverage proving M1/M2/M3/M4 Apple Silicon profiles with the same explicit Metal probe resolve to one shared target and select the same target-matched Runtime package. Intel macOS remains a separate CPU/x86_64 target.
- Source commit: `b8a67167`; regression test commits: `e923d9f8`, `6fda1ad0`, `30c22246`.
- Developer-reported local validation: 28/28 focused unittests passed; targeted Ruff reported `All checks passed!`; targeted compileall and repository-root `git diff --check` completed without reported errors. Evidence is recorded in `docs/history/VALIDATION_LOG.md`.
- This does not publish or admit a Diffusers/PyTorch release wheelhouse, provision ComfyUI or stable-diffusion.cpp, and does not broaden the existing Linux/CUDA-only CogVideoX adapter. The generic signed Python dependency-closure contract now exists; the remaining provisioning work is the engine-specific pinned closure, measured artifact and signed release admission.

### macOS PyTorch / Diffusers compatibility checkpoint (2026-11-30; NOT A DEPENDENCY LOCK)

Official upstream evidence narrows the macOS feasibility question but does not yet admit a release:

- PyTorch 2.15 was released on 2026-10-28. Its release notes state Python 3.11–3.15 support and require macOS 15+ for MPS acceleration. The developer-reported host (CPython 3.14.6, arm64, macOS 27.2.1) is inside those broad platform prerequisites.
- PyPI publishes a standard-ABI `torch-2.15.0-cp314-cp314-macosx_14_0_arm64.whl`. PyPI currently labels this wheel as having no provenance, so its existence/tag/size is package-availability evidence only; it is not publisher-authentication evidence.
- The current Diffusers installation guide states Python 3.10+ and testing with PyTorch 2.6+. This does not prove that the CogVideoX pipeline's full dependency closure is compatible with every newest package version.
- TorchVision 0.29 release notes state ABI compatibility with PyTorch 2.14 and later, including 2.15. Exact macOS CPython 3.14 wheel inventory and runtime import/operation checks still belong in the release build review.
- Current CogVideoX documentation includes an MPS execution example, but its memory guidance reports about 19 GB with model CPU offload and less than 4 GB with sequential CPU offload (very slow). This is execution-feasibility evidence, not a MYAGENT MPS adapter acceptance; the current adapter remains Linux/CUDA-only.

Sources:
- https://pytorch.org/blog/pytorch-2-15-release-blog/
- https://pypi.org/project/torch/2.15.0/
- https://huggingface.co/docs/diffusers/installation
- https://github.com/pytorch/vision/releases
- https://huggingface.co/docs/diffusers/main/api/pipelines/cogvideox
- https://huggingface.co/docs/diffusers/main/optimization/mps

**Decision for the next release-audit step:** do not pin `torch==2.15.0` or `torchvision` from compatibility metadata alone. First freeze one exact Diffusers/CogVideoX dependency set, resolve every transitive dependency for standard CPython 3.14 macOS arm64, verify all wheel tags and native-library closure, measure wheelhouse/installed size, and complete license/SBOM/provenance review. No dependency lock, signed artifact, production candidate or offline installation is claimed by this checkpoint.

## Current baseline and known gaps

- The bundled inference catalog currently contains 31 unique engine identities.
- Diffusers package review/offline-install target admission now includes Apple Silicon `darwin/arm64/metal/macos-arm64` as well as Linux CUDA; the CogVideoX T2V driver remains Linux x86_64 CUDA only. No MPS execution or Chat video asset persistence is enabled.
- ComfyUI has a restricted T2I adapter, not a video-generation adapter.
- stable-diffusion.cpp has a managed official-release installer for macOS arm64 CPU. The upstream prebuilt package is universal arm64/x86_64 and is registered with a conservative CPU target. The release workflow omits -DSD_METAL=ON, while the GGML submodule may still enable generic Metal by default on Apple; actual Metal execution remains unverified. No inference adapter, model manifest/readiness, activation or video Chat delivery is implemented.
- Chat Model Selection includes a planned Video Generation specialty, but the contract keeps it unavailable until a complete typed end-to-end path exists.
- ChatAssetManager is image-only; a video-specific asset lifecycle is missing.
- Existing Runtime provisioning and activation are separate gates under ADR-123. Existing trust/replay requirements remain mandatory and cannot be bypassed by this batch.

## VG-01 baseline implementation map (2026-11-29; SOURCE REVIEW IN PROGRESS)

This section records repository evidence, not runtime acceptance.

### Backend and Runtime composition

- Adapter contract/registry: `backend/agent/inference/runtime_inference_adapters.py` (`ManagedRuntimeInferenceAdapterRegistry`). The shared protocol currently requires generic `generate(...)`; the video adapter's `generate_video(...)` is not yet represented by a typed shared video protocol.
- Bundled composition: `backend/agent/inference/bundled_runtime_inference_adapters.py`; app registration: `backend/main.py`.
- Existing Diffusers video implementation: `backend/agent/inference/diffusers_video_runtime_adapter.py`. It is registered and implements only local CogVideoX T2V, using a fixed `CogVideoXPipeline`, offline loading and MP4 validation. Its only host tuple is `linux/x86_64/generic/cuda`; it is not a macOS adapter and has no Chat asset integration.
- Existing ComfyUI implementation: `backend/agent/inference/comfyui_runtime_adapter.py`. Although the catalog/declaration mentions `video_generation`, executable support is only `safetensors + text_to_image` on `linux/x86_64/generic/cuda`; its entrypoint is `generate_image`. It does not execute video workflows.
- stable-diffusion.cpp: source-specific managed installation is now implemented for the official macOS arm64 release; no source-specific inference adapter or model readiness path is implemented.
- Runtime acquisition/installation remains owned by `RuntimeManifestV2Installer`, the existing consent/review provider, durable install operation and ManagedRuntimeRegistry. VG-01 must extend those paths rather than add parallel lifecycle state.

### Model, API, asset and Desktop boundaries

- Hugging Face package acquisition: `backend/agent/inference/model_package_downloader.py`; current downloader is revision-pinned and accepts reviewed file manifests, but VG-01 still needs an explicit video component-manifest/readiness contract.
- Native inference API and existing managed model inventory: `backend/api/native_inference.py`; a typed video generation request/response and video-mode inventory path are not yet established in the reviewed API.
- Existing Chat assets: `backend/agent/inference/chat_asset_manager.py` and `backend/api/chat_assets.py` are image-specific (Pillow raster validation, image media types and image bytes). They are not a video asset lifecycle.
- Desktop Runtime service: `desktop/lib/services/native_inference_service.dart`. Chat specialty taxonomy: `desktop/lib/widgets/chat_model_selection.dart`. The Chat Model Selection contract explicitly keeps video generation unavailable until typed dispatch, lifecycle and tests exist.
- Focused existing regression locations include `backend/tests/test_bundled_runtime_inference_adapters.py`, `backend/tests/test_chat_asset_manager.py`, `backend/tests/test_chat_asset_api.py`, and the Native Inference API/runtime lifecycle suites. Exact new test slices will be fixed with each implementation task.

### Official upstream audit — preliminary evidence

| Candidate | Official upstream evidence | Current MYAGENT admission state |
|---|---|---|
| Diffusers | Official docs describe Python 3.10+, PyTorch 2.6+ testing, Apple Silicon MPS support and CogVideoX pipelines. CogVideoX documentation includes an MPS device example, but its quantized 5B example reports roughly 16 GB VRAM. | Existing MYAGENT driver is CogVideoX T2V only on Linux x86_64 CUDA. MPS support, dependency closure, macOS memory feasibility and a managed installer are not proven. |
| ComfyUI | Official README lists macOS Desktop/manual installation, Apple Silicon among supported GPU families, and native video families including Wan 2.1/2.2, LTX-Video, HunyuanVideo and CogVideoX. Official core-node documentation includes Wan video conditioning nodes. | MYAGENT driver remains T2I-only on Linux x86_64 CUDA. A restricted MYAGENT-owned core-node video workflow, dependency pinning, local macOS model execution and managed installation are not implemented/proven. |
| stable-diffusion.cpp | Official upstream lists Wan 2.1/2.2, GGUF and Safetensors, macOS and Metal. Its build guide explicitly warns of current Metal inefficiency on very large matrices. Wan model guidance requires task/variant-matched sidecars (including text encoder and VAE; some variants need separate high/low-noise transformer files). | MYAGENT now has a managed official-release candidate/installer for macOS arm64 CPU, but no inference adapter, host-specific execution smoke, model package manifest/readiness or activation. The prebuilt macOS release is registered with a conservative CPU target. The GGML submodule may include its generic Metal backend by default on Apple, but stable-diffusion.cpp SD_METAL custom-extension behavior and actual Metal execution remain unverified. |

Official references reviewed:
- Diffusers installation: https://huggingface.co/docs/diffusers/installation
- Diffusers MPS: https://huggingface.co/docs/diffusers/main/optimization/mps
- Diffusers CogVideoX: https://huggingface.co/docs/diffusers/api/pipelines/cogvideox
- ComfyUI upstream: https://github.com/Comfy-Org/ComfyUI
- ComfyUI Wan core node: https://github.com/Comfy-Org/ComfyUI/blob/master/comfy_extras/nodes_wan.py
- stable-diffusion.cpp upstream: https://github.com/leejet/stable-diffusion.cpp
- stable-diffusion.cpp build/Metal: https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/build.md
- stable-diffusion.cpp Wan components: https://github.com/leejet/stable-diffusion.cpp/blob/master/docs/models/wan.md

This is a preliminary source audit only. Upstream feature/platform statements do not establish a MYAGENT adapter, installer, trusted package, model readiness or successful local inference.

### Developer host assessment (2026-11-29)

Observed facts from the developer-provided command output:
- Target: macOS 27.2.1, Apple Silicon arm64, MacBook Air Mac16,12, Apple M4 (10 CPU cores), 16 GB unified memory, Metal 4.
- The active project interpreter is .venv/bin/python version 3.14.6.
- Importing torch fails with ModuleNotFoundError; therefore this environment has no verified PyTorch/MPS capability at present. No CUDA capability is available or implied on this Apple host.
- The 16 GB figure is unified system memory, not dedicated VRAM. It must not be compared directly to an upstream dedicated-VRAM requirement as if equivalent.

Host-specific implications (not runtime acceptance):
- ComfyUI is the strongest first candidate for a controlled macOS host feasibility spike, because its official installation documentation explicitly names Apple M1-M4 and says Python 3.14 works, while recommending a recent PyTorch nightly for Apple Silicon. This does not establish that MYAGENT can safely provision it, that the current MYAGENT adapter works on macOS, or that a selected video model fits in 16 GB unified memory.
- Diffusers remains a conditional candidate. Its current install docs state Python 3.10+ and PyTorch 2.6+ testing; PyTorch's current macOS installation page recommends Python 3.10-3.14. However, the existing MYAGENT CogVideoX adapter hardcodes CUDA and Linux, and upstream MPS guidance does not establish successful video generation for this exact M4/16 GB host.
- stable-diffusion.cpp now has a managed official-release installer for macOS arm64 with a conservative CPU target. The upstream large-matrix Metal performance warning and model-specific component requirements prevent an inference support claim; Metal execution remains unverified and no MYAGENT driver exists.
- Do not modify the project's active .venv as part of this audit. Any framework compatibility experiment must use a separately managed, disposable environment and pinned dependencies after the candidate audit.

The first host spike should compare fixed, reviewed ComfyUI core-node video workflows against one exact model package and bounded generation profile. It must capture install provenance, Python/Torch versions, MPS detection, peak unified-memory pressure, completion time, output validation and offline behavior. If the exact 16 GB target cannot complete reliably, that model/host tuple remains unsupported; no fallback or silent substitution is allowed.

### Runtime provisioning and dispatch boundary trace (2026-11-29)

- The existing `RuntimeManifestV2Installer` supports the generic signed `archive-installer.v1` and CPython wheelhouse paths plus source-specific OpenVINO, MLX-LM and llama.cpp strategies. Diffusers now uses the signed CPython wheelhouse path and a standalone Desktop review; it does not use an online Direct Upstream resolver. No Diffusers release artifact or trusted manifest candidate is currently admitted.
- The generic `archive-installer.v1` strategy is not itself a Python dependency installer; the signed `python_environment` wheelhouse contract is the managed offline Python path. The ComfyUI macOS upstream path currently calls for a recent PyTorch nightly; a safe MYAGENT deployment therefore still needs an exact, target-specific Python/Torch/Core dependency closure and a reviewed install artifact. Merely downloading a ComfyUI source archive would not produce a runnable Runtime.
- Managed installation and activation are intentionally separate. The installer publishes inactive registry records. Activation requires the same shared `ManagedRuntimeRegistry`, an exact trusted candidate/installed-closure match, host `PlatformTarget`, release-owned health/capability probes and existing trust/replay state. Ordinary Backend startup can remain activation-disabled when release inputs are absent; VG-01 must not create defaults or weaken this boundary.
- The shared `ManagedRuntimeInferenceAdapter` protocol currently requires generic `generate(...)`; the registry validates that entrypoint. Video needs a separately typed protocol/dispatcher while preserving generic fail-closed behavior for video-only adapters.
- The current model package downloader supports revision-pinned reviewed files and bounded atomic acquisition, but the API package-type allowlist and metadata schema do not yet define a video-specific component manifest or readiness proof. Existing model metadata is descriptive and cannot alone authorize a pipeline.
- The native inference API currently owns status, inventory and image/text/GGUF/Ollama flows; no typed video inventory/generation route exists. Chat specialty metadata alone is not a dispatch route. The video asset lifecycle remains separate from the image-only ChatAssetManager.

These traces narrow the first implementation sequence: complete candidate admission and exact source/host package design first; then add a source-specific ComfyUI macOS provisioning strategy and a fixed core-node video adapter only if the pinned dependency closure and exact 16 GB host smoke prove viable. Do not begin by broadening the existing Linux/CUDA adapter's declared host tuple.

### ComfyUI immutable release and macOS dependency audit (2026-11-29; SOURCE AUDIT ONLY)

**Pinned upstream source:** `Comfy-Org/ComfyUI`, release tag `v0.46.4`, immutable release commit `4fcb66254e833ef1f22a81f8bcdd033b57579618` (released 2026-11-28). The tag is used as the candidate baseline, not as an admitted or installable MYAGENT Runtime.

**Repository/source facts**
- The release declares `requires-python = ">=3.10"`; its `pyproject.toml` does not cap Python at 3.14.
- The release's `requirements.txt` pins `comfyui-frontend-package==1.59.6`, `comfyui-workflow-templates==0.11.121`, `comfyui-embedded-docs==0.5.17`, `comfy-aimdo==0.6.0` and `comfy-kitchen==0.2.41`. Core numerical/runtime dependencies including `torch`, `torchsde`, `torchvision`, `numpy`, `transformers`, `tokenizers`, `sentencepiece`, `safetensors`, `aiohttp`, `yarl`, `Pillow`, `scipy`, `SQLAlchemy`, `av`, `requests` and `blake3` are not all pinned to exact versions. Optional dependencies are separately marked non-essential in that file.
- Upstream installation documentation explicitly lists Apple Silicon M1/M2/M3/M4 and directs Apple Silicon users to install the latest PyTorch nightly before the manual ComfyUI install. The README says Python 3.13 is very well supported and Python 3.14 works, with possible compatibility issues in some custom nodes. This is upstream guidance, not MYAGENT host acceptance.
- Upstream `comfyui` source is GPL-3.0. A distributable MYAGENT package therefore requires a license/compliance review of the source bundle and a separate license inventory for every selected dependency; the upstream ComfyUI license alone is not the complete closure license record.

**Host/dependency assessment**
- Candidate host tuple for the first feasibility experiment is `darwin/arm64/metal/macos-arm64` with the exact CPython 3.14 minor ABI already reported by the developer. This is a test target only; no host support is admitted yet.
- Apple's PyTorch/MPS guidance documents Apple Silicon, macOS 14.0+, Python 3.10+ and the MPS backend. ComfyUI's own Apple Silicon instructions currently prefer a recent PyTorch nightly, while the generic requirements file leaves torch/torchvision versions open. A mutable `latest nightly` instruction cannot be copied into the signed wheel manifest: the exact torch/torchvision builds, source index, wheel tags, SHA-256 values and provenance must first be frozen. A stable PyTorch build is a possible controlled comparison, not an upstream-approved replacement for the ComfyUI nightly instruction.
- PyPI release metadata for `comfy-aimdo==0.6.0` shows a universal `py3-none-any` wheel and Windows/Linux native wheels, but no macOS arm64 native wheel. `comfy-kitchen==0.2.41` likewise exposes a universal wheel and Windows/Linux native wheels, but no macOS arm64 native wheel. This is a material platform-specific gap: the universal wheels may permit a reduced/fallback path, but their presence does not prove that ComfyUI's required MPS/core-node execution path works without native extensions. That must be established by an isolated runtime probe.
- The PyPI release pages expose SHA-256 values for individual wheels; `comfy-aimdo==0.6.0` additionally publishes PyPI Trusted Publishing provenance for its listed wheels. `comfy-kitchen==0.2.41` is shown without PyPI provenance. These package-level facts do not authenticate the complete ComfyUI source archive or the assembled MYAGENT Runtime closure.
- No complete CPython 3.14 macOS arm64 wheel closure, total download size, installed size, native-library closure or complete license/SBOM inventory has yet been resolved. The signed Python-environment ceilings are 128 wheels, 2 GiB per wheel, 6 GiB aggregate and 8 GiB installed environment; these are capacity bounds, not evidence that the ComfyUI closure fits. Do not build a candidate manifest from unresolved requirement ranges or an online pip resolution.

**Admission decision**
- `v0.46.4` is the selected immutable source baseline for the next controlled feasibility spike. It is not yet an accepted Runtime release.
- The current MYAGENT ComfyUI adapter remains Linux x86_64 CUDA + safetensors + T2I only. Do not broaden its host tuple, task declaration, registry capabilities or Install UI from upstream documentation alone.
- The source audit favors the existing signed Runtime Manifest v2 lifecycle for a MYAGENT-built source-plus-wheelhouse package. No ComfyUI-specific Direct Upstream resolver/installer exists, and the source archive alone is not a runnable Python Runtime. The signed trust/replay inputs must be provisioned through the existing release process; no new trust root or consent path is allowed.
- Before VG-01.1 can close for ComfyUI/macOS: freeze the exact torch/torchvision/nightly (or explicitly tested stable) artifacts and all transitive wheels; verify wheel tags and digests; establish package provenance and full license inventory; measure archive/wheelhouse/installed sizes; inspect native dylib linkage; and run the isolated CPython/MPS/core-node smoke. The smoke must not modify the active project `.venv`.
- Runtime source/package dependencies remain separate from model weights and model-specific video sidecars. No model artifact is included in this audit.

**Official sources reviewed**
- ComfyUI release: https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.46.4
- Immutable source commit: https://github.com/Comfy-Org/ComfyUI/commit/4fcb66254e833ef1f22a81f8bcdd033b57579618
- Pinned release requirements: https://github.com/Comfy-Org/ComfyUI/blob/v0.46.4/requirements.txt
- Pinned release project metadata: https://github.com/Comfy-Org/ComfyUI/blob/v0.46.4/pyproject.toml
- ComfyUI installation / Apple Silicon guidance: https://github.com/Comfy-Org/ComfyUI/blob/v0.46.4/docs/installation.md
- ComfyUI security policy: https://github.com/Comfy-Org/ComfyUI/blob/v0.46.4/SECURITY.md
- Apple PyTorch/MPS requirements: https://developer.apple.com/metal/pytorch/
- PyTorch macOS installation: https://pytorch.org/get-started/locally/
- PyPI comfy-aimdo 0.6.0 artifacts/provenance: https://pypi.org/project/comfy-aimdo/0.6.0/
- PyPI comfy-kitchen 0.2.41 artifacts: https://pypi.org/project/comfy-kitchen/0.2.41/

This closes only the immutable upstream source-selection subtask for ComfyUI. It does not close VG-01.1, admit a macOS Runtime, prove dependency closure, or establish installation, activation, readiness, video generation or Chat delivery.

### VG-01.0/VG-01.1 outstanding evidence

- Developer-local host facts received 2026-11-29: MacBook Air Mac16,12, Apple M4 (10-core), 16 GB unified memory, macOS 27.2.1, arm64, Metal 4, Python 3.14.6; PyTorch is not installed in the active project .venv, so MPS/CUDA availability has not been measured.
- ComfyUI source baseline is now pinned to v0.46.4 / `4fcb66254e833ef1f22a81f8bcdd033b57579618`; its complete macOS arm64/CPython 3.14 wheel closure, exact PyTorch build, native-extension behavior, license/SBOM, resource fit and publisher-provenance review remain open. The stable-diffusion.cpp release/installer audit is implemented for macOS arm64 CPU-target installation; model-specific compatibility, actual Metal execution, adapter and model-artifact audits remain open.
- Production trust/replay/release configuration must be checked against each proposed candidate source before any install flow is enabled.
- No VG-01 implementation tests or runtime smoke are claimed by this source-review note.

---

## Task register

### VG-01.0 — Repository baseline and implementation map

- [ ] Re-read current main, project context, ADR-121/123/124, Runtime install/consent/activation contracts, native inference contract, Chat model selection and Chat asset contracts before code changes.
- [ ] Trace actual Backend adapter registry, runtime installer composition, Runtime inventory/activation, model artifact downloader/inventory, NativeInference API, Chat orchestration, Desktop service and Composer.
- [x] Record exact current host target(s), macOS hardware/OS/Python ABI and accelerator facts available from developer-provided host output; do not infer unsupported targets.
- [ ] Map existing tests and identify the smallest cohesive source/test slices.
- [ ] Identify current release-owned trust/replay/configuration blockers and distinguish code gaps from environment/release-provisioning blockers.

**Exit:** reviewed file/API map and a bounded implementation plan with no assumed APIs.

### VG-01.1 — Official Runtime installability and host-target audit

- [x] Audit the stable-diffusion.cpp official macOS arm64 release package and implement candidate-bound managed installation with secure ZIP extraction; target-host validation remains pending.
- [ ] Audit Diffusers and ComfyUI against official upstream sources; complete stable-diffusion.cpp model/adapter/Metal capability audit.
- [ ] For each candidate, record supported OS/architecture/ABI/accelerator matrix, official release/package source, version pin strategy, dependency closure, native libraries, licenses and update/removal policy.
- [ ] Determine whether the candidate can be installed and executed on the developer's macOS target. Explicitly mark unsupported targets.
- [ ] Distinguish Runtime package dependencies from model weights and model-specific sidecars.
- [ ] Specify exact artifact verification/provenance semantics; do not call a local digest publisher authentication.
- [ ] Decide whether each engine uses existing signed Manifest v2 acquisition or a permitted source-specific Direct Upstream strategy, without weakening consent/replay/trust policy.
- [ ] Produce source-specific candidate installer designs only for targets with adequate evidence.

**Exit:** reviewed audit matrix and accepted source/target/dependency plan for each candidate; unsupported candidates remain fail-closed.

### VG-01.2 — Video-specific source adapters

- [ ] Audit and harden the existing Diffusers CogVideoX driver and its registry descriptor; preserve its narrow currently declared target until further host evidence exists.
- [ ] Define source-specific Diffusers pipeline admission based on explicit architecture/pipeline allowlists; never accept arbitrary pipeline classes or remote model code.
- [ ] Implement a restricted ComfyUI video adapter only through MYAGENT-owned fixed workflows/core nodes; do not accept arbitrary workflow JSON or custom nodes.
- [ ] Implement a stable-diffusion.cpp video adapter only for exact upstream-supported formats, architectures and host targets; fixed argv, no shell.
- [ ] Use typed video entrypoints and response validation; generic text generate() must fail closed for video-only adapters.
- [ ] Register only verified format/task/host tuples in the existing ManagedRuntimeInferenceAdapterRegistry.
- [ ] Add health/readiness, model-specific readiness, deadline, cancellation, concurrency, cleanup and stable failure taxonomy coverage.

**Exit:** each admitted adapter has explicit source/model/mode/format/host constraints and focused regression tests; no catalog-only support claims.

### VG-01.3 — Managed Runtime acquisition and installation

- [ ] Reuse the existing Runtime candidate review and exact one-time consent lifecycle.
- [ ] Add source-specific official candidate resolvers and immutable target-bound candidate identities for the engines admitted by VG-01.1.
- [ ] Resolve and verify complete Runtime dependency closure using bounded acquisition and safe staging.
- [ ] Implement engine-specific installers using existing installation operation, cancellation/progress, lock, staging, atomic publication and Registry transaction/recovery.
- [ ] Publish installed Runtime records as inactive; do not activate during installation.
- [ ] Integrate existing installed Runtime inventory and Bundled inference engine cards with precise candidate/provenance/status messaging.
- [ ] Preserve production trust/replay fail-closed behavior; document any release configuration needed before live install can proceed.
- [ ] Add tests for candidate drift, consent replay, dependency omission, digest mismatch, path traversal, archive abuse, disk/resource limits, cancellation, restart recovery and partial-publication cleanup.

**Exit:** source-level provisioning tests pass locally; candidate review/install is usable only for proven targets with required trust inputs; installed state is independently verifiable.

### VG-01.4 — Model component package lifecycle

- [ ] Define a versioned component manifest for exact video model revision and architecture.
- [ ] Support required multi-file model packages (for example transformer weights, text encoder/tokenizer, VAE and architecture-specific sidecars) without hard-coding Wan-only assumptions.
- [ ] Review exact component list and aggregate size before download; acquire only reviewed official artifacts.
- [ ] Verify publisher-provided digests/signatures when available and record local-integrity-only evidence distinctly.
- [ ] Validate safe paths, file types, duplicates, sizes and component completeness; reject symlink/path traversal and incomplete packages.
- [ ] Publish package atomically into the existing managed model storage/inventory lifecycle.
- [ ] Add model-level readiness checks tied to exact revision and package fingerprint.

**Exit:** incomplete, stale or mismatched model packages cannot enter the runnable inventory; exact complete package identity is queryable.

### VG-01.5 — Model-to-Runtime compatibility resolver

- [ ] Resolve exact model revision + architecture + requested mode + artifact manifest + Runtime adapter + host target.
- [ ] Return all compatible candidates with evidence or one deterministic selected candidate under an explicit user choice; ambiguity must not be silently resolved.
- [ ] Separate declared, adapter-implemented, host-compatible, installable, installed, active, healthy, model-ready and generation-verified states.
- [ ] Expose safe stable incompatibility reasons to Desktop.
- [ ] Add positive and negative tests for GGUF video versus GGUF text models, Diffusers pipeline families, ComfyUI workflow requirements, unsupported modes and host mismatches.

**Exit:** no format-only, name-only or task-label-only routing; resolver is deterministic and fail-closed.

### VG-01.6 — Typed Backend video generation API

- [ ] Define authenticated local-only inventory and generation request/response schemas.
- [ ] Support only exact model modes proven by the adapter: T2V, I2V and V2V are independent capabilities.
- [ ] Bind each request to exact model/revision/package fingerprint, Runtime/version/fingerprint, host target and mode.
- [ ] Use opaque request-bound asset IDs for media inputs; never accept caller filesystem paths.
- [ ] Integrate the canonical request ID, execution lease, bounded concurrency, timeout and cancellation lifecycle.
- [ ] Validate prompt/options/frame count/dimensions/FPS/steps/seed and per-model constraints before process start.
- [ ] Return bounded progress and safe error categories; validate output container signature/size/metadata.
- [ ] Add API/adapter integration tests for exact routing, no fallback, cancellation, timeout, resource limits and invalid payloads.

**Exit:** typed endpoint generates validated media bytes through one exact selected local model/Runtime pair; unsupported requests fail closed.

### VG-01.7 — Video asset manager and authenticated API

- [ ] Define video-specific transient input/output and saved-output lifecycle; keep image behavior backward-compatible.
- [ ] Add request/conversation ownership, opaque IDs, source lineage and no-path API responses.
- [ ] Add bounded streaming container/codec validation and explicit byte/duration/resolution/frame-rate quotas.
- [ ] Add TTL, aggregate quotas, concurrency limits, shutdown cleanup and orphan staging recovery.
- [ ] Persist generated outputs only after explicit authenticated Save; use private storage, digest manifest and atomic publication.
- [ ] Add authenticated no-store content retrieval, metadata, delete and quota APIs.
- [ ] Add tests for ownership mismatch, malformed media, quota exhaustion, digest mismatch, traversal/symlink, save/reload/delete and cleanup.

**Exit:** video inputs/outputs have a tested lifecycle independent of the image-only contract; generated video survives restart only after explicit save.

### VG-01.8 — Desktop Native Inference and Chat integration

- [ ] Extend video engine cards with source-specific candidate review/install/progress/cancel/error states using existing UI patterns.
- [ ] Add Video Generation model inventory to Add Model, preserving existing Text/Vision/Image assignments.
- [ ] Allow explicit per-conversation selection of one exact downloaded video model; no automatic first-model selection.
- [ ] Display only verified modes and disable unsupported mode/input combinations.
- [ ] Add prompt and media input controls with exact task-mode semantics.
- [ ] Dispatch via typed NativeInferenceService methods and opaque asset IDs; do not call engine processes from Flutter.
- [ ] Show progress, cancellation, safe errors and retry behavior.
- [ ] Render generated video in ordinary Chat, and implement explicit Save/Download/Delete through the video asset API.
- [ ] Keep video model selection isolated per conversation and snapshot the exact target for in-flight requests.
- [ ] Add Flutter service/widget tests for selection, stale inventory, unsupported mode, no fallback, request snapshots, progress/cancel, preview and persistence.

**Exit:** Chat exposes Video Generation only for end-to-end verified exact model/mode pairs; user can generate, preview and explicitly save/delete output.

### VG-01.9 — Regression, operational smoke and acceptance

- [ ] Run focused Backend unit/integration tests and existing Runtime/Chat regression suites.
- [ ] Run targeted Ruff and compileall.
- [ ] Run focused Flutter tests, dart format and scoped flutter analyze.
- [ ] Run repository-root git diff --check.
- [ ] On developer macOS, review exact candidate, install each claimed Runtime, verify Registry, activate, health-check and verify model readiness.
- [ ] Run real model-backed T2V and I2V smoke for each claimed exact model/mode; run V2V only where supported.
- [ ] Verify Chat preview, explicit save/reload/delete, cancellation, app/backend restart recovery and bounded failure behavior.
- [ ] Repeat inference with network disabled and verify no cloud/remote fallback or model substitution.
- [ ] Record exact tested main HEAD, hardware/OS, commands, full outputs, failures and scope in docs/history/VALIDATION_LOG.md.
- [ ] Update CHANGELOG, roadmap, architecture/context indexes and root project context only after the corresponding stage is actually complete.

**Exit:** all applicable local source and operational gates pass with evidence; unsupported host/model combinations remain explicitly unavailable.

## Delivery order and implementation slices

| Slice | Tasks | Primary outcome |
|---|---|---|
| A — Baseline and admission | VG-01.0, VG-01.1 | Verified engine/model/host matrix and implementation boundaries |
| B — Runtime execution and provisioning | VG-01.2, VG-01.3 | Installable/activatable source-specific video Runtimes and typed adapters |
| C — Model package and routing | VG-01.4, VG-01.5 | Complete model artifacts and deterministic compatibility/readiness |
| D — Backend media execution | VG-01.6, VG-01.7 | Secure typed generation and video asset lifecycle |
| E — Chat delivery | VG-01.8 | Explicit model selection and video generation in ordinary Chat |
| F — Acceptance | VG-01.9 | Developer-local validation and operational evidence |

## Ownership and communication

- Maintainer: performs all Repository inspection, design, implementation, tests, code review, source corrections and commits directly to main.
- Developer: runs the exact local commands supplied by the maintainer on macOS and returns the full unedited output plus tested HEAD and host details.
- Maintainer: analyzes every reported failure, corrects source on main and provides exact rerun commands.
- No test is marked PASS based on source presence, CI status, expected behavior or a command that was not actually run.
- Each completed slice receives a focused commit and evidence entry. Do not mix unrelated changes.

## Current state

- Contract and task register: registered.
- VG-01.0: source/document map reviewed; exact developer host facts and a few integration-boundary traces remain pending, so the task is not closed.
- VG-01.1: preliminary official upstream evidence recorded above; pinned package/dependency/provenance and target-host audit remains open.
- VG-01.2: the initial OS/CPU/Metal host-target foundation and generic signed Python wheelhouse provisioning are locally validated. Linux NVIDIA/CUDA detection, Diffusers standalone review and Python manifest drafting are source-committed; local validation and engine-specific release admission remain open.
- VG-01.3–VG-01.9: implementation not started.
- Earlier local source validation covers the prior OS/CPU/Metal host-target foundation and initial generic wheelhouse-provisioning slice only. The new Linux NVIDIA/CUDA probe, Diffusers review, manifest-builder, wheel-tag and expanded resource-bound changes remain local-validation pending. No actual engine wheelhouse installation, installer smoke against a real release, Runtime activation/readiness, model-backed generation or Chat video delivery is claimed.



## Initial implementation — signed Python wheelhouse provisioning (2026-11-29; LOCAL VALIDATION PENDING)

- Extended the signed Runtime Manifest v2 package contract with an optional CPython environment description: exact Python minor version, wheelhouse/venv relative paths, installed-size ceiling and a bounded list of wheel distribution/version/filename/SHA-256/size records.
- Candidate identity now fingerprints every interpreter and wheel field. A wheel change therefore changes the reviewed candidate fingerprint.
- The existing Manifest v2 installer now provisions a declared root-package wheelhouse inside private staging, validates wheel filename/project/version identity, verifies every wheel again through no-follow file descriptors, creates a fresh managed venv, force-installs only explicit wheels offline (`--no-index --no-deps --only-binary=:all:`), runs `pip check` and exact installed-version checks, and enforces signed installed-size and filesystem-entry limits.
- The new path reuses existing signed manifest review, one-time approval, install operation, staging/publication, Registry and inactive-install lifecycle. Python minor version remains independent from the OS/CPU/backend/ABI host target.
- Windows Python-wheelhouse candidates currently fail closed because the shared subprocess process-tree cancellation guard is POSIX-only. No Windows installation support is claimed.
- Source commits: `d32c24b8`, `b0c6cab7`, `855048ce`, `27ce62ab`, `3edaed8c`, `776c91e1`, `99164476`, `114983b0`, `54252a54`, `3f31ef39`, `a942c3a5`, `6e20fc26`, `889801bf` (plus focused test/fixture commits).
- Focused Backend tests, Ruff, compileall and repository-root diff-check remain pending developer-local execution. No engine release wheelhouse, managed Runtime install, activation/readiness, video generation or Chat delivery is established.
- Normative package details: `docs/protocols/RUNTIME_PACKAGE_INSTALLATION_CONTRACT.md`.

## 2026-11-29 — Generic signed Python wheelhouse provisioning local validation PASS

- Developer-local Backend validation: 108 focused unittests passed; targeted Ruff passed; targeted compileall and repository-root `git diff --check` completed without diagnostics.
- The wheelhouse installer tests mock subprocess execution. This validates the generic provisioning contract and guarded install orchestration, not a real PyTorch/ComfyUI/Diffusers wheel installation or macOS video execution.
- Validation evidence: `docs/history/VALIDATION_LOG.md`; validation-log commit `b80a1748842154a8d7571e0bc842e73569ae99c7`; changelog commit `7b8b5ec96983f00ae5c7bfecf0f4b60c52f65a06`.
- Next bounded slice: audit and admit one source-specific, immutable, fully pinned release wheelhouse and manifest; do not add online pip resolution to the installer.



## 2026-11-29 — Diffusers signed Python package review and manifest drafting (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

- Added a standalone Diffusers Install route on the engine card. It requests a runtime-scoped review without requiring a selected model and only accepts one installable signed Manifest v2 candidate for `linux/x86_64/cuda/generic`. The card enables this review affordance only when Backend status reports `linux/x86_64/cuda/generic`; Linux CUDA is selected from a bounded fixed-path root-owned `nvidia-smi` probe, not OS-name inference. The decision scope is bound to `diffusers`; explicit approval, fresh candidate validation and inactive publication remain unchanged.
- Backend installability now requires a Diffusers root package with a signed CPython environment, the exact Linux x86_64 CUDA target and the current host CPython minor. Linux CUDA is selected only after the fixed-path, root-owned NVIDIA `nvidia-smi` probe reports valid device name, total VRAM and driver version. Signed probe policy and complete provenance metadata remain mandatory.
- Extended `prepare_runtime_manifest_v2.py` to draft Python-wheelhouse packages from an actual archive. It hashes and records the actual wheel files, validates wheel names and target tags, and declares the venv Python as a generated platform launcher. It performs no dependency resolution and downloads no packages.
- Raised the signed Python-environment bounds to 2 GiB per wheel, 6 GiB aggregate and 8 GiB installed size to permit a reviewed CUDA stack while remaining inside the existing artifact/expanded-install limits. The separate Direct Upstream OpenVINO/MLX-LM 1 GiB acquisition bound is unchanged.
- Official upstream evidence currently shows Diffusers 0.43.0 published on 2026-11-12 with Python >=3.11, Diffusers installation docs tested with PyTorch >=2.6, and the CogVideoX model instructions listing Transformers >=0.44.0, Accelerate >=0.33.0 and imageio-ffmpeg >=0.5.1. These are audit inputs, not an accepted lock. A published Linux x86_64 torch 2.9.1 wheel is approximately 900 MB, so the former 1 GiB aggregate cap could not safely accommodate the complete CUDA dependency closure. Wheel tags are checked against the release-builder interpreter, again during candidate review, and again by the installer.
- Exact package pins, actual wheelhouse bytes, wheel digests, full dependency license/SBOM review, source revision, signed release archive, signed probe policy and configured trust/replay inputs are still missing. No production installable candidate or live installation is claimed. The current driver remains Linux x86_64 CUDA only. Upstream audit references: [Diffusers 0.43.0 on PyPI](https://pypi.org/project/diffusers/), [PyTorch 2.9.1 on PyPI](https://pypi.org/project/torch/2.9.1/), [Diffusers installation](https://huggingface.co/docs/diffusers/installation) and [CogVideoX pipeline documentation](https://huggingface.co/docs/diffusers/api/pipelines/cogvideox).
- Source commits: `aefe01e3`, `71492b74`, `eb43ce8c`, `346f4079`, `9d90d12b`, `fc504929`, `c5ae2445`, `6a035e6a`, `8350df98`, `382f855d`, `e4be7348`, `febe7f80`, `841b0041`, `9a3c3651`, `55e112a2`, `11d5b791`, `dde05634`, `795f5282`, plus subsequent Linux NVIDIA probe, CUDA-target and Desktop host-gating commits. Backend/Flutter local validation is pending developer execution.


## 2026-11-30 — Diffusers target-host wheelhouse builder source committed (LOCAL VALIDATION PENDING)

Added `backend/scripts/prepare_diffusers_macos_wheelhouse.py` and focused tests. The builder is restricted to Apple Silicon macOS, CPython 3.14.6+, and macOS 15+; it resolves the four pinned root distributions using pip's target-host resolver, requires binary wheels, verifies actual downloaded bytes against the resolver report. Execution of downloaded wheels is disabled by default; only after supply-chain review may `--run-offline-install-smoke` opt into a disposable offline venv, `pip check`, and CogVideoX pipeline import + MPS availability smoke (not a generation test; video-export dependency review remains open). The audited torchvision pin remains opt-in pending import-graph evidence.

The builder emits a hashed requirements lock, resolver report, deterministic wheelhouse ZIP and audit JSON. It never writes into the application Runtime directory and explicitly marks its result metadata-only, unsigned and non-installable. This prepares the exact artifact for subsequent native-library, license/SBOM, provenance, signed-probe and Runtime Manifest v2 release review. It does not create an app-installable candidate or enable CogVideoX MPS execution.

Focused tests and target-host execution have not yet been run locally. No PASS or completed wheelhouse is claimed.


## 2026-12-09 — VG-02.1 Chat video-generation preflight (SOURCE + WIDGET TESTS COMMITTED; LOCAL VALIDATION PENDING)

The selected Video Provider Chat path now presents a request-scoped preflight dialog after validating the selected model/runtime and before creating a conversation turn or invoking video generation. The dialog displays the selected model and the unchanged prompt, and offers explicit return-to-chat/cancel or confirm-and-generate actions. Dismissing/cancelling is treated as no confirmation; the handler returns before conversation creation, request/client allocation, transcript mutation, or the generation API call. The Composer text is cleared only after confirmation when the generation lifecycle begins. Ordinary text/image Chat routing is unchanged.

This is VG-02.1 only: it does not add resolution, duration, FPS, detail, resource profile, capability negotiation or hardware scheduling controls; those remain in VG-02.2–VG-02.5. No request/API contract changed.

Implementation commits: dialog 5e56b48fc9224efc3e4fd91c8ca13ad967af4c5c, Chat dispatch eeafc8d134d48764480d72e2eeae479e2a0d2ab5, Widget tests 04711c1f53c2b06b44121a42b588a08647222556, 0a55b4ff3cb347f3f085de8119b5ee6bd9ada355, a20953a89e7824d944bb42d0276f907c269c3192.
Local Flutter formatting, focused Widget tests, scoped analyzer and macOS Debug visual verification have not been run by the source-editing agent. No validation PASS is claimed. See docs/history/VALIDATION_LOG.md.

# VG-02 — Chat Video Quality Controls and Apple Silicon Resource Optimization

**Status:** BATCH REGISTERED — DESIGN / REPOSITORY REVIEW PENDING; NO IMPLEMENTATION OR VALIDATION CLAIMED  
**Parent domain:** VG-01 — Model-Agnostic Video Generation Runtime and Chat Integration  
**Target branch:** main  
**Scope boundary:** Chat video-generation request configuration, output-quality pipeline, and local Apple Silicon inference resource scheduling. This batch does not add image-to-video or cloud inference.

## Objective

Before a Chat video request starts, present a compact, request-scoped configuration panel. Let users choose output resolution (144p, 320p, 480p, 540p, 720p, 1080p, 2K, 4K), duration, detail/quality, frame rate, aspect ratio and relevant advanced controls. Resolve each selection against the exact model, Runtime, host and post-processing capabilities. Report native generation resolution separately from final upscaled/downscaled output resolution.

Optimize local generation for throughput while keeping resource use, memory pressure, fan/thermal load and system responsiveness within configurable limits. Use available Apple Silicon compute paths only when positively detected and supported by the exact Runtime build.

## Known repository constraints at registration

- Current Chat dispatch calls NativeInferenceService.generateVideo with defaults; no user-facing quality configuration is currently passed from Chat.
- Current Wan adapter validates width/height in the range 256–1280 and multiples of 32; frame count 5–121 with (num_frames - 1) % 4 == 0; steps 1–50; FPS 1–24; CFG 1–10.
- Current adapter invokes sd-cli with --auto-fit on and logs --list-devices plus verbose runtime diagnostics. This is diagnostic/device discovery, not proof that Metal is selected.
- The current managed stable-diffusion.cpp Runtime is conservatively registered for macOS arm64 CPU. The official prebuilt package is documented as not explicitly built with SD_METAL=ON; generic GGML Metal availability/selection remains unverified.
- The existing adapter reports duration as num_frames / fps; frame-timing semantics must be checked against the exact CLI output before defining the public duration contract.
- 144p is below the adapter's current native minimum, while 2K/4K exceed its current native maximum. These presets therefore require a validated resampling/upscaling/downscaling stage or must be shown as unavailable. Never silently label a resized result as native generation.
- Apple Neural Engine (ANE) is not a generic compute target for arbitrary GGUF/stable-diffusion.cpp inference. ANE use requires an explicitly supported model conversion and Core ML execution path; it must not be assumed or advertised as active.

## Work packages and tasks

### VG-02.1 — Chat intent-to-configuration UX
- Detect the typed video-generation route from the selected Video Provider/model; do not infer video mode solely from ambiguous natural-language wording when no video model is selected.
- Insert a preflight configuration panel in the same Chat flow before the generation request is submitted.
- Preserve the original prompt and conversation/model binding; allow edit, cancel and confirm.
- Provide sensible model/host-supported defaults and a clear estimated-cost/resource hint where measurable.
- Keep the panel accessible and responsive; do not block ordinary text/image Chat flows.

### VG-02.2 — Quality preset and output pipeline contract
- Define a versioned request contract for resolution preset, native dimensions, final dimensions, aspect ratio, duration, FPS, detail/steps, CFG, seed and optional negative prompt.
- Define deterministic resolution mapping for 144p/320p/480p/540p/720p/1080p/2K/4K, respecting aspect ratio and encoder/model alignment constraints.
- Distinguish native generation from post-processing. Add explicit capability negotiation for native dimensions and any upscaler; 144p downscale and 2K/4K upscale must be validated paths, not assumed capabilities.
- Validate duration-to-frame mapping against the CLI's actual frame/timestamp semantics and Wan's frame-count constraints; reject or explain unsupported durations rather than silently changing them.
- Define detail levels as bounded, model-aware presets over steps and other supported parameters; do not imply that a subjective detail slider directly guarantees perceptual quality.
- Persist the effective settings and actual output metadata with the request-owned video asset.

**VG-02.2 implementation record (2026-12-09; SOURCE COMMITTED, LOCAL VALIDATION PENDING)**

- Added versioned generation-profile schema v1 and deterministic resolution/aspect-ratio mapping. Preset target dimensions are reported separately from 32-pixel-aligned native dimensions; actual native/final dimensions are persisted with the generated request-owned AVI asset.
- The preflight dialog now edits resolution, aspect ratio, exact frame-count duration, FPS, detail preset, CFG, seed and optional negative prompt. Detail maps to bounded steps: Draft 12, Standard 20, High 30; this is a parameter preset, not a perceptual-quality guarantee.
- Duration is transmitted as an exact integer frame count, not a rounded floating-point duration. Backend computes the profile duration as frame_count/FPS and enforces FPS 1–24, frames 5–121, and (frames−1)%4==0. The adapter now validates the generated AVI RIFF bounds, one video stream, main/stream header consistency, actual `00db`/`00dc` frame-chunk count, dimensions and nominal stream rate; response duration is derived from AVI stream `dwLength * dwScale / dwRate`. The transient asset manager also rejects duration/frame/FPS disagreement and profile-versus-asset metadata mismatches. This source-level gate does not decode frames or establish visual/timestamp quality, and real managed-CLI output inspection remains pending.
- Capability negotiation is exposed at GET /api/v1/video-generation/capabilities; Desktop fetches this matrix before showing the preflight, gates each preset by the selected aspect ratio, and displays the effective aligned native dimensions and actual aligned aspect ratio. The response identifies the registered CPU Runtime target while marking actual device selection, Metal qualification and ANE qualification as unverified/false. The current adapter is native-only: 144p is disabled because it needs an unimplemented downscale; 2K/4K and aspect-ratio combinations outside native 256–1280 aligned dimensions are rejected rather than silently resized/upscaled. 1080p is enabled only for aspect ratios whose aligned dimensions fit the current native bounds and whose native short edge is within the 10% target tolerance.
- Effective profile metadata is attached to the transient video asset. Custom negative prompt is bounded to 1000 characters; the adapter retains its model-default negative prompt when the user leaves it blank.
- Scope remains Wan T2V / AVI / stable-diffusion.cpp only. This does not qualify Metal/GPU execution, add an upscaler, prove model quality, or complete VG-02.3–VG-02.7.
- Focused Backend and Flutter regression tests were added. Developer-local validation, macOS Debug UI acceptance and git diff --check are pending. Formatting is not required for this slice per maintainer instruction.

### VG-02.3 — Backend contract, capability and validation
- Extend the typed Chat/Backend request and response schemas with the versioned generation profile and effective-output metadata.
- Validate every numeric option server-side and enforce exact model/Runtime capability bounds; Desktop values are untrusted.
- Add a capability response describing native resolution/frame/duration bounds, supported post-processing and available compute backends.
- Keep unsupported choices disabled or explain the required conversion/upscaler/runtime; no silent cloud fallback.
- Add focused unit and API regression tests for boundary values, malformed combinations, unsupported presets, cancellation and backward-compatible defaults.

**VG-02.3 implementation record (2026-12-09; SOURCE COMMITTED, LOCAL VALIDATION PENDING)**

- Added strict Pydantic request bounds and type checks for profile version, duration frames, FPS, CFG, seed, prompt/identity lengths and negative prompt length. Boolean and floating-point values cannot masquerade as integer controls; profile-specific enumerations and Wan frame congruence remain enforced by the canonical resolver.
- Added typed response schemas for the capability matrix, effective generation profile, generated AVI asset metadata and generation result. Capability output now reports active, inactive or unavailable state for the compatible CPU Runtime in the managed Registry, separately from the supported target and unverified device selection.
- Cancellation now awaits cleanup of the request-owned generation task before propagating cancellation or returning the client-disconnect response.
- Added API regressions for numeric/type boundaries, schema-v1 defaults, runtime-active capability reporting, typed successful response metadata and cancellation cleanup. Developer-local validation remains pending; end-to-end and real Wan acceptance remain deferred until the complete VG-02 exit gate.

Source commits: API 7d597723b8ff132214e4b1f0edd267a04c782fea (follow-ups 0a6d74a0d8e971de0ee6c461c14ef5aaa7ea93a, 07af5db8052365c4e096d3c3553fe438c9a673e1, b5af6d11cf88a0ba0fca1f65e9d1d3c8101de412); regression tests ae39c3c628e6307890211b95e33a853e51a40e0c, a38a28c332ef33cb6401b5015b5db150835d8639.

**VG-02.3 validation follow-up (2026-12-09):** Developer-local validation exposed BLE001 in cancellation cleanup, two non-finite CFG cases that failed in the HTTP client's JSON serializer before reaching the API, and a trailing blank line in the contract. The cancellation helper now reaps with `asyncio.gather(return_exceptions=True)`; NaN/Infinity are checked directly at the Pydantic boundary; contract EOF whitespace is normalized. Corrective commits: `904afe4d908f258cc5247847e61eb5800130842b`, `fdee63c4c1f754f5f602330102c60c9fd60ba16e`, `836543512342ec06c62c1ce9641b0f2e77a59c48`. Post-fix local validation is pending.

### VG-02.4 — Apple Silicon compute qualification (PARTIAL: CAPABILITY CONTRACT IMPLEMENTED; METAL/ANE ACTIVATION BLOCKED)

- Inspect and qualify the exact managed sd-cli binary/build flags and linked backend capabilities; add a bounded, trustworthy Metal capability/selection probe.
- Verify actual per-stage device selection from runtime diagnostics (text encoder, diffusion, VAE and post-processing where observable); distinguish available devices from devices actually used.
- Evaluate a Metal-enabled stable-diffusion.cpp/GGML Runtime build and its artifact provenance, compatibility matrix, install/activation probe and rollback path before changing the current CPU target.
- Keep CPU fallback explicit and observable. Never infer GPU acceleration from Apple Silicon presence, --auto-fit on, or device enumeration alone.
- Measure CPU/GPU utilization, unified-memory use, peak memory, generation latency and thermal/power behavior on representative M-series hosts.

**Current source slice (LOCAL VALIDATION PENDING; ACCELERATOR ACTIVATION BLOCKED):**
- The typed video capability response now separates Metal host support from the exact registered CPU Runtime and exposes explicit CPU/Metal route state and fail-closed reason codes. Positive host Metal support does not promote or activate the CPU package.
- ANE is explicitly reported as `not_implemented` with `COREML_VIDEO_ADAPTER_NOT_IMPLEMENTED`. The current Wan GGUF video path has no approved Core ML video adapter or converted artifact; ADR-137's blocked Gemma 3 text-generation study is not video support.
- Metal host status is `supported` / `unsupported` / `unknown`; route eligibility remains false until a trusted Metal-enabled Runtime package/build identity and real Wan Metal inference evidence exist. The existing `--list-devices` call is diagnostic enumeration only.
- API regressions cover positive, negative and unknown Metal host probes. Source commits: API `220a2c95da4288a651dd3f7db26f04191bb8da91`, `a32e2b2e7993672773c1b26978320c472181df2d`, `8f300764b1d141d8c32975d347a5146b4a216a2e`; tests `15266d284a068840fc221f5fccca2e9ae8086d05`, `d0f479d69adcfef97fbfa06905f2180731ea34f6`, `2a89484126fd475ebd4233ccd5764d6e96b11075`.
- **Status: PARTIAL / BLOCKED.** The capability-contract source is committed, but Metal and ANE are not activated. Developer-local Ruff, focused Backend unittests, compileall and repository-root diff-check are pending. Full VG-02 E2E and real model/device qualification remain deferred until all VG-02 packages are implemented.

### VG-02.5 — Resource-aware scheduling and thermal policy (PARTIAL SOURCE IMPLEMENTATION; BACKEND LOCAL VALIDATION PASS ON `b54dd0b36bc428aba0146fa096998a5e18ee49dc`; PLACEMENT AND HARDWARE ACCEPTANCE OPEN)
- Introduce bounded resource profiles (e.g. Balanced, Performance, Quiet) with documented throughput-versus-system-responsiveness trade-offs.
- Schedule supported CPU and GPU work with memory-aware concurrency and per-stage placement; avoid oversubscribing unified memory or launching duplicate generations.
- Add cancellation, deadlines, queue limits, backpressure and safe cleanup for temporary model/output buffers.
- Use available OS/runtime telemetry to reduce concurrency or pause/defer work under memory pressure or sustained thermal constraints; do not promise direct thermal control where macOS exposes no supported API.
- Keep the machine responsive by reserving configurable CPU capacity and applying conservative GPU/memory budgets. Performance mode may consume more power/thermal headroom and must be explicit.
- Treat ANE as a separate feasibility spike: verify Core ML model/operator coverage, conversion fidelity, memory transfer overhead and measurable benefit. Do not route Wan GGUF inference to ANE unless a supported implementation and benchmark prove it.
- Developer-local Backend validation on exact commit `b54dd0b36bc428aba0146fa096998a5e18ee49dc`: Ruff passed, 65 focused unittests passed, targeted compileall completed, and repository diff-check completed without diagnostics. The scheduler-only rerun also passed 15/15 tests (included within the 65). See `docs/history/VALIDATION_LOG.md` for commands and scope.
- Remaining acceptance is not waived: CPU module-level placement is implemented, while independent stage scheduling, accelerator/Metal placement, macOS Debug/runtime integration, real model-backed generation, output inspection and M-series thermal/resource benchmarks remain open.

### VG-02.6 — Output quality and observability acceptance
- Decode and inspect generated frames; validate dimensions, frame count, timestamps, color/variance and non-empty visual content rather than checking only the AVI signature.
- Add bounded, privacy-safe diagnostics for effective settings, selected backend/device, per-stage timing, peak memory when available, fallback reason and post-processing.
- Benchmark a fixed prompt/model/seed/profile matrix on supported M-series hardware and compare latency, quality, memory and thermal behavior.
- Add regression coverage for gray/near-uniform output detection as a diagnostic signal, not as a substitute for human/model-quality evaluation.


**2026-12-10 implementation checkpoint — SOURCE + REGRESSION COMMITTED; LOCAL VALIDATION AND HARDWARE ACCEPTANCE PENDING**

- Added bounded AVI MJPEG frame decoding and inspection off the asyncio event loop: all frames are decoded sequentially; per-frame payload size, stream start, dimensions, frame count and rational timing are checked; luma and per-channel RGB means/variances, blank-frame and near-uniform signals are reported as diagnostics. Cancellation waits for the bounded inspection worker to finish before releasing the request lifecycle.
- Added typed, request-owned generation diagnostics to the adapter/API and transient asset metadata. Diagnostics include effective non-prompt settings, planned CPU backend, actual-device status, total CLI elapsed time, output inspection and explicit unavailable states for per-stage timings and peak memory.
- Raw CLI output is no longer written to logs; only bounded diagnostic categories and aggregate output signals are logged. Prompt and negative-prompt text are not copied into diagnostics.
- The current monolithic CLI cannot provide trustworthy per-stage timings or per-process peak memory; those fields remain null/unavailable. The diagnostics distinguish the planned CPU backend from the actual backend, which remains unverified; actual device selection is also unverified. No Metal/ANE execution or hardware result is claimed.
- Fixed benchmark matrix and evidence requirements: `docs/video-generation/VG-02.6_OUTPUT_QUALITY_AND_BENCHMARK.md`.
- Developer-local Ruff, focused unittests, compileall and repository-root diff-check are pending. Real Wan generation, human output review and M-series benchmark evidence remain open; VG-02.6 is not accepted.

### VG-02.7 — Documentation and release acceptance
- Update Chat/Desktop, Backend, Runtime and video protocol documentation plus ADRs where execution placement or Runtime compatibility changes.
- Record local developer validation and real hardware/model acceptance separately; GitHub Actions alone is not acceptance evidence.
- Update the validation log only with actual commands/results and record exact tested commit SHA.
- Do not mark the batch complete until focused tests, static checks, macOS Debug verification, real Wan generation, device-selection evidence and thermal/resource benchmarks pass.

## Acceptance criteria

1. A video request opens the configuration panel before any generation work begins; cancel sends no generation request.
2. All eight resolution choices have deterministic, visible capability states. Native and final output dimensions are accurately identified; unsupported options cannot silently degrade.
3. Duration and FPS produce a validated frame/timing contract with no hidden truncation or frame-count coercion.
4. Effective settings are bound to the exact selected model and request-owned output metadata.
5. The Runtime reports the actual compute backend used, not merely available devices. Metal acceleration is claimed only after positive runtime evidence.
6. CPU/GPU scheduling respects bounded memory/concurrency and maintains system responsiveness under measured load.
7. ANE is used only if a separately qualified Core ML path exists; otherwise it is explicitly reported as unsupported/not used.
8. Tests, local validation, real hardware generation, visual output inspection and thermal/resource benchmark evidence are documented before PASS.

## Dependencies / open engineering gates

- VG-01 Wan T2V local validation and real model-backed acceptance.
- Exact stable-diffusion.cpp build/Metal capability and upstream Wan TI2V backend support.
- Validated image resizer/upscaler and its model/runtime/license/provenance requirements, if 2K/4K final output is required.
- M-series host benchmark matrix; do not extrapolate one chip's results to every M-series generation.
- ANE feasibility evidence; no ANE commitment is implied by this batch registration.

**Registration note:** This is a bounded roadmap batch definition only. No source code, API, UI, Runtime binary, model or hardware behavior is changed by this entry.
### VG-02.1 validation follow-up — 2026-12-09

Developer-reported first focused Flutter run: 3 passed, 1 failed due to the test treating the keyed prompt `Container` as `SelectableText`. The finder was corrected in commit `038809565f8fb1f528d4c7d2bdfdb9bf7216c725`. Rerun is pending. Targeted analyzer showed two info-level diagnostics in `main.dart`; formatter and macOS Debug acceptance are still pending. Status remains SOURCE IMPLEMENTED / VALIDATION PENDING.
A follow-up source correction also addressed the two analyzer info findings by guarding BuildContext use after the conversation-creation await and using a null-aware optional map entry (commit `756f986ec525693554d4980ba1c1a165cf4710a1`). Local analyzer/test rerun is required; no PASS is claimed.
### VG-02.1 focused validation checkpoint — 2026-12-09

Developer-reported macOS Flutter rerun: the preflight widget test selection passed **4 tests**, and targeted `flutter analyze` returned **No issues found**. The earlier Container/SelectableText test finder issue and two analyzer infos have been corrected and these focused gates now pass. Dart format and macOS Debug visual/integration acceptance are still pending; do not mark the entire VG-02.1 acceptance complete until those are recorded.


### VG-02.5 stage-resource planner source follow-up — 2026-12-09

Added a typed, fail-closed stage planning module and focused tests. The planner models CPU, Metal and ANE, validates host RAM/thread snapshots, and selects only explicitly qualified backends whose estimated memory fits the host reserve and backend budget. Unknown capability does not enable a device; CPU fallback must be declared by the stage.

The planner is now connected to scheduler admission and adapter module assignments. The current Wan adapter remains monolithic and CPU-targeted; independent stage processes, measured per-stage working-set estimates, Metal/ANE Runtime qualification and local validation remain open. Do not mark VG-02.5 complete based on module-level CPU placement alone.

### VG-02.5 stage planner validation hardening — 2026-12-09

The pure stage planner now requires a non-empty plan, unique stages and canonical pipeline ordering; it rejects a non-`VideoResourceSnapshot` input with a stable `TypeError`. Optional stages may be omitted while preserving order. Added four focused regression tests for empty plans, duplicate stages, reordered stages and invalid resource snapshot type. Canonical plan validation now protects the live scheduler-to-adapter module-assignment handoff; independent stage execution and exact Runtime/model accelerator qualification remain open. Local Ruff/unittest/compileall/diff-check are pending.

### VG-02.5 sustained in-flight thermal guard — 2026-12-09 (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Beyond the pre-launch thermal recheck, the scheduler now runs a thermal monitor concurrently with generation and the existing memory monitor. Two consecutive explicit constrained samples (default 3-second interval, threshold 2) raise `VIDEO_THERMAL_PRESSURE`, cancel the operation and rely on the adapter's existing process-group termination/reaping/temp-directory cleanup. A normal sample or telemetry gap resets the streak; unknown/malformed telemetry never counts as safe and never independently triggers cancellation. The capability response publishes the monitor defaults. Focused tests cover sustained-pressure cancellation and telemetry-gap streak reset. Local validation is pending.
