# CU-J.2 — Local OCR and Hybrid Perception Source Slice

## Scope

CU-J.2 adds a bounded, read-only local OCR adapter over the existing Operation-owned visual evidence. It does not add a screenshot store, capture API, Action authority, target resolver or Provider Tool. The existing typed API Vision path remains `ApiVisionInferenceService`; the existing local Ollama image adapter remains capability-probed and independent. Neither is replaced by OCR.

## Implementation

- `backend/agent/computer_use/local_ocr.py` defines the typed `LocalOCRService`, `OCRTextLine`, and `LocalOCRResult` contract.
- `backend/agent/computer_use/local_ocr_vision.swift` uses Apple's Vision `VNRecognizeTextRequest` on macOS. It accepts only one bounded PNG file and emits normalized image-space bounding boxes.
- The Python adapter validates PNG structure and the existing 4 MiB / 4,194,304-pixel limits through `VisualEvidenceStore`, requires a distinct authenticated local-OCR consent bound to Operation, Request, Conversation, proposal digest, Provider, Model and destination, and invokes the fixed helper through the existing managed `ProcessManager` boundary.
- Input is placed in a private request-scoped temporary directory and removed on exit. No image bytes are returned, logged, persisted or sent to a Provider.
- OCR output is bounded to 256 lines, 256 characters per line and 32 KiB total text. Geometry and confidence are finite and range-checked. Sensitive labels and their following value line, plus common credential-shaped values, are redacted.
- Output is typed as `untrusted_observation`; it is descriptive evidence only and cannot authorize or create an Action target.

## Explicit integration boundary

This source slice does not yet expose a route or Desktop consent control for `destination=local_ocr`. Existing capture consent is not treated as OCR consent. The new adapter therefore remains unconnected until the Desktop decision contract and per-Operation API can carry and verify this distinct consent end-to-end. API Vision continues to require the existing exact API destination consent and local Ollama continues to require its live capability probe. No provider fallback or fan-out is introduced.

## Local validation

Run from `backend/`:

```bash
python -m pytest -q tests/test_computer_use_local_ocr.py
ruff check agent/computer_use/local_ocr.py tests/test_computer_use_local_ocr.py
python -m compileall -q agent/computer_use/local_ocr.py tests/test_computer_use_local_ocr.py
```

On macOS, also validate the helper against the deployment SDK/runtime and perform an OCR smoke test using a non-sensitive fixture. Repository-side source commits are not local validation evidence. CU-J.2 remains partial until the consent/route integration and local macOS validation are complete.
