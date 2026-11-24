## 2026-11-23 — Normalize imported package and loose-folder inventory (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The separate `GET /models/local-packages` inventory now uses schema version 2. Verified imported package entries and discovered loose model folders expose stable discovery and inspection state without claiming format compatibility or inference readiness. Loose-folder traversal now enforces a maximum depth of 32, a 20,000-file bound and a 2 TiB aggregate-size bound; symlink directories are excluded and existing package marker/file digest-size/path checks remain in force. The API remains read-only and does not mutate user model files.

Regression coverage was added for a digest-verified imported package and an unverified loose folder. This source change is part of Batch 09; local Backend validation remains pending.
## 2026-11-23 — UMRMP Batches 09–13 source implementation update

UI Preview approval was explicitly provided by the developer. The source implementation slices for Batches 09–12 and the Batch 13 acceptance matrix are now committed on `main`. Developer-local validation has **not** yet been run against this revision.

Implemented source changes:
- Batch 09: the managed model inventory now uses a versioned schema envelope and normalizes identity, discovery and inspection status. Top-level Safetensors artifacts receive bounded header/config architecture inspection. ONNX artifacts are visible with an explicit `FORMAT_INSPECTOR_NOT_REGISTERED` outcome; verified package manifests preserve ONNX as unsupported rather than selecting it as a runnable primary artifact. Arbitrary files and symlinks are not promoted to model entries.
- Batch 10: signed-catalog candidates that satisfy model/host capability matching remain visible even when signed review metadata, dependency closure or probe policy is missing. Installability is a separate per-candidate fact with reason codes.
- Batch 11: the app-owned adapter registry exposes typed descriptors for the actual dispatch capabilities. The only registered managed inference vertical remains `llama.cpp-cli` / GGUF / `text_generation`; no new runtime adapter or artifact was fabricated.
- Batch 12: Desktop consumes the generic model inventory API contract, renders compatible-but-not-installable candidates, and gates Install per candidate on its own installability and adapter facts. Installed, Active and Ready are populated from exact lifecycle identity evidence rather than inferred from compatibility.
- Batch 13: a source-level acceptance matrix and real-host validation runbook were added. Existing opt-in real-model and lifecycle suites remain the evidence path for actual execution and managed installation.

Source commits:
- `8f46904387eb560b755cc816cee0511a3554059e` — generic Safetensors/ONNX inventory discovery.
- `bd65a053069a47ada90bcbf953fb84c84d8bc628` — retain compatible non-installable candidates.
- `6029363df7a19e2e333e336dd017dddd3f5ae763` — candidate-specific installability and Desktop status rendering.
- `8c6cc8a3b2e734d3e9e4df6fd8df2ac9a3d6a659` — typed adapter capability descriptors.
- `2dbf88dcdad254c49911710262539a4ed82d0f20` — generic Desktop inventory service and candidate workflow.
- `6051db67ff7cffdb5e8ec0f009eebfa318d9cc55`, `69f0514c911fb4a935e0a6da92df8cd073b53ec6`, `a19d7c7a5d5447a9dccde8dd65d2b1c2eaf15645` — inventory and compatibility regression tests.
- `04ea8bf80e300c39b464aa5baef95061b9366585`, `194c3582c3269337e0d488c4d4b2ad69aee01f70` — normalized inspection states and precise package blockers.
- `35cc2848c7106b302876454f04e80a9662e78248`, `779cba01fd9eba0706814cf9b8cbb56946598ce3` — acceptance matrix and exact managed lifecycle-state reporting.

Operational limitations remain explicit:
- `desktop/macos/Runner/runtime-acquisition-config.json` is `{}`.
- The official llama.cpp source catalog is discovery-only and does not authorize installation.
- No signed immutable, host-targeted install candidate with verified dependency closure and probe policy is currently configured.
- Safetensors has metadata inspection but no managed inference adapter; ONNX has no registered graph inspector or adapter.
- The existing real-model smoke test exercises download and generation with a separately configured llama.cpp executable; it does not prove the managed signed install → activation → model-specific readiness chain.

**Validation:** pending developer-local execution. No tests, formatter, analyzer, real install, activation or model inference result is claimed for this implementation revision. Batch 13 remains open until the managed-runtime acceptance path is exercised with a real signed package on the target host.
 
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

Source commits:
- `2898fe7d4862d981493f83692f6374d6d133f1c6` — remove model/task selector and retain Downloaded Models handoff.
- `89a512a4a11d07d79ddcb5bb63de9733961e1ceb` — add Discovery Runtime empty state and navigation action.
- `1cddfc8d6885eaad55ea2fab9f1227cd8e6ae755` — add empty-state widget regression.
- `2856118ffc6edf7d5d39ad90c6494161ec68549c` — preserve local-import handoff and automatically check compatibility when trusted task metadata exists.
- `4214b2313606ce32e197d580762ca8d525527739` — cover missing task metadata and keep compatibility discovery disabled without it.

**Validation:** no local Dart formatting, Flutter tests, analyzer or manual UI verification has been run for these commits. Previous local test results predate this revision and do not validate it. Developer-local validation and visual review are pending; Batches 09–13 remain blocked pending explicit UI approval.

---

# UMRMP Batches 09–13 — Implementation Contract & UI-First Approval Gate

**Status:** UI PREVIEW APPROVED; BATCH 09–12 SOURCE IMPLEMENTATION COMMITTED; LOCAL VALIDATION PENDING; BATCH 13 OPERATIONAL E2E OPEN  
**Planning baseline:** `main` at `83f88c1265c4934cc55dfc2e32401d95cb3e6f82` (2026-11-23)  
**Execution rule:** Build and present the Desktop UI preview first. Do not begin Batch 09–13 backend/operational implementation until the developer has reviewed and explicitly approved the UI flow.

## 1. Non-negotiable execution order

1. Re-read `MYAGENT_PROJECT_RULES.md`, `MYAGENT_PROJECT_CONTEXT_UPDATED.md`, `docs/00_PROJECT_CONTEXT.md`, the current UMRMP audit/checklist, ADRs and the exact source files on the current `main`.
2. Refresh the source audit against the then-current `main`; the older audit document may describe an earlier baseline and must not be treated as current evidence without revalidation.
3. **UI Preview Gate (must happen before Batch 09):** implement the model-scoped UI flow described below using the current real API/state contracts where available. Where a backend capability does not yet exist, show an explicitly labeled preview/proposed state; do not fake successful installation, compatibility, health, activation or readiness.
4. Present the UI flow and its navigation, states, disabled/enabled actions, reasons and failure paths to the developer. Stop and obtain explicit approval or requested revisions.
5. Only after approval, implement Batches 09, 10, 11, 12 and 13 in order. Each batch is bounded, source-reviewed, tested by source-level regression additions, committed on `main`, and handed over for developer-local validation.
6. Do not proceed to the next batch if the current batch's source review or required local validation has unresolved failures, unless the developer explicitly authorizes a documented exception.
7. Never claim local tests were run by the assistant. Record developer-reported commands/results separately from source-level checks.

## 2. UI Preview Gate — first deliverable

### User journey to demonstrate

From **Downloaded Models**, every discovered/downloaded/imported model must expose a consistent **Find Compatible Engine** action, with model identity and inspection context preserved.

The review surface, hosted under **System & Inference Engines**, must make the following distinct states visible and must not conflate them:

- **Detected:** model/package is present in the managed inventory; inspection may still be pending.
- **Inspected:** format, package shape, architecture and task evidence are shown, including unknown/missing fields.
- **Compatible:** an engine's declared capabilities match the model and host; this alone does not mean it can be installed.
- **Installable:** a compatible, trusted, host-targeted immutable package and required installation inputs are available.
- **Installed:** exact runtime identity/version and installation location are recorded.
- **Active:** runtime activation and active identity are confirmed.
- **Ready for Inference:** model-specific health/capability checks and inference dispatch evidence pass.

### Required UI states and actions

- Model inspection summary: detected files/package layout, format, architecture, task, required capabilities, hardware/OS constraints and evidence provenance.
- Compatible engine list: ranked candidates, exact engine identity/version/target, compatibility reasons and unsupported/missing capability reasons.
- Candidate details: installed vs not installed; installable vs not installable; trusted source status; signed manifest/artifact status; prerequisites; download size only when sourced; and explicit reason when any field/action is unavailable.
- Actions: **Review compatibility**, **View engine details**, **Download & Install**, **Activate**, **Health Check**, **Rollback** (only when applicable), and **Open model / Run inference** only when the corresponding real contract is satisfied.
- Progress and terminal states: queued/downloading/verifying/installing/probing/activating/succeeded/failed/interrupted, with operation identity and actionable error detail when supported by the real backend.
- Empty/negative paths: no compatible engine, compatible but not installable, unsupported model format/task, missing task metadata, untrusted/expired/replayed candidate, unsupported host target, missing prerequisite, install failure, probe failure, activation failure and interrupted operation.
- Keep the page separation invariant: hardware facts/tuning stay in **Hardware & Model Tuning**; runtime discovery/review/download/install/activation/health/rollback stay in **System & Inference Engines**; model inventory remains in **Downloaded Models**.
- Download/import handoffs that require runtime work must open **System & Inference Engines** with the selected model context.

### UI approval evidence

Before backend implementation starts, provide:
- screenshots or a runnable UI preview for the primary journey and important negative states;
- a field/action-to-existing-API mapping, identifying every proposed UI-only placeholder;
- a short explicit list of behaviors that are not yet operational;
- confirmation that no success/readiness state is fabricated.

**Gate:** developer's explicit approval is required. A request for changes returns to this UI gate; Batch 09 remains blocked.

## 3. Batch 09 — Generic Model Inventory & Package Inspector

**Goal:** remove GGUF-only assumptions from the model inventory and represent model packages safely across supported formats.

Work areas to re-inspect on current `main` before editing:
- `backend/api/native_inference.py` (currently known broader flow still includes `list_managed_gguf_models()`);
- `backend/agent/inference/model_format_inspectors.py` and model-inspection abstractions;
- package/local-folder/local-package discovery and their API schemas;
- composition/registration points and focused Backend tests;
- Desktop model inventory DTOs and Downloaded Models presentation contracts.

Required work:
1. Replace suffix-hardcoded inventory selection with a registry of explicitly registered inspectors and supported package handlers.
2. Distinguish single-file artifacts from multi-file model packages; represent package roots, shard/index/config/tokenizer/weight files without treating an arbitrary directory as a runnable artifact.
3. Add bounded, safe inspection for each format only where a real parser/inspector exists; enforce approved roots, symlink/path containment, file-count/size/depth limits and deterministic diagnostics.
4. Register real inspectors through application composition; do not infer support from file extension alone.
5. Preserve unsupported/ambiguous/partial package states with explicit reason codes; do not mark them compatible or runnable.
6. Add regression tests for GGUF, Safetensors, ONNX, Diffusers and other formats only to the extent their actual inspector/package contract exists. An unimplemented format must remain explicitly unsupported.
7. Ensure manually imported `local_folder` and `local_package` inventory entries enter the same safe discovery path without mutating user files.

**Exit criteria:** generic inventory contract, package-aware inspection, explicit unsupported outcomes, focused regression tests and no fabricated format support.

## 4. Batch 10 — Runtime Recommendation & Compatibility Resolver

**Goal:** present every actually compatible runtime candidate, independently of whether that candidate can currently be installed.

Work areas to re-inspect:
- `backend/agent/inference/model_runtime_compatibility.py`;
- `backend/agent/inference/runtime_consent_provider.py`;
- runtime capability profiles, trusted catalog/provider and host target detection;
- compatibility API schemas/endpoints and tests;
- Desktop compatibility DTOs and candidate-review presentation.

Required work:
1. Build model requirements from trusted model metadata and registered inspectors; require explicit task selection when task evidence is absent or ambiguous.
2. Resolve candidates against exact OS, CPU architecture, accelerator/backend, ABI, model format, architecture, task and declared capabilities.
3. Return **Compatible**, **Installable**, **Installed**, **Active** and **Ready** as separate facts/states.
4. Do not hide a compatible candidate merely because it is not installable. Include it with a precise non-installable reason (for example missing signed package, trust root, target artifact, probe policy or prerequisite).
5. Rank only evidence-backed candidates; expose the reasons for ranking and incompatibility.
6. Keep candidate trust and installability bound to the exact signed candidate/version/host target; discovery catalogs alone must never imply installability.
7. Return structured reasons for unsupported format/task, missing metadata, host mismatch, absent capability and missing trust/acquisition inputs.

**Exit criteria:** all compatible candidates visible with truthful installability and lifecycle distinctions; exact host/model constraints; tests for positive, negative and ambiguous cases.

## 5. Batch 11 — Runtime Adapter & Lifecycle Integration

**Goal:** integrate real engine-specific adapters without merging distinct runtime ownership or trust boundaries.

Known source baseline (must be reverified):
- Managed UMRMP adapter registration currently includes `llama.cpp-cli` for GGUF text generation.
- Bundled `llama.cpp`, managed `llama.cpp-cli`, external Ollama daemon and `mlxgen_mlx` are distinct paths.
- Safetensors inspector presence is not evidence of a Safetensors inference adapter.
- ONNX Runtime, MLC LLM, whisper.cpp and video runtime must not be described as managed/installable unless real package, adapter and lifecycle evidence is implemented.

Work areas to re-inspect:
- `backend/agent/inference/runtime_inference_adapters.py`;
- `backend/agent/inference/official_runtime_catalog.py`;
- `backend/agent/inference/runtime_source_catalog.json`;
- managed runtime provider/installer/registry/operation manager/activation/probe/recovery modules;
- adapter composition, signed catalog schemas, platform-specific packaging and focused tests.

Required work:
1. Define a typed adapter contract for model capability matching, runtime identity/version/target, package acquisition metadata, install, health/capability probe, activation, inference dispatch and rollback/recovery where that engine truly supports those operations.
2. Implement/register one engine vertical at a time only when its genuine immutable artifacts, signed manifest/trust inputs, dependency closure, probe policy and host support are available.
3. Preserve separate lifecycle boundaries for bundled engines, managed runtimes, external daemons and specialty providers. Do not relabel one as another.
4. Reuse the existing fail-closed signature, freshness/replay, hash, path-containment, dependency-closure, consent, operation-state, activation, rollback and recovery controls; extend them only through reviewed contracts.
5. If a runtime can only be discovered externally (for example a running Ollama daemon), report it as externally managed and do not offer UMRMP install/rollback controls that do not exist.
6. Do not invent release URLs, versions, hashes, signing keys, signatures, manifests, probes, dependency metadata or adapter support.
7. Make interrupted operations and restart behavior explicit; do not claim auto-resume if the implementation only marks an operation interrupted/failed.

**Exit criteria:** each registered adapter has real source/artifact/trust and lifecycle evidence plus tests; unsupported engines remain honestly unavailable.

## 6. Batch 12 — Model-to-Runtime Desktop Workflow

**Goal:** connect every supported Downloaded Models entry to the model-scoped compatibility and runtime lifecycle journey.

Work areas:
- `desktop/lib/screens/native_inference_screen.dart`;
- Desktop API client/DTOs/state management for model inspection, compatibility, operation progress and runtime lifecycle;
- focused widget/service tests and navigation/handoff tests.

Required work:
1. Replace per-format special-case gaps with one model-scoped action for every inventory entry; unsupported entries still show the action and a reasoned result.
2. Preserve selected model/package identity through navigation to System & Inference Engines.
3. Render candidate compatibility and installability independently, including exact engine/version/host target and reasons.
4. Bind Download & Install, Activate, Health Check and Rollback to real Backend operations and operation IDs; disable actions when prerequisites are absent.
5. Show progress, terminal outcomes, interrupted operations and recovery affordances without optimistic success.
6. Keep Hardware & Model Tuning free of runtime management; keep System & Inference Engines free of hardware tuning controls.
7. Do not expose Run Inference or Ready for Inference until the actual model-specific adapter dispatch and required health/capability checks succeed.

**Exit criteria:** consistent end-to-end UI for every inventory item, with truthful unsupported/failure states and focused Desktop tests.

## 7. Batch 13 — End-to-End Acceptance & Closure

**Goal:** prove the model → inspection → compatible runtime → trusted installation → activation → health → inference chain with real evidence.

Required work:
1. Build an acceptance matrix across each actually supported model format, task, runtime adapter and host target.
2. Cover positive paths and negative/security paths: unsupported package, ambiguous task, host mismatch, untrusted/replayed/expired candidate, hash mismatch, unsafe archive/path, missing dependency, install failure, probe failure, activation failure, rollback and interrupted/restart recovery.
3. Verify real signed immutable runtime artifacts and exact dependency closure; mocks/fixtures are unit tests, not operational acceptance.
4. Verify the exact selected model is dispatched through its matching adapter and real inference output is returned; no neighboring or placeholder model can satisfy the test.
5. Record host/OS/architecture, model and runtime identities/versions, artifact/manifest digests, trust domain, commands, operation IDs and raw developer-local test outcomes.
6. Update the relevant protocol/roadmap/desktop docs, ADRs if needed, Validation Log, Changelog and both project context files only with evidence actually obtained.
7. Keep unrelated release gates (including ADR-104 Darwin production memory isolation and ADR-105 Windows Job Object acceptance) distinct; do not silently mark them closed.

**Exit criteria:** supported verticals pass the acceptance matrix on the relevant local host(s); unsupported verticals are explicitly listed with blockers; all evidence and remaining release gates are documented. Batch 13 cannot be declared complete from unit tests alone.

## 8. Progress ledger — preserve exact stopping point

| Item | State | Evidence / stopping point |
|---|---|---|
| Source audit before this plan | Focused audit performed; refresh required | Prior review identified generic inventory, compatibility visibility, adapter and UI integration gaps. Re-read current source before implementation. |
| UI Preview Gate | DEVELOPER APPROVED | UI implementation commits `23e7a05`, `f28e3a1`, `bf8efb1`, `fb7956e`, `a678c36`, `031ad2b`; developer must run local formatting/tests/analyzer and review the actual UI before explicit approval. |
| Batch 09 | SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING | Generic inventory/package inspection not yet implemented as this plan defines. |
| Batch 10 | SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING | Compatible vs installable vs installed/active/ready distinction not yet complete. |
| Batch 11 | ADAPTER CONTRACT SOURCE IMPLEMENTED; NO NEW INSTALLABLE ENGINE ARTIFACT; LOCAL VALIDATION PENDING | Only the currently evidenced engine vertical(s) may be treated as implemented; additional engines require real adapter/artifact evidence. |
| Batch 12 | DESKTOP SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING | Uniform model-scoped workflow across all Downloaded Models entries not yet complete. |
| Batch 13 | ACCEPTANCE MATRIX ADDED; REAL MANAGED INSTALL/ACTIVATION E2E OPEN | Real end-to-end acceptance not established. |

**Last known repository point:** `main` = `83f88c1265c4934cc55dfc2e32401d95cb3e6f82`. No implementation files were changed while recording this plan. Re-fetch `main` before every write and update this ledger with exact commit SHA, changed paths, local commands/results supplied by the developer, and remaining blockers.

## 9. Global invariants

- Repository source and validation evidence outrank docs, conversation memory and assumptions.
- All source work is performed on `main` in bounded commits; the developer runs local tests.
- Never run destructive cleanup/reset/stash/stage/commit operations on user-local data under `backend/data/` or `../data/`.
- Never fabricate URLs, immutable artifacts, hashes, keys, signatures, manifests, trust roots, probes, compatibility or readiness.
- Installed is not Active; Active is not Ready; Compatible is not Installable.
- A format inspector is not an inference adapter. A catalog row is not a trusted installable package. A discovered daemon is not a UMRMP-managed installation.
- Every implementation claim must identify source evidence and validation status. Unknown means unknown, not supported.


## 12. UI Preview refinement — remove the redundant model selector (2026-11-23)

The developer requested removal of the standalone **Select a model** card from System & Inference Engines. This is the accepted navigation contract for the UI Preview Gate:

- Model selection occurs only in **Downloaded Models**, through the exact model card's **Install inference engine** action. That action carries model identity and available trusted task metadata to System & Inference Engines.
- System & Inference Engines must not duplicate this action with a model dropdown or manually editable task field.
- Discovery Runtime is the first workflow section. When no model context is present, show an empty state and an **Open Downloaded Models** action; do not show a second selector.
- When task metadata is absent or ambiguous, keep compatibility discovery disabled and explain that reliable task evidence is missing. Do not ask the user to invent a task identifier.
- Keep the sequence visually ordered: Discovery Runtime → exact candidate **Review & approve installation** (only after Install returns candidates) → installed-runtime lifecycle/status and Bundled Inference Engines.
- Installation progress and all install/activation state remain backed by existing operation and inventory data; no optimistic success or trust bypass is allowed.

Source commits: `2898fe7d4862d981493f83692f6374d6d133f1c6`, `89a512a4a11d07d79ddcb5bb63de9733961e1ceb`, `1cddfc8d6885eaad55ea2fab9f1227cd8e6ae755`.


Local-import handoff is also preserved: when exactly one imported model is identified, its model identity is carried into Discovery Runtime and compatibility is checked automatically only when the imported metadata contains a task.

**Gate remains open:** local formatter, focused Flutter tests, targeted analyzer and manual UI review are pending. Do not start Batch 09–13 until the developer explicitly approves the revised UI.


## 10. Developer UI requirements — Downloaded Models → Discovery Runtime

These requirements are part of the UI Preview Gate and take precedence over any generic wording above:

1. Every model card in **Downloaded Models** must show its detected/known inference engine identity. If no corresponding engine is discovered in the app's runtime inventory, the card must show an **Install inference engine** action (the developer described this as “install interface engine”; the intended target is the model's inference engine). Do not silently substitute a generic “Check Runtime” label.
2. Selecting that action navigates to **System & Inference Engines** and carries the exact selected model identity/context into a dedicated **Discovery Runtime** section.
3. **Discovery Runtime** presents the model-recommended engine as an engine card visually consistent with **Bundled Inference Engines** cards, but with a bottom-aligned **Install** action. The card must identify engine name, version/target when actually known, model association, compatibility and trust/installability state, and reasons for any unavailable action. Unknown values must remain unknown.
4. The Install action starts the real download/install operation only when an actual trusted, host-targeted immutable candidate and required security inputs exist. During the operation, show honest stage/progress and terminal success/failure/interrupted states from operation data. Before those backend contracts exist, show a clearly marked non-operational UI preview; clicking a preview control must not claim or simulate a successful install.
5. Discovery Runtime must also provide a user-driven runtime search field and search action. Search results are separate from trusted/installable candidates until verified metadata establishes otherwise. Each result must clearly show whether it is merely discovered, compatible, trusted, installable, already installed or unavailable, and why.
6. A runtime becomes a card in **Bundled Inference Engines** only after it has actually been installed and the app's runtime inventory/registry confirms it. A discovery/search result or download in progress must not be added as installed/bundled.
7. After installation, the engine card appears in **Bundled Inference Engines** (the section's presentation may include installed managed engines as well as app-bundled engines, but must label ownership accurately). Activation, health and readiness remain distinct and must not be inferred from installation.
8. The model card's engine label and action must update from real inventory state: known/discovered engine, installed engine, active engine, or no engine found. If multiple compatible engines exist, the UI must not imply there is only one; present the recommended candidate and a way to inspect alternatives.
9. Keep the existing page boundary: model cards and model-specific handoff originate in Downloaded Models; Discovery Runtime/search/install and Bundled Inference Engines remain on System & Inference Engines; Hardware & Model Tuning remains untouched.

### Updated UI gate acceptance checklist
- [ ] Downloaded Models cards display the engine identity/status for each model.
- [ ] Missing engine produces the exact per-card **Install inference engine** action.
- [ ] Action opens System & Inference Engines and preserves selected model context.
- [ ] Dedicated Discovery Runtime section shows a Bundled-Inference-Engine-style card with bottom Install action.
- [ ] Runtime search is available inside Discovery Runtime and distinguishes search discovery from trusted installability.
- [ ] Real operation progress and failure states are shown only from actual operation data; otherwise UI is explicitly preview-only.
- [ ] Installed engine appears in Bundled Inference Engines only after confirmed installation/inventory reconciliation.
- [ ] Engine ownership and Installed/Active/Healthy/Ready states are individually labeled.


## 11. UI Preview source implementation — 2026-11-23 (NOT YET VALIDATED OR APPROVED)

The first UI Preview source slice is committed on `main`. It is not Batch 09 and does not enable global runtime-catalog discovery or invent an install source.

### Implemented source behavior
- Downloaded Models cards now display an inference-engine label based only on evidence already present in the inventory: known specialty MLX-Gen flow, known external Ollama source, explicit runtime identity if present, auxiliary projector, or **Not discovered**. Unknown engine identity is not inferred from file extension.
- Model cards without a discovered engine expose **Install inference engine** and navigate to System & Inference Engines with the exact model ID/task context. Runtime model selection now includes all unique non-projector Downloaded Models entries, not only the managed GGUF inventory.
- System & Inference Engines now contains a **Discovery Runtime** section. It displays model-scoped compatibility candidates returned by the existing compatibility API as cards with a bottom **Install** action. That action enters the existing exact signed-candidate review/consent flow; explicit consent remains required before the tracked download/install operation begins.
- Discovery Runtime includes a runtime search field that filters the compatibility candidates currently returned for the selected model. **A global upstream runtime-catalog search endpoint is not connected**; the UI says so explicitly and does not manufacture results.
- Existing operation progress/cancellation and exact candidate consent UI are reused. Installed runtime cards are shown under the Bundled Inference Engines section only from the actual installed-runtime inventory; ACTIVE and INSTALLED remain distinct and neither label asserts model readiness.
- Added focused widget tests for candidate display, local filtering, install gating when the adapter is unavailable, and the no-candidate state.

### Source commits
- `23e7a05ad457ee765985939841a71118a266c6fb` — Discovery Runtime widget.
- `f28e3a16b54213a99e959aae35850fba60f2f68b` — Downloaded Models handoff and System page integration.
- `bf8efb14d799dd19bdd623062546b7e0a916fc3e` — Discovery Runtime widget tests.
- `fb7956e74f251cac70da5acd72f3403d46a96481` — installed managed-runtime cards in engine inventory.
- `a678c36f09d5d7fd8ce67da37879433084115acd` — pass installed runtime inventory and active identity to engine section.
- `031ad2b7b01bfea463ed51b856065fa2520632fd` — unique all-model runtime selector.
- `7d9aab37678edb07da017c4422a30a91d1c5faa0` — require exact runtime ID/version match before displaying ACTIVE.
- `e2b2b34e471a698bd74f889a3a6868f808dd7e8b` — simplify task-label rendering in Discovery Runtime.

### Validation and approval still required
- No Flutter/Dart command has been executed by the assistant; local validation is **PENDING**.
- From `desktop/`, format the four changed Dart files, then run the focused Discovery Runtime widget test together with the existing tuning and inference service suites, and run Flutter analyze on the three changed screen/widget source files.
- Manually verify: model-card engine label and handoff; selected model persistence; missing-task behavior; candidate card/install enablement; exact consent then progress flow; installed runtime card appears only after inventory confirmation; active vs installed labels; empty/error/search states; page separation.
- Developer UI approval is **PENDING**. Batch 09–13 backend/operational work remains BLOCKED until explicit approval.

### Known non-operational UI-preview boundary
- Runtime search currently filters model-scoped compatibility candidates; global catalog-wide engine search is not connected.
- Candidate Install CTA can proceed only when the existing compatibility API reports installable and a registered inference adapter; the existing signed candidate review/consent flow remains authoritative.
- The current bundled build manifest reports the listed engines as not packaged/unverified. This UI does not change those facts or enable runtime downloads by itself.


## 2026-11-24 — Local AI Setup T1: Unified Model Inventory source slice (LOCAL VALIDATION PENDING)

The first task of GitHub issue #339 is source-implemented on `main`:
- Added the typed source-aware inventory contract and deterministic identity normalization for Hugging Face, Ollama and legacy/local-file entries.
- Hugging Face identity is bound to the completed package manifest's repository and immutable revision; per-file package entries retain a package-relative artifact identity.
- Ollama identity is based on its exact daemon model name/tag and includes the provider-reported digest only when it has valid SHA-256 syntax. Ollama models remain stored/owned by the external daemon.
- Added `GET /api/v1/native-inference/models/inventory`, which combines managed inventory and local Ollama discovery. Ollama unavailability is represented independently and does not suppress the managed inventory.
- Existing `/models` and `/ollama/models` endpoints remain backward compatible. Compatibility, Downloaded Models handoff and Desktop migration are explicitly deferred to T2/T3.

Files:
- `backend/agent/inference/model_inventory.py`
- `backend/api/native_inference.py`
- `backend/tests/test_model_inventory.py`
- `backend/tests/test_model_inventory_api.py`
- `docs/protocols/UNIFIED_MODEL_INVENTORY_CONTRACT.md`
- `docs/protocols/LOCAL_AI_SETUP_AND_MODEL_LIFECYCLE.md`

**Status:** T1 accepted for the unified inventory contract/read-only aggregate endpoint after developer-local validation on corrected `main`: Ruff clean, 89/89 focused/regression tests passed, targeted compileall and `git diff --check` completed without diagnostics. This does not close the broader UMRMP Batch 09 package-inspector scope or downstream runtime integration.

## 2026-11-24 — Local AI Setup T1 acceptance evidence

T1 — Unified Model Inventory Contract has passed developer-local validation on corrected `main`: targeted Ruff clean, 89/89 focused/regression Backend tests passed, targeted compileall and `git diff --check` completed without diagnostics. The exact commands and tested pull base are recorded in `docs/history/VALIDATION_LOG.md`. This closes only T1's inventory-contract scope; it does not change the separate Batch 09–13 progress states or imply runtime package inspection, compatibility, installability, activation, readiness, Desktop E2E or real inference. T2 remains the next task in issue #339 and requires a fresh repository/context/source inspection before implementation.


## 2026-11-24 — T2 Install engine entry flow (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

Scope completed in source:
- [x] Resolve Runtime Discovery selections through the canonical Unified Model Inventory instead of the legacy managed-GGUF-only list.
- [x] Preserve Hugging Face repository identity, immutable revision, package-relative artifact ID and canonical task.
- [x] Preserve Ollama daemon model name, source kind and provider-reported digest when syntactically valid; do not invent a task or managed filesystem path.
- [x] Refresh Ollama installed-model inventory during Downloaded Models initialization and manual inventory refresh.
- [x] Reject stale model references, ambiguous revision/artifact matches and task conflicts with explicit API codes.
- [x] Report unavailable Ollama daemon separately from stale/missing model identity.
- [x] Keep unknown/incomplete model metadata in an unknown state while allowing read-only Runtime Discovery.
- [ ] Developer-local Backend Ruff, focused unittest, compileall and diff-check.
- [ ] Developer-local Flutter formatting, focused service tests and targeted analyzer.

**Boundary:** T2 wires model selection into Runtime Discovery only. Compatibility-backed recommendations remain T3; this does not authorize or perform Runtime installation, activation or inference. Exact validation commands are in `docs/history/VALIDATION_LOG.md`.
