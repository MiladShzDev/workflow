## VG-02.5 — Local video-generation scheduling boundary

The dedicated video scheduler is scoped to the FastAPI application and owns only local video admission. It is not RequestWorker, does not schedule generic Agent requests, and does not execute Actions. One active stable-diffusion.cpp CLI process is permitted; queued requests are bounded and cancellation is propagated to the exact adapter task. Physical-memory headroom and explicit macOS thermal-throttle signals are checked before process launch. Balanced/Performance/Quiet policy and error codes are normative in the video-generation protocol.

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
