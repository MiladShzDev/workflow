# Backend Architecture

## Layers
FastAPI API → Request/Application services → Agent Core → Local Agent → Workspace.

## Core Components
- Request intake/state/persistence
- Provider routing and execution
- Semantic analysis and action extraction
- Decision/Aggregation
- Action planning/validation/execution
- Metrics/history

## Request Execution
`created → queued → running → completed|failed|cancelled`.
RequestWorker concurrency را با semaphore محدود می‌کند؛ queued cancellation، running cancellation و execution timeout باید lifecycle را consistent نگه دارند.

## Multi-Provider
MultiProviderExecutor providerها را deduplicate و bounded fan-out می‌کند و exception را به failed result تبدیل می‌کند؛ action اجرا نمی‌کند. DecisionAggregator contract canonical تولید می‌کند و ExecutionEngine فقط winner را execute می‌کند.

## Key Files
`backend/agent/core/decision_aggregator.py`
`backend/agent/execution/multi_provider_executor.py`
`backend/agent/execution/execution_engine.py`
`backend/agent/execution/request_worker.py`
`backend/agent/core/request_metrics.py`
`backend/api/metrics.py`
