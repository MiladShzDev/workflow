# Phase 26 — Cross-Platform Product Architecture & macOS/Windows Parity

## Status

**RESERVED FUTURE PHASE — NOT ACTIVE**

Phase 26 is formally registered as the project-wide cross-platform architecture and product-parity phase. It may be prepared while Phase 25 is still active, but it MUST NOT become the active implementation phase until Phase 25 is fully closed.

## Objective

Establish and validate MYAGENT as one product architecture that operates correctly on both **macOS and Windows**, with explicit platform adapters where operating-system behavior differs and no accidental macOS-only assumptions in the product core.

This phase is intentionally broader than Computer Use or WebView. It audits the entire product surface and establishes cross-platform parity as a first-class architectural invariant.

## Architectural principle

Shared MYAGENT Contracts / Domain / Backend / Product Semantics
→ Platform-Neutral Desktop Boundaries
→ Explicit macOS / Windows Adapters
→ Real Host Validation on Both Platforms

No platform-specific behavior may leak upward into Provider Intelligence, Project orchestration, Action semantics, persistence contracts or other shared domain authorities.

## Scope

1. Flutter Desktop application shell, window lifecycle, sizing, DPI/scaling and lifecycle events.
2. Provider WebView/runtime substrate, bridge lifecycle, controller ownership and viewport behavior.
3. Provider authentication/session lifecycle and OS-native credential storage.
4. Generic composer/action discovery, response observation and Capability Discovery.
5. Provider runtime creation, readiness, disconnect, reconnect and persistence.
6. Computer Use and all trusted platform adapters.
7. Filesystem paths, workspace containment, file watching and platform-specific filesystem semantics.
8. Process/terminal execution, process lifecycle, cancellation, timeout and environment behavior.
9. Networking, localhost bridges, ports and platform firewall/permission behavior.
10. Application permissions, accessibility/input permissions, screen capture and security prompts.
11. Startup, shutdown, crash recovery and stale-runtime cleanup.
12. Persistence locations, atomic writes and OS filesystem semantics.
13. Build, packaging, signing, installer/runtime dependencies and update/readiness checks.
14. Logging, diagnostics, telemetry boundaries and failure reporting.
15. Test architecture, contract tests, platform integration tests and real-host E2E acceptance.
16. Responsive behavior across representative desktop sizes and high-DPI configurations.

## Planned batches

### 26.1 — Cross-Platform Inventory & Support Matrix
Produce a repository-backed inventory of every OS-dependent surface, current platform assumptions, existing adapters, unsupported paths and required acceptance evidence.

### 26.2 — Desktop Platform Substrate Parity
Harden the Flutter/macOS/Windows runner, window lifecycle, sizing, DPI, WebView embedding, controller lifecycle and bridge integration behind platform-neutral contracts.

### 26.3 — Provider Runtime & WebView Parity
Validate Web Provider runtime behavior on both platforms, including authentication/session state, controlled viewport geometry, generic input/composer discovery, provider-neutral action discovery, response observation and capability persistence.

### 26.4 — Computer Use Platform Adapter Parity
Complete the platform-neutral adapter contract and implement/validate the required trusted macOS and Windows Computer Use capabilities without bypassing policy, permissions or canonical Action boundaries.

### 26.5 — OS Services, Filesystem, Process & Secrets Parity
Audit and harden Workspace paths, filesystem behavior, process execution, native secret stores, environment handling, permissions and lifecycle semantics across macOS and Windows.

### 26.6 — Cross-Layer Integration & Failure Semantics
Validate Desktop → Bridge → Backend → Agent Core behavior, cancellation, timeout, disconnect, crash/restart, stale-controller and error propagation semantics identically across supported hosts.

### 26.7 — Packaging, Installation & Operational Readiness
Validate release artifacts, native dependencies, runtime prerequisites, installation/upgrade behavior, signing/packaging requirements and clean-start behavior on both operating systems.

### 26.8 — Real Host Acceptance Matrix
Execute authoritative developer-machine acceptance on real macOS and real Windows hosts across representative window sizes, DPI/scaling configurations and critical product workflows.

### 26.9 — Final Cross-Platform Architecture Audit & Closure
Reconcile code, contracts, documentation and validation evidence; explicitly record any intentionally unsupported capability and prove that unsupported paths fail closed.

## Acceptance criteria

Phase 26 is closure-eligible only when:

- every shared product authority remains platform-neutral;
- every OS-specific dependency is behind an explicit platform boundary;
- macOS and Windows both have supported Desktop runtime paths;
- Provider WebView/runtime behavior is validated on both platforms;
- Capability Discovery and provider-neutral action discovery are validated on both platforms;
- required Computer Use capabilities have real host evidence on both platforms, or are explicitly and contractually unsupported;
- Workspace/filesystem/process/secrets behavior has parity evidence;
- representative window-size and high-DPI configurations are validated;
- startup, shutdown, reconnect, cancellation, timeout and crash/recovery semantics are validated;
- packaging/install/runtime prerequisites are validated on both platforms;
- cross-platform regression evidence is recorded in docs/history/;
- no new duplicate orchestration, mutation, routing or verification authority is introduced.

## Explicit non-goals

- Replacing Flutter with another desktop framework.
- Duplicating Agent Core or backend logic per operating system.
- Creating a second Provider architecture.
- Introducing arbitrary shell or automation authority.
- Treating one vendor/provider as the platform reference implementation.
- Declaring platform parity based only on mocked tests.

## Gate

Phase 26 MUST NOT start as the active project phase before Phase 25 final acceptance and merge are complete.

The phase is reserved now so it cannot be forgotten; activation remains explicitly gated.
