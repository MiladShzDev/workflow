# Provider Contract

## Provider Responsibility
Reasoning، planning، coding، research، analysis و response generation.

## Provider Non-Responsibilities
Filesystem mutation، command execution و اجرای Action خارج از Local Agent.

## Two-Stage Provider Lifecycle — Canonical Contract

A Provider-backed request that requires semantic admission has two ordered interactions under one outer request identity:

1. semantic_admission — non-executing NLU interpretation. Its output is internal semantic control-plane data, never the user-facing response, and never emits execution_completed.
2. execution — user-facing response generation or task execution output. It starts only after successful semantic admission and is the only interaction eligible to emit the single execution_completed event.

Stage A must be validated and canonicalized before Stage B starts. Its resolved_intent is routing context, not the final answer and not a replacement for the original user task.

For say hello: semantic_admission returns the NLU graph with intent_class CHAT and goal say hello; execution then produces the user-facing hello response.

request_id identifies the outer request. interaction_kind is the mandatory lifecycle discriminator; prompt-string inspection is not an authority. If needed, interaction_id may identify an individual interaction without creating a second request lifecycle.

A non-empty provider response that cannot be canonicalized as the required semantic graph is a semantic-admission failure and must fail closed with a semantic-resolution reason rather than waiting for the generic execution timeout.

Stage A and Stage B for one outer request must not run concurrently. Each stage has a bounded budget. A late response from one stage must not overwrite another stage's state or response.

## Two-Stage Lifecycle Rules

A semantic_admission interaction is internal NLU control-plane data only. It must be canonicalized before execution and can never be the user-facing result. An execution interaction may start only after successful semantic admission and is the only interaction eligible to emit execution_completed. The outer request_id may correlate both interactions; interaction_kind is mandatory and prompt text is never the lifecycle authority. Non-empty but invalid semantic output must fail closed as semantic_resolution_failed rather than waiting for the generic execution timeout.

## Interaction Lifecycle

Provider calls carry an explicit interaction kind across the ProviderSession → WebView bridge boundary. semantic_admission is non-executing NLU interpretation; execution is user-facing provider response generation. The same outer request_id may correlate both interactions, but interaction_kind is the lifecycle discriminator.

## Capability Identity and Routing

Provider catalog capability IDs and task-router domain capability IDs are not guaranteed to use identical names. Routing must apply only explicit, centrally defined capability aliases when matching declared capability evidence to task requirements. The current compatibility alias is `code-generation` ↔ `coding`.

Alias matching does not rewrite the provider's persisted declaration or imply capabilities not declared by the provider. In particular, `code-execution` is not an alias for `coding`; execution capability must not be inferred from code-generation capability.

## Routing
Provider selection باید policy-driven باشد و fan-out ناخواسته ایجاد نکند.

## Desktop ProviderService Boundary
ProviderService queue and polling responses must be validated fail-closed, including exact boolean success and request identity. A rejected or mismatched response must never enter polling or terminal-state handling.
