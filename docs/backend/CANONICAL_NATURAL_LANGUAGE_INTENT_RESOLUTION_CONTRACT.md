# Canonical Natural-Language Intent Resolution Contract

**Status:** Implemented — Batch 228 local validation and MPA-05 acceptance complete

## Authority

`NaturalLanguageIntentResolver` is the language-to-semantic boundary. It is non-executing and has no Workspace, ProcessManager or ActionExecutor authority.

The configured Provider system may supply semantic interpretation. Provider output is untrusted input and must be canonicalized before downstream use.

## Input

- Human-language task text.
- Stable `request_id`.

Input text must be a non-empty string after normalization. The resolver may normalize Unicode and whitespace but must not rewrite the user's semantic meaning through phrase-specific execution rules.

## Canonical semantic graph

The provider-facing graph currently contains:

- `language`
- `confidence`
- `goal`
- `entities`
- `requirements`
- `constraints`
- `operations`

Each operation contains:

- `kind`
- `parameters`
- `constraints`
- `depends_on`

Only operation kinds in the resolver allowlist may survive canonicalization.

For file creation/write, `path` and `content` are required and must be strings.

Unknown or malformed operations are not promoted into executable actions.

## Application-level admission

Batch 228 must establish a validated application-level mapping for high-level project intent without changing downstream authorities.

A high-level project request must preserve semantic facts such as project/product goal, platform/framework, domain and material requirements when those facts are present in the canonical graph.

The application admission seam is `CanonicalApplicationIntentAdapter`. It reuses `NaturalLanguageIntent` and requires a project-creation goal, at least one requirement, an explicit project identity, and an allowlisted high-level operation set. The adapter rejects conflicting project identities and execution-oriented low-level operations rather than silently ignoring them. `IntelligenceRequest.application_intent` carries the validated semantic object into the existing Intelligence runtime; the runtime materializes the existing `Mission` / `ProjectPlanRequest` / `SemanticPlannerProposal` contracts. No competing ProjectPlan or TaskGraph schema is introduced.

## Equivalence

Two natural-language requests are semantically equivalent for this contract when their validated canonical application semantics are equivalent for the downstream planning decision, even if:

- language differs;
- sentence structure differs;
- articles/prepositions differ;
- synonymous verbs/nouns differ;
- wording is concise or descriptive.

The test oracle must compare canonical semantic fields relevant to planning, not raw text or provider prose.

## Ambiguity and failure

The boundary must fail closed when:

- provider output is malformed;
- required semantic fields are absent;
- confidence is invalid;
- operation kinds are unsupported;
- required operation parameters are invalid;
- high-level project intent cannot be mapped unambiguously to the existing Intelligence/planning contract.

No fallback may silently select the counter workflow or another unrelated project type.

## Security boundary

The resolver never executes operations.

The only valid mutation path remains:

`Canonical semantic intent → existing semantic conversion → ActionProtocol → ActionValidator → ActionExecutor → Workspace/Process authority`

Provider output must never directly invoke Workspace, filesystem, process, shell or UI automation APIs.

## Compatibility

Literal deterministic file requests remain supported through the existing low-level semantic/action path. Batch 228 must not regress their ActionProtocol behavior.

## Acceptance

Focused coverage must demonstrate:

1. Persian/English/German equivalent project requests converge to equivalent planning semantics.
2. A non-counter project request is not routed to the counter-specific workflow merely because it is natural language.
3. Invalid/ambiguous provider semantics fail closed.
4. Provider output cannot bypass canonical action validation/execution; low-level `command`/filesystem/process operations are not admitted as high-level project semantics.
5. Existing low-level file action behavior remains green.
6. Unchanged MPA-05 passes after implementation.
