# Model Catalog Image Metadata

## Purpose

Discovery cards should display real upstream model artwork when the model publisher provides it. The UI must not present a shared decorative placeholder as if it were the model's actual image.

## Hugging Face

- The catalog first reads the documented `thumbnail` field from the model repository's `cardData` metadata.
- If absent, it reads the public `README.md` on the repository's `main` revision and extracts the first HTML `img`, Open Graph image, or Markdown image declaration. Relative image paths are resolved against that README URL.
- Only absolute HTTPS image URLs are exposed to the desktop client as `thumbnail_url`; the backend fetches only the Hugging Face README, not the referenced image.
- Missing/invalid images leave the URL absent; the desktop renders a model-seeded cyberpunk neural-core artwork rather than a letter.

## Ollama Library

- Search results provide model identifiers and canonical model-page URLs, but do not include image metadata.
- The catalog fetches each returned model page with at most four concurrent requests and a 2 MiB response cap.
- It extracts model-scoped `img`, `og:image`, and `twitter:image` metadata. Only an image hosted on `ollama.com` under that exact model's `/assets/library/{model}/` path is accepted.
- Missing pages, missing images, oversized responses, and upstream failures leave `thumbnail_url` absent. They do not fail model discovery or reuse another model's image.

## Desktop rendering

The Discovery model grid consumes `thumbnail_url` (and retains the existing `image_url`/`avatar_url` compatibility fields). A failed or missing image displays a custom cyberpunk neural-core illustration, with deterministic per-model accent variation, not an uppercase initial.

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


## Validation status for expanded image extraction and artwork

- Added source coverage for Open Graph metadata and relative README image paths.
- Local backend tests, Dart formatting/analyzer/tests, and desktop visual verification are still pending; do not treat this source update as validated.
