# MYAGENT — System Architecture

## Canonical Flow

```text
User
 → Flutter Desktop UI
 → WebView Provider UI
 → Flutter Bridge
 → FastAPI Backend
 → Agent Core
 → Local Agent
 → Workspace
```

## Agent Core
Task Intake → Classification → Planning → Provider Routing → Multi-Provider Execution → Response Parsing → Action Extraction → Decision/Aggregation.

## Local Agent
ActionPlanner → ActionProtocol → ActionValidator → ActionExecutor → Workspace/FileSystemManager. ActionRegistry منبع Actionهای مجاز است.

## Trust Boundary
Provider output untrusted است. Semantic Layer آن را به intent/action canonical تبدیل می‌کند. فقط validator/executor اجازه mutation دارند.

## Request Control Plane
RequestStateManager و RequestStore هویت/persistence/lifecycle را کنترل می‌کنند. RequestWorker اجرای asynchronous، concurrency، cancellation و timeout را کنترل می‌کند. علاوه بر سقف execution concurrency، تعداد taskهای queued/running نیز با `max_pending_requests` محدود می‌شود تا backlog حافظه بدون bound رشد نکند.

## Multi-Provider Plane
MultiProviderExecutor fan-out محدود و جمع‌آوری result را انجام می‌دهد. DecisionAggregator winner را deterministic انتخاب می‌کند. ExecutionEngine فقط Actionهای winner را downstream اجرا می‌کند.

## Invariants
1. Provider → Workspace مستقیم ممنوع.
2. Raw LLM output → Executor مستقیم ممنوع.
3. Action execution بیش از یک‌بار برای winner ممنوع.
4. Failure یک Provider نباید بدون contract semantics کل aggregation را مبهم کند.
5. همه filesystem mutationها داخل Workspace boundary هستند.
6. Request backlog نباید بدون resource bound رشد کند.
