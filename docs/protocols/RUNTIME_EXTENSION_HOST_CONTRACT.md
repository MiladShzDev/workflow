# Runtime Extension Host & OpenAI Protocol Contract — Batch 3

**Status:** Source implementation committed; developer-local validation pending. The extension execution boundary is fail-closed unless a trusted application-owned sandbox implementation is supplied.

## Signed extension package v1

An extension package consists of exact manifest bytes, a detached Ed25519 signature envelope, and one raw WebAssembly module. The manifest is bounded to 64 KiB and contains only schema version, extension identity/version, publisher identity, ABI, module size/SHA-256, and declared capabilities. The module is bounded to 64 MiB and must begin with the WebAssembly v1 magic/version header.

The signature covers the exact manifest bytes. The signing key must be active in a release-owned `RuntimeManifestTrustStore`, its trust domain must begin with `runtime-extension-`, and the configured key-to-publisher binding must match the manifest publisher. Existing revoked-key handling is reused: revoked keys are absent from active trusted keys.

## Capability grants and sandbox boundary

Declared capabilities are restricted to:
- `inference.custom_protocol`
- `source.metadata_read`
- `installer.plan_contribute`

Admission verifies signature, publisher binding, module digest/size/format, ABI and the explicit grant subset. Admission is not execution authorization. Runtime execution requires an app-owned sandbox implementation that declares and enforces all of: no filesystem, no network, no subprocess, no environment access, bounded memory and bounded fuel. Missing or incomplete isolation fails closed. Input/output and resource policies are bounded. No in-process Python import, arbitrary shell, host path, environment inheritance or implicit network grant exists.

**Current implementation limit:** this batch defines the signed admission and sandbox dispatch contract but does not ship a concrete WASM engine/runtime. Therefore extension modules can be verified and staged by a caller, but cannot execute until a reviewed sandbox backend is integrated. A fake sandbox in unit tests proves dispatch gating only, not OS/WASM isolation.

## OpenAI-compatible inference protocol

The core adapter sends a bounded non-streaming Chat Completions request to the fixed `/v1/chat/completions` path. Origins must be explicitly allowlisted. Plain HTTP is accepted only for loopback endpoints; redirects and ambient proxy environment are disabled. Prompt, token count, timeout and response size are bounded. No credentials are sourced from descriptors or environment.

## Trust and lifecycle boundaries

- A descriptor or extension manifest is untrusted until exact-byte signature verification succeeds.
- Extension signature trust is publisher-bound and separate from Runtime Manifest v2 signing/replay state.
- Capability grants are explicit inputs and must be derived from user-reviewed consent by the caller.
- This module does not provision trust roots, persist grants, fetch modules, map descriptors to Manifest v2, install packages, register runtimes, activate them, or assert readiness.
- Batch 4 must integrate verified extension identity and grants with UMRMP review/consent and durable lifecycle state before production use.

## Validation commands

Run from `backend/`:
```bash
ruff check agent/inference/runtime_extension_host.py agent/inference/runtime_openai_protocol.py tests/test_runtime_extension_host.py
python -m unittest tests.test_runtime_extension_host
python -m compileall agent/inference/runtime_extension_host.py agent/inference/runtime_openai_protocol.py
```
