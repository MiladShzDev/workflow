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

Language-specific vocabulary is isolated inside the resolver. The execution and Action layers must not contain language-specific routing logic.

The initial acceptance coverage includes:

- English
- Persian
- German

Additional languages may be added through the semantic language-adapter boundary without duplicating planning or execution logic.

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


## Local LLM semantic interpreter

The canonical resolver uses a replaceable `LocalLLMInterpreter` before its deterministic legacy adapters. The current concrete adapter is local-only Ollama HTTP inference.

Configuration:

- `MYAGENT_LOCAL_LLM_BASE_URL` — default `http://127.0.0.1:11434`
- `MYAGENT_LOCAL_LLM_MODEL` — default `llama3.2`
- `MYAGENT_LOCAL_LLM_TIMEOUT_SECONDS` — bounded request timeout

The model must return a JSON semantic graph containing language, confidence and zero or more intents. Each intent may carry parameters, constraints and dependencies. This graph is semantic data, not executable data.

The resolver validates the shape and required slots before admitting an intent. Invalid model output or unavailable local inference falls back only to the existing narrow deterministic resolver. No arbitrary-language request is guessed into an executable action.

Canonical multi-intent path:

```text
Any Human Language
    ↓
Local LLM Semantic Interpreter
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
```

The local model has no Workspace, Provider routing, credential, scheduler, persistence or execution authority.
