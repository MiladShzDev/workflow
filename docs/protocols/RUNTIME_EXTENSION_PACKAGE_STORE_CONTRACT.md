# Runtime Extension Package Store Contract

**Status:** Source implemented; developer-local validation pending (2026-11-25).

## Purpose

Persist the exact signed Runtime Extension ZIP after the user explicitly approves at least one capability supported by this release (`inference.custom_protocol` or `inference.model_adapter`). A later bind or dispatch can refer to the immutable object by SHA-256 rather than uploading the archive again.

## Storage

- Root: `<Application State Root>/runtime-extension-store/sha256/<first-two-hex>/<sha256>.zip`.
- Objects are exact ZIP bytes; the key is SHA-256 of the entire archive, not the WASM module digest.
- The store is created lazily on the first approved package write. Construction does not provision directories.
- Directories use mode 0700 and objects mode 0600 on POSIX.
- Writes use a private temporary file, fsync and atomic no-overwrite link. Existing objects are verified and never replaced.
- Limits: 65 MiB per archive (the package parser limit), 128 objects and 256 MiB total.
- Symlinks, non-regular objects, hard-linked objects, digest mismatch, malformed digests and over-capacity writes fail closed.
- This batch does not delete objects or infer retention from consent state.

## Authorization boundary

- Review alone does not persist package bytes.
- Decline does not persist package bytes.
- Approval persists the exact archive and then records the selected consent.
- A stored digest is not a capability grant or an authorization token.
- Every digest-based bind/dispatch reloads the object, verifies its archive digest, parses the package, checks the current durable grant and re-admits publisher signature, manifest and module digest.
- Existing `package_base64` callers remain supported. Requests must supply exactly one of `package_base64` or `package_sha256`.

## API additions

- Review response: `package_sha256` for the reviewed exact ZIP.
- Approval response: `package_sha256` and `package_persisted`.
- Binding and dispatch: accept `package_sha256` instead of `package_base64`.

## Non-goals

No Runtime installation/activation, no automatic consent, no extension code execution during review/approval, no WASM host filesystem/network/process capability, no implicit package deletion, and no change to the standard managed GGUF generation path.

## 2026-11-25 — ADR-119 focused validation status

The package-backed model-adapter binding implementation and its focused regressions are covered by the developer-local validation PASS recorded in `docs/history/VALIDATION_LOG.md`: 152 passed, 20 subtests passed on the synchronized macOS `main` checkout at `b18cbe5de`; root diff-check completed without diagnostics. Ruff and targeted compileall passed on source commit `2a85514c`, followed only by documentation commits. The single AnyIO/Pytest `CallSpec2` deprecation warning is non-failing.

Operational acceptance remains pending a real signed Extension, active managed Runtime binding and model-backed `generate-managed` inference smoke test.
