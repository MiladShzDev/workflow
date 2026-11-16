# Native Hugging Face metadata review — Batch 2

## Scope

The read-only review service resolves metadata for one explicit Hugging Face repository, immutable 40-character commit SHA, and simple filename. It contacts the fixed HTTPS Hugging Face metadata API with a bounded timeout and no inherited proxy configuration. It confirms that the response identifies the requested revision and that the selected file exists exactly once in the revision's file listing.

The service reads the metadata response as a bounded stream (2 MiB maximum), rejects an oversized declared content length before reading the body, and stops if streamed bytes exceed the cap. It returns the file's LFS SHA-256 only when the metadata provides a syntactically valid digest, and returns a license identifier only when the model card provides a supported string value. Missing digest or license metadata leaves `review_metadata_complete` false. Source and provenance links are derived from the validated repository ID and pinned commit SHA.

## Credential behavior

- A stored Hugging Face token is optional for metadata review. If the OS credential vault cannot be read, the review endpoint continues without a token so public repositories remain reviewable; gated repositories are still rejected by Hugging Face with their normal authentication/access response.
- Package download is stricter: inability to read the credential vault remains a service-unavailable failure rather than silently starting an authenticated package flow without its configured credential.

## Safety boundaries

- `GET /api/v1/native-inference/hugging-face/review` is metadata review only.
- The endpoint never downloads artifact bytes, installs a runtime, loads a model, or enables generation.
- A complete metadata flag is not an authenticity verdict, license/legal approval, malware scan, or proof that the artifact is safe.
- User-supplied repositories remain `user_supplied`; they are not promoted to `curated`.
- If Hugging Face does not expose an LFS SHA-256 for the chosen file, no digest is inferred. A later acquisition stage must independently hash downloaded bytes and compare them against trusted expected metadata before activation.
- Any later download/activation path must require explicit candidate-bound consent and remain disabled until trust, storage, lifecycle, rollback, and Provider integration gates are satisfied.

## API

Query parameters:

- `repo_id`: owner/repository
- `revision`: immutable 40-character commit SHA
- `filename`: one explicit filename at the repository root

Known upstream authentication/access failures map to stable API codes (`HUGGING_FACE_AUTHENTICATION_REQUIRED`, `HUGGING_FACE_ACCESS_DENIED`). Other review-service failures return HTTP 502 with `HUGGING_FACE_REVIEW_FAILED`; exception message text is not exposed as an API code.

Example shape (use a real pinned revision and filename when calling):
`GET /api/v1/native-inference/hugging-face/review?repo_id=owner%2Frepo&revision=<40-char-sha>&filename=model.gguf`

## Local validation

Run from `backend/`:

```bash
python -m unittest \
  tests.test_model_source_contract \
  tests.test_ollama_discovery \
  tests.test_hugging_face_review \
  tests.test_native_inference_api -v

python -m compileall -q agent/inference api tests
```

The Hugging Face service tests mock HTTP and do not require internet access or a model download. API-level regression tests cover the endpoint success envelope, required query parameters, and service-error mapping. The developer reports that the updated suite passed **24/24 tests** on commit `ff49a98ef5ec4f7113f27d68c61d2455a27dd4b7`, including rejection of a declared metadata response above the 2 MiB cap; `compileall` also completed without reported errors. This is developer-run local evidence, not independently executed by the assistant. It does not validate model artifact downloads, loading/generation, Desktop integration, or Provider E2E. Native Inference and Phase 25.7 remain OPEN / NOT ACCEPTED.


## Desktop OAuth sign-in

The Desktop model catalog uses the Hugging Face public OAuth Device Authorization Grant. The app embeds only its public OAuth Client ID; no Client Secret is shipped or requested. The OAuth application must grant the least-privilege `read-repos` and `gated-repos` scopes.

1. Public repository review and download proceed without requiring an account connection.
2. When a gated repository requires authentication, Desktop offers **Connect Hugging Face**. The user starts the flow explicitly.
3. Desktop requests a device authorization challenge from `https://huggingface.co/oauth/device`, opens the returned HTTPS verification URI in the system browser, and displays the short user code.
4. Desktop polls `https://huggingface.co/oauth/token` using the Device Authorization Grant. Pending, slow-down, denial and expiry responses are handled without exposing the device code.
5. On approval, Desktop sends the OAuth access token only to the authenticated loopback credential endpoint. Backend validates and stores it in the existing OS-native SecretStore. Credential status remains presence-only.
6. The user retries **Download / Resume**. The existing package manager reads the credential from SecretStore and retains its origin-scoped Authorization and CDN/Xet redirect stripping behavior.

Device codes and OAuth access tokens are transient in Desktop memory during the flow. They are not written to settings, logs, task journals or model metadata. The access token is never returned by Backend status APIs. Disconnect removes the SecretStore entry. The flow does not request private-repository or write scopes.

OAuth device flow is documented by Hugging Face at https://huggingface.co/docs/hub/oauth. Local validation must cover successful authorization, pending polling, user denial, expiry, invalid responses, token persistence, and the existing package download / redirect security regressions.
