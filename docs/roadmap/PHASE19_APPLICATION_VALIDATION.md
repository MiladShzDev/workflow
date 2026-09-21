# Phase 19 — Full Application Validation & Product Acceptance

## Status

**CURRENT**

Phase 19 is dedicated to proving that the real MYAGENT application works across the capabilities implemented through Phase 18 and the existing Desktop/WebView product.

This is an evidence-driven application validation workstream. When validation exposes a defect, the defect is fixed in a bounded implementation batch, regression-covered, locally validated and documented before the affected acceptance batch is closed.

## Canonical validation path

Application Startup → Provider/WebView/Bridge → Task Lifecycle → Mission/Project/TaskGraph → Routing/Failover → Software Factory E2E → Computer Use/IDE E2E → Workspace/Artifact/Verification → Failure/Recovery → Full Product Acceptance

## Validation batches

1. Application Startup & Infrastructure
2. Provider / WebView / Bridge
3. Task Lifecycle
4. Mission / Project / TaskGraph
5. Dynamic Routing & Provider Failover
6. Software Factory E2E
7. Computer Use / IDE E2E
8. Workspace / Artifact / Verification
9. Failure / Recovery / Negative Paths
10. Full Real Product Acceptance

## Batch acceptance

Each batch must validate the real boundary it claims to cover. Test source inspection alone is insufficient.

Required evidence:
- real local command output;
- direct and regression tests;
- compile/static checks appropriate to the changed component;
- real Desktop/WebView interaction when the batch covers it;
- explicit PASS/FAIL status;
- commit SHA;
- documentation synchronization.

Successful validation is recorded in docs/history/VALIDATION_LOG.md.

## Defect-resolution policy

A discovered defect does not justify broad refactoring.

Each fix must identify the exact architectural boundary, remain bounded, add or update direct regression coverage, preserve existing contracts unless a contract change is required, and be revalidated locally.

## Batch 1 — Application Startup & Infrastructure

Validate backend startup and health, Desktop startup, bridge availability, API reachability, initial application composition and deterministic startup failure handling.

## Batch 2 — Provider / WebView / Bridge

Validate:

Provider Definition → WebView → Controller → Flutter Bridge → Provider Registration → Backend Provider Manager → Provider Status

Cover controller readiness, bridge registration, authentication state, registration/disconnect lifecycle and truthful provider status.

## Batch 3 — Task Lifecycle

Validate:

Task Submission → Queue → RequestWorker → Routing → Provider Execution → Terminal Request State

Cover success, failure, cancellation, timeout, malformed/rejected submission and truthful Desktop polling behavior.

## Batch 4 — Mission / Project / TaskGraph

Validate:

Mission → Project → ProjectPlan → TaskGraph → TaskInputBinding → Application Submission → Runtime → Lifecycle

Verify identity preservation, task ordering, terminal admission and non-completion on stopped paths.

## Batch 5 — Dynamic Routing & Provider Failover

Validate provider capability discovery, routing requirements, connected-provider filtering, ranking, bounded failover, attempted-provider exclusion and terminal no-provider behavior.

Capability behavior must remain data-driven through the repository's provider-definition contract. No hard-coded vendor exception is acceptable.

## Batch 6 — Software Factory E2E

Validate the full Software Factory application path established through Phase 18, including preparation, invocation, composition root, task-input binding, runtime and integrated E2E.

## Batch 7 — Computer Use / IDE E2E

Validate supported Desktop/WebView/Local Agent interaction scenarios, including IDE-oriented workflows and canonical Action execution.

No direct provider-to-Workspace mutation is acceptable.

## Batch 8 — Workspace / Artifact / Verification

Validate Workspace scan/read behavior, artifact creation and identity, verification evidence, lifecycle admission, malformed payload fail-closed behavior and artifact absence on failed/blocked paths.

## Batch 9 — Failure / Recovery / Negative Paths

Validate provider failure, blocked routing, recoverable verification failure, cancellation, timeout, recovery exhaustion, no-provider conditions and malformed provider/API responses.

## Batch 10 — Full Real Product Acceptance

Run the highest-value real product workflows end-to-end with backend, Desktop, real WebView provider where supported, real bridge, real request lifecycle, workspace observation and terminal result.

The batch is closed only when the acceptance matrix has explicit evidence for each supported critical workflow and known limitations.

## Explicit exclusions

Phase 19 does not redesign the Desktop visual system, introduce a new provider architecture, bypass ActionProtocol/ActionValidator/ActionExecutor, move Workspace authority into UI or providers, introduce unbounded retries, invent unsupported capabilities or treat GitHub Actions as primary acceptance authority.

## Current known investigation

The first functional-validation pass exposed a routing/provider capability issue: a connected openai provider with an empty declared capability set is excluded by capability-based routing for a coding task. The remediation must preserve the dynamic provider capability contract rather than introduce a hard-coded vendor exception.

PR #181 remains open/draft and is not a Phase 19 acceptance artifact. Its UI implementation is reassigned to Phase 20.
