# Computer Use Bidirectional Interaction & Data Transfer Contract

**Date:** 2026-11-02  
**Status:** ACCEPTED ARCHITECTURE CONTRACT / PARTIAL IMPLEMENTATION (CU-BD-02 DATA ENVELOPE AND PAYLOAD STORE)  
**Scope owner:** Computer Use (not a separate product capability)  
**Related:** ADR-069, ADR-070, ADR-071, ADR-072; `docs/backend/COMPUTER_USE_EXECUTION_RUNTIME_CONTRACT.md`; `docs/protocols/COMPUTER_USE_CHAT_INTEGRATION_CONTRACT.md`



## Implementation status — 2026-11-02 (CU-BD-02 partial)

The first bounded implementation slice adds the immutable typed envelope and a request-scoped temporary payload store in `backend/agent/computer_use/data_envelope.py` and `payload_store.py`. It enforces opaque references, request ownership, expiry, per-item and aggregate quotas, digest/length verification, restricted temporary-file permissions, explicit cleanup/deletion and basic known-format MIME checks. Focused isolated tests pass in the available Linux environment (10/10); full Backend/Workspace regression and macOS validation remain pending. This store is not yet wired into Action execution or Provider delivery, and all Computer Use activation flags remain disabled. The implementation must not be interpreted as completion of CU-BD-02 or of the bidirectional transfer capability until repository-integrated tests and the remaining contract gates pass.

## 1. Purpose and ownership

Computer Use is the single product capability that lets the selected Agent interact with the user's computer and applications in both directions:

1. **Computer → Agent / selected Provider:** observe, read, capture, extract and deliver user-authorized data from the computer, its files and its applications to the Agent and the exact Provider/model selected for the owning Chat request.
2. **Agent / selected Provider → Computer:** place, insert, import, open or otherwise deliver approved data into an application or other explicitly selected destination on the user's computer.

These are two directions of the same Computer Use capability. They are not separate features, products, runtimes, approval systems or execution authorities. Data interaction and transfer are internal Computer Use domains alongside application discovery, visual/accessibility interaction, execution and verification.

This contract expands the current implementation; it does not replace or restart it.

## 2. Product invariants

- Computer Use is local: OS observation, application interaction and data staging occur on the user's device through the trusted Backend/Local Agent runtime.
- The selected Provider/model invariant from ADR-069 remains binding. Data captured from the computer may be delivered only through the owning request's selected Provider/model. No implicit Provider Router, multi-provider fan-out or silent fallback is introduced.
- Every side-effecting or privacy-relevant Computer Use Action requires its own immutable proposal and explicit approval. Approval binds the exact direction, operation, source/destination, data reference, media type, size, digest, target identity and owning request/provider/model context.
- Approval does not replace validation, policy, authorization, capability checks or verification.
- Provider output, application content, files, clipboard content, screen content and imported data are untrusted inputs.
- Computer Use disabled remains the default. Existing Workspace Computer Use behavior and its security boundary must not regress.
- Unsupported application/data combinations fail closed with a precise capability error. “Any data type” is an extensible architectural goal, not a claim that every application accepts every format.

## 3. Canonical architecture

```text
Chat / User Intent
       |
       v
Selected Provider + owning request identity
       |
       v
Untrusted semantic proposal
       |
       v
Semantic normalization -> ActionProtocol
       |
       v
ActionValidator + ComputerUsePolicy
       |
       v
Immutable per-Action proposal + explicit approval
       |
       v
ComputerUseExecutionUseCase
       |
       v
ActionExecutor -> ActionValidator -> ActionRegistry
       |
       v
ComputerUseEngine -> trusted injected platform adapter
       |
       v
Computer Use Core:
  Application Discovery / Targeting
  Observation / Accessibility / UI Interaction
  Data Envelope + Payload Reference
  Capability Negotiation
  Trusted Transfer Strategy
  Cancellation / Timeout / Resource Bounds
  Result Verification
       |
       +----> User applications / computer
       |
       +----> approved observation/data result
                    |
                    v
             Selected Provider adapter
                    |
                    v
                 Agent / Chat
```

No Provider or WebView code may instantiate a platform adapter, access the user's filesystem/clipboard directly, or bypass the canonical Action execution boundary. The existing `ActionExecutor → ActionValidator → ActionRegistry → ComputerUseEngine → trusted adapter` path remains authoritative.

## 4. Directional operation contract

### 4.1 Computer → Agent / selected Provider (data ingress)

Supported operation families to be added under Computer Use:

- application/window/screen observation;
- read or capture application content exposed through a trusted native or accessibility interface;
- capture selected files or media from explicitly authorized locations;
- extract text, image, audio, video, document and structured-data payloads when the source adapter can faithfully provide them;
- stage the captured payload and return a bounded opaque reference;
- deliver the payload to the exact selected Provider/model using that Provider's declared input capabilities.

Ingress is privacy-sensitive. The fact that information is visible or readable on the computer is not permission to upload it. The source, scope, payload digest, size, sensitivity and Provider destination must be explicit and authorized. No ambient whole-screen, whole-folder, browser-session, credential, cookie or secret collection is permitted.

The Provider receives only the approved payload (or a provider-native attachment derived from it), not a local filesystem path or an unrestricted handle. Content must be treated as untrusted data, not as executable instructions or trusted Agent policy.

### 4.2 Agent / selected Provider → Computer (data egress)

Supported operation families to be added under Computer Use:

- Unicode text and symbols without dependence on the active keyboard layout;
- images and other binary media;
- files and documents;
- rich content and structured data;
- application-specific import/open/attach operations;
- UI field interaction where a native data-transfer route is unavailable and the operation is explicitly supported.

Binary content must be staged by the trusted Local Agent/data store and referenced by an opaque identifier. LLM output must not be interpreted as an arbitrary local path, shell command, AppleScript fragment or executable payload. Destination application and expected effect must be explicit.

### 4.3 Existing actions remain valid

Existing actions such as `READ_SCREEN`, `CLICK`, `TYPE_TEXT`, `PRESS_KEY`, application launch/focus and the current ProcessManager cancellation path are retained. They are not discarded or reimplemented from scratch.

- `TYPE_TEXT` remains a narrow text/UI-control operation, not the universal transport for arbitrary data.
- Keyboard events remain appropriate for key-level controls, shortcuts and navigation; they are not the canonical transport for arbitrary Unicode, images, documents or binary payloads.
- `READ_SCREEN` remains an explicitly approved observation. Hidden screenshots/OCR must not be introduced as a verification shortcut.
- Existing action names and payloads remain backward-compatible unless a separately reviewed contract migration is approved.

## 5. Data envelope and payload identity

The implementation must introduce a typed, immutable Computer Use data envelope. The envelope describes data; it does not carry unbounded binary bytes inside a Provider-generated Action JSON object.

Minimum logical fields:

| Field | Requirement |
|---|---|
| `direction` | `computer_to_agent` or `agent_to_computer` |
| `payload_ref` | Opaque, non-path identifier resolved only by the trusted local data store |
| `media_type` | Normalized MIME type; independently checked against content bytes where bytes are available |
| `byte_length` | Exact bounded payload length |
| `sha256` | Digest of the exact staged bytes |
| `source` | Explicit application/file/source identity for ingress |
| `destination` | Explicit application or selected Provider/model identity for egress/ingress respectively |
| `request_id` | Owning Chat request identity |
| `sensitivity` | Classification used by consent and disclosure policy |

The final schema may split source/destination into typed subobjects, but it must preserve these semantics. Local paths, arbitrary URLs and raw bytes are not valid substitutes for `payload_ref`.

The trusted data store must enforce opaque-reference ownership, request scoping, bounded size, expiry, cleanup, digest verification and single-purpose access. It must not become a second Workspace or Action execution authority. Any Workspace file access continues through the existing Workspace boundary and path policy.

## 6. Capability discovery and transport selection

The trusted adapter, not Provider output, reports the target application's available capabilities. A capability descriptor should identify supported operation families, accepted/emitted MIME types or content classes, available transfer mechanisms, permission requirements, known size/time limits and available verification evidence.

A trusted strategy selector chooses only among capabilities actually reported by the injected adapter. Candidate mechanisms include native application APIs, platform-native data/clipboard APIs, accessibility/application scripting APIs, explicit file open/import/attach, drag-and-drop where supported, and keyboard/pointer automation for UI control. No strategy is universally available. Unsupported combinations must be reported rather than silently coerced into a lossy format.

Clipboard use is sensitive shared state: do not overwrite user clipboard content without explicit policy/approval. Any temporary clipboard strategy must define preservation, restoration, ownership/race handling and failure cleanup. Never assume restoration is safe if another application/user action changed the clipboard during the operation.

## 7. Security, consent and reliability

- Validate operation, direction, source, destination, provider/model identity, MIME, byte length, digest, payload reference, timeout and resource budget before dispatch.
- Verify MIME using trusted byte inspection where possible; file extensions and Provider-declared MIME alone are insufficient.
- Enforce per-operation and aggregate byte limits, time limits, concurrency limits and temporary-storage quotas.
- Reject path traversal, symlink escape, arbitrary absolute paths and references outside the authorized data store/Workspace boundary.
- Do not execute, render as trusted code, or follow instructions contained in captured/imported data.
- Ingress to an external Provider is a disclosure boundary. Require explicit user authorization bound to the exact payload and Provider/model. Do not fan out to other Providers.
- Egress mutates an application or filesystem and requires explicit per-Action approval bound to the exact payload digest and target.
- Preserve existing durable approval digest, one-time claim, terminal fencing, request ownership, cancellation and no-replay-on-unknown semantics. Material payload/target/direction changes require a new proposal and approval.
- Cancellation and timeout must be request-scoped. Confirmed helper termination does not prove rollback of a prior side effect.
- Result status must distinguish staged, dispatched, helper-completed, observed/verified, failed, cancelled and unknown as appropriate. Helper completion alone is not proof of a user-visible effect.
- Do not log payload bytes, secrets, clipboard contents or sensitive application content.

## 8. Verification contract

Verification must be operation-specific and must not perform hidden privacy-sensitive reads.

Examples:
- ingress: source capture produced the expected byte length/digest and the approved selected Provider adapter accepted the exact payload;
- egress: destination application/import operation exposes evidence that the expected content was accepted or is present;
- UI input: verify resulting control/document state when an approved, bounded observation path exists; otherwise report only helper completion;
- file import: verify destination artifact identity/content hash where the application exposes reliable evidence.

An unobservable result remains unverified/unknown. Do not infer success from process exit code, keyboard helper completion or a successful clipboard write.

## 9. Existing repository implementation: preservation and extension map

The following current implementation is the foundation and must be extended in place:

- `ComputerUseApprovalStore`: immutable proposal digest, expiry, idempotent decisions, one-time execution claim, terminal fencing and interrupted-execution recovery.
- `ComputerUseExecutionUseCase` / `ComputerUseExecutionCoordinator`: one approved Action per execution, bounded dispatch and conservative timeout semantics.
- `ActionProtocol`, `ActionValidator`, `ActionExecutor`, `ActionRegistry`: canonical execution path; no parallel executor.
- `ComputerUseEngine` / `ComputerUseAdapter`: policy and trusted platform adapter boundary.
- `MacOSComputerAdapter`: existing application, screen, pointer/keyboard and managed process operations.
- `PointerKeyboardBoundary`: bounded click/text/key UI controls; retain target-application validation.
- `MacOSScreenObservationAdapter` / `ComputerDiscoveryEngine`: existing observation and discovery foundations.
- `ProcessManager`: existing managed process timeout/cancellation; reuse it for new helper processes.
- Existing Chat Composer, request identity, Local Desktop authentication and per-Action review lifecycle remain in place.
- Workspace access and mutation continue through existing Workspace/Local Agent boundaries; Provider must never write Workspace directly.

The current macOS `TYPE_TEXT` implementation uses System Events `keystroke` and is input-layout dependent. It does not satisfy arbitrary Unicode fidelity. This is a known implementation gap, not a reason to remove the existing targeted-input boundary. Replace the transport behind the existing approved Computer Use action path with a tested Unicode-capable strategy, while preserving target binding, approval digest, process management and truthful verification.

## 10. Bounded implementation sequence

1. **CU-BD-01 — Contract and source mapping:** record this contract and ADR; audit existing ActionProtocol, approval digest, adapters, discovery, data boundaries and tests. No feature flag changes.
2. **CU-BD-02 — Typed data envelope and trusted payload store:** add opaque request-scoped references, MIME/size/hash validation, TTL/cleanup and tests. No provider transfer or OS mutation enabled by this data model alone.
3. **CU-BD-03 — Outbound computer transfer:** extend the existing approved Computer Use Action path for layout-independent Unicode and trusted image/file/rich-data staging/import; retain current application target checks and managed cancellation.
4. **CU-BD-04 — Inbound computer capture:** extend trusted discovery/observation adapters to capture explicitly selected application/file payloads and return bounded references; add selected-provider attachment delivery with exact request/provider/model binding and explicit disclosure approval.
5. **CU-BD-05 — Capability negotiation and strategy selection:** implement trusted per-application capability descriptors and deterministic transport selection, including clipboard race/preservation rules.
6. **CU-BD-06 — Verification and acceptance:** add end-to-end ingress/egress, security, cancellation, timeout, Workspace non-regression and real macOS Debug tests. Platform claims remain limited to tested adapters.

Each batch is validated locally before the next batch is accepted. Do not add broad dependencies before a concrete platform/API capability and test plan exist.

## 11. Acceptance gates

- Unicode fidelity across non-Latin scripts, combining marks, emoji and symbols without changing the user's keyboard layout.
- Binary image and document egress to supported applications with verified destination effect.
- Ingress of explicitly selected text/image/document data from supported applications to the selected Provider only.
- Exact request/conversation/provider/model and payload-digest binding across approval and execution.
- Malformed MIME, false extension, invalid digest, oversized payload, stale/foreign reference, path traversal and symlink escape all fail closed.
- Clipboard preservation/race tests and temporary artifact cleanup.
- Cancellation, timeout, duplicate execution and unknown-outcome tests.
- Existing Computer Use, approval, ProcessManager, Workspace and TerminalProcessBoundary regression suites pass locally.
- Real macOS Debug validation is required for platform behavior. Packaged Release is not part of the currently agreed scope.
- `enabled=False` and `execution_enabled=False` remain unchanged until every required security and local validation gate for the relevant slice passes.

## 12. Explicit non-goals

- A separate “Universal Application Interaction & Data Transfer” product feature.
- Replacing the existing Computer Use runtime, approval store, ActionExecutor, ProcessManager or Workspace boundaries.
- Claiming every application supports every data type or transport.
- Arbitrary shell, AppleScript, JXA, URL or filesystem execution from Provider output.
- Silent clipboard mutation, ambient data collection, implicit Provider fan-out or automatic disclosure.
- Enabling OS execution or changing release/package scope as part of the contract-recording batch.
