# Phase 19 Scope Realignment — 2026-09-21

## Decision

Phase 19 is reassigned from Product UI/UX Design System and Visual Excellence to Full Application Validation & Product Acceptance.

The former UI/UX scope is reassigned to Phase 20.

## Preserved UI work

- Former Phase 19 Batch 1 — UX Audit + Information Architecture — PR #178 remains accepted.
- Former Phase 19 Batch 2 — Design System Foundation — PR #179, merge e8467ca91de5c2dd096ab5196cecebdc9ac701a, remains accepted.
- Former Phase 19 Batch 3 — Application Shell Presentation Boundary — PR #181 remains open/draft and is reassigned to Phase 20. It is not merged by this realignment.

## Phase 19 validation scope

The validation workstream covers startup/infrastructure, provider/WebView/bridge, task lifecycle, Mission/Project/TaskGraph, dynamic routing/failover, Software Factory E2E, Computer Use/IDE E2E, Workspace/artifact/verification, negative/recovery paths and final real-product acceptance.

## Current functional finding

The first real application validation exposed a dynamic capability-routing gap: a connected openai provider with no declared capabilities is excluded by capability-based routing for a coding task. The remediation must preserve the dynamic provider-definition contract and must not introduce a hard-coded vendor exception.

## Governance

Local validation remains authoritative. Each Phase 19 acceptance batch requires bounded scope, direct/regression tests, real command evidence, documentation synchronization and a commit SHA.
