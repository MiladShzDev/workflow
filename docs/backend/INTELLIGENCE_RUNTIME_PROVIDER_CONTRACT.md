# Phase 19 Batch 4 — Intelligence Runtime Provider Boundary

## Scope

Batch 4 establishes the replaceable runtime seam behind the canonical
Intelligence contract:

IntelligenceRequest → IntelligenceRuntime → IntelligenceDecision

The runtime may later be backed by a local runtime, external model/API, Web
provider, or hybrid implementation. This batch does not select or install any
provider/model.

## Contracts

### IntelligenceRuntime

IntelligenceRuntime is a runtime/provider adapter contract. It accepts only
the already validated IntelligenceRequest and returns an IntelligenceDecision.

The runtime boundary does not accept raw provider credentials, Workspace
handles, scheduler/runtime controls, ActionExecutor instances, persistence
stores, or provider-selection policy.

### IntelligenceRuntimeBoundary

IntelligenceRuntimeBoundary.decide() is fail-closed:

- input must be an IntelligenceRequest;
- runtime must implement IntelligenceRuntime;
- output must be an IntelligenceDecision;
- the immutable decision is reconstructed through the existing
  IntelligenceDecision validation;
- any proposal must preserve the incoming request_id.

No provider routing occurs inside this boundary.

### RuntimeIntelligenceAdapter

RuntimeIntelligenceAdapter exposes an assigned runtime through the canonical
Intelligence protocol. It does not choose a provider or own provider
credentials. Provider selection, if required later, remains outside this
contract.

## Authority boundaries

The runtime/provider seam has no authority over:

- Workspace or filesystem mutation;
- ActionProtocol, ActionValidator or ActionExecutor;
- provider credential storage/resolution;
- provider selection/routing policy;
- task scheduling or execution lifecycle;
- persistence;
- autonomous retry/recovery loops.

Provider output remains untrusted structured input and must pass through the
existing IntelligenceDecision validation before it is accepted.

## Non-goals

- local LLM/Ollama/llama.cpp/MLX selection or installation;
- concrete external/local provider implementation;
- provider routing;
- scheduler implementation;
- task execution;
- Workspace mutation;
- persistence;
- verification/recovery/replan loop.


## Batch 6 integration note

Batch 6 consumes the runtime/provider decision seam established here through an immutable assignment bound to an existing `RoutingDecision`. Provider selection remains outside the runtime boundary. The resulting structured provider output is non-executable and continues downstream through the canonical Semantic/Action validation pipeline.
