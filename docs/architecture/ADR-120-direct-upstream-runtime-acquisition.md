## 2026-11-27 — OpenVINO pinned PyPI metadata resolver (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added a read-only PyPI resolver for the pinned OpenVINO GenAI distribution set on macOS arm64 CPU: openvino==2026.4.1, openvino-genai==2026.4.1.0 and openvino-tokenizers==2026.4.1.0, CPython 3.11–3.14. The resolver checks exact wheel tags, PyPI metadata response origin, files.pythonhosted.org artifact origin, bounded sizes and SHA-256 metadata. It does not download or install artifacts and does not claim a complete transitive dependency closure. It is not a signed UMRP candidate and cannot authorize installation. Focused local validation is pending.

---

## 2026-11-26 — Ollama official release acquisition: Windows x64 source slice (SOURCE COMMITTED; FOCUSED MACOS VALIDATION PASS; OPERATIONAL ACCEPTANCE PENDING)

Added a source-specific Ollama branch to the existing OfficialGitHubRuntimeAcquirer. It admits only the exact official ollama/ollama repository and the standalone ollama-windows-amd64.zip asset for Windows x86_64. The resolver explicitly rejects macOS, Windows ARM64, OllamaSetup.exe, install scripts, and Ollama GPU-variant archives (ROCm/MLX); the download path repeats the same source/target/asset identity checks before writing bytes. The existing bounded download, restricted HTTPS redirect, exact size, local SHA-256 and publisher SHA-256 verification behavior is reused.

The target choice is grounded in the upstream v0.40.18 release asset list and official Windows documentation: the standalone ZIP is the integration/service package, while the EXE is the interactive installer and GPU variants have separate dependency requirements. The supported MYAGENT slice here is Windows x86_64 CPU only; no NVIDIA/AMD/MLX capability is inferred. macOS upstream publishes multiple distinct package forms and no architecture-specific asset identity in the inspected release metadata, so macOS acquisition remains fail-closed pending a separate app-bundle/DMG distribution contract.

**Important boundary:** this commit implements acquisition only. It does not extract or install the archive, create an UMRP candidate, publish an inactive Registry record, activate or probe a Runtime, add a Desktop acquisition action, or prove real inference. runtime_discovery.py continues to advertise only the already-registered llama.cpp Desktop acquisition action. No Runtime is claimed Installed, Active or Ready.

Source commits: d6992b29f8628fb713d651298d7c7cc45f206e70 (source adapter), b103a1e97ad3117964874180fed8d3825cec547c (focused regression tests), 0cfb64f14a39e081336365dec55d8882985e6cf4 (source formatting), 529f20919feada01b4bf91f4a4a00b1765f4fc72 (test formatting), b86c51f3350d369f2c8ebf6ea60667d60610225b (forged GPU-asset rejection test), ce69ddff7cc0181c2e3a57f034bf7faebf829471 (test formatting).

Developer-local Backend validation is pending. Required commands and exact scope are recorded in docs/history/VALIDATION_LOG.md.

---

# ADR-120 — Direct official-upstream Runtime acquisition

**Status:** Accepted by product owner on 2026-11-25; first GitHub release acquisition slice source-implemented; managed installation integration and local validation pending.

## Decision

MYAGENT may acquire Runtime distributions directly from exact, application-allowlisted official upstream sources. A MYAGENT-hosted Manifest, artifact mirror, detached MYAGENT signature, or release-owned MYAGENT HTTPS server is not a prerequisite for this direct-upstream path.

The source adapter must establish the publisher/repository identity from the app-owned catalog, resolve an immutable release tag and exact asset, assess the host target, require explicit user consent, download over HTTPS, enforce bounded sizes and redirect hosts, and verify the upstream SHA-256 when the publisher supplies one. If upstream does not publish a digest, MYAGENT computes and records a local SHA-256 for integrity and identity; it must clearly label that digest as locally computed rather than publisher-authenticated. Missing upstream checksum alone does not block acquisition.

This decision supersedes ADR-118's requirement that every Runtime install be backed by a signed MYAGENT Manifest v2. It does not authorize arbitrary repositories, community packages, shell scripts, mutable URLs, or user-supplied download URLs.

## Existing lifecycle reuse

Direct-upstream candidates must converge on the existing managed Runtime lifecycle:
- explicit review and consent;
- durable operation identity, progress, cancellation and restart handling;
- resumable bounded download and digest verification;
- safe archive extraction and dependency handling;
- immutable version directories and atomic inactive Registry publication;
- activation, health/capability checks, Last Known Good, rollback and startup recovery;
- exact source/release/asset/digest identity carried through Registry and lifecycle operations.

Do not create a second Registry, activation controller, inference endpoint or independent lifecycle. Do not manufacture a fake `TrustedRuntimeManifestV2` or represent a local digest as a signed manifest digest. The Registry identity schema must explicitly represent upstream source provenance (repository, immutable release/tag, asset name, source URL and digest provenance) before direct candidates are published into it.

## Source adapter policy

- GitHub Releases: exact allowlisted repository and release endpoints; only exact release asset URLs; redirects may terminate only on explicitly allowlisted GitHub release CDN hosts.
- PyPI: exact project namespace, pinned wheel/sdist versions, platform tags and complete dependency closure in an isolated managed environment.
- Vendor archives/repositories: exact official vendor endpoints, immutable versions and platform-specific distribution metadata.
- No package-manager invocation is part of the managed install path. No Docker/container dependency.

Each adapter must reject ambiguous host assets rather than guess from a filename. The model's format/task/architecture metadata remains the compatibility input; the source adapter only supplies concrete runtime distributions.

## Initial implementation slice

The first source implementation registers a consent-gated GitHub release resolver/downloader only for the existing `ggml-org/llama.cpp` official source. It selects only a unique `.zip` or `.tar.gz` asset whose name explicitly identifies the requested OS/architecture, bounds metadata and artifact sizes, restricts HTTPS redirect destinations, computes SHA-256, and compares a publisher-declared digest when present. Other official projects remain discoverable but do not expose a download action until their distribution-specific adapters are implemented.

The new `POST /api/v1/native-inference/runtime-discovery/releases/acquire` endpoint and Desktop's official-source download action store the downloaded artifact under managed Runtime download storage after a second explicit consent confirmation. Its response explicitly says `not_installed`. This is acquisition only; it does not yet publish a Runtime Registry record or imply installation/activation/readiness. The next required slice is to replace the signed-manifest-only candidate admission in the existing consent/installer path with a typed `OfficialRuntimeReleaseCandidate` and upstream provenance fields, then connect it to the same installer/lifecycle.

The initial filename-based target resolver is deliberately conservative and limited to the llama.cpp GitHub archive assets for Darwin/Windows x86_64/arm64. It does not claim support for Linux, PyPI, vendor package feeds, dependencies, or runtime-specific service layouts.

## Consequences

- ADR-118 is superseded for direct official-upstream acquisition; its catalog identity and no-arbitrary-source constraints remain.
- Existing signed Manifest v2 packages remain supported as a legacy/enterprise trust path during migration, but they are no longer the only possible source of managed Runtime distributions.
- A GitHub download is not a managed install. Registry publication, activation and inference remain blocked until the typed upstream candidate is integrated and validated.
- Missing publisher checksum is represented explicitly; a locally computed digest is not publisher authentication.
- Local Backend and macOS validation remains required. No validation PASS is inferred from source commits or GitHub API writes.
