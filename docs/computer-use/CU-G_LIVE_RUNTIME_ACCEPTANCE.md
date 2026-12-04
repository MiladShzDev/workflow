# CU-G — Live Runtime Acceptance Runbook

**ADR:** 080  
**Scope:** Provider Capability Matrix — exact API Vision, Local Ollama Vision, and WebView negative boundary  
**Code/focused validation:** PASS (see `docs/history/VALIDATION_LOG.md`)  
**Live runtime acceptance:** OPEN  
**Execution owner:** developer on the configured macOS host

This runbook records the remaining runtime evidence. It does not expand the canonical capability matrix, enable new Tool adapters, or replace CU-H end-to-end acceptance. Do not mark a check PASS from source inspection or unit tests alone.

## 1. Safety and prerequisites

- Run against the current `main` revision and record its full commit SHA.
- Use a non-sensitive test window with a harmless, unique visible marker (for example, `CU-G-VISION-<random>`). Never place credentials, personal data or production secrets in the test window.
- Confirm the exact Request, Conversation, Session, Operation, Provider ID, Model ID and destination before granting consent.
- Keep API credentials in the existing credential store. Never paste credentials into terminal transcripts, test evidence, screenshots or this document.
- Do not capture, persist or attach raw screenshot bytes to validation logs. Record only timestamps, identifiers, destination metadata, result codes and sanitized observations.
- Do not use Provider/model substitution, automatic fallback, fan-out or an unreviewed adapter during acceptance.

## 2. API Vision — exact allowlist and explicit remote disclosure

### Preconditions

- An enabled API Provider is configured with an exact `vision_protocol`, HTTPS `endpoint`, credential reference and one unambiguous configured model (`configuration.model_id` or `configuration.body.model`).
## 2026-12-04 — Eligibility precondition update

The former exact model-name allowlist precondition is superseded. The exact model ID must still match the Provider/Request/Session binding, but API Vision eligibility is now protocol-scoped and requires the Provider's declared vision or image-input capability. Supported typed API Vision protocols are OpenAI Chat Completions, Anthropic Messages, and Gemini GenerateContent. Local Ollama requires a live Vision capability probe before sending image data. Computer Use Tool transport additionally requires the matching reviewed protocol adapter and a text-generation-capable Provider.

This source change does not constitute live runtime acceptance. A model/provider test, macOS permission check, and Operation-bound visual evidence validation are still required.



- The Operation is bound to the exact Request/Conversation/Provider/Model and its visual evidence belongs to that Operation and single Application Target.

### Positive acceptance

1. Open the harmless marker in the target application and initiate a Computer Use Operation that requires visual observation.
2. In the authenticated Desktop approval surface, explicitly grant Visual Capture and API image-processing consent for the exact displayed Provider/model. Do not grant consent for another destination.
3. Complete the one-shot capture and allow the Desktop to invoke the Operation's `/vision-inference` route.
4. Verify the configured API destination received one image-bearing request for the exact allowlisted protocol/model and returned a response that correctly identifies the harmless marker.
5. Verify the result is correlated to the same Operation, Request, Conversation, Approval and digest. Verify no raw image bytes or credentials appear in Backend logs or persisted conversation history.

**Evidence to record:** main SHA; exact protocol/model; sanitized HTTPS host/path (no query or credential); Operation/Request IDs; consent decision timestamp; HTTP/result status; whether the marker was correctly identified; confirmation that logs/history contain no raw image or secret.

### Negative acceptance

- An unlisted model or unsupported protocol must be rejected before visual evidence is read or sent.
- A Provider endpoint/model change after consent must be rejected before evidence disclosure.
- Missing, mismatched, stale or revoked capture/API consent; mismatched Operation digest; expired Operation; or inactive Request must fail closed with no image-bearing Provider request.

Record the observed rejection status and confirm the Provider received no image request.

## 3. Local Ollama Vision — live probe and dispatch-time authorization

### Preconditions

- A Local Ollama service is already running on the validated loopback endpoint.
- The exact selected model is installed locally and its `/api/show` response includes `vision` in `capabilities`.
- The test image is a harmless capture of the marker. Local model consent is explicit and bound to the current Operation/Request.

### Positive acceptance

1. Select the exact Local Ollama model; do not rely on model-name inference as proof of Vision support.
2. Initiate a visual Computer Use Operation and grant the required one-shot capture and local-model processing consent.
3. Confirm the adapter performs `POST /api/show` for the exact model before any image-bearing generation request.
4. Confirm the model's live response includes `vision`, then confirm `POST /api/generate` is sent to the same loopback Ollama service with the image payload.
5. Confirm the model identifies the harmless marker and the response remains bound to the original Request/Operation.

### Negative acceptance

- A model whose `/api/show` capabilities omit `vision`, a malformed/oversized probe response, or a failed probe must not receive an image-bearing `/api/generate` request.
- If the Request is cancelled/terminalized or its authorization becomes invalid after the capability probe, the pre-image-send callback must reject before the image-bearing POST.
- Missing callback must fail before constructing the HTTP client. No remote fallback is permitted.

Record sanitized request order, model ID, probe result, dispatch decision and final status. Do not record image bytes.

## 4. WebView — negative capability confirmation

WebView Providers are text-only for Computer Use and have no Tool adapter in the canonical matrix.

1. Select a WebView Provider and verify the capability resolver does not advertise Vision or Tool transport for it.
2. Attempt the Computer Use visual path using the same harmless marker.
3. Verify no screenshot/image bytes, Base64 image, visual-evidence reference or hidden Tool schema/call is injected into the WebView page or its Provider request.
4. Verify no fallback to API or Local Vision occurs. The operation must remain text/AX-only or report the unsupported capability.

Record Provider class, selected Provider identity, visible capability/error state and sanitized network/DOM inspection result. Do not retain raw page contents or user data.

## 5. Final disposition

| Gate | Required evidence | Status |
|---|---|---|
| API Vision positive | Exact allowlisted destination receives explicitly consented image and identifies marker | OPEN |
| API Vision negative | Unsupported/stale destination and consent fail closed before image disclosure | OPEN |
| Local Ollama positive | Live `/api/show` Vision probe precedes same-model image POST | OPEN |
| Local Ollama negative | Missing Vision or failed dispatch-time authorization prevents image POST | OPEN |
| WebView negative | No image injection, hidden Tool transport or fallback | OPEN |

Attach sanitized evidence to the project validation record only after the developer executes these checks locally. A PASS for one row does not imply the others pass. Full Task/Session E2E remains CU-H and is not part of this CU-G runbook.
