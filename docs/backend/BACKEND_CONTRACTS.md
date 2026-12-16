# Backend Contracts

## Request Contract
UUID identity، persistence و transition-controlled lifecycle. Terminal states: `completed`, `failed`, `cancelled`.

## Provider Result Contract
Provider result باید canonical و untrusted تلقی شود؛ failure و partial failure باید explicit باشند.

## Aggregation Contract v1
DecisionAggregator fields شامل `contract_version`, `consensus`, `no_consensus`, `support`, provider counts، `partial_failure`, provider lists، `candidate_results` و selection metadata است.

## Action Contract
Canonical action باید قبل از execution normalize و سپس توسط ActionValidator/ActionExecutor از نظر registry membership و execution safety کنترل شود.

## Compatibility
Single-provider behavior تا حد امکان حفظ می‌شود و multi-provider semantics بدون تغییر صریح contract نباید آن را بشکند.

 
## Project Revision Control Plane

Canonical contract: docs/backend/PROJECT_REVISION_CONTROL_PLANE_CONTRACT.md.

This contract defines project-level change admission, target resolution, dependency-aware impact analysis, revision preview, conflict control, transactional revision, version lineage, revision-aware verification and arbitrary-point editing. It does not replace TaskGraph/replan or ProjectExecutionLoop authorities.
