# Product Capability Acceptance Contract

**Phase:** 28 — Product Capability Correctness, Request Fidelity & Project Creation Acceptance  
**Status:** Defined; RESERVED / NOT ACTIVE.  
**Tracking issue:** https://github.com/MiladShzDev/workflow/issues/303

## 1. Purpose

Define evidence-based acceptance for supported MYAGENT user requests. This contract separates intent recognition, answer correctness, execution, artifact correctness, verification and UI presentation. It does not promise correctness for every possible prompt; supported scope and known limitations must be explicit.

## 2. Normative principles

1. Derive the supported capability inventory from repository code, contracts, UI and runtime evidence; declarations alone do not prove runtime support.
2. Define expected outcomes before running tests. The model response under test cannot be the sole judge of its own correctness.
3. Track intent correctness, answer correctness, action correctness, durable state, artifact correctness, verification and UI visibility separately.
4. HTTP 2xx, task `completed`, no reported failed tasks, or a persuasive response is not sufficient acceptance evidence by itself.
5. Missing evidence, ambiguity, unsupported behavior and uncertain side effects must not be silently converted to success.
6. Preserve the canonical mutation path: `ActionProtocol → ActionValidator → ActionExecutor`. Provider output is untrusted and cannot directly mutate Workspace.
7. Do not introduce parallel scheduler, ProjectExecutionLoop, executor, verifier, router, Workspace mutation or recovery authorities.
8. Developer-machine validation and real Desktop/provider observations are authoritative; GitHub Actions is informational only.
9. Record reproducible evidence without secrets or unnecessary user data.
10. Report bounded claims, coverage and limitations; never infer universal correctness from a small sample.

## 3. Test-case schema and result states

Before acceptance, inventory the actual supported request classes/capabilities. At minimum, evaluate canonical intent classes `PROJECT`, `TASK`, `CHAT`, `QUESTION` and `AMBIGUOUS`. Declared-but-unprobed provider capabilities remain unverified.

Each test case records: stable ID/version; capability and request class; exact prompt or fixture; preconditions; expected intent/route and user-visible outcome; expected artifacts/content; prohibited side effects; independent oracle; commands/evidence; actual outcome.

Allowed states: `PASS`, `FAIL`, `BLOCKED`, `NOT RUN`, `UNSUPPORTED`. Do not collapse non-PASS states into PASS; include reasons.

## 4. Request and answer correctness

Cover, where supported: reference-answer factual questions; explanations and transformations of supplied content; chat/follow-up context; bounded tasks; multi-intent/dependency-ordered requests; ambiguous prompts requiring clarification; unsupported requests/provider failures; conflicting/adversarial instructions; and supported non-English/multilingual prompts.

For open-ended answers, use a predeclared rubric for relevance, factual support, completeness, instruction adherence and fabricated claims. Use human review or a trusted independent reference when exact comparison is inappropriate. Another uncalibrated model score must not be the sole oracle.

## 5. Natural-language project creation acceptance

Exercise the real production path:

`Desktop UI → Backend → canonical intent resolution → provider-backed planning → durable materialization → routing → existing ProjectExecutionLoop → ActionProtocol → ActionValidator → ActionExecutor → Workspace → independent verification → Desktop presentation`

Required evidence:
1. Exact prompt and environment/preconditions.
2. Correct PROJECT admission or justified clarification/rejection.
3. Validated plan, task dependencies and bounded completion criteria.
4. Durable project/control-plane identities and idempotent materialization.
5. Auditable provider routing and action outcomes.
6. Expected Workspace paths and exact file contents read through normal Workspace operations.
7. Relevant generated-project checks actually executed (tests/build/lint where applicable).
8. Verification evidence bound to the right project, execution and artifacts.
9. Durable terminal state consistent with observed side effects.
10. Independent Desktop visibility/refresh evidence, separate from filesystem read-back.
11. Evidence against duplicate execution and direct provider mutation.
12. Preservation of unrelated/pre-existing files.

Partial file creation followed by task failure is not successful project creation. The result must truthfully report partial state.

## 6. Existing-project changes and regression safety

For bounded feature-change prompts, define expected behavior/diff, run relevant project checks, verify unrelated files remain unchanged, and confirm previously verified work is not needlessly re-executed or invalidated. Stale project/version/plan identities and conflicting revisions must follow existing fail-closed contracts.

## 7. Failure, lifecycle and security coverage

Include malformed/missing semantic output; provider disconnect/timeout/late response; cancellation before admission, during provider interaction, execution and verification; partial action failure and ambiguous side effects; retry, duplicate submission, terminal re-entry and resume/restart; Workspace refresh races and missing/stale UI evidence; path traversal, absolute paths outside Workspace, symlink escape and disallowed actions; concurrency/resource boundaries; and unsupported provider capabilities.

Check terminal status and whether prohibited downstream work occurred. A stale provider result must not reopen a terminal request or start new side effects.

## 8. Coverage and scorecard

Report inventoried vs tested supported capabilities; pass/fail/blocked/not-run/unsupported counts by request class; deterministic automated tests separately from real provider/Desktop E2E; project-creation success over a declared reproducible scenario set; artifact/read-back/verification/UI agreement; lifecycle/security regressions; provider/platform coverage; and known defects/flakiness/evidence gaps.

Disclose the denominator, scenario set, environment and exclusions. Critical correctness, security, unauthorized mutation, duplicate execution or false-success defects block closure until resolved or explicitly accepted through a documented product decision.

## 9. Sequence and closure criteria

1. Inventory capabilities and link each to source contracts/APIs/UI.
2. Define a versioned matrix and independent oracles.
3. Add/repair deterministic unit and integration tests for discovered gaps.
4. Run focused and relevant regression suites locally.
5. Run representative real Desktop/provider E2E on declared supported hosts.
6. Record exact local commands/results and evidence in `docs/history/VALIDATION_LOG.md`.
7. Sync context, roadmap, changelog and contract to actual results.
8. Audit remaining gaps before closure.

Phase 28 closes only when every supported capability has a coverage status; the request corpus covers the canonical intent classes; project creation and modification pass independent artifact, project-check, durable-state and UI verification; lifecycle/security invariants pass; evidence is reproducible; critical defects are resolved; remaining limitations are documented; and docs match the verified state.

## 10. Activation gate

Phase 28 is **RESERVED / NOT ACTIVE** until Phase 25 is accepted and merged to `main`, Phase 26 cross-platform parity is complete, and Phase 27 UI/UX stabilization is complete. This contract does not replace the independent Phase 25.7 acceptance gate.


## 11. Canonical user-owned Project Creation lifecycle (PRODUCT REQUIREMENT)

This section makes the expected end-user behavior explicit. It is a normative target contract, not a claim that the current implementation already satisfies it. Implementation and acceptance status must be reported separately.

### 11.1 Entry and intent resolution

A user submits a natural-language request in the real Desktop UI. The request is resolved through the canonical intent-resolution path. Domain-specific vocabulary must not be required for PROJECT admission: a request to build a new application, service, tool, website, or other software product is a PROJECT when its meaning and requested outcome establish that intent. If the target or requirements are materially ambiguous, ask a focused clarification rather than silently inventing essential requirements. Do not classify every coding-related question as PROJECT.

### 11.2 Mandatory plan-first boundary

For a newly admitted PROJECT, MYAGENT must complete a durable planning/materialization stage before implementation begins. The stage produces reviewable files in a project-specific directory under the configured `myagentworkspace` root. It must record at least:

- project identity, purpose, scope, assumptions and acceptance criteria;
- selected technologies and rationale, with unresolved choices explicitly marked;
- architecture and component boundaries;
- phases, batches and tasks;
- dependency edges and deterministic ordering constraints;
- task-specific deliverables, verification commands/oracles, required capabilities and provider-routing constraints;
- current lifecycle state and durable execution history.

The planning stage MUST NOT start implementation tasks. It terminates in a visible `PLANNING_REVIEW_REQUIRED` state only after the plan and its durable metadata have been written and independently read back. If planning or materialization is incomplete, report failure/partial state and do not present the project as ready to resume.

### 11.3 Project directory and ownership boundaries

The project directory separates MYAGENT control-plane records from generated implementation roots. Exact filenames may evolve only through a versioned contract and migration; the separation is mandatory.

Illustrative shape (technology-specific roots are created according to the accepted plan, not blindly all at once):

```text
myagentworkspace/
  <project-id>-<slug>/
    .myagent/
      project.json
      requirements.md
      architecture.md
      technology-decisions.md
      phases/
        phase-001/
          phase.md
          batches/
            batch-001/
              batch.md
              tasks/
                task-001.md
      dependency-graph.json
      execution-state.json
      routing-decisions.jsonl
      verification/
      history/
    flutter_app/          # only when selected by the plan
    fastapi_backend/      # only when selected by the plan
    <other-planned-root>/ # for other selected technologies
```

Control-plane files are durable, schema-versioned, tied to a stable project identity, and never confused with application deliverables. Every path must remain contained in the configured workspace. Materialization is idempotent: retrying creation for the same identity must not duplicate projects or overwrite unrelated/pre-existing files. Conflicts must be surfaced for review.

### 11.4 Review gate and Resume Build

After successful plan materialization, Desktop must show the project and its reviewable plan, including technology choices, phase/batch/task structure, dependencies, state and any unresolved decisions. The initial flow stops here. No build task starts automatically.

Only an explicit user action, **Resume Build**, authorizes transition from `PLANNING_REVIEW_REQUIRED` to execution eligibility. Resume must reload and validate durable state; it must not rely solely on stale in-memory UI state. It selects only eligible pending tasks in phase → batch → task order, respects dependency completion and existing execution-loop concurrency/cancellation/recovery rules, and never skips a prerequisite. Already verified work is not repeated unnecessarily. Stale plans, unresolved conflicts, invalid dependency graphs or ambiguous prior side effects must fail closed or enter the established review/reconciliation path.

### 11.5 Capability-aware provider routing

Each task declares required capabilities and expected outputs. The existing provider-definition/profile and routing mechanisms select an enabled provider whose evidenced expertise/capabilities match the task. Routing decisions, capability evidence, fallback and failure reasons are durable and auditable. Provider identity/vendor names are not hard-coded as the product architecture. Missing, unprobed or contradicted capabilities are treated as unverified; do not claim a match based on a label alone.

Providers may produce plans, reasoning and proposed actions, but never directly mutate Workspace. All effects remain behind the existing canonical chain:

`ProjectExecutionLoop → ActionProtocol → ActionValidator → ActionExecutor → Workspace`

No parallel scheduler, executor, mutation authority, verifier or recovery authority may be introduced.

### 11.6 Task execution and truthful completion

For each task, MYAGENT persists task identity, dependencies, selected provider, execution attempts, canonical actions, outputs, verification evidence and terminal state. A task is complete only when its declared output contract and independent verification pass. Project completion requires all required tasks to reach verified terminal states and all project-level acceptance criteria to pass. HTTP success, provider text, a task status alone, or the existence of a directory is insufficient.

Failure, timeout, cancellation, partial output and ambiguous side effects must remain visible. Resume may continue only under the existing durable recovery/idempotency contracts; it must not create duplicate effects or silently turn unknown outcomes into success.

### 11.7 Required Desktop states

The UI must distinguish at least:

`RECEIVED → CLASSIFYING → PLANNING → MATERIALIZING → PLANNING_REVIEW_REQUIRED → BUILDING → VERIFYING → COMPLETED`

and the applicable `NEEDS_CLARIFICATION`, `BLOCKED`, `FAILED`, `CANCELLED`, `PARTIAL` and `RECOVERY_REQUIRED` outcomes. The UI must show the durable project identity, current phase/batch/task, dependency blockers, provider routing, progress, artifact links/paths and verification result. State must be sourced from canonical backend/project records; the UI must not invent progress or infer success from transport-level events.

### 11.8 Implementation order and acceptance gates

Implement in dependency order, with each stage tied to code paths, tests and visible evidence:

1. **Source audit and gap matrix:** map the existing Desktop entry, intent resolution, planner, project/mission/task graph models, materializer, routing, execution loop, action boundary, persistence, verification and UI. Mark each behavior implemented/partial/missing/unverified with source references.
2. **Contract and state model:** define versioned schemas, stable identities, lifecycle transitions, plan validation, dependency semantics, idempotency/conflict policy and API/UI contract.
3. **Plan-first materialization:** create/reopen the project control-plane and selected implementation roots; persist and read back the plan; prove no implementation task ran before review.
4. **Desktop review gate:** display the actual durable plan and unresolved decisions; make Resume Build an explicit state transition.
5. **Dependency-aware resume:** reload durable state and feed eligible tasks into the existing ProjectExecutionLoop only; preserve cancellation, concurrency, recovery and no-duplicate-effect guarantees.
6. **Capability-aware routing:** bind each task's required capabilities to existing provider profiles and evidenced routing outcomes.
7. **End-to-end evidence:** verify exact paths and contents through Workspace operations, run applicable project checks, inspect durable terminal state, refresh Desktop independently and confirm UI/backend/artifact agreement.
8. **Regression and closure:** cover generic project domains, ambiguity, provider failures, partial materialization, duplicate submission, restart/resume, dependency blockers, pre-existing files, path containment and all supported platforms. Update validation log, context, roadmap and changelog only with evidence actually observed.

A stage is not complete merely because its code or tests exist. Report separately: implemented, automated tests run, local runtime validated, real provider/Desktop E2E validated, and accepted. Phase 25.7 remains OPEN / NOT ACCEPTED until its real Desktop evidence is recorded. Phase 28 activation gates remain in force; this product contract does not silently bypass them.


## 11.9 Review-file integrity and Resume Build authorization

The durable validated control-plane plan is the canonical execution input. Before Resume Build changes the project lifecycle to `building`, MYAGENT must re-materialize/compare the expected review files and verify they still match that validated plan. Missing files may be restored only when the exact canonical content is known and no conflict exists. A modified or conflicting review file blocks execution; MYAGENT must not silently ignore edits or execute unvalidated file content. Plan changes require an explicit replan/revision path that validates a new plan identity and dependency graph.

The initial Resume Build is accepted only from `PLANNING_REVIEW_REQUIRED`. Subsequent Resume Build attempts may be accepted only from explicitly recoverable terminal states (`FAILED`, `PARTIAL`, `BLOCKED`, `CANCELLED`, `RECOVERY_REQUIRED`) under the existing durable execution/recovery contract. The transition to `BUILDING` must be guarded against duplicate submissions; a second concurrent submission must not execute the same plan again. The existing durable execution/recovery contracts remain responsible for side-effect ambiguity and restart behavior.
