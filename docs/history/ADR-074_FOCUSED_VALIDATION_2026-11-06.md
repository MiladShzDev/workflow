# ADR-074 focused validation evidence — 2026-11-06

**Source tip:** `1b378b4bc1eb75af7754a984f0e0e784aa4152fd` on `main`.

**Evidence provenance:** developer-provided macOS terminal output; the assistant did not execute these commands.

From the repository's `backend/` directory:

```sh
python -m unittest tests.test_computer_use_application_intent tests.test_computer_use_approval_api -v
python -m compileall agent api tests
```

**Result:** 29 tests ran, `OK`, 0 failures/errors (7 application-intent resolver tests and 22 approval API tests). `compileall` listed the `agent`, `api`, and `tests` packages without reporting errors.

The attempted `cd backend` returned `No such file or directory` because the shell was already in `backend/`; the two validation commands then ran successfully from that directory.

**Scope:** This is focused Backend resolver/admission regression validation and Python compilation only. It does not establish full Backend suite acceptance, live macOS action success, Debug TCC readiness or ADR-073 end-to-end acceptance. Computer Use execution gates remain disabled; no OS action was executed.
