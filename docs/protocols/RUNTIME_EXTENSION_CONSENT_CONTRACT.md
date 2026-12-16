# Runtime Extension Trust and Capability Consent Contract

## 1. Scope and authority

This contract defines how a signed Runtime Extension package is reviewed and how the user grants a bounded capability subset. It is separate from the UMRMP Runtime package installation consent API.

The authorities remain distinct:

- Release-owned Extension trust configuration determines which Ed25519 publisher keys and Extension identities can be admitted.
- `RuntimeExtensionHost` verifies the exact signed manifest and module digest.
- Desktop presents the verified identity and requested capabilities and obtains explicit user approval.
- `RuntimeExtensionStateStore` durably records the exact package-scoped decision.
- The existing managed Runtime Registry and `RuntimeExtensionProtocolDispatcher` remain the only authority for later Runtime binding and dispatch.

A consent decision does not install, bind, activate, execute, or mark an Extension or Runtime ready.

## 2. Release-owned trust configuration

The macOS Runner reads only `runtime-extension-trust-config.json` from the signed application bundle in Release builds. It passes the validated document to the child Backend as `MYAGENT_RUNTIME_EXTENSION_TRUST_CONFIG`. The child environment is constructed explicitly; caller environment values are not inherited.

The document is bounded to 64 KiB and has this exact schema:

```json
{
  "schema_version": 1,
  "trust_store": {
    "schema_version": 1,
    "trust_domain": "runtime-extension-<release-domain>",
    "keys": [
      {
        "key_id": "<reviewed-key-id>",
        "algorithm": "Ed25519",
        "public_key": "<canonical-unpadded-base64url-32-byte-public-key>"
      }
    ],
    "revoked_key_ids": []
  },
  "publisher_by_key_id": {
    "<reviewed-key-id>": "<publisher-id>"
  },
  "revoked_extension_ids": []
}
```

The publisher map must cover every active trust-store key exactly. Key IDs, publisher IDs and revoked Extension IDs are validated. Trust domains must begin with `runtime-extension-`. Release rejects the dedicated Debug prefix `runtime-extension-myagent-debug-`.

Debug builds never fall back to Release trust. They accept only an explicitly selected external file at `MYAGENT_DEBUG_RUNTIME_EXTENSION_TRUST_CONFIG_PATH`, outside the app bundle, with the isolated `runtime-extension-myagent-debug-` trust-domain prefix.

Only public keys are shipped. Private signing seeds remain outside the repository and app bundle. Trust changes require a reviewed application release. No HTTP endpoint, user setting, descriptor, model metadata or Extension package can add or replace trust roots.

The checked-in `desktop/macos/Runner/runtime-extension-trust-config.json` is deliberately `{}`. Therefore the current source tree does not contain production trust roots and packaged consent remains disabled until release/security owners provide reviewed public-key and publisher-binding values. No key, publisher identity or production trust domain is fabricated.

## 3. Extension package container

Desktop selects one ZIP package and uploads it to the authenticated local Backend. The archive must contain exactly these three regular files at its root:

- `manifest.json` — exact signed Extension Manifest v1 bytes.
- `signature.json` — detached Ed25519 signature envelope.
- `module.wasm` — exact WebAssembly module bytes.

Directories, duplicate names, path components, symlinks, special files, encryption, unsupported compression, ZIP64/multi-disk archives and excessive compression ratios are rejected. The archive is bounded to 65 MiB; the module is bounded to 64 MiB, manifest to 64 KiB and signature envelope to 16 KiB. The parser bounds central-directory entry count before opening the archive.

The Host verifies publisher/key binding, Ed25519 signature, Extension revocation policy, module size and SHA-256, WASM header and manifest schema. Review never executes the module.

## 4. API

All endpoints require `require_local_desktop_client` authentication.

### `GET /api/v1/runtime-extensions/consent/status`

Returns whether a release-owned Host and durable state store are configured, whether the durable state store is independently available, the trust domain when configured, and the capability identifiers this release can grant. It does not reveal public-key bytes. Existing grants remain listable/revocable through the state store even when the current release trust Host is unavailable; new package review/approval remains disabled.

### `POST /api/v1/runtime-extensions/consent/review`

Accepts the ZIP bytes with content type:

`application/vnd.myagent.runtime-extension+zip`

Returns a random 10-minute review ID, verified Extension identity (Extension ID, version, publisher, signing key ID, ABI and module digest), requested capabilities, grantable capabilities and unsupported capabilities. The server retains the verified package in memory only, in a bounded process-local review session; package bytes are never written to the durable consent store. Sessions are one-use, capped at 32 and collectively retain no more than 64 MiB of module bytes; at most one package verification runs concurrently. Expired sessions are purged on use and by the Backend's periodic cleanup loop.

### `GET /api/v1/runtime-extensions/consent/grants`

Returns only currently effective durable grants. Each entry includes the exact package identity and effective capability subset; declined, fully revoked and release-revoked identities are omitted.

### `POST /api/v1/runtime-extensions/consent/revoke-capability`

Accepts the exact package identity (Extension ID, version, publisher, signing key ID and module digest), one capability and a bounded reason. The capability must currently be granted to that exact identity. The API persists an irreversible package-scoped revocation tombstone; it cannot revoke an arbitrary or ungranted capability. Desktop lists current grants and provides a per-capability Revoke action. Revocation blocks future dispatch but does not forcibly terminate an already-running guest invocation.

### `POST /api/v1/runtime-extensions/consent/decisions`

Accepts exactly:

```json
{
  "review_id": "<server-issued-32-hex-id>",
  "action": "approve",
  "capabilities": ["inference.custom_protocol"],
  "acknowledged_identity": true
}
```

The decision endpoint accepts no manifest, signature, module, publisher, digest, key, path or grant data from the client. It consumes the server-owned review session, re-runs signature and digest admission against the current release Host, validates the selected subset and durably records the decision. Expired or reused review IDs fail.

Decline requires an empty capability list. Approval requires at least one supported capability. The current release can grant `inference.custom_protocol` and `inference.model_adapter`. The latter is grantable only when the exact signed manifest contains a valid `myagent-model-adapter/1` declaration with bounded supported-format and supported-task lists. `source.metadata_read` and `installer.plan_contribute` remain unsupported. A model-adapter grant records consent to the signed declaration; it does not yet register an executable inference adapter, bind it to a Runtime, or make it available to `generate-managed`.

Responses explicitly report that execution, installation and activation did not start.

## Durable binding state evolution

The existing `RuntimeExtensionStateStore` remains the durable authority for consent, revocation and Runtime Extension bindings. The model-adapter implementation adds a separate `model_adapter_bindings` collection in state schema v2; it does not reuse the `inference.custom_protocol` binding records. Existing schema-v1 state is migrated in memory on read, preserving all prior consent, revocation and protocol-binding entries and initializing the model-adapter collection empty. The next atomic state write stores schema v2. A binary that does not understand schema v2 must reject it rather than ignore or rewrite unknown authorization records.

A model-adapter binding is scoped to the complete active Runtime candidate, exact signed Extension identity, immutable ZIP digest, ABI, model format and task. Creating one requires a current package-scoped `inference.model_adapter` grant and a matching signed declaration. A binding does not itself activate a Runtime, authorize inference without fresh execution-time checks, or prove that the Extension is executable.

## 5. Durable identity and lifecycle

The durable state store contains authorization metadata only; it does not retain the ZIP, manifest or WASM module bytes. A grant is bound to the exact tuple:

`extension_id + version + publisher_id + signing_key_id + module_sha256`

The existing bounded `runtime-extensions.json` store persists consent under the validated Application State Root using the managed Runtime cross-process lock, private atomic publication and fsync. Decline records a durable negative decision. A new package digest, version, publisher or signing key does not inherit an earlier grant.

A later Runtime protocol binding must separately reference an exact registered Runtime ID/version/target and must pass the existing `inference.custom_protocol` consent check. Consent alone does not create that binding. Revocation blocks future dispatches; it does not forcibly terminate an already-running bounded guest invocation.

## 6. Non-goals and remaining gates

This contract does not add Extension discovery, download, installation, descriptor-to-Manifest-v2 mapping, Runtime binding UI, host capability APIs for unsupported capabilities, or separate OS-process/kernel isolation. Wasmtime remains an in-process WebAssembly isolation boundary. The empty checked-in Release trust resource means production approval is intentionally unavailable until reviewed Release values are supplied.

## 7. Focused validation commands

Run from `backend/`:

```bash
ruff check agent/inference/runtime_extension_release.py agent/inference/runtime_extension_package.py api/runtime_extensions.py main.py tests/test_runtime_extension_release.py tests/test_runtime_extension_api.py
python -m unittest tests.test_runtime_extension_release tests.test_runtime_extension_api tests.test_runtime_extension_runtime tests.test_runtime_extension_host tests.test_runtime_wasmtime_sandbox
python -m compileall -q agent/inference/runtime_extension_release.py agent/inference/runtime_extension_package.py api/runtime_extensions.py main.py tests/test_runtime_extension_release.py tests/test_runtime_extension_api.py
```

Run Desktop tests from `desktop/`:

```bash
flutter test test/native_inference_service_test.dart
flutter analyze lib/screens/native_inference_screen.dart lib/screens/runtime_extension_consent_section.dart lib/services/native_inference_service.dart
```

Run macOS Runner tests using the existing Xcode RunnerTests scheme. Local validation is required; GitHub Actions is not acceptance evidence.

## Runtime binding and protocol invocation

Consent approval alone does not bind or execute an Extension. After approval, the local Desktop client must explicitly call `POST /api/v1/runtime-extensions/bindings` with the signed package and protocol ID. The Backend binds it to the exact currently active managed Runtime ID/version/target; clients cannot choose a Runtime identity.

Invocation uses `POST /api/v1/runtime-extensions/dispatch`. The signed ZIP package is re-supplied and re-admitted on every call. The durable package-scoped grant and binding are rechecked by the protocol dispatcher before Wasmtime execution. Input is bounded to 256 KiB. Revocation or Runtime deactivation blocks subsequent calls. These APIs do not install, activate, or mark a Runtime ready, and the package archive is not persisted by the invocation API.


## 8. Model-adapter declaration and consent

A Manifest v1 package may optionally contain `model_adapter` with exactly `abi`, `supported_formats` and `supported_tasks`. The ABI must be `myagent-model-adapter/1`; each support list contains 1–8 unique lowercase tokens. The `inference.model_adapter` capability and this object are paired: requesting the capability without the object, or including the object without the capability, is rejected. The complete object is covered by the publisher signature because verification remains over the exact manifest bytes.

Review returns the verified adapter ABI, formats and tasks. Desktop can grant or revoke `inference.model_adapter` independently of `inference.custom_protocol`. This is not execution permission for arbitrary host APIs: the extension still has no filesystem, network, process or environment access. A later implementation must add a host-mediated model request/response ABI and bind the adapter to the exact active managed Runtime before generation can use it.

## 2026-11-25 — ADR-119 model-adapter execution implementation and validation update

The earlier declaration/consent-only descriptions above are historical and are superseded for model-adapter execution by ADR-119 and `docs/protocols/RUNTIME_EXTENSION_HOST_CONTRACT.md`. The following implementation is now source-committed and has passed focused developer-local validation:

- A package-store-backed `POST /api/v1/runtime-extensions/model-adapter/bindings` endpoint binds an immutable stored package digest and declared model format/task to the exact active Runtime candidate; the client cannot select Runtime identity.
- Managed generation revalidates the signed package, module digest, exact candidate fingerprint, current package-scoped grant and revocation state, and holds a Runtime execution lease across prepare, trusted-driver execution and finalize.
- The Extension uses separate fresh-instance no-import Wasmtime calls for prepare/finalize. The trusted app-owned driver remains the only authority for model files, executable selection and process lifecycle.
- Focused validation on the synchronized macOS `main` checkout at `b18cbe5de`: 152 passed, 20 subtests passed, one non-failing AnyIO/Pytest `CallSpec2` deprecation warning; root diff-check completed without diagnostics. Ruff 0.17.6 and targeted compileall passed on source commit `2a85514c`. Full evidence is recorded in `docs/history/VALIDATION_LOG.md`.

**Trust provisioning gate:** the checked-in `desktop/macos/Runner/runtime-extension-trust-config.json` is intentionally empty, so production Release approval is unavailable until reviewed public keys and publisher bindings are supplied through the application release process. Debug builds accept only an explicitly selected external trust file via `MYAGENT_DEBUG_RUNTIME_EXTENSION_TRUST_CONFIG_PATH` and require the isolated `runtime-extension-myagent-debug-` trust-domain prefix; Debug does not fall back to Release trust. Never add private signing material to the repository or app bundle.

**Remaining operational gate:** exercise a real signed Extension package under an appropriately provisioned Debug trust configuration (or a reviewed Release build), bind it to an active managed Runtime, and complete a model-backed `generate-managed` smoke test. Focused regression PASS is not operational acceptance.
