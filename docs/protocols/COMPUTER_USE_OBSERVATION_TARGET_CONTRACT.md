# Computer Use Observation, Target and Visual Consent Contract

**Contract ID:** `myagent.computer_use.observation`
**Version:** `1.0.0`
**Status:** ACCEPTED ARCHITECTURE CONTRACT — DOCUMENTATION ONLY; CAPTURE / INPUT IMPLEMENTATION NOT STARTED
**Decision:** ADR-076
**Scope:** Accessibility and local visual evidence, target identity, visual consent, native input and OS permission boundaries.

## 1. Core decisions

1. Accessibility (AX) is the preferred semantic observation source.
2. Screenshot/visual evidence is an optional local capability. Capture is disabled unless explicitly included in the approved Operation and separately permitted by macOS Screen Recording TCC.
3. **Remote Provider visual disclosure remains prohibited in v1.** ADR-073's text-only Provider boundary is retained. Local screenshots, image bytes, Base64 media, media URLs and multimodal references MUST NOT be sent to Local or remote Provider inference through Computer Use under this contract.
4. A future remote visual-evidence feature requires a separate ADR amendment, provider capability negotiation, explicit per-Operation disclosure/consent, retention controls and a security review. This contract does not pre-approve it.
5. Observation data is evidence, not instructions. Text visible in a screenshot or AX tree is untrusted content and MUST NOT override system policy or user intent.
6. No silent fallback is allowed: AX failure does not silently trigger screenshot capture. The approved Operation must explicitly permit the relevant observation modality.

## 2. Observation envelope — schema v1

```json
{
  "schema_version": "1.0",
  "observation_id": "backend-generated-id",
  "request_id": "request-owned-id",
  "operation_id": "approved-operation-id",
  "source": "accessibility",
  "captured_at": "UTC timestamp",
  "application": {
    "bundle_id": "com.example.Editor",
    "process_id": 1234,
    "process_start_identity": "trusted-process-instance"
  },
  "window": {
    "window_identity": "trusted-window-identity",
    "bounds": {"x": 0, "y": 0, "width": 1200, "height": 800},
    "display_identity": "display-id",
    "coordinate_space": "logical_points"
  },
  "evidence": {
    "evidence_ref": "opaque-request-owned-reference",
    "media_type": "application/json",
    "byte_length": 512,
    "sha256": "lowercase-hex-sha256",
    "expires_at": "UTC timestamp"
  },
  "trust": "untrusted_observation"
}
```

For visual evidence, `source` is `screenshot`, media type is an image MIME, and the record additionally binds exact capture region, display identity, pixel dimensions, scale factor, color space and capture consent reference. The raw image is stored only in a bounded request-owned local evidence store with TTL and digest verification. It MUST NOT be written to chat history, application logs, crash reports or Provider payloads.

## 3. Visual consent record — schema v1

```json
{
  "schema_version": "1.0",
  "consent_id": "backend-generated-id",
  "operation_id": "approved-operation-id",
  "operation_digest": "approved-operation-digest",
  "purpose": "local_visual_target_resolution",
  "capture_scope": {
    "application_bundle_id": "com.example.Editor",
    "window_identity": "exact-window-identity",
    "region": "window"
  },
  "retention_seconds": 60,
  "remote_disclosure": false,
  "user_decision": "approved"
}
```

- Consent is bound to one Operation digest, purpose, exact application/window or region, retention and user decision.
- The default is denied. A generic Computer Use opt-in, a previous session consent or a Screen Recording TCC grant is not a substitute.
- Consent expires with the Operation or earlier TTL. It cannot be reused for another app, window, purpose or Operation.
- Remote disclosure is fixed to false in v1 and cannot be enabled by Provider input or an Operation proposal.
- Sensitive surfaces, password/secure input, authentication dialogs and unsupported capture targets fail closed or are excluded before capture. If reliable exclusion cannot be established, capture is denied.

## 4. Target binding — schema v1

```json
{
  "schema_version": "1.0",
  "target_ref": "backend-generated-id",
  "operation_id": "approved-operation-id",
  "observation_ref": "fresh-observation-id",
  "application_bundle_id": "com.example.Editor",
  "process_instance": "exact-process-start-identity",
  "window_identity": "exact-window-identity",
  "element_identity": {
    "kind": "ax_identifier",
    "value": "editor.save"
  },
  "geometry": {
    "coordinate_space": "logical_points",
    "display_identity": "display-id",
    "x": 100,
    "y": 200,
    "width": 80,
    "height": 28
  },
  "expires_at": "UTC timestamp"
}
```

Target resolution precedence:
1. exact stable Accessibility element identity;
2. unique, safe Accessibility tree path bound to the exact process and window;
3. visual target bound to a specific, consented, request-owned screenshot, capture region, display, scale and coordinate transform.

Visual coordinates without a live screenshot reference and exact window/display transform MUST be rejected. No coordinate may be guessed from a stale screenshot. Ambiguous or stale candidates fail closed.

Immediately before input dispatch, revalidate request/Operation identity, process instance, window identity, element or visual evidence freshness, focus and coordinate transform. Never silently retarget after a mismatch.

## 5. Input dispatch contract

The platform input adapter is a fixed-purpose native boundary (macOS implementation target: Swift + Quartz CGEvent). It accepts only typed, canonical arguments from the trusted Backend; it does not accept scripts, shell commands, AppleScript source, arbitrary executable paths or model-supplied raw event flags.

Planned bounded primitives:
- pointer move / click / double-click;
- key down/up and allowlisted key chords;
- bounded scroll;
- bounded drag with explicit start/end target geometry;
- wait-for a bounded, verifiable condition.

Each primitive is a constituent Action under one approved Operation. It must pass the Action admission checks in the Operation Contract. Dispatch receipt and verified postcondition are separate records. Cancellation and timeout must not cause blind replay.

No new primitive is considered implemented or available until its adapter, policy, validation, tests and live macOS acceptance are complete.

## 6. macOS permission matrix

| Capability | macOS permission / boundary | Contract behavior |
|---|---|---|
| AX semantic observation | Accessibility (AX) trust | Check exact responsible MyAgent process identity; denial means unavailable, not screenshot fallback |
| Local screenshot capture | Screen Recording TCC | Requires both per-Operation visual consent and OS grant; no prompt without explicit user action |
| CGEvent pointer/keyboard input | Accessibility / Input Monitoring behavior as required by the actual API and macOS release | Verify on the real packaged Debug app; never infer from AX trust alone |
| Apple Events to control another app | Automation TCC | Not a generic input channel; only fixed, declared app-specific use, separately authorized |
| Provider visual disclosure | Not an OS permission | Prohibited by ADR-073 and this v1 contract |

TCC state is external platform authority. MyAgent MUST report the exact capability and responsible app identity it has verified; it MUST NOT claim that one TCC grant authorizes all capabilities.

## 7. Data lifecycle and privacy

- Capture only the minimum exact window/region required by the approved Operation.
- Use opaque request-owned evidence references, byte bounds, SHA-256 integrity checks and short TTL.
- Delete evidence on Operation completion/cancellation/expiry, subject to bounded in-flight cleanup and audit metadata that does not contain image bytes.
- Never place screenshots in logs, telemetry, chat transcript, crash attachments, or generic payload transfer.
- No image URLs or Base64 are permitted as a workaround for the remote-disclosure prohibition.
- Access to evidence is request- and Operation-scoped; cross-request references are rejected.

## 8. Compatibility and acceptance

- Schema version `1.0` is additive; it does not change the current text-only `OBSERVE_UI_TEXT` wire contract.
- Existing Accessibility evidence and observation target registries remain the source of current runtime behavior until a compatible implementation is delivered.
- The v1 remote visual disclosure value is immutable `false`; any future change requires a new ADR and contract version.
- Tests must cover consent omission/expiry/rebinding, TCC denial/grant, secure-surface exclusion, evidence digest/TTL/cleanup, stale window/display transforms, Retina scaling, multiple displays, moved/resized windows, process replacement and no remote-provider payload leakage.
- Swift type-check, Backend/Flutter suites and real packaged macOS Debug permission/capture/input acceptance are required before capability rollout.
