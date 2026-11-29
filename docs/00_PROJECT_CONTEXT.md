## 2026-11-29 — llama.cpp release portability audit (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

The release audit now has an opt-in macOS Mach-O dependency/RPATH check that covers every packaged executable and dylib and rejects machine-local Homebrew references. Regression tests and the release runbook are updated. Local validation is pending; this does not provision a signed release, trust root or replay checkpoint and does not enable managed installation. See `docs/protocols/RUNTIME_PACKAGING_AUDIT.md`, `docs/protocols/RUNTIME_RELEASE_RUNBOOK.md` and `docs/history/VALIDATION_LOG.md`.

