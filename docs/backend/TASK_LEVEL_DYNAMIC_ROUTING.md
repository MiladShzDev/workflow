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


## Local-only generic request admission and output-only Provider execution

Generic natural-language requests do not invoke Provider-backed NLU and do not require a CHAT/QUESTION/TASK/PROJECT classification. ApplicationIntentIntegration handles only explicit mission:/project: compatibility prefixes; all other requests pass through unchanged.

ExecutionEngine uses the deterministic local analyzer only for bounded, explicitly expressed local operations. When local analysis does not produce an executable Action, the request follows ProviderBridge.respond and the shared output-only prompt contract. Executable local Actions remain behind ActionProtocol → ActionValidator → ActionExecutor. Provider generation for coding/artifact plans continues to use the same output-only prompt contract and cannot bypass Action validation for Workspace mutations.

No semantic_admission interaction is created for generic requests. The ordinary Provider turn uses the normal execution transport lifecycle; internal transport metadata is not inserted into Provider-visible prompt text.

## Generic task submission acknowledgement

Generic task submission remains asynchronous with respect to execution.

The `POST /api/v1/task` boundary acknowledges a newly created request as `queued`; the RequestWorker then runs the ordinary local gate and Provider response/execution lifecycle in the background. Submission does not wait for a Provider classification turn because no such turn exists.

The request ID returned by the submission response remains the correlation key for status polling and execution events. Explicit `mission:` / `project:` contracts retain their local admission path.
