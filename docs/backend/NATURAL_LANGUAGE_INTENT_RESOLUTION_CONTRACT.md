# Natural-Language Intent Resolution Contract

## Purpose

This contract defines the semantic boundary used by the Manual Product Acceptance flow when a user expresses an actionable request in natural language.

Canonical flow:

```text
Human Language
    ↓
NaturalLanguageIntentResolver
    ↓
Canonical NaturalLanguageIntent
    ↓
SemanticAnalyzer / IntentConverter
    ↓
ActionProtocol
    ↓
ActionValidator
    ↓
ActionExecutor
    ↓
Workspace
```

The resolver is not an execution authority.

## Canonical intent

`NaturalLanguageIntent` contains:

- `kind`
- `language`
- bounded `confidence`
- canonical semantic `parameters`

Current bounded kinds:

- `create_file`
- `create_project`
- `ambiguous`

A resolved file request uses canonical slots:

- `path`
- `content`

Equivalent language expressions must produce the same canonical intent and parameter values.

## Multilingual boundary

The production language boundary is provider-backed and language-independent. The user's request is forwarded to the existing configured Provider without language-specific keyword/regex routing in the execution layer.

The canonical graph can represent arbitrary language input, wording, sentence structure, multiple goals, requirements, entities, constraints and dependencies. The Provider identifies the semantic structure; MYAGENT validates the resulting canonical graph.

The execution and Action layers remain language-independent.

## Trust boundary

The resolver:

- does not call a Provider;
- does not access Workspace;
- does not execute commands;
- does not mutate filesystem state;
- does not bypass ActionProtocol;
- fails closed when required semantic slots are missing.

Provider output remains untrusted and cannot be treated as executable merely because it resembles natural-language instructions.

## Local execution with an explicit Provider route

An explicitly selected Provider is not evidence that every request must execute through that Provider.

When the canonical semantic layer resolves a safe local action and no coding artifact decomposition applies, `ExecutionEngine` may execute that canonical local action through the existing Orchestrator/Action boundary. Provider execution remains unchanged for requests that require Provider reasoning or coding generation.

## Non-goals

- replacing TaskGraph;
- replacing ActionProtocol, ActionValidator or ActionExecutor;
- granting Workspace authority to the resolver;
- implementing unrestricted natural-language computer use;
- selecting a permanent NLP/LLM vendor;
- treating arbitrary Provider prose as an executable plan.


## Provider-backed semantic interpreter

The production resolver uses the existing user-managed Provider system. MYAGENT does not install or embed a default NLU model.

The selected connected Provider receives a strict semantic translation prompt and must return a JSON intent graph containing:

- language
- confidence
- goal
- entities
- requirements
- constraints
- operations
- dependencies

The Provider response is untrusted semantic data. The resolver validates the response shape, supported operation kinds and required semantic slots before the result can enter the SemanticAnalyzer / IntentConverter path.

Provider selection uses the existing Provider registry and availability state. No separate NLU provider registry is created.

If no connected user-managed Provider exists, production resolution fails closed with:

ابتدا یک Provider اضافه و فعال کنید تا MYAGENT بتواند درخواست شما را درک و اجرا کند.

No Provider has Workspace, ActionExecutor, filesystem or command-execution authority through this boundary.

Canonical path:

Any Human Language
    ↓
Existing Provider System
    ↓
NaturalLanguageIntentResolver
    ↓
Canonical Intent Graph
    ↓
Semantic Validation
    ↓
ProviderIntent / StructuredIntent
    ↓
ActionProtocol
    ↓
ActionValidator
    ↓
ActionExecutor
    ↓
Workspace
