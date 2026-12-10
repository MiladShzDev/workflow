# CU-J.2 — Local OCR and Hybrid Perception Source Slice

## Scope

CU-J.2 adds a bounded, read-only local OCR adapter over the existing Operation-owned visual evidence. It does not add a screenshot store, capture API, Action authority, target resolver or Provider Tool. The existing typed API Vision path remains `ApiVisionInferenceService`; the existing local Ollama image adapter remains capability-probed and independent. Neither is replaced by OCR.

## Implementation

- `backend/agent/computer_use/local_ocr.py` defines the typed `LocalOCRService`, `OCRTextLine`, and `LocalOCRResult` contract.
- `backend/agent/computer_use/local_ocr_vision.swift` uses Apple's Vision `VNRecognizeTextRequest` on macOS. It accepts only one bounded PNG file and emits normalized image-space bounding boxes.
- The Python adapter validates PNG structure and the existing 4 MiB / 4,194,304-pixel limits through `VisualEvidenceStore`, requires a distinct authenticated local-OCR consent bound to Operation, Request, Conversation, proposal digest, Provider, Model and destination, and invokes the fixed helper through the existing managed `ProcessManager` boundary.
- Input is placed in a private request-scoped temporary directory and removed on exit. No image bytes are returned, logged, persisted or sent to a Provider.
- OCR output is bounded to 256 lines, 256 characters per line and 32 KiB of final joined text, including line separators. Geometry and confidence are finite and range-checked. Sensitive labels and their following value line, plus common credential-shaped values, are redacted.
- Output is typed as `untrusted_observation`; it is descriptive evidence only and cannot authorize or create an Action target.
- The Desktop API client independently validates the OCR response schema, exact line/text projection, 32 KiB total text budget, 256-line/256-character limits, confidence range and normalized bounding-box geometry before exposing the result to the local target-resolution prompt.

## End-to-end source integration

- Desktop presents a distinct default-off local OCR consent in the per-Operation decision. The Backend persists it against the exact Operation, Request, Conversation, approved proposal digest, Provider and Model; it is not inferred from capture, local image-processing or API Vision consent.
- The authenticated per-Operation `POST /local-ocr` route verifies the active Request/Operation, exact capture and OCR consent, enabled original local Ollama Provider, Operation deadline and exact VisualEvidenceStore reference/application ownership. The route accepts an opaque evidence reference only; it does not accept image bytes or arbitrary paths.
- The existing `VisualEvidenceStore` atomically consumes one local OCR attempt on the exact evidence entry before starting the helper. The attempt is consumed even if OCR fails and is released only with the evidence lifecycle. This prevents repeated helper launches without creating a second registry.
- The fixed Swift helper is invoked through the existing ProcessManager with Request cancellation and Operation deadline. Its bounded, redacted result is marked `untrusted_observation`; Desktop caches the text only for the current Operation run and supplies it only to the same local Ollama model as descriptive context. It cannot authorize or create an Action target.
- API Vision and local Ollama image inference remain independent adapters with their own exact destination/capability consent. Local OCR consent does not authorize image submission, remote disclosure, provider fallback or fan-out.

## Local validation

Run from `backend/`:

```bash
python -m pytest -q tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
ruff check agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py tests/test_computer_use_local_ocr.py tests/test_computer_use_operation_api.py tests/test_computer_use_visual_evidence_store.py
python -m compileall -q agent/computer_use/local_ocr.py agent/computer_use/visual_evidence_store.py api/computer_use_approvals.py
```

On macOS, also validate the helper against the deployment SDK/runtime and perform an OCR smoke test using a non-sensitive fixture. Repository-side source commits are not local validation evidence. Consent/route integration is now implemented; CU-J.2 remains partial until the focused Backend regressions for the one-shot claim are rerun locally, followed by the macOS SDK/runtime type-check and a non-sensitive OCR smoke test.
