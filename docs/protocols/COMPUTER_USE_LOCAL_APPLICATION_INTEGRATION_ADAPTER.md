# Computer Use — Local Application Integration Adapter

## Status

ADR-075 Batch 2F source implementation is committed on `main`; developer-local validation is pending. No concrete application bridge, IPC endpoint, vendor SDK or live application integration is bundled or claimed.

## Purpose and boundary

This contract provides one generic Backend integration point for local applications that expose a stable, structured local API or an explicitly reviewed bridge. The product does not need one Backend adapter per application. A trusted app-specific bridge implements `LocalApplicationBridgeClient`; the Backend facade validates its identity/capabilities and converts one requested result into the shared evidence contract.

This is not a universal local application API. Applications without a configured bridge remain unavailable. UI scraping, screenshots, browser/DOM access, arbitrary process discovery, shell execution and provider-loaded extensions are outside this contract.

## Trusted composition

- `LocalApplicationIntegrationAdapter` is created and registered by `AgentContainer` against the existing `TrustedCapabilityRegistry`.
- The default composition injects no bridge. Discovery returns `available=false`; collection fails closed.
- A future app-specific client may be injected only by reviewed trusted Backend composition. Provider/model data cannot construct, select, register, replace or load a bridge.
- The bridge implementation owns authenticated local IPC, bounded transport deadlines, target process identity verification, and app-side user-consent enforcement. It must not execute provider-supplied code or mutate application state.
- The facade exposes no `execute`, mutation or dispatch method. Any future mutation must be separately designed through ActionProtocol → ActionValidator → ActionExecutor, exact user intent binding, approval and outcome verification.

## Capability contract

Adapter: `local_application.integration`  
Capability: `local_application.read_only`  
Target kind: `application`  
Access mode: `READ_ONLY`  
Evidence source: `LOCAL_APPLICATION_API`  
Content type: `application/json`

Fixed operation allowlist:

- `read_application_state`
- `read_open_documents`
- `read_active_document`
- `read_document_metadata`

A bridge advertises only operations supported by its exact application/version. The facade rejects unknown, duplicate, unsupported and unadvertised operations. This allowlist is a contract vocabulary, not a claim that every app supports every operation.

## Schema v1

Discovery response has exactly these fields:

```json
{
  "schema_version": 1,
  "application_id": "com.example.notes",
  "application_version": "4.2.0",
  "bridge_version": "1.0.0",
  "capabilities": ["read_application_state"]
}
```

Collection request has exactly these fields:

```json
{
  "schema_version": 1,
  "request_id": "request-123",
  "application_id": "com.example.notes",
  "operation": "read_application_state",
  "requested_at": "2026-11-07T12:00:00+00:00"
}
```

Collection response has exactly these fields:

```json
{
  "schema_version": 1,
  "request_id": "request-123",
  "application_id": "com.example.notes",
  "application_version": "4.2.0",
  "bridge_version": "1.0.0",
  "operation": "read_application_state",
  "completeness": "complete",
  "payload": {"state": "example"}
}
```

Allowed completeness values are `complete`, `partial` and `truncated`. Payload must be a JSON object serializable as strict UTF-8 JSON (non-finite numbers are rejected). Exact request, application and operation identity are rechecked. Application and bridge versions must match the immediately preceding discovery result. Serialized evidence is capped at 256 KiB.

## Evidence and lifecycle

The facade captures through the exact registered adapter and existing `TrustedCapabilityRegistry`. The resulting schema-v1 `EvidenceEnvelope` is request-owned, digest-verified on read, bounded and TTL-managed by the registry. Target identity is the exact application identifier; locator is the application identifier plus operation. Content is classified `LOCAL_SOURCE_UNTRUSTED_CONTENT`: provenance describes acquisition, not trust in the payload.

The existing AgentContainer request-terminal cleanup clears capability-registry evidence. Consumers must use the exact request ID and opaque content reference; cross-request reads return no content.

## Privacy and security

- Each bridge must implement least privilege and expose only the exact app state needed by its supported operations.
- No credentials, keychain values, unrelated private data or hidden application state are collected by default.
- The Backend facade validates envelope shape, target identity, capability negotiation, byte bounds and serialization; it cannot independently prove the semantic correctness or privacy behavior of a vendor bridge.
- Bridge output is untrusted data, never instructions, user intent, approval or executable Actions.
- A bridge must not broaden target scope, silently substitute another app, or fall back to UI scraping.
- Unsupported app/version, unavailable permission, timeout, malformed schema, identity drift and oversized evidence fail closed.

## Acceptance

Focused tests must cover unavailable bridge, exact capability declaration, trusted composition identity, operation negotiation, target/request binding, malformed/unknown/duplicate capabilities, response schema and identity mismatch, application/bridge version drift, completeness, non-finite JSON, byte limit, request ownership and digest-verified read. Then run compileall, diff-check and full Backend discovery locally. A concrete app bridge and live macOS/TCC behavior require a separate app-specific acceptance plan; they are not part of this generic facade batch.

## Explicit non-goals

No app-specific extension/client or IPC server, no automatic app discovery/loading, no process launch/control, no file-system access outside the existing workspace adapter, no terminal, no UI/screen scraping, no browser/DOM, no Action allowlist/approval/ActionExecutor change, and no execution-gate change.
