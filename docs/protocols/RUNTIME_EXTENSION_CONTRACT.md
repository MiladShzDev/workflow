# Universal Runtime Extension Descriptor Contract

**Status:** Contract v1 and strict structural parser implemented; local validation pending. Descriptor trust, source resolution, plugin loading, dependency planning and managed installation are not enabled by this parser.

## 1. Purpose

This contract defines a dynamic, versioned description of a Runtime distribution. It replaces the assumption that every Runtime, package source, hardware requirement, installation workflow and inference adapter must be compiled into the application.

The descriptor is metadata, not executable code and not an installation authorization. Parsing a descriptor proves only structural and semantic validity. Trust is established separately by the release-owned signature/trust chain and the existing UMRMP Manifest v2 path.

## 2. Descriptor v1

A descriptor is bounded UTF-8 JSON (maximum 512 KiB) with duplicate-key rejection and unknown-field rejection. Its top-level fields are:

| Field | Purpose |
|---|---|
| schema_version | Descriptor contract version; currently 1 |
| descriptor_id | Stable descriptor identity |
| publisher | Publisher ID, display name and HTTPS homepage origin |
| runtime | Runtime ID, display name and version |
| source | Distribution kind, HTTPS origin and optional exact repository |
| targets | OS, architecture, ABI and accelerator target tuples |
| artifacts | Target-bound opaque source references, media type, size and SHA-256 |
| requirements | Declarative OS, CPU, GPU, driver, library, Python, ABI, package manager, memory or storage requirements |
| dependencies | Exact Runtime ID, version and required/optional edge declarations |
| installation | Registered installer adapter ID and allowlisted declarative operations |
| inference | Protocol, model formats and task identifiers |
| probes | Allowlisted probe kind, bounded timeout and optional capability |

The parser returns immutable typed records. It does not fetch URLs, execute commands, load plugins, verify publisher signatures or mutate storage.

## 3. Security and trust model

1. A descriptor from public discovery is untrusted metadata.
2. Source origins must be HTTPS origins without credentials, path, query or fragment. A future source resolver must additionally enforce a trust-domain origin allowlist.
3. Artifacts require an explicit target, bounded size and SHA-256. A descriptor-provided digest is still an untrusted publisher claim until the trusted release process binds it into a signed Manifest v2 package.
4. source_ref and signature_ref are opaque source-specific references; they are never passed to a shell or treated as arbitrary URLs.
5. Unknown fields, duplicate JSON keys, unsupported schema versions, unknown operations/probe kinds, invalid identifiers and oversized collections fail closed.
6. Installation operations are a fixed declarative vocabulary. Descriptor v1 does not support arbitrary commands, scripts, environment mutation, post-install hooks or dynamic imports.
7. An adapter ID is a reference to an already trusted implementation. The descriptor cannot supply executable adapter code.
8. Inference capabilities remain claims until verified by signed probes and a model-specific readiness check.

## 4. Allowed v1 vocabularies

Source kinds: github_release, vendor_registry, pypi, conda, oci, homebrew, system_package, https_artifact.

Installer operations: download_artifact, verify_sha256, extract_archive, create_isolated_environment, install_python_wheel, install_package_manager_package, register_runtime. register_runtime must be the final operation.

Inference protocols: openai_http, http_json, grpc, cli_jsonl, extension.

Probe kinds: process_version, http_health, protocol_handshake, model_smoke_test, device_enumeration.

Requirement kinds: operating_system, architecture, cpu_feature, gpu, gpu_driver, system_library, python, abi, package_manager, memory, storage.

These are contract vocabularies, not promises that every operation or protocol already has an executor.

## 5. Trust and lifecycle handoff

The required path is:

Discovery → Descriptor Parse → Publisher/Origin Verification → Host Assessment → Dependency Resolution → Signed Manifest v2 Candidate → User Review/Consent → UMRMP Install → Inactive Registry → Activation → Signed Probe → Model Readiness

No descriptor parser, source connector or plugin may bypass the existing signed Manifest v2 loader, replay checkpoint, dependency closure, consent provider, installer, Registry, activation, probe and rollback components.

## 6. Compatibility and extension rules

- Unknown descriptor schema versions are rejected; schema evolution requires a new parser version and fixtures.
- New source kinds, install operations, inference protocols and probe kinds require explicit implementation and security review.
- New Runtime identities do not require hardcoded Runtime entries when they use an already supported source, installer operation set and inference protocol.
- Runtime-specific behavior not expressible through the declarative contract requires a separately signed, versioned and sandboxed Extension package. Extension execution is not implemented in Batch 1.
- A source connector may discover any public repository, but publisher identity, artifact provenance and installability are separate states.

## 7. Current implementation boundary

Implemented in Batch 1:
- strict bounded JSON parser;
- typed immutable descriptor, target, artifact, requirement, dependency and probe records;
- duplicate-key and unknown-field rejection;
- fixed operation/protocol/probe/source vocabularies;
- HTTPS origin validation, target/artifact binding and resource bounds.

Not implemented by Batch 1:
- remote descriptor discovery or catalog synchronization;
- cryptographic descriptor signature verification;
- trust-domain origin policy integration;
- host capability assessment;
- dependency graph resolution from descriptor requirements;
- generic source downloaders or package-manager executors;
- dynamic adapter/plugin loading or sandbox;
- mapping descriptor to signed UMRMP Manifest v2;
- Runtime Registry, activation, probe and inference integration.

See docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md and docs/roadmap/UNIVERSAL_RUNTIME_EXTENSION_ROADMAP.md.
