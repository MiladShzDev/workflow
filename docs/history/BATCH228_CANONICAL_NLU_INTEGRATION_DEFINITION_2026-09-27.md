# Batch 228 — Canonical Natural-Language Intent Resolution Integration

**Status:** PASS — implementation and MPA-05 local acceptance complete  
**Date:** 2026-09-27  
**Base:** main at `f7c4edf19c36b9534a6e68a1cd406d6570575833`  
**Issue:** #228

## Audit finding

The repository already contains `NaturalLanguageIntentResolver`, provider-backed semantic graph validation, `IntentConverter`, `ActionMapper`, `ActionProtocol` integration, and ExecutionEngine routing. Therefore this batch is not a greenfield NLU implementation.

The remaining gap is the application-level admission and canonical semantic convergence of high-level natural-language project intent. `ApplicationIntentIntegrationBoundary` still admits only explicit `mission:/project:` forms or the narrow `Flutter + Android Studio counter` workflow. Consequently, materially equivalent high-level requests can remain outside the canonical Intelligence/planning path.

The lower-level semantic path is already capable of provider-backed canonical operations, but its contract and production acceptance coverage do not yet prove Persian/English/German equivalence for high-level project intent.

## Bounded objective

Connect high-level natural-language intent to the existing canonical Intelligence/planning boundary without creating a second planner or execution authority.

Target flow:

```
Human Language
      ↓
NaturalLanguageIntentResolver
      ↓
Validated Canonical Semantic Intent
      ↓
Application Intent Admission
      ↓
Existing Intelligence / Planning / TaskGraph
      ↓
Existing Semantic → ActionProtocol
      ↓
ActionValidator
      ↓
ActionExecutor
      ↓
Workspace / Process authorities
```

## In scope

- Define the canonical application-level semantic representation required by the existing Intelligence/planning contracts.
- Reuse `NaturalLanguageIntentResolver` and the existing configured Provider system rather than adding another NLU runtime.
- Validate language, confidence, goal, entities, requirements, constraints, operations and dependencies before application admission.
- Map equivalent Persian, English and German project requests to equivalent canonical semantics.
- Replace the narrow counter-workflow admission dependency with generic validated high-level intent admission.
- Preserve deterministic low-level literal file/action handling through the existing semantic/action path.
- Fail closed on malformed, unsupported or ambiguous high-level intent.
- Prove that provider output cannot bypass ActionProtocol/ActionValidator/ActionExecutor.
- Add focused unit/integration/acceptance coverage and rerun unchanged MPA-05.

## Out of scope

- New execution engine, scheduler, planner, verifier, recovery engine or TaskGraph implementation.
- Direct provider access to Workspace/process authorities.
- Arbitrary provider output becoming executable.
- Full multilingual coverage beyond the explicit Persian/English/German acceptance set.
- Removal of the legacy deterministic resolver API unless required by an evidence-backed compatibility decision.
- Replacing existing ActionProtocol, ActionValidator or ActionExecutor.
- Autonomous retry/replan/recovery expansion.

## Required invariants

1. Equivalent natural-language project requests converge to equivalent canonical application semantics.
2. Language-specific variation remains confined to semantic resolution; downstream planning/execution remains language-independent.
3. High-level project intent is not silently downgraded to an unrelated fixed workflow.
4. Low-level literal file requests remain executable only through the existing canonical action boundary.
5. Provider/LLM output is untrusted data.
6. Ambiguous or invalid semantic data fails closed.
7. No NLU component mutates Workspace or starts/terminates processes.
8. Existing Intelligence, TaskGraph, ActionProtocol, validation and execution authorities remain authoritative.
9. Request identity is preserved through the boundary.
10. MPA-05 remains the final acceptance decision point for this batch.

## Validation sequence

Repository tests → focused Batch 228 tests → relevant semantic/application regressions → compileall/static checks → unchanged MPA-05 → documentation and validation evidence → commit.

Local developer-machine execution is authoritative.

## Current implementation evidence

Already present on main:

- `backend/agent/semantic/nlu.py`: provider-backed canonical semantic graph resolver and fail-closed validation.
- `backend/agent/semantic/intent_converter.py`: semantic-to-structured operation conversion.
- `backend/agent/semantic/action_mapper.py`: ActionProtocol-normalized action mapping.
- `backend/agent/execution/execution_engine.py`: canonical local semantic routing before provider execution.
- `backend/agent/runtime/application_intent_integration.py`: current high-level admission boundary, still restricted to explicit markers or the counter workflow.
- Existing tests cover provider NLU, action-boundary routing and the narrow project workflow, but do not establish the full Persian/English/German high-level semantic-equivalence acceptance.

Implementation adds a narrow `CanonicalApplicationIntentAdapter`, extends `IntelligenceRequest` with validated application semantics, integrates `NaturalLanguageIntentResolver.resolve_async()` into `ApplicationIntentIntegrationBoundary`, and materializes generic project intent through the existing deterministic Intelligence/planning boundary. Explicit mission/project and counter workflow compatibility remain unchanged.
