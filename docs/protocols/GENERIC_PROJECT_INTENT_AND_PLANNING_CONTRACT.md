# Generic Project Intent & Planning Contract — Phase 25

## 1. Intent Resolution

### Canonical Enum

```text
PROJECT
TASK
CHAT
QUESTION
AMBIGUOUS
```

Exactly one value is admitted.

### Resolution Input

- request_id
- raw user request
- optional existing request metadata
- optional explicit project/mission prefix
- available provider context

### Resolution Output

- request_id
- intent_kind
- confidence
- evidence
- classifier/provider identity
- normalized objective
- project_candidate when PROJECT

### Admission Rules

1. PROJECT requires sufficient semantic evidence that the user intends creation/modification/execution of a Project.
2. TASK represents a bounded task request that does not require Project orchestration.
3. CHAT represents conversational interaction.
4. QUESTION represents information-seeking without Project execution intent.
5. AMBIGUOUS is mandatory when evidence is insufficient or contradictory.
6. Provider output that cannot be parsed into this contract is rejected.
7. Domain/framework/vendor names are content, not classification rules.

## 2. Project Plan

A canonical Project Plan contains:

- `mission`
- `project`
- `architecture`
- `phases`
- `batches`
- `tasks`
- `dependencies`
- `task_capabilities`
- `task_modality`
- `execution_constraints`
- `verification_intent`

### Plan Invariants

- project identity is unique within the admitted scope;
- Task IDs are unique;
- dependency references resolve;
- TaskGraph is acyclic;
- every executable Task has bounded capability/modality requirements;
- plan revision identity is explicit;
- no provider-generated instruction is executable before canonical normalization and validation.

## 3. Routing Contract

Provider eligibility is the intersection of:

```
Capability Match
∩ Modality Match
∩ Availability
∩ Health
∩ Quota / Rate Limit
∩ Resource Policy
```

An ineligible Provider MUST NOT receive an executable Task assignment.

Routing MUST produce auditable reason/evidence.

## 4. Materialization Contract

Only a validated canonical Project Plan may be materialized.

Materialization:

- is idempotent for the same Project identity and plan identity;
- rejects conflicting identity;
- preserves exact workspace identity;
- persists canonical control-plane records;
- does not mutate Workspace.

## 5. Execution Contract

Materialized Project execution MUST enter the existing `ProjectExecutionLoop`.

No Phase 25 component may directly invoke a new Task executor or scheduler.

Workspace mutation MUST enter:

```
ActionProtocol
    ↓
ActionValidator
    ↓
ActionExecutor
    ↓
Workspace
```

## 6. Verification Contract

Verification remains separate from execution.

Execution success means an Action/Task execution reached its terminal execution state.

Verification success requires the existing verification authority to admit the required evidence.

Project completion MUST NOT be inferred solely from provider response or execution return value.

## 7. Failure / Recovery Contract

- malformed semantic output → reject;
- ambiguous intent → AMBIGUOUS;
- invalid plan → reject;
- routing conflict → no assignment;
- materialization conflict → fail closed;
- execution failure → existing bounded ProjectExecutionLoop recovery;
- crash/restart → existing durable recovery;
- revision → existing Project Revision Control Plane.

## 8. Forbidden Behaviors

The following are protocol violations:

- provider directly mutating Workspace;
- provider directly writing Project control-plane state;
- bypassing ActionValidator;
- executing raw provider output;
- creating a second ProjectExecutionLoop;
- creating a second scheduler;
- silently converting AMBIGUOUS into PROJECT;
- using a domain allowlist as generic intent classification;
- treating execution success as verification success.

