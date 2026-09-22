# Phase 20 — Full Application Validation & Product Acceptance

## Status

**PLANNED — starts after Phase 19**

Phase 20 validates the real product after the Intelligence & Autonomous Product Orchestration architecture is implemented.

## Canonical acceptance path

Application Startup → Intent Intake → Intelligence → Mission / Project / ProjectPlan / TaskGraph → Scheduling → Provider / Local Intelligence → Semantic Layer → ActionProtocol → Workspace → Verification → Diagnosis / Recovery / Replan → Terminal Product Acceptance

## Acceptance batches

1. Application Startup & Infrastructure
2. Intent Intake & Intelligence Runtime
3. Mission / Project / TaskGraph lifecycle
4. Provider / WebView / Bridge
5. Task scheduling and lifecycle
6. Software Factory end-to-end
7. Computer Use / IDE end-to-end
8. Workspace / Artifact / Verification
9. Failure / Recovery / Replan / Negative Paths
10. Full Real Product Acceptance

## Evidence rules

Each acceptance batch requires reproducible local evidence, direct and regression tests, appropriate compile/static checks, real Desktop/WebView interaction where applicable, explicit PASS/FAIL status and documentation synchronization.

Phase 20 is validation-first. Defects discovered here are fixed only through bounded implementation batches that preserve the Phase 19 architecture.

## Exit criteria

Phase 20 closes only when critical supported user workflows have explicit evidence from user intent to terminal verified product result, including representative success and negative/recovery paths.

Phase 21 is presentation work over this validated runtime; it does not redefine runtime authority.
