# Universal Runtime Discovery Contract

**Status:** Source implemented; focused Backend local validation PASS (developer-reported, 2026-11-24). This contract defines read-only discovery and its boundary with UMRMP installation.

## 1. Purpose and separation

Universal Runtime Discovery answers which upstream Runtime projects and package distributions can be inspected.

UMRMP signed candidate review answers which exact, trusted, host-targeted immutable package MYAGENT may install after explicit consent.

These are separate operations. A search result is never an install candidate.

## 2. Current sources

| Source | Role | Current behavior | Trust classification |
|---|---|---|---|
| GitHub public repository search | Broad upstream project discovery | Query-based public repository search, bounded to 20 records | Exact allowlisted repositories are recognized; all others are unverified |
| GitHub exact upstream registry | Known project discovery | App-owned repository identity list for llama.cpp, Ollama, MLX-LM, MLC LLM, whisper.cpp, vLLM, OpenVINO, TensorRT-LLM and SGLang | Repository identity recognized; release artifact is not thereby trusted |
| Homebrew Formula API | macOS package metadata | Exact formula lookup for llama.cpp, Ollama, whisper.cpp and OpenVINO; includes current stable version and bounded package metadata | Official only when formula name and homebrew/core tap match |
| Hugging Face Hub | Model catalog / model metadata | Existing model download and metadata workflow | Not a universal Runtime binary catalog |
| Ollama Library | Model catalog | Existing Ollama model workflow | Not a universal Runtime binary catalog |

GitHub public repository search has upstream rate limits. Source status is returned separately so partial discovery remains visible.

## 3. Model handoff

Desktop sends only the stable managed model_id and search query. Backend re-resolves the ID from its managed model inventory and returns bounded context:
- model ID
- detected format
- inspected architecture when available
- trusted task metadata when available
- task status (identified or unknown)
- source kind and known artifact size

The Backend never trusts a Desktop absolute path. GGUF architecture inspection uses the bounded metadata parser. Task is not inferred from a filename, model name, quantization, architecture or repository label.

An unknown task does not block source discovery. It prevents a model compatibility claim until reliable task metadata exists.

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
- The exact Homebrew formula list is currently bounded to four known Runtime formulae; this is not a full Homebrew formula search.
- A separate read-only endpoint resolves the latest stable GitHub Release for one exact allowlisted upstream repository and returns bounded asset metadata; arbitrary community repositories are not accepted.
- No universal package-manager installer or generic installer adapter is implemented.
- All upstream discovery results remain non-installable until an exact managed adapter and signed candidate are configured.
- Production managed Runtime installation, activation, rollback, model readiness and inference remain separate acceptance gates.

## 8. API

GET /api/v1/native-inference/runtime-discovery/search?model_id=<managed-id>&q=<query>&limit=<1..20>

Authentication: local Desktop client token.

The response includes model_context, results, source_status and an explicit read-only installation_policy. The endpoint accepts no path, package URL, digest, command, task override, or install decision.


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


## 11. Explicit Homebrew-core installation adapter (SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING)

The first source-specific installer supports macOS Homebrew core formulae only:
- `homebrew:llama.cpp`
- `homebrew:ollama`
- `homebrew:whisper-cpp`
- `homebrew:openvino`

The API accepts only an exact runtime ID and `consent_granted=true`; it never accepts a formula name, URL, command, path or digest from the client. Before installation, Backend re-fetches the official Homebrew Formula API record and requires exact formula name, `homebrew/core` tap, stable version, and non-deprecated/non-disabled status. It invokes the locally installed Homebrew executable with a fixed argument vector and no shell. Homebrew performs bottle integrity validation, dependency resolution and package installation.

This is a system-managed installation, not UMRMP managed installation. The response deliberately reports `managed_runtime_registered=false`, `active=false`, and `ready=false`. It does not claim inference support or readiness. The adapter is macOS-only and requires Homebrew to already be present. Other operating systems, GitHub release archives, runtime activation, model-specific readiness, and UI handoff remain separate implementation work.

API:
`POST /api/v1/native-inference/runtime-discovery/install`
```json
{"runtime_id":"homebrew:llama.cpp","consent_granted":true}
```

Local validation is pending; no installation success or runtime readiness is inferred from source changes alone.


## 12. Approved next Runtime adapter targets (2026-11-24)

The next implementation targets are Ollama (`ollama/ollama`), whisper.cpp (`ggml-org/whisper.cpp`), OpenVINO (`openvinotoolkit/openvino`) and MLX-LM (`ml-explore/mlx-lm`). Their repository identities are already recognized by the app-owned official project list. Target selection does not make release assets or package metadata installable.

Each source requires an exact distribution adapter, immutable version/artifact resolution, OS/architecture/ABI/accelerator assessment, dependency policy, signed Manifest v2 mapping, and dedicated inference adapter/probe. The runtime-specific constraints and acceptance gates are specified in `docs/roadmap/OFFICIAL_RUNTIME_ADAPTER_ROADMAP.md`. All four must converge on the existing UMRMP consent and managed lifecycle; no parallel installer or direct registry mutation is permitted.

No signed manifest, trust root, replay checkpoint, artifact digest, dependency closure or probe policy is supplied by this target-selection change. Until genuine release-owned trust inputs exist, these targets remain discovery-only or otherwise non-installable through UMRMP.


## 13. Installed engine status and post-install detection (SOURCE IMPLEMENTED; HOST VALIDATION PENDING)

`GET /api/v1/native-inference/runtime-discovery/engines` is a read-only, authenticated report of which engines are actually present and healthy. It installs, starts, registers and activates nothing.

- `bundled:llama.cpp-cli` reflects the existing bundled-runtime verification.
- `homebrew:llama.cpp` and `homebrew:ollama` are detected only when the binary resolves into `<prefix>/Cellar/<exact formula>/<version>/bin/` under `/opt/homebrew` or `/usr/local`. A same-named executable elsewhere is ignored. The probe runs `<binary> --version` through argv (no shell) with a 10 s limit and bounded output.
- Each record reports `installed`, `binary_verified`, `probe_status`, `version`, `inference_adapter_available`, `ready` and `ready_reason`. For Ollama, `ready` additionally requires the loopback service to answer `/api/version`.
- `ready` is never true for a healthy system llama.cpp: the backend has no execution path that may run a system-managed llama.cpp (`/gguf/generate` accepts only the verified bundled or UMRMP-managed runtime), so it reports `inference_adapter_not_available`.
- The response also carries `format_engines`, the backend-owned mapping from model format to the engines that may run it. The Desktop must not infer this itself.

`POST .../runtime-discovery/install` now adds a `detection` object (the same record, or `null` if detection failed) after Homebrew finishes. The existing contract is unchanged: the response still reports `managed_runtime_registered=false`, `active=false` and `ready=false`.

The Homebrew executable check no longer rejects every symlink. A symlinked `brew` (Intel macOS `/usr/local/bin/brew`) is accepted only when it resolves to `/opt/homebrew/bin/brew`, `/opt/homebrew/Homebrew/bin/brew` or `/usr/local/Homebrew/bin/brew`. This was not exercised on real macOS hardware.

Not implemented: starting the Ollama service, an inference path for system-managed llama.cpp, and any non-Homebrew installer.
