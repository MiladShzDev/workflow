# Phase 28 — Product Capability Correctness, Request Fidelity & Project Creation Acceptance

**Date:** 2026-10-14  
**Status:** DEFINED — RESERVED / NOT ACTIVE  
**Tracking issue:** #303  
**Contract:** `docs/protocols/PRODUCT_CAPABILITY_ACCEPTANCE_CONTRACT.md`

## Problem

Existing evidence proves only bounded paths, not general correctness across supported requests. HTTP success, task completion or partial file existence does not prove answer correctness, artifact quality, sound verification or accurate Desktop presentation.

## Objective

Establish measurable, independently verified acceptance for supported MYAGENT request classes, prioritizing natural-language project creation and modification through the existing production architecture.

## Scope

- Repository-grounded capability/provider/platform support inventory.
- Versioned correctness corpus for QUESTION, CHAT, TASK, PROJECT and AMBIGUOUS.
- Independent oracles and explicit answer-quality rubrics.
- Real Desktop E2E for project creation and existing-project modification.
- Artifact contents, generated-project checks, durable lifecycle, verification and UI visibility.
- Failure, cancellation, timeout, retry, resume, concurrency, duplicate-execution and security regressions.
- Coverage scorecard and evidence-based final audit.

## Planned batches

| Batch | Deliverable | Exit evidence |
|---|---|---|
| 28.1 | Capability inventory and support/claim matrix | Each supported capability maps to code/contract and current evidence |
| 28.2 | Request intent and answer correctness corpus | Versioned scenarios with independent oracles and recorded results |
| 28.3 | Natural-language project-creation E2E | Real Desktop run; correct plan, artifacts, exact read-back, checks, verification, terminal state and visible UI |
| 28.4 | Existing-project modification | Expected changes applied; unrelated/prior verified work preserved; relevant checks pass |
| 28.5 | Failure, lifecycle and security matrix | Covered cases show no false success, unauthorized mutation, stale-request execution or duplicate side effect |
| 28.6 | Workspace read-back and Desktop visibility | Filesystem, exact content and rendered visibility independently verified |
| 28.7 | Provider/platform scorecard | Coverage/results separated by supported provider/platform; unsupported capabilities explicit |
| 28.8 | Final audit and closure | Reproducible local evidence, critical gaps closed, docs aligned to verified state |

## Non-goals

- Guaranteeing correctness for every possible prompt.
- Replacing Phase 25.7 acceptance or waiving its gate.
- Treating provider declarations, task terminal status or GitHub Actions as sufficient runtime evidence.
- Introducing new orchestration, routing, mutation, verification or recovery authorities.
- Expanding advertised support without capability-specific evidence.

## Architecture constraints

Preserve the canonical mutation path and existing authority boundaries. Provider output remains untrusted. Verification oracles must be independent. Ambiguous/unsupported behavior must remain explicit. Separate execution success from answer/artifact correctness and user-visible success.

## Gate and sequencing

Phase 28 remains **RESERVED / NOT ACTIVE** until Phase 25 is accepted and merged to `main`, Phase 26 is complete, and Phase 27 is complete. This is phase planning only; no implementation or validation PASS is claimed.
