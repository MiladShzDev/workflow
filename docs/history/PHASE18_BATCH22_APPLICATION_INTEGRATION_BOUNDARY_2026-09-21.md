# Phase 18 Batch 22 — Application Integration Boundary — 2026-09-21

## Scope

Add the missing application-facing adapter for the already-implemented Software Factory runtime path.

Canonical path:

Application Request → SoftwareFactoryApplicationIntegrationBoundary → SoftwareFactoryRuntimeBoundary → Project E2E

## Implementation

- backend/agent/runtime/software_factory_application.py
- backend/tests/test_software_factory_application.py
- docs/backend/SOFTWARE_FACTORY_APPLICATION_INTEGRATION_BOUNDARY_CONTRACT.md

The boundary accepts already-admitted Mission, Project and ProjectPlan objects plus complete TaskGraph-keyed task inputs. It preserves identity and delegates to the existing runtime boundary.

No endpoint, TaskRunner, RequestWorker, or ExecutionEngine was changed.

## Guardrails

No new planning, provider selection, provider execution, Action execution, scheduler, retry, verification, diagnosis, recovery, artifact, completion, persistence, or Workspace authority is introduced.

## Validation

Local validation is required before merge: focused application-boundary tests, relevant Phase 18 regression, compileall, and git diff --check.