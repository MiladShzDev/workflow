# Phase 18 Batch 24 — Application Use-Case Caller — 2026-09-21

## Scope

Introduce a concrete application use-case caller above SoftwareFactoryApplicationEntryPoint.

## Added

- backend/agent/runtime/software_factory_application_caller.py
- backend/tests/test_software_factory_application_caller.py
- docs/backend/SOFTWARE_FACTORY_APPLICATION_USE_CASE_CALLER_CONTRACT.md

## Validation

Local validation completed before merge:

- Focused Batch 24 tests: **28/28 PASS**
- Full backend: **913 PASS, 2 skipped**
- `python -m compileall -q agent api core main.py`: **PASS**
- `git diff --check`: **PASS**
- One non-fatal Python 3.14 `ResourceWarning` occurred during full unittest discovery.

PR #155 squash-merged as `9781522fe7ab5a55efd0b26a51642e39994085dd`.

## Constraints

No HTTP endpoint or legacy Task API wiring changed. No new orchestration authority or loop was introduced. The caller invokes the existing application entry point exactly once and preserves exact SoftwareFactoryApplicationResult identity.
