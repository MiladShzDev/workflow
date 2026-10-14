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
