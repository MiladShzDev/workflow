# Project Architecture / Technology Plan Contract

## Purpose

Batch 21.3 introduces a bounded planning contract between project initialization/workspace ownership and the existing ProjectPlanBuilder. The contract materializes architecture and technology decisions as deterministic domain data before project execution begins.

## Canonical model

ProjectArchitecturePlan carries project/workspace identity, bounded technology/framework selections, project structure constraints, architecture rules, required project phases, required execution capabilities/modalities, and verification expectations.

TechnologySelection is immutable and bounded by category, technology name and optional version.

All collections are normalized, duplicate-free and deterministically ordered. The materialized plan is provider-independent and has no Action or Workspace mutation authority.

## ProjectPlan integration

ProjectPlanRequest, ProjectPlan and ProjectPlanBuilder accept an optional ProjectArchitecturePlan.

The integration enforces exact project/workspace identity matching and architecture-rule consistency while preserving the existing TaskGraph as the canonical task dependency model.

## Durable planning artifact

The architecture plan is persisted only inside the first-class project workspace:

`.myagent/planning/architecture-plan.json`

Persistence is schema-versioned and fail-closed. It validates project/workspace identity, planning-directory containment, workspace/planning symlink boundaries, persisted artifact symlink rejection, and supported schema version.

This persistence is planning-only. It does not represent project execution state and does not execute Actions.

## Bounds and security

The contract bounds plan collections and textual fields to prevent unbounded planning payloads. Technology selections and textual collections reject duplicates and are canonically ordered.

The architecture plan cannot grant Workspace or filesystem mutation authority. Provider/Intelligence output is materialized into validated domain data before downstream planning.

## Explicit non-goals

Batch 21.3 does not introduce Phase / Batch / Task execution grouping, persistent project execution state, Task → Executable Operation binding, capability/modality routing, autonomous execution loops, or provider/model execution authority.

## Validation

Local developer validation:
- focused/regression suite: **36/36 PASS**;
- `python -m compileall -q agent api core main.py`: **PASS**;
- `git diff --check`: **PASS**.

Detailed evidence: `docs/history/PHASE21_BATCH21_3_ARCHITECTURE_TECHNOLOGY_PLAN_2026-09-23.md`.