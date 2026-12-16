# ADR-127 — Explicit cloud WebView image-output ingestion into ordinary Chat

**Date:** 2026-12-01  
**Status:** ACCEPTED POLICY; SOURCE IMPLEMENTATION PARTIAL; LOCAL VALIDATION AND LIVE E2E PENDING  
**Supersedes:** The prohibition in ADR-083 only for the narrowly scoped provider-output ingestion path defined below. All other ADR-083 restrictions remain in force.

## Context

ADR-126 defines five bundled cloud WebView Providers and an output-only request contract. The first source implementation now captures bounded bytes from a request-correlated fresh assistant node, uploads them through the authenticated local Chat Asset API, and verifies the returned opaque asset references in Backend ProviderBridge before transcript publication. This path has not yet been validated locally or against live Provider UIs. A prompt asking a Provider to create an image is not evidence that image bytes reached MYAGENT Chat.

ADR-083 currently prohibits cloud/API execution, remote asset transfer and remote fallback. The product requirement is specifically to ingest an image that a user explicitly asked a selected cloud WebView Provider to generate, then transfer that output inward through the trusted Desktop bridge to the local Backend and render it in the same Chat conversation. This is not permission to upload local assets to a Provider or to route local multimodal inference to a cloud service.

## Decision

1. Permit one narrow exception to ADR-083: a user-requested image output produced in an active, selected built-in cloud WebView Provider session may be transferred **from that WebView, through Desktop, into the local Backend ChatAssetManager**, then rendered in the same MYAGENT Chat conversation.
2. This exception is output-ingestion only. It does not enable cloud/API model execution through Backend inference adapters, local-to-cloud asset upload, remote asset storage, cloud sync, remote fallback, Provider fan-out, or model substitution.
3. Only the five code-owned built-in WebView Provider IDs from ADR-126 are eligible: `chatgpt_web`, `claude_web`, `gemini_web`, `copilot_web`, and `perplexity_web`. Actual support remains conditional on that Provider's live UI exposing a complete, extractable image artifact; a capability profile is not runtime proof.
4. The Desktop bridge may extract media only from a fresh assistant response associated with the exact active bridge `request_id` and capture generation. It must not scrape unrelated page images, prior conversation images, user uploads, avatars, thumbnails, or arbitrary page resources. DOM selectors and extraction logic must be Provider-scoped and fail closed when response ownership cannot be proven.
5. The transport carries image bytes, not a remote URL. Backend must never fetch a Provider-supplied URL. Desktop must bound extraction and transfer before materializing bytes. The initial accepted formats are JPEG, PNG and WebP; each image is limited to 4 MiB, 8192 pixels per axis and 4,194,304 decoded pixels, and only one raster frame is accepted. A response may contain at most four images and 16 MiB aggregate encoded bytes.
6. Backend validates the active Request, exact conversation binding, Provider allowlist, media signature/type, dimensions, pixel count and complete raster decode before creating an opaque transient asset with `purpose=generated`. Request and conversation IDs are obtained from trusted Backend Request state, not trusted solely because Desktop supplied them. Asset bytes remain in memory under the existing bounded TTL/quota policy; durable persistence still requires the user's explicit save action.
7. The result is represented in the existing assistant Chat message contract using opaque `image_asset_id` references and the existing image asset card. The transcript stores only the opaque asset marker; it never stores Base64, data URLs, remote URLs, raw HTML or local paths.
8. Image output is not an Action, Provider Tool, Workspace file, Computer Use visual evidence or approval payload. It cannot authorize filesystem or Workspace mutation. Computer Use remains text-only and isolated.
9. Cancellation, timeout, Provider disconnect, stale capture generation, incomplete transfer, malformed media, quota exhaustion or request/conversation mismatch must discard partial bytes/assets and must not publish a successful image message. Diagnostics may contain only bounded metadata and error codes, never image bytes, prompts, URLs, credentials or raw Provider content.
10. If a Provider UI does not expose a complete image artifact through a reviewed extraction path, MYAGENT must report media unavailable rather than inventing a URL, showing a broken placeholder, or claiming that the image was delivered.

## Rationale

The amendment satisfies the explicit product requirement while preserving a strict directionality and trust boundary: user-requested Provider output flows inward to local storage; local user data is not sent outward by this feature. Request-scoped extraction prevents stale or unrelated page content from being attached to a Chat turn. Backend-owned validation and opaque asset IDs preserve the existing asset lifecycle and keep WebView/Provider output untrusted.

## Consequences

- ADR-083 remains local-only for inference and all other multimodal execution. This ADR is a narrowly scoped exception for importing user-requested output from the five built-in WebView Providers.
- ADR-084 remains the owner of Chat asset identity, validation, quotas, TTL, explicit persistence and private storage. Its API/contract must be extended only for the authenticated Desktop-to-Backend generated-output ingress described here.
- ADR-126 remains the owner of fixed Provider capability profiles and output-only prompting. It does not imply every Provider can generate an image or that extraction succeeds.
- The Desktop WebView bridge now adds a typed, request-bound media capture and calls the authenticated `/api/v1/chat-assets/provider-output` ingress. Backend derives conversation identity from active Request state, binds capture generation into transient asset metadata, verifies opaque IDs in ProviderBridge, and adds only opaque markers to the assistant result.
- Source implementation is PARTIAL and does not imply acceptance. The current extractor uses a provider-host allowlist and the fresh assistant node selected by the existing DOM observer; provider-specific selector compatibility, local test/analysis runs, and live WebView-to-Chat acceptance remain pending. The feature remains PARTIAL until focused Backend/Flutter tests and a live WebView-to-Chat image acceptance run demonstrate actual bytes rendered in the intended conversation.


## Current source implementation slice (not yet accepted)

The current source path is:

`Provider WebView fresh assistant node → Desktop byte capture → authenticated POST /api/v1/chat-assets/provider-output → Backend ChatAssetManager transient generated asset → opaque asset IDs returned to Desktop → ProviderBridge verifies Request/Provider/conversation/capture generation → assistant transcript marker → existing Chat image asset card`. Failed or unacknowledged uploads call authenticated `POST /api/v1/chat-assets/provider-output/cleanup`, which tombstones and clears only the matching transient capture generation, preventing late in-flight uploads from recreating it; cleanup is skipped if the transcript already references a published image.

Image-only responses are admitted only when the stable request-scoped DOM probe finds a fresh assistant image node. The Desktop payload contains `provider_id`, `request_id`, `capture_generation`, and bounded `generated_media` entries (`media_type`, `image_base64`). It deliberately contains no `conversation_id`; Backend derives that value from the active Request. The Backend persists `capture_generation` in transient asset metadata so ProviderBridge can verify that the IDs returned by Desktop refer to the same capture. The raw Base64 is not returned through the ProviderBridge result or written to the transcript.

Current implementation limits are four images, 4 MiB per image, 16 MiB aggregate, JPEG/PNG/WebP signature sniffing in Desktop, and full Backend raster validation before asset creation. The five mapped WebView runtime IDs (`chatgpt`, `claude`, `gemini`, `copilot`, `perplexity`) and canonical `*_web` IDs map to the code-owned profiles; actual image ingestion additionally requires that the fixed profile declares `image_generation`. At present that means ChatGPT, Gemini, Copilot and Perplexity. Claude remains eligible for other WebView interactions but its fixed profile does not advertise image generation, so this path rejects it.

Source-level capture hardening now centralizes the four image-capable Provider host mappings, rejects lookalike hosts, includes the exact bridge Request ID in capture metadata, and validates Request identity, positive capture generation and the 1–4 image bound before byte transfer. The capture gate additionally requires a stable request-correlated DOM completion probe, hidden Stop control, enabled Send control, a still-connected fresh assistant node and a positive completion timestamp. The returned metadata carries the probe identity/generation and completion facts; Desktop rejects stale, unstable, still-generating, detached-node or incomplete probe state before reading image bytes. Desktop transfer regressions cover each supported short/canonical Provider ID and reject mismatched Backend correlation fields. A separate CPC-001 send-boundary guard now validates the active WebView origin against the selected cloud Provider for all five integrations before any composer mutation or prompt submission; cross-Provider and lookalike origins fail closed with `provider_host_mismatch`.

A further source-level provenance hardening binds each asynchronous image capture to the exact DOM completion-probe object and assistant node selected at capture start. The WebView checks that the probe object, Request ID, generation, selected node identity and node connectivity remain unchanged while image bytes are retrieved and immediately before capture completion. Final metadata exposes only boolean provenance assertions; Desktop requires all of them before reading Base64 chunks. The DOM completion observer likewise restarts its stability interval if the selected assistant node changes, even when the replacement has identical text/HTML. Regression cases reject missing/false probe-object and source-node identity assertions. Backend ingress regression also covers a late upload arriving after the matching capture generation has been tombstoned by cancellation.

Provider-specific selector profiles and matching completion-observer profiles are now implemented at source level for the five CPC Providers; ChatGPT retains its correlated network/SSE path, while Claude, Gemini, Copilot and Perplexity use scoped assistant-root/content-boundary selectors. These selectors are provisional and still require live authenticated WebView review.

Developer-reported focused validation: the two targeted Flutter test files passed **57 tests**; the focused Backend Provider-output-ingress and Chat-asset API suites passed **28 tests** with one non-blocking AnyIO deprecation warning; targeted Ruff and compileall passed. These results do not establish full Backend/Desktop regression or live Provider compatibility.

Outstanding acceptance gates: full relevant Backend regression, full Desktop Flutter suite and analyzer, selected local-model non-regression suites, live ordinary-response smoke for all five Providers, and a real macOS run proving that decoded image bytes appear in the same Chat transcript for the four image-capable Providers. Until those pass, this ADR remains source implementation with focused tests, not live acceptance.

## Required acceptance

1. A selected eligible Provider receives the original user request with the shared output-only prompt contract; no extra classification turn is introduced.
2. A fresh assistant image is extracted from that response only, with exact Request/capture-generation correlation.
3. Desktop transfers bounded image bytes to the authenticated local Backend; Backend validates and creates a transient generated Chat asset bound to the active Request and exact conversation.
4. The same Chat conversation renders the actual decoded image from the opaque asset reference.
5. The conversation transcript contains only the opaque asset marker, not image bytes or remote URLs.
6. Cancellation, stale capture, malformed/oversized/animated images, unsupported media and mismatched identities fail closed without partial assets or success events.
7. Existing local-only multimodal inference, Computer Use text-only isolation, explicit-save semantics and all ADR-083 non-goals remain unchanged.

**Related contracts:** ADR-083, ADR-084, ADR-126; `docs/protocols/MULTIMODAL_CHAT_CONTRACT.md`, `docs/backend/CHAT_ASSET_MANAGEMENT_CONTRACT.md`, `docs/desktop/DESKTOP_WEBVIEW_BRIDGE.md`.


The Desktop chunk reader revalidates this provenance on every JavaScript chunk read, including complete capture state, exact Request/generation, probe-object identity, assistant-node identity/connectivity, stable completion, hidden Stop and enabled Send. A final proof is checked after the last chunk and before capture buffers are consumed. A capture that changes ownership mid-transfer is discarded.
