# Phase 10 — TaskService `provider_names` Input Boundary Hardening — Final Validation

## Status

**Complete and validated**

## Concrete repository gap

`TaskService.queueTask()` accepted the optional `providerNames` input without enforcing the Desktop-side semantic boundary already required by the Task API: the value must be a non-empty list and every provider name must be a non-empty string.

The Desktop boundary therefore needed to fail closed before issuing an HTTP request for malformed provider selections while preserving valid provider-name lists unchanged.

## Implementation

Implementation commit:
- `e78515318188ccfabc70e458a9a32748c8c675a7` — reject empty `providerNames` lists and provider names that are empty/whitespace-only before sending the queue request.

Regression test commit:
- `985e563dbcc84580e8cdd107f62492bbb91a885b` — add focused `TaskService` input-contract coverage for empty/blank provider names and valid provider-name preservation.

Compatibility/failure-order corrections discovered during validation:
- `f472fb7177002cc3b927a091e02389b8f57dc0db` — preserve established TaskService history/status failure semantics while retaining strict response validation.
- `c874ba86a69385389934f47d7fb28aac428e2ad1` — validate the history `tasks` collection before pagination metadata so malformed task payloads retain the canonical `Invalid history tasks payload` failure.
- `2e505ebf9fca8d0cbb2f1f92351b0409e0196cdd` — align `main.dart` with the `TaskHistoryResult` return contract.
- `3b0c3e6b8c92197ce2e857d558d8ce1cf254f45e` — request exactly 10 recent tasks from the shell so the strict pagination response contract matches the recent-task UI contract.
- `8ae05dc26974797e02358d8ac381591723023e73` — harden the AgentShell sidebar `ListTile` material boundary and remove the unused `ProviderPanel` import exposed by `flutter analyze`.

## Validated behavior

- Empty `providerNames` is rejected before any HTTP request.
- Blank/whitespace-only provider names are rejected before any HTTP request.
- A list containing a blank provider name is rejected before any HTTP request.
- A valid provider-name list is serialized unchanged.
- Existing task input validation remains intact.
- Existing queue response/status/request-identity contracts remain intact.
- Task History malformed-task and pagination response contracts remain fail-closed.
- AgentShell recent-task navigation continues to preserve exact request identity and stale-selection protection.
- No backend API, lifecycle state, provider protocol, execution protocol, or Workspace contract was changed.

## Validation evidence from developer execution on 2026-09-14

Focused TaskService contract suite:

```text
flutter test \
  test/services/task_service_test.dart \
  test/services/task_service_status_contract_test.dart \
  test/services/task_service_input_contract_test.dart \
  test/services/task_service_history_pagination_response_contract_test.dart
```

Result: **39/39 tests passed**.

AgentShell navigation regression suite:

```text
flutter test test/screens/agent_shell_navigation_test.dart
```

Result: **6/6 tests passed**.

Full Desktop suite:

```text
flutter test
```

Result: **125/125 tests passed**.

Static analysis:

```text
flutter analyze
```

Result: **passed — No issues found!**

Whitespace/error check:

```text
git diff --check
```

Result: **passed — no output**.

## Architectural impact

No new API or lifecycle state was introduced. The change is limited to Desktop input validation and regression coverage at the existing TaskService boundary.

The canonical flow remains unchanged:

`Flutter Desktop → TaskService → existing Task API → existing request lifecycle`

## Final status

**PASS — Slice complete and validated.**
