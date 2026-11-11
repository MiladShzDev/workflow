> **Contract status (2026-11-12): CLOSED / SUPERSEDED.** This document remains historical decision context only. It is not an open implementation contract and cannot authorize Provider media disclosure, new transfer Actions, alternate approval flows or execution paths. ADR-076 is the sole normative Computer Use contract; only capabilities explicitly permitted by ADR-076 and the current Backend Action catalogue may be implemented.

# ADR-072 — Bidirectional Computer Interaction and Data Transfer within Computer Use

**Date:** 2026-11-02  
**Status:** HISTORICAL ARCHITECTURE DECISION — STANDALONE COMPUTER USE CONTRACT SUPERSEDED / CLOSED BY ADR-076  
**Canonical contract:** [Computer Use Bidirectional Interaction & Data Transfer Contract](backend/COMPUTER_USE_BIDIRECTIONAL_DATA_CONTRACT.md)  
**Related:** ADR-069, ADR-070, ADR-071

## Context

The current Computer Use implementation already contains a trusted platform adapter boundary, application/window discovery, screen observation, pointer/keyboard interaction, ActionProtocol/ActionExecutor dispatch, per-Action durable approval, bounded execution coordination, managed process cancellation and conservative result verification.

The required capability is bidirectional: it must deliver approved data from the Agent/selected Provider into supported applications on the user's computer and capture explicitly authorized data from the computer/applications for delivery to the exact selected Provider/model.

The current macOS TYPE_TEXT implementation uses System Events keystroke; its result depends on the active keyboard input source. The Persian-layout TextEdit probe demonstrates that this is not a universal Unicode transport. The existing target-process binding remains valuable and must be retained.

## Decision

1. Bidirectional observation, capture, extraction, insertion, import and data transfer are internal domains of Computer Use, not a separate product capability, service, approval system or execution authority.
2. Support Computer → Agent/selected Provider ingress and Agent/selected Provider → Computer egress under the same Computer Use policy, request identity, proposal, approval, execution and audit lifecycle.
3. Every mutating or privacy-sensitive operation follows Semantic normalization → ActionProtocol → ActionValidator/ComputerUsePolicy → immutable per-Action approval → ComputerUseExecutionUseCase → ActionExecutor/ActionRegistry → ComputerUseEngine → trusted injected adapter.
4. Extend current approval storage/digest, one-time execution claim, terminal fencing, ActionExecutor, ComputerUseEngine, adapters, discovery/observation, ProcessManager and Workspace boundaries. Do not rewrite or discard them.
5. Represent binary/text/media data with a bounded typed envelope and opaque request-scoped payload reference; do not accept arbitrary bytes, local paths or executable strings as Provider-authored transfer instructions.
6. Bind inbound disclosure to the exact Provider/model selected for the owning Chat request. No implicit fan-out, router or fallback is introduced; ADR-069 remains binding.
7. Select transport only from trusted adapter-reported capabilities. Native APIs, accessibility, OS data APIs, pasteboard, import/open, drag-and-drop and UI input are strategies, not universal guarantees.
8. Ingress requires approval bound to exact source/payload/digest/destination Provider; egress requires approval bound to exact payload/digest/destination application. Clipboard and sensitive source access have explicit preservation/consent rules.
9. Helper completion is not UI/data-effect verification. Unsupported or unobservable outcomes remain failed, unverified or unknown; no hidden observation is permitted.
10. Implement incrementally under CU-BD-01 through CU-BD-06 in the linked contract. Each batch requires local validation and Workspace regression. Keep enabled=False and execution_enabled=False until the relevant gates pass.
11. The architecture is extensible to arbitrary data classes and applications, but each application/format/transport combination must be discovered and validated. Unsupported combinations fail closed.

## Rationale

This gives Computer Use one coherent ownership boundary; preserves Local execution, selected Provider and per-Action approval; separates semantic intent/data identity from platform transport; and treats data leaving the computer as a privacy boundary and data entering an application as a mutation boundary.

## Consequences

- Computer Use now contractually includes ingress, egress, application capability discovery, typed payload identity, transport selection and operation-specific verification.
- New source work is required for a trusted payload store, typed data envelope, Unicode-safe text transport, binary/media import/export, selected-provider attachment delivery and capability descriptors.
- Existing actions, proposal approval and Workspace behavior remain in place while their strategy support is extended.
- This ADR records the architecture decision only; it does not claim implementation or local validation of new transfer paths.
- Packaged Release remains outside the agreed scope. No execution feature flag is promoted.
