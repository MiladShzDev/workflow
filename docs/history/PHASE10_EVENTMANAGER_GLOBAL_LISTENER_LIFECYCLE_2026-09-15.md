# Phase 10 — EventManager Global Listener Lifecycle

**Status:** Complete and validated

## Concrete repository gap

`EventManager` supported `subscribe_global(listener)` but had no corresponding lifecycle operation for removing a registered global listener. Dynamic listeners therefore had no explicit unregister boundary and could remain registered for the lifetime of the manager.

## Implementation

Added `unsubscribe_global(listener)` with the following contract:

- `listener` must be non-null.
- Only the requested listener is removed.
- Removing an unregistered listener is a no-op.
- Existing global-listener failure isolation in `publish()` is preserved.
- Request-specific subscription and unsubscribe semantics are unchanged.

Implementation commit:
- `1b8ae2e5cc1aaaa5eff7f1642736ea5380d03448`

Implementation content SHA:
- `0435acfc0a9cb3416b0fd76c2390a50498ea2ac`

Regression test commit:
- `2704d34aa142ec7216cf7c6a018da571d5d53a27`

Regression test content SHA:
- `c568d8b834226d8b03cc9bebc9fed503be898d5e`

## Validation evidence

Developer execution on 2026-09-15:

```text
python -m unittest tests/test_api_events_input_contract.py
.............
Ran 13 tests in 0.014s
OK

python -m compileall -q agent api core main.py

python -m unittest discover -s tests -p 'test_*.py'
.........................................................................................................................................................................................................................................................................................................
Ran 297 tests in 1.690s
OK
```

Validation result:
- Focused Event API/EventManager contract suite: **13/13 passed**.
- Backend compileall: **passed**.
- Full backend test suite: **297/297 passed**.

## Scope / architecture impact

This is an internal EventManager lifecycle contract hardening slice. It does not introduce a new backend protocol, request lifecycle state, provider execution behavior, or workspace mutation path.
