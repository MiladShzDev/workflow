# Model Source and Storage Lifecycle Contract

**Status:** DESIGN + PARTIAL BACKEND API IMPLEMENTATION; LOCAL VALIDATION PENDING  
**Scope:** Model discovery/acquisition through Hugging Face direct artifacts and the local Ollama daemon. This contract does not enable runtime package acquisition or Native Inference acceptance.

## 1. User-facing source choices

MYAGENT exposes three distinct source types:

1. **llama.cpp runtime packages** — the execution engine. Runtime binaries are acquired only through the separately reviewed signed runtime-manifest release flow. The upstream project page is informational, not an approved production artifact URL.
2. **Hugging Face GGUF files** — direct model artifacts that MYAGENT downloads into its own managed model store after explicit user consent and source metadata/digest review.
3. **Ollama Library models** — model identifiers that MYAGENT asks an already-running local Ollama daemon to pull. This is an Ollama-managed installation, not a GGUF file copied into MYAGENT's model directory.

Catalog browsing is read-only. Discovering a listing never grants trust, starts a download, installs a runtime, or enables generation.

## 2. Storage ownership and paths

The MYAGENT-managed app-state root is resolved by `ManagedInferenceStorage` and may be explicitly set with `MYAGENT_APP_STATE_ROOT`; otherwise the application uses its existing per-user default.

- Runtime packages: `<app-state-root>/runtimes/`
- Direct Hugging Face model files: `<app-state-root>/models/`
- Ollama models: the storage configured and managed by the local Ollama daemon. MYAGENT must not claim that these files live under `<app-state-root>/models/` unless a separately designed and verified Ollama configuration explicitly establishes that fact.

The Ollama service endpoint remains loopback-only and may be configured using `MYAGENT_OLLAMA_BASE_URL`. A pull through Ollama does not silently change the daemon's model root. Ollama model identifiers, inventory and generation are tracked independently from direct GGUF files.

## 3. Independent lifecycles

### Direct Hugging Face artifact lifecycle

`discover → inspect metadata → select immutable revision + GGUF filename → verify source digest metadata → request explicit consent → download to temporary file → verify SHA-256 and size bounds → atomically publish under models/ → inspect local file → separately select/activate for inference`

A failure removes the partial artifact. Download success does not mean the model is trusted, loaded, compatible, or generating. Only GGUF files with complete source size/digest metadata are eligible for the current direct-download API.

### Ollama lifecycle

`browse Ollama Library → select model identifier → confirm explicit consent → ask existing loopback Ollama daemon to pull → query daemon inventory → separately select for Ollama generation`

The daemon owns transfer progress, on-disk representation, deduplication and removal semantics. The MYAGENT API must identify Ollama as the storage owner and must not report this operation as a MYAGENT model-store download. Ollama pull does not install the Ollama application or start the daemon.

### Runtime lifecycle

`reviewed release metadata → signed manifest/trust verification → explicit user consent → package download + digest verification → safe extraction → health check → atomic activation`

This remains governed by the runtime release contract. The upstream llama.cpp project URL must not be treated as a direct executable-download endpoint, and a public repository URL alone is not enough to establish production trust. The bundled acquisition configuration remains fail-closed until real reviewed release inputs exist.

## 4. API boundaries

Existing catalog routes remain read-only:

- `GET /api/v1/native-inference/hugging-face/catalog/search`
- `GET /api/v1/native-inference/hugging-face/catalog/detail`
- `GET /api/v1/native-inference/ollama/catalog/search`
- `GET /api/v1/native-inference/models/recommendations`

Direct Hugging Face download:

- `POST /api/v1/native-inference/hugging-face/download`
- Requires exactly `repo_id`, immutable `revision`, `filename`, `expected_sha256`, and `consent_granted=true`.
- The service rechecks upstream metadata and digest agreement before writing into the MYAGENT-managed model root.

Ollama pull:

- `POST /api/v1/native-inference/ollama/pull`
- Requires exactly `model` and `consent_granted=true`.
- Sends a validated model identifier to the already-running loopback Ollama daemon.
- Success response identifies `storage_owner=ollama`, `storage_location=ollama_daemon_managed`, and `myagent_model_store_used=false`.
- It does not install Ollama, enable generation, or imply a model was copied to the MYAGENT-managed model root.

Ollama inventory/generation and local GGUF inventory/generation remain separate routes and services. Do not merge them into a single implicit storage namespace.

## 5. Security and reliability invariants

- Every mutating acquisition requires an explicit user action/consent.
- Catalog results and model metadata are untrusted input.
- Hugging Face downloads use an immutable commit revision, validated filename, HTTPS host/redirect policy, bounded streaming, expected SHA-256, and atomic no-overwrite publication.
- Ollama calls must remain loopback-only; no arbitrary remote Ollama host may be accepted through user-controlled request data.
- Never accept a filesystem path from the Ollama catalog as a target for writes.
- Never delete or relocate Ollama-managed files through MYAGENT's direct GGUF cleanup path.
- Runtime and model storage remain separate.
- Download completion is not model trust, compatibility, activation, or inference acceptance.
- Cancellation, progress reporting, resumable download, uninstall/delete UI, and full Desktop workflow must be implemented and tested as explicit lifecycle features; do not imply they are complete merely because the acquisition primitives exist.

## 6. Acceptance gates

- [ ] API tests cover consent, malformed input, upstream unavailable/timeout, storage boundary and no cross-store writes.
- [ ] Direct Hugging Face path is locally validated for digest mismatch, partial cleanup, atomic no-overwrite and real source metadata.
- [ ] Ollama pull is locally validated against a local test server/mock and a real installed Ollama daemon on the developer machine.
- [ ] Desktop UI displays source, storage owner/path, size, progress, error and completion state distinctly.
- [ ] User can independently view direct GGUF inventory and Ollama inventory.
- [ ] Tests prove that one source's list/delete/lifecycle cannot mutate the other source's storage.
- [ ] Real local model generation is verified separately for llama.cpp and Ollama paths.
- [ ] Runtime acquisition stays fail-closed until its own release trust gate passes.

Until these gates are evidenced, Native Inference / Phase 25.7 remain OPEN / NOT ACCEPTED.

## Hugging Face package download credentials and recovery (2026-11-16; local validation pending)

- Optional Hugging Face access tokens are managed only through the authenticated local Desktop API and stored in the platform SecretStore (macOS Keychain / Windows Credential Manager). Status APIs disclose presence only; token values are never returned or written to task journals.
- Package download attaches Authorization only to requests whose origin is exactly `https://huggingface.co`. On redirect, the Authorization header is removed before following an allow-listed Xet/CDN URL.
- HTTP access failures, rate limiting, service errors, network interruption, timeout, disk exhaustion and storage permission failures have distinct task error codes. The Desktop maps common codes to corrective guidance.
- The package downloader checks available volume capacity before transfer. Range resume and `.myagent.partial` files remain intact for retryable network/cancellation failures; final publication remains digest-verified and atomic.
- Ollama catalog/pull paths and their request contracts are unchanged. Focused Backend and Flutter regression validation is pending developer execution; no PASS is claimed.
