# Phase 19 Batch 9 — Local Intelligence Runtime

## Scope

Batch 9 provides the first concrete implementation behind the replaceable
IntelligenceRuntime contract. The implementation is deterministic,
provider/model-independent, local, bounded, and side-effect free.

Flow:

IntelligenceRequest → DeterministicLocalIntelligenceRuntime → IntelligenceDecision

## Behavior

DeterministicLocalIntelligenceRuntime delegates intent interpretation to the
existing DeterministicIntentUnderstanding boundary.

It produces a PROPOSE decision only when:
- the request is explicitly classified as a mission;
- the mission has explicit acceptance criteria;
- the existing immutable Mission / Project / ProjectPlan request /
  SemanticPlannerProposal contracts can be constructed.

For ambiguous, project-scoped, or task-scoped input it returns CLARIFY
instead of inventing a Mission boundary.

Generated identities are deterministic hashes of request_id. The runtime
does not persist these objects.

## Authority preservation

The local runtime has no authority over:
- Workspace or filesystem mutation;
- ActionProtocol, ActionValidator or ActionExecutor;
- provider selection or provider credentials;
- task scheduling or execution;
- persistence;
- verification, recovery, or replan execution.

The resulting proposal remains untrusted structured data and must pass through
the existing Intelligence and materialization boundaries.

## Determinism and bounds

- No network or model call.
- No mutable runtime state.
- One task is proposed at most.
- max_parallelism=1 and max_tasks=1.
- IDs are deterministic for the same request identity.
- Unsupported ambiguity fails closed through CLARIFY.

## Composition

The composition root will expose the concrete local runtime through the
existing RuntimeIntelligenceAdapter, without changing the canonical
Intelligence contract.

## Non-goals

This batch does not install or select Ollama, llama.cpp, MLX, an LLM model,
external provider, provider routing policy, scheduler, execution engine,
Workspace integration, persistence, or autonomous looping.
