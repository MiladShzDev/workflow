# Runtime Extension Platform — Change History

## 2026-11-24 — ADR-111 and Descriptor v1 foundation

- Recorded the Universal Runtime Extension & Management Platform direction; the four approved Runtime engines are examples, not a fixed catalog.
- Audited current discovery, Homebrew installation, static Runtime source catalog, inference adapter registry, Manifest v2 dependency resolver, signed lifecycle and Desktop integration.
- Added the Runtime Extension Descriptor v1 contract and strict bounded JSON parser.
- Added parser regression tests for unknown fields, duplicate keys, unsupported operations, HTTPS origin validation, target/artifact binding, digest/size bounds and capability requirements.
- No remote descriptor registry, signature verification, host/dependency resolver, plugin sandbox, UMRMP descriptor mapping or dynamic Desktop integration is claimed.
- Local validation pending; see docs/roadmap/RUNTIME_EXTENSION_GAP_ANALYSIS.md.
