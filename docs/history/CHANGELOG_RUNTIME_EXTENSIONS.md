# Runtime Extension Platform — Change History

## 2026-11-24 — ADR-111 and Descriptor v1 foundation

- Recorded the Universal Runtime Extension & Management Platform direction; the four approved Runtime engines are examples, not a fixed catalog.
- Audited current discovery, Homebrew installation, static Runtime source catalog, inference adapter registry, Manifest v2 dependency resolver, signed lifecycle and Desktop integration.
- Added the Runtime Extension Descriptor v1 contract and strict bounded JSON parser.
- Added parser regression tests for unknown fields, duplicate keys, unsupported operations, HTTPS origin validation, target/artifact binding, digest/size bounds and capability requirements.
- No remote descriptor registry, signature verification, host/dependency resolver, plugin sandbox, UMRMP descriptor mapping or dynamic Desktop integration is claimed.
- Local validation pending; see docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md.

 
## Batch 1 validation and Batch 2 — Dynamic source registry and host/dependency planning

- Developer-reported Descriptor v1 Batch 1 validation passed: 13/13 tests, targeted Ruff passed, and targeted compileall completed without diagnostics.
- Added a Runtime-ID-independent registry for explicitly injected trusted-core source connectors, with bounded registration, query and result limits, source-kind binding and HTTPS origin allowlists.
- Added explicit unverified/not-assessed discovery states; descriptor metadata does not confer trust or install authority.
- Added host capability and target matching, requirement evaluation, exact required dependency resolution, optional dependency warnings, cycle detection and deterministic dependency-first plans.
- No production network connector, signature verifier, installer, Manifest v2 bridge, extension loader or Desktop path is enabled by Batch 2.
- Batch 2 local validation is pending. No PASS is claimed.
