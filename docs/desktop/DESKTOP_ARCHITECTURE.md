## 2026-10-21 — Reconstruct unpathed ChatGPT CHAT/QUESTION deltas (VALIDATION PENDING)

A completed ChatGPT SSE stream can contain assistant response fragments as records with a string-valued v but no operation/path fields. For CHAT/QUESTION only, the extractor appends these fragments in stream order after an assistant content patch establishes the active response. The generic extraction path remains strict to avoid accepting unrelated protocol strings. Regression coverage is committed; local Flutter validation and live macOS E2E remain pending. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## 2026-10-21 — Fresh ChatGPT conversation for semantic admission

ChatGPT semantic admission now starts by requesting a fresh conversation, then Stage B still starts a separate fresh conversation. This mitigation targets a user-reported terminal stream containing `model_editable_context` and assistant `code` events without a semantic contract. If the New Chat control/composer cannot be confirmed, the request fails closed. Live macOS validation is pending; this does not prove root cause. Phase 25.7 remains OPEN / NOT ACCEPTED.

---

## ChatGPT response lifecycle boundary (2026-10-21)

For `CHAT` and `QUESTION`, Flutter Bridge must not publish a response from a merely stable DOM/body sample. It waits for a request-correlated ChatGPT SSE capture that is both available and terminal, then evaluates the extracted network response and only then permits the existing DOM fallback. This prevents thinking/tool deltas and intermediate media prompts from being accepted as final answers. Terminal gating and content reconstruction are separate concerns: the mixed-delta regression test covers patch/string-delta reconstruction, while local test execution and real macOS E2E remain required. See ADR-051 and `docs/history/VALIDATION_LOG.md`.

---

# Desktop Architecture

## Flow
Flutter Desktop UI → WebView Provider UI → Flutter Bridge → FastAPI.

Desktop مسئول presentation، provider lifecycle و bridge transport است؛ Workspace mutation در Backend/Local Agent انجام می‌شود.

## UI Surfaces
- Task submission/status/cancellation
- Provider WebView
- Request history
- Metrics
- Workspace explorer

## Reliability
WebView/Bridge باید request identity و lifecycle را حفظ کنند. UI نباید فرض کند operation موفق شده مگر backend state آن را تأیید کند.

## Compatibility
تغییرات UI نباید API یا request lifecycle contract را بدون تصمیم معماری بشکنند.


## Provider response presentation

Task result text is passed to `RichResponseRenderer` instead of being unconditionally shown as a plain string. The renderer supports GitHub-flavored Markdown and a sanitized static-HTML subset; it allowlists tags and safe URL schemes, drops scripts/active embedded content and unsafe CSS, permits a narrow inline-style subset, opens approved links externally, and loads public HTTP(S) images. Typography, headings, lists, blockquotes, inline code and Markdown tables receive dedicated presentation styles. Fenced code blocks are rendered as dedicated Flutter widgets with a language label, selectable horizontally scrollable source, and a copy-to-clipboard action. Images use bounded sizing, a loading indicator and a readable failure fallback. File entities render metadata cards and only expose a link when a safe URL is explicitly supplied. Plain text remains selectable. Provider-specific tags without source metadata must use readable fallbacks rather than leak raw component syntax or invent image/citation URLs. Implementation: `desktop/lib/widgets/rich_response_renderer.dart`; focused tests, formatter/analyzer and real macOS E2E remain unverified.
