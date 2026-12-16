# Batch 228 — Dependency / Contract Review
## 2026-09-27

**Status:** Reviewed — implementation design bounded

## 1. Current canonical path

The repository has two distinct semantic paths that must not be conflated:

1. **High-level application admission**
   `ApplicationIntentIntegrationBoundary → MissionIntakeRequest → IntelligenceBoundary → Intelligence → ProjectPlan materialization`

2. **Low-level natural-language action execution**
   `SemanticAnalyzer → NaturalLanguageIntentResolver → IntentConverter → ActionMapper → ActionProtocol → ActionExecutor`

The second path is already canonical for executable semantic actions. Batch 228 closes the remaining gap in the first path.

## 2. Existing authorities

| Concern | Existing authority | Batch 228 treatment |
|---|---|---|
| Language → semantic graph | `NaturalLanguageIntentResolver` | Reuse |
| Provider selection / transport | existing Provider system | Reuse |
| Semantic graph validation | `NaturalLanguageIntentResolver._canonicalize` | Reuse, with high-level admission validation added at the application boundary |
| Low-level semantic → action conversion | `IntentConverter` | Reuse unchanged |
| Action normalization / validation | `ActionProtocol` | Reuse unchanged |
| Action execution | `ActionExecutor` | Reuse unchanged |
| Mission/project proposal | `Intelligence` / `DeterministicLocalIntelligenceRuntime` | Reuse as planning authority, but admit validated canonical application intent rather than re-running text-only deterministic recognition |
| TaskGraph materialization | `SemanticPlannerMaterializer` / existing planner contracts | Reuse |
| Project execution | `ProjectExecutionApplicationBoundary` and existing execution authorities | Unchanged |

## 3. Verified current gap

`ApplicationIntentIntegrationBoundary.evaluate()` currently admits only:

- explicit `mission:` / `project:` prefixes; or
- `DeterministicProjectWorkflowIntent`, which is limited to Flutter + Android Studio + counter.

Therefore a provider-resolved high-level project intent cannot currently enter the Intelligence/planning boundary unless it happens to match one of those legacy admission forms.

`NaturalLanguageIntentResolver` already returns a canonical semantic graph containing goal, entities, requirements, constraints and operations. The missing contract is a validated bridge from that graph to the existing application-level Intelligence input.

## 4. Bounded insertion point

The insertion point is **inside `ApplicationIntentIntegrationBoundary`, before `MissionIntakeRequest` reaches `IntelligenceBoundary`**.

The boundary will:

1. Validate `request_id` and raw task text.
2. Invoke the existing `NaturalLanguageIntentResolver.resolve_async()`.
3. Admit a high-level project intent only when the canonical semantic graph contains sufficient, unambiguous project-level facts.
4. Convert those facts into the existing bounded application-intent input required by Intelligence without creating a competing ProjectPlan/TaskGraph type.
5. Preserve the original `request_id`.
6. Route the admitted request through the existing Intelligence and materialization boundaries.
7. Leave literal low-level file/action requests on the existing semantic/action path rather than forcing them through project admission.
8. Fail closed when the graph is malformed, unsupported, ambiguous, or insufficient.

## 5. Critical contract decision

The implementation must **not** serialize a canonical intent back into a synthetic `mission:` string and then re-parse it through `DeterministicIntentUnderstanding`. That would create a lossy text round-trip and make language resolution occur twice.

Instead, the existing Intelligence boundary needs a narrow application-intent adapter that accepts the already validated canonical application facts while retaining the existing Mission/Project/ProjectPlan construction and materialization authorities.

This adapter is a composition boundary, not a planner, scheduler, executor, verifier, recovery engine, or TaskGraph authority.

## 6. Canonical application admission shape

The implementation should reuse `NaturalLanguageIntent` as the semantic source and introduce only the minimum application-admission adapter needed to project:

- canonical goal/objective;
- project identity/name when explicitly present;
- framework/platform/domain entities when present;
- bounded requirements/acceptance criteria;
- validated operation/dependency facts relevant to planning.

No provider prose, raw provider response, or unsupported operation becomes executable.

The adapter must reject project intent when required planning facts are absent or contradictory. It must not infer a fixed project type such as `counter`.

## 7. Multilingual equivalence test oracle

Persian, English and German requests will be supplied through the same injected fake semantic interpreter. The interpreter returns language-specific canonical graphs representing the same project semantics.

The acceptance oracle compares the resulting application-level planning semantics, not the source text, provider prose, language tag, or generated identifiers.

This proves the application boundary consumes canonical semantics rather than language-specific wording.

## 8. Compatibility constraints

- `NaturalLanguageIntentResolver.resolve()` legacy deterministic API remains unchanged.
- `SemanticAnalyzer`, `IntentConverter`, `ActionMapper`, `ActionProtocol` and `ActionExecutor` remain the low-level action path.
- Existing explicit `mission:` behavior remains valid.
- Existing Flutter counter compatibility remains covered, but generic natural-language admission must no longer depend on it.
- Unsupported/ambiguous high-level intent remains fail-closed.
- No provider receives Workspace, filesystem, process or execution authority.

## 9. Focused implementation/test set

Primary production changes:
- application-level canonical admission contract/adapter;
- `ApplicationIntentIntegrationBoundary` integration with `NaturalLanguageIntentResolver`;
- only the minimum Intelligence seam required to consume the validated application semantics.

Primary tests:
- Persian/English/German semantic equivalence;
- generic non-counter project admission;
- missing/ambiguous/invalid semantic facts → fail closed;
- request identity preservation;
- provider output cannot bypass ActionProtocol;
- explicit mission/project compatibility;
- unsupported project remains unhandled/rejected rather than counter-routed;
- existing low-level semantic/action tests remain green;
- unchanged MPA-05 remains green.

## 10. Explicit non-goals

No new:
- planner;
- TaskGraph schema;
- execution engine;
- scheduler;
- verifier;
- recovery/retry engine;
- provider execution path;
- autonomous replan capability.

**Review conclusion:** Batch 228 is implementation-ready with the insertion point and authority boundaries above. The next stage is implementation of this narrow application-admission adapter and its focused tests.
