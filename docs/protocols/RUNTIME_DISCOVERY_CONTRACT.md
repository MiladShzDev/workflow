## 2026-11-28 — OpenVINO wheelhouse acquisition deadline adjustment (FOCUSED LOCAL VALIDATION PASS; LIVE RETRY PENDING)

The total acquisition deadline is 300 seconds, increased from 120 seconds after a real PyPI acquisition attempt exceeded the previous global limit while the large OpenVINO wheel was still downloading. The default per-request HTTP timeout remains 30 seconds and its constructor bound is unchanged. Timeout remains fail-closed: private staging is removed and no partial wheelhouse is published. Regression tests cover the five-minute bound and timeout cleanup.

Developer-reported local validation on `ff448e17208141fd7f15047cc68163dd5295c746`: 36/36 focused tests passed, targeted Ruff passed, compileall and `git diff --check` completed without diagnostics. A live acquisition retry with the new deadline has not yet been performed. Batch 4B remains OPEN; no new successful acquisition or installation is claimed.

## OpenVINO PyPI update check

Authenticated endpoint:

`GET /api/v1/native-inference/runtime-discovery/openvino/pypi/updates`

The endpoint is supported on macOS arm64 CPU and queries the official PyPI JSON API for the latest stable versions of exactly:
- `openvino`
- `openvino-genai`
- `openvino-tokenizers`

For each package, the response includes the installed version (when uniquely resolved from the managed Runtime Registry), latest stable PyPI version, earliest valid upload timestamp among that release's files, and nullable `update_available`. Version ordering uses PEP 440; release dates are informational and never determine whether an update exists. If no unique installed Runtime record exists, the installed version and comparison remain unknown rather than being inferred from the Backend interpreter or an acquired wheelhouse.

The response identifies `pypi.org` as its metadata source. Project identity, stable version syntax, response size and non-redirected HTTPS response are validated. This endpoint is read-only: it does not download, install, activate or mutate Runtime state. It introduces no signing, manifest, publisher authentication or replay mechanism.

**Focused validation: PASS.** Developer-reported local validation on `main` at `bac33b13676172af68aaea579adefa2e1b821f46`: 42/42 focused tests, targeted Ruff, compileall, root diff-check and commit check passed. See `docs/history/VALIDATION_LOG.md`. This is not installation or operational acceptance.

## 17. OpenVINO wheelhouse acquisition — focused validation status (2026-11-27)

Batch 4B1 is closed after developer-reported local macOS validation on `main` at `7fa52b61c9827a337c6d4a9608f0784d6b8ad4f9`: 46 focused unittest cases passed across acquisition, acquisition API, recursive resolver, wheelhouse contract and Runtime Discovery API; targeted Ruff, compileall, `git diff --check` and `git show --check` also passed. See `docs/history/VALIDATION_LOG.md` for the exact commands and evidence provenance.

This is source-level validation only. PyPI metadata digest matching is not publisher authentication. The acquired wheelhouse remains metadata-only trust and non-installable; no virtualenv, pip install, Runtime registration, activation or inference is part of this batch. The wider Batch 4B remains open pending genuine signed candidate/trust/replay material and subsequent authorized lifecycle integration.
## 2026-11-27 — OpenVINO PyPI wheelhouse acquisition (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

### Authenticated acquisition API

`POST /api/v1/native-inference/runtime-discovery/openvino/pypi/acquire` accepts a JSON body with:
- `consent`: explicit boolean `true`;
- `review_fingerprint`: the 64-character `wheelhouse_fingerprint` returned by the current `GET /openvino/pypi/review` response.

Before download, Backend remeasures the host/CPython tuple, resolves the exact PyPI release set again, and constant-time compares its fingerprint with the submitted review. A stale or malformed review is rejected before acquisition. The request cannot select a URL, package, version, Python interpreter or target.

### Download and byte-verification contract

`OpenVinoWheelhouseAcquirer` revalidates the complete immutable dependency graph and fingerprint, then:
- accepts only exact HTTPS artifact URLs on `files.pythonhosted.org`, with no userinfo, non-default port, query, fragment or path/filename mismatch;
- disables redirects and environment proxy inheritance; only a direct HTTP 200 response at the exact reviewed URL is accepted;
- requires identity content encoding and exact declared `Content-Length` when present;
- streams raw response bytes and computes SHA-256 over the received bytes (not the metadata JSON);
- requires exact byte count and digest equality for every wheel;
- enforces 256 MiB per wheel, 1 GiB aggregate and a 300-second total acquisition deadline (the per-request HTTP timeout remains 30 seconds by default);
- writes mode-restricted files in a private staging directory and publishes the fingerprint directory only after every wheel and the verification record are durable; failed staging is removed.

The response and persisted `verification.json` record identify the result as `verified_against_pypi_release_metadata`. This proves only that downloaded bytes match the digest returned by the PyPI metadata resolver. It is not a publisher signature, an independent trust root, a signed MYAGENT Candidate, or install authorization.

### Lifecycle boundary

The acquired wheelhouse remains quarantine data:
`trust_status=pypi_release_metadata_only`, `publisher_identity_verified=false`, `signed_candidate_bound=false`, `installable=false`, `installation_status=not_installed`. The API does not create a virtual environment, invoke pip, import a wheel, publish a Runtime Registry record, activate a Runtime or enable inference.

Batch 4B1 source implementation and focused acquisition/API regressions are committed; local validation is pending. The next steps require a genuine release-owned signed candidate and configured trust/replay inputs before the existing authorization boundary can be reused for environment creation and offline installation. The current generic Manifest v2 installer remains ZIP/TAR.GZ-only. No parallel unsigned wheel installer is permitted.

---## 2026-11-28 — OpenVINO PyPI metadata response bound (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The recursive resolver now permits up to 8 MiB per individual PyPI JSON metadata response. The cap is still enforced against both a declared `Content-Length` and the cumulative streamed response bytes before JSON parsing. This accommodates the full NumPy project index response observed at 3,785,289 bytes while retaining a finite per-response memory bound. The 8 MiB limit is specific to this OpenVINO resolver; it does not change other PyPI consumers.

Regression coverage accepts a dependency-index response above the former 2 MiB ceiling and rejects a response above 8 MiB. Local unittest, Ruff, compileall and root diff validation remain pending.

## 2026-11-27 — OpenVINO Wheelhouse Contract and bounded recursive resolver / Batch 4A (FOCUSED LOCAL VALIDATION PASS; BATCH 4A CLOSED)

`agent.inference.openvino_pypi_acquisition` resolves the three pinned roots (OpenVINO 2026.4.1, GenAI 2026.4.1.0 and Tokenizers 2026.4.1.0) plus their active transitive PEP 508 dependencies for the measured CPython 3.11–3.14 / macOS arm64 target. The API passes the measured interpreter implementation, and both release-level and per-wheel `Requires-Python` constraints are enforced. It reads only bounded PyPI JSON metadata from the exact `pypi.org` origin and accepts only non-yanked binary wheels from `files.pythonhosted.org`. Wheel selection uses target CPython/macOS arm64 compatibility tags; source distributions are never candidates.

The resolver evaluates environment markers for the target, combines all version constraints before selecting a dependency, and chooses the highest stable compatible candidate from a bounded release window. Limits are 128 total packages, 512 metadata requests (including the pinned root), 32 candidate releases per dependency, 8 MiB for pinned root-release and dependency version-release metadata, 16 MiB for dependency PEP 691 Simple Index responses, 16,384 Simple Index files, 2,048 candidate versions, 256 MiB per wheel, a 120-second dependency-resolution deadline and the wheelhouse contract's 1 GiB aggregate cap. Direct-reference requirements and active requested extras are rejected; requirements guarded by inactive optional extras are excluded from the base-install dependency closure. It does not backtrack: if a later transitive constraint conflicts with an already selected version, resolution fails closed rather than changing the earlier selection. Missing candidates, ambiguous wheels, malformed metadata, unsupported requirements and incomplete graphs are errors.

Before reporting `dependency_closure_complete=true`, the resolver passes the complete selected graph through `OpenVinoWheelhouseContract.validate`. The contract verifies the exact roots, Python constraints, wheel tags, artifact identity, active dependency edges, version satisfaction, reachability, resource bounds and deterministic wheelhouse fingerprint. The fingerprint is a stable metadata identity checksum only; it is not a signature, publisher proof or install authorization.

Developer-reported local validation on macOS Apple Silicon, source HEAD `f3a0e5d068024cc0eafaa140d6b05024382ed847`: all 38 focused resolver/contract/API tests passed; targeted Ruff reported `All checks passed!`; targeted compileall and `git diff --check` completed without diagnostics; `git show --check` passed on the same HEAD. See [VALIDATION_LOG.md](../history/VALIDATION_LOG.md).

The implementation remains metadata-only: `trust_status=pypi_release_metadata_only`, `installable=false`, and `installation_status=not_installed`. PyPI SHA-256 values are metadata claims; no wheel bytes are downloaded or hashed and no publisher signature/trust root is established. No managed Python environment or installation is created. Batch 4A focused source validation is closed; wheel-byte verification, signed-candidate binding, managed provisioning and installation are deferred to Batch 4B.

The metadata review is exposed by authenticated GET `/api/v1/native-inference/runtime-discovery/openvino/pypi/review`. Backend derives OS, architecture and CPython version from the measured host/runtime; no client-supplied target or Python version is accepted. The endpoint remains read-only and non-installable.

## 2026-11-27 — Initial OpenVINO root-wheel metadata discovery (HISTORICAL; SUPERSEDED BY THE RECURSIVE RESOLVER ABOVE)

The Backend now contains a source-specific, read-only PyPI resolver for the OpenVINO GenAI package set. It admits only the pinned projects/versions openvino==2026.4.1, openvino-genai==2026.4.1.0 and openvino-tokenizers==2026.4.1.0, the exact darwin/arm64 target, and CPython 3.11–3.14. It selects a unique wheel with the matching interpreter/ABI and macosx_11_0_arm64 tag, rejects yanked or ambiguous wheels, requires the exact PyPI JSON metadata origin and files.pythonhosted.org artifact host, and validates bounded size and SHA-256 metadata.

This paragraph records the initial root-only implementation before the recursive resolver above. At that revision the response reported dependency_closure_complete=false. The focused validation evidence below applies only to that earlier resolver/review endpoint source. The current recursive resolver now validates the complete active dependency graph, but remains metadata-only: a PyPI SHA-256 field is not downloaded-byte verification, a publisher signature or MYAGENT trust-root proof. No venv or UMRP installation/activation lifecycle is entered.


Developer-local validation on main commit `35c6ef354d3de17f9ddc1ff777577f70e4d23947`: 27/27 focused Backend tests passed, targeted Ruff reported `All checks passed!`, and targeted compileall completed without diagnostics. This evidence validates the resolver/review endpoint source only. Wheel-byte verification, complete dependency closure, managed installation and Runtime readiness are not established.
---

## 2026-11-27 — Candidate-bound direct-upstream release review (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Backend now exposes `GET /api/v1/native-inference/runtime-discovery/releases/review`. It resolves one exact source-specific host-compatible release asset and returns a deterministic review fingerprint bound to repository, release tag/URL, asset name/URL, target, size and publisher-declared digest metadata. The response explicitly remains `upstream_release_metadata_only`, `installable=false`, and `not_installed`; the fingerprint is an identity checksum, not a signature or proof that an upstream tag is immutable.

The acquisition endpoint now requires explicit consent plus that exact review fingerprint. It resolves the current release again and compares the fingerprint before downloading; changed or missing review identity is rejected, and a stale review cannot start a download. Desktop's service exposes the review request and sends the fingerprint with the explicit acquisition decision.

This slice still downloads only into managed Runtime download storage. It does not create a managed Runtime Registry record, extract/install/activate/probe a Runtime, or enable inference. Local Backend and Flutter validation is pending; do not treat this source commit as accepted.

---

## 2026-11-26 — Typed direct-upstream provenance (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The Backend now defines a frozen `UpstreamRuntimeProvenance` value object for a completed official GitHub asset download. Its schema binds the exact allowlisted repository, release tag and release URL, asset name and URL, target OS/architecture, declared byte size, publisher-provided SHA-256 when available, locally computed artifact SHA-256, digest status and deterministic provenance fingerprint.

Trust semantics are explicit:
- `publisher_digest_status=verified` means the downloaded bytes match a SHA-256 value declared by the upstream release API. It is not a publisher signature or a MYAGENT trust-root verification.
- `publisher_digest_status=not_provided` means only the local artifact SHA-256 is available.
- `trust_status=upstream_release_metadata_only` and `installable=false` are invariant.
- The release tag remains a tag selector; the fingerprint does not prove that the upstream tag cannot be moved.

Before creating the provenance record, the factory re-opens the reported downloaded path, rejects a final-component symlink, checks the opened file is regular and has the declared size, then recomputes SHA-256 and compares it with the download result. A caller-supplied digest field alone is not accepted as byte evidence.

The value object is not accepted by the signed Manifest v2 Registry, consent or installer APIs. It does not synthesize manifest sequence, manifest digest or signed candidate fingerprint fields, and it does not publish a Registry record. Extraction, archive validation, consent integration, installation, activation and readiness remain separate work.

Focused tests and local Ruff/compileall validation are pending developer execution; see `docs/history/VALIDATION_LOG.md`.

---

## 2026-11-26 — Ollama official release acquisition: Windows x64 source slice (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS; OPERATIONAL ACCEPTANCE PENDING)

Added a source-specific Ollama branch to the existing OfficialGitHubRuntimeAcquirer. It admits only the exact official ollama/ollama repository and the standalone ollama-windows-amd64.zip asset for Windows x86_64. The resolver explicitly rejects macOS, Windows ARM64, OllamaSetup.exe, install scripts, and Ollama GPU-variant archives (ROCm/MLX); the download path repeats the same source/target/asset identity checks before writing bytes. The existing bounded download, restricted HTTPS redirect, exact size, local SHA-256 and publisher SHA-256 verification behavior is reused.

The target choice is grounded in the upstream v0.40.18 release asset list and official Windows documentation: the standalone ZIP is the integration/service package, while the EXE is the interactive installer and GPU variants have separate dependency requirements. The supported MYAGENT slice here is Windows x86_64 CPU only; no NVIDIA/AMD/MLX capability is inferred. macOS upstream publishes multiple distinct package forms and no architecture-specific asset identity in the inspected release metadata, so macOS acquisition remains fail-closed pending a separate app-bundle/DMG distribution contract.

**Important boundary:** this commit implements acquisition only. It does not extract or install the archive, create an UMRP candidate, publish an inactive Registry record, activate or probe a Runtime, add a Desktop acquisition action, or prove real inference. runtime_discovery.py continues to advertise only the already-registered llama.cpp Desktop acquisition action. No Runtime is claimed Installed, Active or Ready.

Source commits: d6992b29f8628fb713d651298d7c7cc45f206e70 (source adapter), b103a1e97ad3117964874180fed8d3825cec547c (focused regression tests), 0cfb64f14a39e081336365dec55d8882985e6cf4 (source formatting), 529f20919feada01b4bf91f4a4a00b1765f4fc72 (test formatting), b86c51f3350d369f2c8ebf6ea60667d60610225b (forged GPU-asset rejection test), ce69ddff7cc0181c2e3a57f034bf7faebf829471 (test formatting).

Developer-local Backend validation is pending. Required commands and exact scope are recorded in docs/history/VALIDATION_LOG.md.

---


## 15. T5 — exact trusted Candidate binding

Upstream search results and Extension discovery plans remain read-only discovery records. The only model-scoped Install review source is the signed-catalog compatibility candidate set. Desktop now forwards the selected model's exact source identity to `POST /api/v1/native-inference/runtime-consent/review`; the Backend reuses the T3 source resolver and requires an exact signed candidate identity, immutable artifact metadata, compatible measured target, complete required dependency closure, signed review metadata, signed probe policy and registered inference adapter before creating a review session.

The review response echoes `source_kind`, `model_id`, `revision` and `artifact_id`. Desktop rejects source-identity drift and binds the pending approval UI to the full source selector, including task. Approval still submits only the server-issued review ID and explicit decision; the Backend retains and re-resolves the exact source selector/task, requires the same signed Manifest sequence/digest and candidate identity to remain installable/adapter-backed, then re-fetches/re-verifies the signed manifest and candidate before consuming one-time consent and starting the existing UMRP install operation.

This does not promote Legacy/Homebrew or unverified Extension discovery records into managed candidates. The Extension bridge remains available only for exact-byte publisher-signed descriptors that bind to the independently signed Manifest v2 dependency closure. The default upstream connector currently emits no descriptor signature envelope and the Release descriptor trust configuration is empty, so those records remain non-installable. Ollama daemon-owned payloads remain outside managed UMRP installation.

**Status:** source implementation and regression additions are committed; local validation pending. No trust material, signature, manifest, digest, dependency or readiness evidence is fabricated.

# Universal Runtime Discovery Contract

**Status:** T2 source-aware Downloaded Models handoff validated locally (developer-reported, 2026-11-24); contract remains read-only and separate from UMRMP installation.

## 1. Purpose and separation

Universal Runtime Discovery answers which upstream Runtime projects and package distributions can be inspected.

UMRMP signed candidate review answers which exact, trusted, host-targeted immutable package MYAGENT may install after explicit consent.

These are separate operations. A search result is never an install candidate.

## 2. Current sources

| Source | Role | Current behavior | Trust classification |
|---|---|---|---|
| GitHub public repository search | Broad upstream project discovery | Query-based public repository search, bounded to 20 records | Exact allowlisted repositories are recognized; all others are unverified |
| GitHub exact upstream registry | Known project discovery | App-owned repository identity list for llama.cpp, Ollama, MLX-LM, MLC LLM, whisper.cpp, vLLM, OpenVINO, TensorRT-LLM and SGLang | Repository identity recognized; release artifact is not thereby trusted |
| Homebrew Formula API | Retired from active Runtime Discovery | Not queried by the native-only catalog path; no Homebrew install action is exposed by Runtime Discovery | Not an active Runtime source |
| Hugging Face Hub | Model catalog / model metadata | Existing model download and metadata workflow | Not a universal Runtime binary catalog |
| Ollama Library | Model catalog | Existing Ollama model workflow | Not a universal Runtime binary catalog |

GitHub public repository search has upstream rate limits. Source status is returned separately so partial discovery remains visible.

## 3. Source-aware model handoff

Desktop preserves the selected model's canonical source identity from Downloaded Models:
- source_kind: `hugging_face`, `ollama` or `local_file`;
- model_id: exact provider model/repository identity (not a display label);
- optional immutable/provider revision and package-relative artifact ID;
- task only when present in the canonical inventory.

Backend re-resolves the complete selector against `GET /api/v1/native-inference/models/inventory`. It never trusts a Desktop absolute path or client-supplied model metadata. A selector that resolves to multiple revisions/artifacts is rejected as ambiguous; a missing or changed reference is rejected as stale. An unavailable Ollama daemon is reported as `OLLAMA_DISCOVERY_UNAVAILABLE`, rather than being collapsed into a missing-model response.

The response returns `inventory_id`, source kind, canonical model ID, revision, artifact ID, format, architecture, task, inspection status, size and bounded metadata. GGUF architecture inspection may use the bounded metadata parser only when a managed artifact path is present; Ollama daemon metadata is not treated as a managed file.

Task remains canonical inventory metadata. A client task that conflicts with the inventory is rejected; unknown task remains unknown and does not block upstream Runtime discovery. Unknown/incomplete metadata never becomes a compatibility, installability or readiness claim.

## 4. Result states

- official source: exact repository identity is in the app-owned upstream list, or a Homebrew formula is returned by the official API with exact formula name and homebrew/core tap.
- unverified source: a public GitHub repository matched the search but its publisher is not in the exact allowlist.
- not assessed: model/runtime compatibility has not been established.
- not installable: no registered installer adapter plus trusted signed candidate exists for this discovery record.

The result schema may include descriptive source metadata and stable source URLs. It does not include an executable command to run.

## 5. Installation security boundary

No upstream discovery result may directly:
- download or execute a release asset;
- invoke shell scripts or package-manager commands;
- add a Runtime to the managed registry;
- activate a Runtime or mark a model ready;
- bypass signed immutable manifest verification, artifact digest/signature checks, endpoint allowlists, dependency closure, signed probe policy, replay checkpoint validation or explicit consent.

Installation requires:
1. an app-owned installer adapter for the exact distribution type;
2. a signed, immutable, host-targeted package declaration;
3. verified package digest, provenance and dependency closure;
4. a signed health/capability probe policy;
5. trust-domain and replay validation;
6. a fresh exact candidate review and explicit user consent;
7. installation, activation and readiness as separately reported lifecycle states.

A Homebrew formula version/checksum or a GitHub Release asset is upstream metadata, not a MYAGENT signed manifest.

## 6. Extension policy

Future sources may include official vendor registries, PyPI/Conda, OCI registries, Hugging Face Runtime distributions, custom user-provided repositories and additional package managers. Each source requires:
- a fixed HTTPS origin allowlist and bounded query/response limits;
- explicit source identity and publisher verification rules;
- version and immutable artifact identity;
- distribution-specific dependency/installation semantics;
- no implicit shell execution;
- source-specific tests and failure/rate-limit reporting.

Do not represent Hugging Face model repositories or Ollama model tags as generic Runtime packages. Do not claim that every discovered Runtime supports the current host, model format, architecture or task.

## 7. Current implementation limits

- GitHub public search is broad but rate-limited and can return unrelated/unverified repositories.
- Homebrew formula discovery/installation is retired from the active Runtime Discovery path; native host artifacts are the only eligible distribution type.
- A separate read-only endpoint resolves the latest stable GitHub Release for one exact allowlisted upstream repository and returns bounded asset metadata; arbitrary community repositories are not accepted.
- No universal package-manager installer or generic installer adapter is implemented.
- All upstream discovery results remain non-installable until an exact managed adapter and signed candidate are configured.
- Production managed Runtime installation, activation, rollback, model readiness and inference remain separate acceptance gates.

## 8. API

`GET /api/v1/native-inference/runtime-discovery/search`

Required query parameters:
- `model_id`: canonical source model/repository identity;
- `source_kind`: `hugging_face`, `ollama` or `local_file`.

Optional identity/context parameters:
- `revision`: exact canonical source revision/digest (up to 71 characters, including the `sha256:` prefix plus 64 hexadecimal digits used by Ollama);
- `artifact_id`: exact package-relative artifact identity;
- `task`: assertion that must exactly match the canonical inventory task;
- `q`: bounded Runtime search query;
- `limit`: 1–30 (defaults to 30 so the complete curated catalog is returned).

Authentication: local Desktop client token.

The response includes source-aware `model_context`, results, source_status and an explicit read-only installation_policy. The endpoint accepts no path, package URL, command, metadata override or install decision. Stale references return 404, ambiguous source identities and task conflicts return 409, and an unavailable selected Ollama provider returns 503.


## 9. Focused Backend validation evidence (2026-11-24)

Developer-reported checks on the current `main` baseline: targeted Ruff passed for the Runtime Discovery service/API and associated files; `tests.test_runtime_discovery` plus `tests.test_runtime_discovery_api` passed **10/10**; targeted compileall completed without diagnostics. This validates the bounded read-only discovery implementation only. It does not validate release-asset resolution, any installer adapter, signed package acquisition, managed lifecycle or inference.


## 9. Latest stable GitHub Release metadata endpoint (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

`GET /api/v1/native-inference/runtime-discovery/releases/latest?repository=<exact-official-repository>`

- Repository identity must exactly match the app-owned official upstream allowlist.
- Returns latest stable release identity and at most 50 bounded asset records.
- Asset URLs are retained only for HTTPS github.com paths belonging to that exact repository's release-download endpoint.
- Asset OS/architecture remains `not_assessed`; filenames are not used to infer compatibility.
- Publisher-provided SHA-256 is labeled `publisher_declared_unverified`; MYAGENT has not downloaded or verified the artifact.
- Missing stable release and rate-limit responses are explicit.
- No download, execution, trust promotion, registration, installation, activation or probe is performed.

Local Ruff, unit-test and compileall validation is pending developer execution.


## 2026-11-24 — Fix GitHub Release asset URL userinfo filtering (VALIDATION PENDING)

The developer-reported 14/15 test run exposed that the valid GitHub asset was rejected. HTTPX represents absent URL username/password as empty strings, not `None`; checking `is not None` therefore rejected every ordinary asset URL. The URL validator now rejects non-empty `url.userinfo` instead, while preserving HTTPS/host/repository-path/port/query/fragment checks. The regression fixture now also includes a credential-bearing github.com URL and asserts that only the valid repository asset remains. Ruff, focused unit tests and compileall must be rerun locally.


## 10. Focused validation result — 2026-11-24

Developer-reported local validation on `d7a2cb0ead5d8af9aeb69b79a3e7f96e7ba2980a`:
- Targeted Ruff: **PASS** (`All checks passed!`).
- Runtime Discovery service/API tests: **15/15 PASS**.
- Targeted compileall: **PASS**, no diagnostics.

This closes only the focused Backend validation for the read-only Release metadata endpoint. The endpoint remains metadata-only; artifact download, local digest verification, target assessment, installer adapters, signed package acceptance and managed Runtime lifecycle are not validated or enabled.


## 11. Retired Homebrew installation path

The former Homebrew-core installation adapter was removed from the active Runtime Discovery API and Desktop flow by ADR-118. MYAGENT must not invoke Homebrew or another package manager to install Runtime engines. This historical implementation is no longer a supported installation path; native signed UMRP packages remain the intended managed acquisition route.


## 12. Approved next Runtime adapter targets (2026-11-24)

The next implementation targets are Ollama (`ollama/ollama`), whisper.cpp (`ggml-org/whisper.cpp`), OpenVINO (`openvinotoolkit/openvino`) and MLX-LM (`ml-explore/mlx-lm`). Their repository identities are already recognized by the app-owned official project list. Target selection does not make release assets or package metadata installable.

Each source requires an exact distribution adapter, immutable version/artifact resolution, OS/architecture/ABI/accelerator assessment, dependency policy, signed Manifest v2 mapping, and dedicated inference adapter/probe. The runtime-specific constraints and acceptance gates are specified in `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`. All four must converge on the existing UMRMP consent and managed lifecycle; no parallel installer or direct registry mutation is permitted.

No signed manifest, trust root, replay checkpoint, artifact digest, dependency closure or probe policy is supplied by this target-selection change. Until genuine release-owned trust inputs exist, these targets remain discovery-only or otherwise non-installable through UMRMP.


## 13. T2 — Downloaded Models source-aware handoff (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Runtime Discovery API now resolves the selected model through the canonical Unified Model Inventory instead of the legacy managed-GGUF-only list. Hugging Face entries are selected by exact repository identity plus optional immutable revision/artifact identity. Ollama entries are selected by exact daemon model name and optional provider-reported digest. Desktop sends source kind and canonical task alongside the identity; it refreshes local Ollama inventory when Downloaded Models is refreshed.

Failure behavior is explicit:
- unavailable Ollama daemon: 503 `OLLAMA_DISCOVERY_UNAVAILABLE`;
- missing/stale model identity: 404 `MODEL_REFERENCE_STALE_OR_NOT_FOUND`;
- multiple matching revisions/artifacts: 409 `MODEL_REFERENCE_AMBIGUOUS`;
- client task differing from canonical inventory: 409 `MODEL_TASK_MISMATCH`;
- incomplete task metadata remains `unknown` and still permits read-only Runtime source discovery.

This change does not add compatibility resolution for Ollama, infer a task, create a Runtime candidate, or authorize installation. T3 owns compatibility-backed recommendations. Focused Backend and Desktop local validation is pending developer execution.


## 14. T2 local validation acceptance (2026-11-24)

On source baseline `cb3f35e0384deabe881092f539fd168e27b3eb2d`, developer-reported local checks passed: Desktop formatter (four scoped files, clean dry-run), focused Flutter service tests (**109/109**), targeted Flutter analyzer (**83 info-level findings; zero errors/warnings**), Backend Ruff, focused Runtime Discovery + Model Inventory unittest suite (**30/30**), targeted compileall and repository-root `git diff --check` (both invocations). This accepts only the source-aware model handoff and its failure/identity regressions. Compatibility assessment, trusted candidate binding, installation, activation, readiness and inference remain outside T2 acceptance.


## 10. T3 — compatibility-backed Runtime recommendation

The source-aware handoff is now connected to the signed Runtime compatibility boundary through authenticated `POST /api/v1/native-inference/models/runtime-compatibility`. Desktop submits the exact source kind/model ID/revision/artifact ID and optional task; Backend re-resolves that selector against the unified inventory and resolves only server-owned managed artifact paths. Client paths and client-supplied architecture/format claims are not accepted.

For managed Hugging Face/local-file artifacts, bounded inspection derives model format and architecture; task remains canonical inventory metadata or an explicit task for a local file. The trusted provider supplies candidate profiles only from the current verified signed Manifest v2 catalog and compares them against the measured host target (OS, CPU architecture, backend, ABI). The resolver returns all exact matches and does not invent a best-version ranking. If the verified catalog declares no model-compatibility profiles, the result is `unknown` (`NO_RUNTIME_CANDIDATES`); `incompatible` is reserved for a non-empty profile set where none matches.

The compatibility response adds `recommendation_status`: `compatible`, `incompatible`, `unknown`, or `requirements_incomplete`. Adapter availability and per-candidate installability remain independent. A compatible profile without a registered inference adapter, complete signed review metadata, dependency closure or signed probe policy is not installable. Active/Ready remain separate exact lifecycle checks.

Ollama daemon-owned models return `unknown` for the managed UMRP recommendation path; no local file path or managed runtime compatibility is fabricated. Missing task/inspection evidence returns `requirements_incomplete`; task and architecture are never guessed. Candidate review/install remains gated by the existing model-scoped signed candidate flow.

**T3 implementation status:** source committed on `main`; Backend and Desktop developer-local validation pending. Exact commands and regression coverage are recorded in `docs/history/VALIDATION_LOG.md`.

## T4 — Unified Desktop Discovery (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The Desktop discovery service now composes the existing model-scoped Legacy Runtime Discovery response with the authenticated Runtime Extension descriptor discovery response. The Legacy API remains responsible for source-aware model identity, model context and its existing source-status contract. The Extension API remains responsible for measured-host descriptor requirement/target resolution.

The unified response is a Desktop composition, not a new trust or installation authority:
- Legacy records retain their existing source verification and Homebrew-specific installation fields.
- Extension records retain descriptor/publisher/source identity, trust state, host compatibility state and the dependency/requirement plan.
- Extension records are normalized for the shared list with `discovery_origin=runtime_extension`, `source_verified=false` and `installable=false`.
- Failure of Extension discovery is reported independently as `runtime_extension_discovery=unavailable`; successful Legacy results remain visible.
- Neither discovery source can create an install authorization. The existing signed-candidate review/consent and UMRMP lifecycle remain the only managed installation path.

The Desktop list identifies Extension provenance and displays trust/host-compatibility separately. A compatible Extension plan is not a verified publisher descriptor, signed Manifest v2 candidate, installable Runtime, installed Runtime, active Runtime or ready inference adapter.

**T4 source implementation:** Desktop service, model-scoped screen integration and provenance-aware result presentation are committed on `main`. Focused local Flutter tests/analyzer and `git diff --check` remain pending; see `docs/history/VALIDATION_LOG.md`.



## 14. Native-only catalog integration (2026-11-24)

The official upstream project identities are loaded from `backend/agent/inference/runtime_discovery_catalog.json` (schema v1, catalog ID `myagent.native-runtime-discovery`). The catalog now contains 30 exact GitHub repository identities: llama.cpp, Ollama, MLX-LM, MLC LLM, whisper.cpp, vLLM, OpenVINO, TensorRT-LLM, SGLang, Transformers, ONNX Runtime, Diffusers, ComfyUI, faster-whisper, Piper, PyTorch, TensorFlow, ExecuTorch, DeepSpeed, NVIDIA NeMo Speech, SpeechBrain, ESPnet, PaddlePaddle, PaddleNLP, TensorRT, ONNX Runtime GenAI, Triton Inference Server, MediaPipe, BentoML and Ray. The Backend discovery service and API accept/return up to 30 records, and Desktop requests the full 30-entry catalog. Backend validates the catalog envelope, bounded size, source count, repository identity syntax, uniqueness and required metadata before exposing these entries through the existing model-scoped Runtime Discovery API. New entries require a reviewed catalog change; arbitrary GitHub search results remain unverified.

The active discovery path no longer queries Homebrew formula metadata and the Runtime Discovery Homebrew install endpoint has been removed. Runtime package acquisition is intended to use native host artifacts only; no Docker/container engine or external package manager is required or invoked by this path. The existing Desktop search flow continues to call the authenticated Runtime Discovery API. The exact-repository GitHub Release endpoint returns bounded metadata. ADR-120 adds `POST /api/v1/native-inference/runtime-discovery/releases/acquire` and a Desktop download action for the registered `ggml-org/llama.cpp` adapter. It resolves one unambiguous Darwin/Windows x86_64/arm64 archive and downloads it only after explicit consent. Other official projects remain discovery-only until their distribution-specific adapters are registered. GitHub release CDN redirects are restricted to the documented host allowlist; asset size is bounded and publisher SHA-256 is compared when present. If absent, MYAGENT records only its locally computed digest.

**Lifecycle boundary:** the current acquisition endpoint reports `not_installed` and writes only to managed Runtime download storage. It does not publish a Registry record, install, activate, probe or enable inference. The next implementation slice must admit a typed upstream candidate into the existing consent/installer/Registry/lifecycle path; it must not fabricate a signed UMRP manifest. See ADR-120 and the Official Runtime Adapter Roadmap.

## 15. Runtime source badges in Desktop Discovery

The Discovery Runtime result card presents a source-origin badge:
- `official source` in the success/green color only when the Backend marks the record `source_verified=true` from the exact app-owned official repository allowlist and the record is not a Runtime Extension descriptor.
- `informal source` in the orange `MyAgentTokens.sourceInformal` color for public community results not in that allowlist and for Runtime Extension discovery records whose publisher signature has not been verified.

“Informal source” is a provenance classification for the UI; it does not assert that a publisher is malicious. Likewise, “official source” means the upstream project identity is allowlisted, not that a release asset is publisher-authenticated, compatible, installable or safe to execute. The badge never changes compatibility, trust, signed UMRP candidate admission, consent, installation, activation or readiness decisions. The Extension-specific trust and host-compatibility details remain visible separately.


## 16. 30-engine official discovery catalog (2026-11-25)

The app-owned catalog is expanded to 30 curated upstream identities. It broadens descriptive discovery across LLMs, vision, diffusion/image/video generation, speech, on-device/edge inference, model serving and distributed execution. This is a discovery inventory only: exact repository allowlisting identifies the upstream project, not its release artifacts, host compatibility, package installability or managed inference readiness. The existing native-only policy and signed/consent-gated installation lifecycle remain unchanged. Only llama.cpp currently advertises the registered direct acquisition adapter; the other 29 records remain discovery-only until their own distribution and managed-lifecycle adapters are implemented.

## 2026-11-28 — OpenVINO PyPI optional metadata compatibility validation

Developer-reported focused local validation on macOS after pulling `main` at `00cbe96db5f43472b65a40cc89e0b1a563e13935`:

- `python -m unittest tests.test_openvino_pypi_acquisition tests.test_openvino_wheelhouse_contract tests.test_openvino_wheelhouse_acquisition tests.test_openvino_runtime_candidate -v` — **PASS: 34 tests, 0 failures, 0 errors**.
- Targeted Ruff over the resolver, wheelhouse contract and their test modules — **PASS: All checks passed!**
- Targeted `python -m compileall -q ...` — **PASS: completed without diagnostics**.
- `git diff --check` — **PASS: completed without diagnostics**.

The regression covers a dependency release whose PyPI metadata explicitly has `requires_python=null` and `requires_dist=null`; the fixture now emits wheel tags compatible with the measured Python 3.14 target. Missing required metadata remains rejected. This is focused source validation only: live PyPI review/acquisition, wheelhouse download, managed installation, Runtime registration, activation, readiness and inference are not established. Batch 4B remains operationally open; see `docs/history/VALIDATION_LOG.md`.
