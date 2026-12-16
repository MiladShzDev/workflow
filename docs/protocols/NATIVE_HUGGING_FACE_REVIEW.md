## 2026-11-16 — Gated access handoff through the system browser

The gated model page is opened in the operating system's external browser, not an embedded WebView. This deliberately reuses the browser profile used by the Hugging Face OAuth authorization flow and removes the embedded platform-view scrolling/input dependency. The user must complete sign-in and the repository's licence/access step in that browser using the same Hugging Face account connected in MYAGENT, then return to Desktop and choose `Check access & continue`.

The OAuth bearer token remains in the Backend OS-native SecretStore and is used only by authenticated Backend-to-Hugging-Face API requests. It is never injected into browser cookies, page headers, JavaScript, or WebView state. A browser session is not manufactured from the API token. After the user returns, the package downloader checks access using the stored credential and Hugging Face remains authoritative. A manual request may remain pending until the repository author approves it. If the user connected MYAGENT in a different browser profile, they must switch the system browser to the same account/profile or reconnect with the account they intend to use.

Public/non-gated repositories retain the ordinary download path. MYAGENT does not automate or simulate acceptance. Local formatting, focused Flutter tests/analyzer, and live gated-flow checks remain pending; no PASS is claimed.

## 2026-11-16 — Gated review WebView interaction and authoritative retry

The embedded review WebView explicitly claims pointer gestures for its platform view so vertical/horizontal scrolling is delivered to the page. Its dialog is constrained by the current desktop viewport and reports page-load progress. The primary action is labelled `Check access & continue`; it only retries the exact pinned package and therefore rechecks access with Hugging Face. It does not submit consent or accept terms. The user must sign in on the model page with the same Hugging Face account whose OAuth credential is connected in MYAGENT, then complete the repository's own licence/access action. A submitted manual request can remain pending until the repository owner approves it. Access-denied responses remain authoritative and do not trigger an automatic bypass. Local formatter, Flutter tests/analyzer and live gated-flow validation remain pending.

## 2026-11-16 — Gated model licence review in embedded Desktop WebView

Desktop opens an embedded WebView only when the selected Hugging Face repository metadata is explicitly normalized as `gated: true`. The embedded page is the exact `https://huggingface.co/{owner}/{repo}` model page and permits only HTTPS navigation to Hugging Face domains. The user remains responsible for signing in, reviewing the terms, and accepting them or submitting an access request; MYAGENT does not automate or simulate acceptance. A manual approval may remain pending. The existing access verification/retry behavior remains authoritative after the user returns to the app.

Public/non-gated repositories do not create this WebView and retain the ordinary download path. The external-browser link is retained only as a fallback if Hugging Face sign-in or a third-party identity step is unavailable in the embedded view. This feature does not change OAuth PKCE: account authorization and token callback continue through the existing external-browser + loopback flow, and no OAuth token or callback is handled by this WebView. Local formatter, focused Flutter tests/analyzer, and live gated-repository acceptance remain pending; no PASS is claimed.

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

The Desktop model catalog uses Hugging Face's public OAuth Authorization Code flow with PKCE (S256). The app embeds only its public OAuth Client ID; no Client Secret is shipped or requested. The OAuth Application itself must be configured as a public client: if a Client Secret exists, delete it in Hugging Face application settings. Desktop deliberately sends no client authentication secret. A token endpoint rejection is surfaced using only its bounded OAuth `error` code and HTTP status; response descriptions and token material are never included in the UI error. The OAuth application must grant `gated-repos`; Desktop explicitly requests only this scope. The app must also register the loopback redirect URI `http://127.0.0.1/oauth/callback`. Hugging Face permits a dynamically selected port for HTTP loopback redirects when the remaining URI components match the registered value.

1. Public repository review and download proceed without requiring an account connection.
2. When a gated repository requires authentication, Desktop offers **Connect Hugging Face**. The user starts the flow explicitly.
3. Desktop creates a cryptographically random PKCE verifier and OAuth state, computes the S256 challenge, and starts a one-shot HTTP callback listener bound only to IPv4 loopback on an ephemeral port.
4. Desktop opens `https://huggingface.co/oauth/authorize` in the system browser with the public Client ID, exact loopback redirect URI, requested `gated-repos` scope, state and PKCE challenge. The user signs in (if needed) and approves MYAGENT; no one-time code needs to be copied.
5. The callback validates state, receives the authorization code, and closes the local listener before token exchange. Desktop posts the code, exact redirect URI, Client ID and PKCE verifier to `https://huggingface.co/oauth/token`.
6. Desktop sends the resulting access token only to the authenticated loopback credential endpoint. Backend validates and stores it in the existing OS-native SecretStore. Credential status remains presence-only.
7. If a package download was blocked by authentication, Desktop automatically retries that exact pinned package after successful authorization. Existing origin-scoped Authorization and CDN/Xet redirect stripping remain in force.

PKCE verifier, OAuth state, authorization code and access token are transient in Desktop memory. They are not written to settings, logs, task journals or model metadata. The callback listener is loopback-only and is closed on success, error or timeout. The access token is never returned by Backend status APIs. Disconnect removes the SecretStore entry. Private-repository and write scopes are not requested. The access token is not refreshed by this flow; users can reconnect after it expires.

OAuth and loopback redirect behavior are documented by Hugging Face at https://huggingface.co/docs/hub/oauth. Local validation must cover successful authorization, state mismatch, user denial, timeout, invalid callback, token exchange and persistence, automatic package retry, and the existing package download / redirect security regressions.


### OAuth HTTP-200 response diagnostics

### OAuth token length bound

Desktop and Backend accept Hugging Face access tokens only when they match the `hf_` prefix, the existing URL-safe character allowlist, and a bounded length of 10–4,096 characters after the prefix. The previous 512-character ceiling rejected the reported 573-character OAuth token even though its diagnostic confirmed the expected `hf_` prefix. The 4,096-character ceiling remains finite and is enforced consistently by OAuth response validation, Desktop credential submission, Backend credential storage, metadata review, and package download. This is a compatibility bound, not proof that an arbitrary token is valid; Hugging Face remains the authority that accepts or rejects the credential.

If the token endpoint returns HTTP 200 but the response cannot provide a token accepted by Desktop and Backend, Desktop reports response-shape metadata only. Depending on the response, this can identify invalid JSON, a non-object JSON shape, bounded top-level field names, the JSON type of access_token, whether its prefix is unexpected, and its length. For a token with the expected prefix and bounded length but a failed character allowlist, Desktop reports only counts of ASCII punctuation, whitespace, and non-ASCII code points. No response values, token characters or substrings, authorization code, or raw response body are included. Use these counts to identify the class of incompatibility; do not weaken token validation until the expected format is established.

The official Hugging Face OAuth documentation demonstrates access tokens with an hf_oauth_… prefix, which is compatible with the project's hf_… validation rule: https://huggingface.co/docs/hub/oauth. Live response shape and end-to-end exchange remain unverified. The invalid-character-class diagnostic is pending local validation and a new live attempt.

### Gated model licence and access handoff — 2026-11-16

The Hugging Face model catalog preserves the Hub's gated metadata (gated: true, auto, or manual) as a normalized boolean. Desktop uses this metadata before starting a package task. Selecting Download for a gated repository opens an in-app access dialog showing the repository and published license identifier, with an explicit link to the exact Hugging Face model page. The user reviews/accepts the terms or submits an access request on Hugging Face, then returns to MYAGENT and confirms continuation. The exact repository revision and file manifest remain pinned for the package task.

MYAGENT must not simulate or submit acceptance of Hugging Face terms. Hugging Face documents that gated access requests are submitted from the browser; automatic approval may grant access immediately, while manual approval requires the repository author to approve the request. The app's in-dialog confirmation is only the user's instruction to retry; the Hub remains authoritative. A subsequent access-denied result keeps the package retry path available and reuses retained partial bytes only under the existing downloader safety checks. Public repositories do not show this additional dialog. See https://huggingface.co/docs/hub/models-gated.

Regression coverage covers normalization of the Hub gated flag, propagation through catalog API metadata, and preservation by the Desktop catalog detail service. Local Backend/Flutter formatting, focused tests, analyzer and live gated-repository flow remain pending; no PASS is claimed.


## 2026-11-17 — Nested model package source integrity

- Metadata review accepts safe nested relative file paths for complete model snapshots, while rejecting absolute paths, backslashes, empty/dot/parent segments and hidden path components.
- LFS-backed files continue to use source SHA-256. Non-LFS repository files use the pinned Hub Git `blobId` SHA-1 and exact file size; the downloader verifies the Git object header `blob <size>\\0` while streaming and records a computed SHA-256 after verification.
- Typed `ModelSourceReference` now represents either SHA-256 or Git blob SHA-1 integrity while retaining license, source URL and immutable revision requirements. Package download accepts only source-reviewed digests.
- This extension is used only by `package_type=mlx_image`; existing GGUF packages remain SHA-256 reviewed by default. Local validation is pending.
