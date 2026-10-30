# Model Catalog Image Metadata

## Purpose

Discovery cards should display real upstream model artwork when the model publisher provides it. The UI must not present a shared decorative placeholder as if it were the model's actual image.

## Hugging Face

- The catalog reads the documented `thumbnail` field from the model repository's `cardData` metadata.
- Only absolute HTTPS URLs are exposed to the desktop client as `thumbnail_url`.
- A repository without a declared thumbnail has no upstream thumbnail; the UI uses a model-specific monogram fallback.

## Ollama Library

- Search results provide model identifiers and canonical model-page URLs, but do not include image metadata.
- The catalog fetches each returned model page with at most four concurrent requests and a 2 MiB response cap.
- Only an image hosted on `ollama.com` under that exact model's `/assets/library/{model}/` path is accepted.
- Missing pages, missing images, oversized responses, and upstream failures leave `thumbnail_url` absent. They do not fail model discovery or reuse another model's image.

## Desktop rendering

The model grid consumes `thumbnail_url` (and retains the existing `image_url`/`avatar_url` compatibility fields). A failed or missing image displays the model's own initial, not a generic artwork shared by every card.

## Implementation commits on `main`

- Backend catalog metadata: `b9e82c1c38d64a375155297a12350133c48dd426`.
- Desktop thumbnail rendering: `851113499881f53c20890ad55c59f291814ad349`.
- Regression tests: `c179f617be9aeb18698286bab5b9ebfaa2dff29d`.

## Validation

Focused tests cover Hugging Face HTTPS thumbnail validation, Ollama model-scoped image parsing, and thumbnail enrichment. Run locally from `backend/`:

```bash
python -m unittest tests.test_model_catalog
```

Also run the desktop Flutter format/analyzer/test commands and visually inspect both Hugging Face and Ollama Discovery cards. Record actual local output in `docs/history/VALIDATION_LOG.md`; no validation is claimed until those commands have run.
