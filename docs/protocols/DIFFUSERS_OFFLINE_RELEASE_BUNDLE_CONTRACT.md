# Diffusers Offline Release Bundle Contract

**Contract ID:** `myagent.diffusers-offline-release.v1`  
**Format version:** `1`  
**Status:** Batch 1 contract and Batch 2 focused builder validation PASS; actual target-host bundle build pending  
**Initial target:** macOS 15.0+ / Apple Silicon arm64 / CPython 3.14 / ABI `cp314` / Metal intent

## 1. Purpose and boundary

This contract defines the metadata identity of a transferable Diffusers Python dependency bundle. It is deliberately separate from the online PyPI resolver contract.

The contract validates a manifest mapping and dependency metadata only. It does not:
- open or extract ZIP archives;
- verify that wheel or lock bytes match declared size/SHA-256;
- fetch PyPI metadata or resolve dependencies online;
- establish publisher identity, signatures, provenance approval, or malware safety;
- install packages, create a Runtime, or prove MPS inference.

Those checks belong to the bundle builder and offline installer batches. A well-formed manifest is not proof that the archive contains the declared bytes.

## 2. Canonical archive layout

The v1 archive member set is exact:

```text
manifest.json
requirements.lock.txt
wheels/
  <one wheel file per manifest inventory entry>
```

The wheel member path is `wheels/<filename>`. Directory entries may be omitted by ZIP writers; no unlisted file/member is permitted. Audit/provenance reports and the archive-level checksum are release sidecars, not additional v1 archive members. Model weights are never part of this bundle.

## 3. Manifest schema

Top-level keys are exact; missing and unknown keys are rejected:

| Field | Contract |
|---|---|
| `schema` | `myagent.diffusers-offline-release.v1` |
| `bundle_format_version` | Integer `1` (booleans are not integers for this field) |
| `runtime_id` | `diffusers` |
| `target` | Exact macOS/arm64/Metal-intent target below |
| `python` | Exact CPython 3.14 / cp314 target below |
| `roots` | Exact pinned root distribution map below |
| `lock` | Exact lock filename, byte count, SHA-256 |
| `wheels` | Canonically sorted complete distribution inventory |
| `bundle_fingerprint` | SHA-256 of canonical manifest content excluding this field |

### Target

```json
{
  "os": "darwin",
  "architecture": "arm64",
  "backend": "metal",
  "macos_min_version": "15.0"
}
```

### Python

```json
{
  "implementation": "cpython",
  "version": "3.14",
  "abi": "cp314"
}
```

The initial v1 target is intentionally narrow. Other Python minors, architectures, operating systems, ABIs, or backend targets require a separately versioned/explicitly supported target contract; they must not be inferred from a wheel's tags.

### Pinned roots

```json
{
  "torch": "2.15.0",
  "diffusers": "0.43.0",
  "transformers": "5.24.1",
  "accelerate": "1.16.0"
}
```

### Lock record

```json
{
  "filename": "requirements.lock.txt",
  "size_bytes": 123,
  "sha256": "<64 lowercase hexadecimal characters>"
}
```

The lock is a reproducibility/audit artifact. It is not a substitute for the explicit wheel inventory and must not cause pip to resolve dependencies at install time.

### Wheel inventory record

Each wheel record has exactly these fields:

```json
{
  "project": "example-distribution",
  "version": "1.2.3",
  "filename": "example_distribution-1.2.3-py3-none-any.whl",
  "size_bytes": 123,
  "sha256": "<64 lowercase hexadecimal characters>",
  "tags": ["py3-none-any"],
  "requires_python": ">=3.11",
  "requires_dist": []
}
```

Rules:
- `project` is PEP 503 normalized (canonicalized) distribution name.
- Filename must parse as a wheel and encode the same normalized project and version.
- Declared tags must exactly equal the tags encoded in the wheel filename, be unique and sorted, and intersect the supported CPython 3.14/macOS arm64 tag set.
- `size_bytes` is a positive integer; booleans are rejected. Per-wheel and aggregate limits are enforced.
- SHA-256 is exactly 64 lowercase hexadecimal characters.
- `requires_python` is null or a valid specifier that admits Python 3.14.0.
- `requires_dist` contains bounded PEP 508 requirement strings. Active requirements with direct URLs or extras are rejected by v1. Environment markers are evaluated against the fixed CPython/macOS arm64 base environment.
- Distribution names and filenames must be unique. Inventory order is canonicalized by normalized project name and noncanonical input order is rejected.
- All four pinned roots must exist at their exact versions. Every active dependency must exist at a satisfying version. Every listed distribution must be reachable from a root; unreferenced/extra distributions are rejected.

## 4. Fingerprint algorithm

The manifest fingerprint is:

1. Copy the complete manifest mapping.
2. Remove only `bundle_fingerprint`.
3. Serialize as UTF-8 JSON with sorted object keys, separators `,` and `:`, ASCII escaping enabled, and non-finite numbers disallowed.
4. SHA-256 the resulting bytes and encode as lowercase hexadecimal.

The fingerprint binds target, Python/ABI, roots, lock identity, wheel inventory, hashes, sizes, tags and dependency metadata. It is a content identity, not a digital signature and not publisher authentication.

The Runtime candidate identity is separately derived from the validated local manifest. It includes the bundle fingerprint and exact wheel distribution/version/filename/size/hash inventory. It does not authorize installation or set `installable=true`.

The ZIP file itself requires a separate archive SHA-256 in the builder output; that digest is not recursively embedded in the manifest.

## 5. Deterministic validation failures and resource bounds

The implementation exposes stable error identifiers prefixed by `diffusers_offline_`. Validation rejects malformed/duplicate JSON keys, unknown/missing fields, unsupported target/schema, invalid lock metadata, malformed wheel identity/tags, duplicate distributions/filenames, noncanonical inventory, incompatible Python/platform tags, root mismatch, dependency closure errors, size limits and fingerprint mismatch.

Current v1 ceilings: 128 wheels, 256 MiB per wheel, 1 GiB aggregate wheel bytes, 8 MiB lock file, 256 active requirements per wheel, 64 tags per wheel, and 2 MiB manifest JSON.

## 6. Compatibility and evolution

- Unknown schema identifiers and format versions fail closed.
- v1 target is CPython 3.14 only. Do not silently treat a future CPython minor or ABI as compatible.
- Additive top-level or wheel fields are not accepted in v1; a schema/format version change is required.
- A future target matrix or changed root versions requires an explicit contract change and new tests.
- The online `DiffusersWheelhouseContract` remains the resolver/acquisition contract. This offline release manifest is not a replacement for it and contains no PyPI URL.

## 7. Security and status semantics

Manifest SHA-256 values bind declared bytes when the archive consumer independently recomputes them; they do not prove who published those bytes. Provenance, publisher identity, signature status, human review, structural review and installability remain separate evidence fields.

The Batch 1 contract and Batch 2 focused source validation are **PASS** based on developer-reported local evidence (31 focused tests, Ruff clean, compileall and diff-check clean). The actual target-host bundle build has not yet run. No release bundle was built or installed by this Batch 1 change. Archive member validation, byte verification, bundle creation and managed installation remain later batch responsibilities.


## 8. Builder output and verification

The Batch 2 builder runs on the supported Apple Silicon macOS / CPython 3.14.6+ host and reuses the existing PyPI resolver, hash-pinned lock generation and wheel acquisition. The v1 release archive is a separate artifact from the legacy `wheelhouse/` archive retained for existing audit tooling.

The release ZIP contains exactly:
- `manifest.json`
- `requirements.lock.txt`
- `wheels/<filename>` for every manifest wheel

The builder serializes the manifest deterministically, stores already-compressed wheel bytes without recompression, fixes ZIP member timestamps and ordering, then reopens the completed archive. It verifies the exact unique member set, regular-file member types, manifest schema/fingerprint, lock bytes/size/SHA-256, and every wheel's byte count and SHA-256. Any missing, extra, duplicate, incompatible, corrupt or unreferenced distribution fails the build.

The output directory contains the release ZIP, a detached `.sha256` checksum sidecar, and `wheelhouse-audit.json` with the release bundle fingerprint and archive digest. The existing resolver report and wheelhouse audit archive remain available for the current provenance/structural-review tools. Provenance is not automatically evaluated by the builder and remains explicitly `not_evaluated` until the separate provenance workflow runs.

The builder does not install or import wheels. The former `--run-offline-install-smoke` option is removed because package installation/import executes package-controlled code and the previous builder path did not establish the required macOS isolation boundary. Build success, archive integrity, provenance, publisher identity, signatures, security approval and installability remain separate statuses; the builder always leaves installability/security/activation flags false.

## 9. Batch 3 — read-only transferred archive verification

`backend/agent/inference/diffusers_offline_bundle_verifier.py` adds a read-only archive verification boundary. The caller must provide the detached archive SHA-256; the verifier checks the archive as a regular non-symlink file, bounded archive size, exact unique member inventory, ZIP member path/type constraints, manifest schema/fingerprint, lock bytes and each wheel's declared size/SHA-256. It also checks ZIP CRCs.

This stage does not extract members, create a wheelhouse, invoke pip, import packages, create a venv, write a Runtime Registry record, or activate a Runtime. The returned `VerifiedDiffusersOfflineBundle` is integrity evidence only; `installable` remains false. A matching checksum is not publisher authentication, provenance approval, or malware review. Package execution remains blocked until a supported macOS isolation boundary is available.


## 10. Batch 3 verifier validation evidence

Developer-reported focused local validation for the read-only verifier:
- `python -m pytest tests/test_diffusers_offline_bundle_verifier.py -q`: 6 passed; two warnings (AnyIO/pytest `CallSpec2` deprecation and intentional duplicate ZIP member fixture warning).
- `ruff check agent/inference/diffusers_offline_bundle_verifier.py tests/test_diffusers_offline_bundle_verifier.py`: all checks passed after test lint fixes.
- `python -m compileall -q agent/inference/diffusers_offline_bundle_verifier.py`: successful before the final test-only lint cleanup.
- `git diff --check`: successful before the final test-only lint cleanup.

This evidence closes focused validation of the verifier slice only. It does not validate installation, package execution, Managed Runtime integration/activation, publisher identity, security approval or MPS inference. The two latter checks (compileall and diff-check) should be rerun against the post-cleanup working tree when convenient.

## Offline Runtime candidate identity

The offline candidate schema is `myagent.diffusers-offline-runtime-candidate.v1`. It is derived only from `VerifiedDiffusersOfflineBundle`, and candidate creation re-runs archive verification against the detached archive SHA-256 and compares archive size, manifest identity and bundle fingerprint. Its deterministic fingerprint binds the target, CPython version, bundle fingerprint, archive digest/size and sorted wheel project/version/size/digest tuples. The source kind is `offline_bundle`; it is not interchangeable with the PyPI-bound direct-upstream candidate. Integrity verification does not establish publisher identity, signature, malware safety or installability. The candidate always reports `installable=false` and `installation_status=not_installed` until the managed installer has a validated macOS isolation boundary.

## Offline Runtime candidate identity — Batch 3 follow-up

`backend/agent/inference/diffusers_offline_bundle_candidate.py` defines the separate `myagent.diffusers-offline-runtime-candidate.v1` identity for a transferred bundle. It accepts only the read-only verifier's `VerifiedDiffusersOfflineBundle`, re-verifies the archive against the detached SHA-256, and binds target, CPython version, bundle fingerprint, archive digest/size and sorted wheel project/version/size/digest tuples into a deterministic candidate fingerprint.

The candidate trust state is integrity-only: `trust_status=bundle_integrity_verified_only`; publisher identity and signed-candidate binding remain false; `installable=false` and installation status remains `not_installed`. This candidate is deliberately separate from the existing PyPI-metadata-bound candidate. It performs no pip invocation, package execution, Registry publication or Runtime activation.

Focused developer-local validation: 9 tests passed (2 warnings); targeted Ruff passed after import-order correction; compileall and diff-check completed without reported diagnostics. See `docs/history/VALIDATION_LOG.md`.

## Batch 3 — macOS offline execution isolation boundary

Added `backend/agent/inference/diffusers_offline_sandbox.py` as a dedicated fail-closed Seatbelt runner for the future offline managed installer. It uses `/usr/bin/sandbox-exec` with a deny-by-default profile, explicit `(deny network*)`, bounded filesystem reads (system roots, the selected host Python roots and the private staging root), and writes limited to the private staging root plus `/dev/null`. The preflight runs only `/usr/bin/true`; every package-controlled command must pass this preflight before launch. The runner uses argument arrays, a sanitized caller-supplied environment, bounded timeout, process-group cancellation and no shell.

This is an isolation primitive only. It is not yet connected to the managed Diffusers offline install lifecycle. A nonzero/aborted sandbox preflight blocks execution; it must never fall back to the general unsandboxed Runtime command runner. The host's previously observed `sandbox-exec` SIGABRT means real installation remains blocked until the target host passes this preflight and the complete install path is integrated and validated.

## Batch 3 — Managed Runtime offline install path

`RuntimeManifestV2Installer.install_diffusers_offline_bundle()` now connects the verified transferred ZIP and offline-specific candidate to the existing managed Runtime lifecycle. It revalidates candidate/archive identity, re-hashes the same no-follow archive file descriptor used for extraction, streams only manifest-declared wheel members into private staging, and rechecks each extracted wheel's size and SHA-256. It creates the CPython 3.14 venv, installs only explicit wheel paths with `--no-index --no-deps`, runs `pip check` and exact-version/import/MPS probes, and publishes one inactive Registry record using the existing publication marker, fsync, atomic rename and Registry transaction.

Package-controlled commands run only through `DiffusersOfflineSandboxRunner`; sandbox preflight failure is propagated as a hard error before archive extraction or package execution. The Registry's new `offline_bundle` source kind binds the bundle fingerprint, archive SHA-256/size and Python version separately from direct PyPI provenance. It requires the complete Diffusers root package set and rejects cross-source provenance fields.

Source and regression tests are committed; developer-local pytest, Ruff, compileall and diff-check are pending. The previously observed target-host `sandbox-exec` SIGABRT remains unresolved, so real installation is not accepted. No publisher identity, signature, security-review approval, Runtime activation or MPS inference is claimed.


## Batch 3 managed installer validation status

The managed installer integration and its regression suite have developer-reported focused local validation (76 tests and 15 subtests passed; two warnings; targeted Ruff, compileall and diff-check clean). However, the target-host Seatbelt preflight fails with `diffusers_offline_isolation_preflight_failed`. Therefore the implementation's fail-closed behavior is validated, but the offline installation lifecycle is not accepted as operational. No unsandboxed fallback is permitted. Publisher identity, signature, human review, Runtime activation and inference remain separate gates.


## Managed installer isolation status — 2026-12-01

The offline bundle verifier/candidate and managed-installer regression suite has developer-reported focused validation of 77 passing tests (2 warnings; 15 subtests), with targeted Ruff, compileall and diff-check passing. This does not establish installability. The target macOS Seatbelt preflight fails with SIGABRT (return code -6); package execution remains fail-closed. Bundle integrity does not establish publisher identity, signature, or security approval.


## Batch 3 cancellation regression — 2026-12-01

Added a regression proving that cancellation at the first managed staging checkpoint prevents sandbox/package process launch, removes the installer's owned staging directory, and preserves an already-registered active Diffusers `offline_bundle` Runtime record. Test commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

The new regression has not yet been run locally. Existing 77-test evidence predates this addition; no updated PASS is claimed. The actual macOS Seatbelt preflight remains blocked (`SIGABRT`, return code `-6`), so package execution and real offline installation remain unavailable.


## Batch 3 cancellation regression — 2026-12-01

Added a regression proving that cancellation at the first managed staging checkpoint prevents sandbox/package process launch, removes the installer's owned staging directory, and preserves an already-registered active Diffusers `offline_bundle` Runtime record. Test commit: `224e6440e2b0b933e6d907d4e4d693ba125d16ee`.

The new regression has not yet been run locally. Existing 77-test evidence predates this addition; no updated PASS is claimed. The actual macOS Seatbelt preflight remains blocked (`SIGABRT`, return code `-6`), so package execution and real offline installation remain unavailable.


## Offline bundle Consent binding — Batch 3

The managed offline Runtime path now uses the existing Runtime Consent decision journal with a dedicated source_kind=offline_bundle identity. The identity is not a direct_upstream_pypi candidate and must not contain PyPI metadata fields. It binds:

- deterministic offline candidate fingerprint;
- offline manifest bundle fingerprint;
- detached archive SHA-256 and archive size;
- exact macOS arm64 / Metal target and CPython 3.14 identity;
- Diffusers root version and the verified wheel inventory through the candidate fingerprint.

The local review API imports the selected archive into private app-state storage under diffusers-offline-bundles/<archive_sha256>.zip. Store import checks the selected source bytes even if an entry for that digest already exists, rejects symlinked store roots/files, uses a temporary private file and no-overwrite content-addressed publication, and verifies the stored archive before review. Persistent storage is bounded to four published archives, 2 GiB aggregate bytes and eight total store entries (including interrupted temporary entries); capacity exhaustion fails closed. A matching digest is integrity evidence only, not publisher authentication.

The provider re-verifies the stored archive when resolving the current review and again immediately before consuming the one-time approval. Archive replacement, digest/size drift, bundle fingerprint drift or installed-version baseline drift invalidates the approval. Successful approval dispatches to RuntimeManifestV2Installer.install_diffusers_offline_bundle; the existing managed installer remains responsible for deny-network sandbox preflight, exact wheel extraction/install, inactive Registry publication and recovery.

The API verifies the returned Registry record against the consented bundle fingerprint, archive SHA-256/size and Python version. The review exposes approval_ready=false and installable=false. An approve decision is rejected until wheel security review and execution-isolation gates are satisfied; publisher identity, signature, human security review and isolation availability remain separate gates. Desktop file selection is Batch 4. Local validation is pending and real installation remains blocked while target-host Seatbelt preflight fails with SIGABRT.
