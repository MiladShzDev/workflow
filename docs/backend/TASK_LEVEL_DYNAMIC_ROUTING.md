# Phase 12 Slice 12.3 — Task-Level Dynamic Routing Contract

## Scope

این slice contract مستقل routing در سطح Task را تعریف می‌کند:

- TaskRoutingRequirements
- RoutingPolicy
- RoutingCandidate
- RoutingDecision
- TaskRouter

Router از CapabilityProfile و eligibility فعلی Health/Quota استفاده می‌کند و یک decision deterministic و قابل مشاهده تولید می‌کند.

## Candidate Eligibility

Provider فقط در صورت عبور از تمام این مرزها candidate می‌شود:

- Provider فعال باشد.
- CapabilityProfile برای آن Provider موجود باشد.
- Health در وضعیت routable باشد.
- Quota exhausted نباشد.
- modality موردنیاز را پشتیبانی کند.
- context capacity حداقل موردنیاز را داشته باشد.
- reliability حداقل موردنیاز را داشته باشد.
- latency از سقف صریح Task عبور نکند.
- تمام capabilityهای موردنیاز را با confidence مثبت داشته باشد.

RATE_LIMITED، COOLDOWN، AUTH_REQUIRED، UNAVAILABLE و DISABLED از routing حذف می‌شوند؛ recovery در این slice انجام نمی‌شود.

## Deterministic Decision

برای candidateهای eligible یک score مشترک و بدون provider-specific preference محاسبه می‌شود:

- capability match: وزن پیش‌فرض 0.60
- reliability: وزن پیش‌فرض 0.25
- latency: وزن پیش‌فرض 0.15

Capability score میان confidence تمام capabilityهای موردنیاز محاسبه می‌شود. تمام این capabilityها ابتدا به‌عنوان hard requirement بررسی می‌شوند؛ سپس میانگین آن‌ها score را تشکیل می‌دهد.

Complexity روی capability match اعمال می‌شود تا Taskهای پیچیده‌تر نسبت به capabilityهای ضعیف حساس‌تر باشند، بدون hard-code کردن vendor یا provider name.

Tie با provider_id حل می‌شود. Candidateها و reasons در RoutingDecision باقی می‌مانند تا انتخاب قابل مشاهده و audit-friendly باشد.

## Boundaries

Router:

- Provider را اجرا نمی‌کند.
- retry یا cooldown ایجاد نمی‌کند.
- health/quota state را mutate نمی‌کند.
- credential، token یا cookie را inspect نمی‌کند.
- Workspace را mutate نمی‌کند.
- ExecutionEngine را تغییر نمی‌دهد.
- provider switching در حین اجرای Task را پیاده نمی‌کند.

اگر candidate مناسبی وجود نداشته باشد، decision با selected_provider_id=None و blocked_reason=no_eligible_provider برمی‌گردد؛ retry نامحدود انجام نمی‌شود.

## Inputs / Outputs

TaskRoutingRequirements
        +
ProviderDefinition[]
        +
CapabilityProfile[]
        +
ProviderHealthTracker
        +
ProviderQuotaTracker
        ↓
     TaskRouter
        ↓
RoutingDecision
  ├── selected_provider_id
  ├── ordered candidates
  ├── candidate scores
  └── observable reasons

این contract برای Sliceهای بعدی Provider Session / Multi-Provider Orchestration خواهد بود.


## Generic Request Runtime Integration

مسیر عمومی Request/Task نیز باید از همین TaskRouter استفاده کند:

TaskRunner → capability classification → TaskRouter + CapabilityProfile → single selected Provider → ProviderBridge

provider_names فقط وقتی مجاز است که caller آن را صریحاً ارسال کرده باشد. نبودن provider_names به‌هیچ‌وجه به معنی fan-out روی همه Providerهای فعال نیست.

برای درخواست‌های generic، capability پیش‌فرض دیگر coding نیست؛ درخواست‌های non-coding به text-generation می‌روند و درخواست‌هایی که CodingTaskDecomposer آن‌ها را به‌عنوان coding artifact تشخیص دهد با capability coding route می‌شوند.

## Capability Profile Bootstrap Contract

Generic text execution depends on a real, routable CapabilityProfile; it must not rely on provider-name fallback or prior task evidence.

The runtime capability contract currently provides:

- every supported dynamic runtime adapter exposes a text request/response boundary;
- `text-generation` is therefore bootstrapped as a baseline capability for supported provider types;
- metadata capabilities are recorded with the `text` modality so modality filtering does not reject otherwise valid text providers;
- provider-specific declared capabilities remain the specialization signal;
- probe, task-outcome, verification and history evidence may refine the profile after bootstrap.

This bootstrap makes a newly configured text-capable Provider routable on its first task while preserving TaskRouter as the sole capability-aware selector. It does not introduce a provider-name preference or default fan-out.


## Single-resolution semantic lifecycle

Generic non-project natural-language admission may resolve intent before the execution worker starts. For CHAT and QUESTION intents, that canonical resolved intent is carried forward through TaskRunner → RequestWorker → ExecutionEngine so the execution path does not invoke the provider-backed NLU boundary a second time.

The execution provider call remains separate from semantic admission: a chat request therefore has one semantic-resolution call followed by the provider response-generation call. The NLU prompt/result is not persisted as the user-facing execution result. The provider boundary carries an explicit interaction kind: semantic admission uses `semantic_admission`, while user-facing generation uses `execution`. The Desktop WebView bridge must emit `execution_completed` only for the latter; semantic admission may return a provider response but cannot complete the task lifecycle.

When no coding-artifact plan exists, ExecutionEngine resolves semantic intent before provider execution even if a provider is explicitly supplied. This allows provider-backed NLU to produce a canonical local ActionProtocol action (for example create_file) without sending that already-resolved local action back through provider generation. A pre-resolved intent skips this second semantic-resolution step. Coding-artifact plans remain on their explicit provider-generation path.


## Generic task submission acknowledgement

Provider-backed generic natural-language admission is asynchronous with respect to the HTTP task submission contract.

The `POST /api/v1/task` boundary must acknowledge a newly created request as `queued` without waiting for the provider-backed NLU call. The NLU admission then continues in the background and transitions the same request through the existing RequestWorker lifecycle.

This separation prevents a WebView/provider response latency from consuming the Desktop's short task-submission timeout. The request ID returned by the submission response remains the correlation key for status polling and execution events.

Explicit `mission:` / `project:` contracts retain their existing synchronous admission path because their local admission does not depend on the provider-backed NLU round trip.
