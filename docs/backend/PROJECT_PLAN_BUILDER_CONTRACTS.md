# Phase 13.2 — Deterministic Project Plan Builder Contracts

## Scope

این slice مرز deterministic بین ProjectPlanRequest معتبر و ProjectPlan/TaskGraph canonical را ایجاد می‌کند.
ورودی فقط task specification ساختاریافته است؛ NLP، provider و execution در این boundary وجود ندارند.

## Contract

`PlannedTaskSpec` شامل شناسه پایدار، title، description، acceptance criteria و dependency ids است.
`ProjectPlanBuilder.build()` task budget، شناسه‌های تکراری، parallelism، scope و dependency semantics را validate کرده و در نهایت از `ProjectPlan.from_tasks()` استفاده می‌کند.

## Determinism

Builder شناسه تولید نمی‌کند، dependency را infer نمی‌کند، taskها را reorder نمی‌کند و external service یا mutable global state ندارد. `TaskGraph` همچنان مرجع canonical dependency validation و topological ordering است.

## Boundary

- بدون NLP/LLM planning
- بدون Provider call
- بدون scheduling/execution
- بدون Workspace mutation
- بدون verification/recovery
- بدون persistence
- بدون unbounded task generation
- بدون credential/secret storage
