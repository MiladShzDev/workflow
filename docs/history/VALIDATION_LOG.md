## 2026-11-29 — Desktop inventory-unavailable widget regression assertion (FAILURE DIAGNOSED; CORRECTION COMMITTED; RERUN PENDING)

Developer-reported focused Flutter run produced **143 passing tests and 1 failing test**. The sole failure was `does not claim not-installed when inventory is unavailable`: the test expected no visible `Install` text, but all 30 cards correctly retain a visible, disabled Install button for consistent card layout. Source inspection confirms `canInstall` is gated by `installedInventoryAvailable`, and the button's `onPressed` is null when inventory is unavailable. The production guard was already present; the regression assertion was too strict and did not distinguish a disabled button from an enabled action.

- Corrected the widget test to keep asserting 30 **Inventory unavailable** labels and zero **Not installed** labels, while inspecting every catalog card's keyed `FilledButton` and requiring `onPressed == null`.
- Test correction commit: `e2fb347800b120a603655e8da1afe43fbe134986`.
- The reported analyzer run completed with **83 info-level diagnostics** and no warning/error diagnostics in the supplied output. These are analyzer infos, not a clean analyzer result.
- Flutter test rerun, formatter, root `git diff --check`, and live application restart verification: **PENDING**. The earlier 143-pass/1-fail run is recorded as FAIL; no restart persistence acceptance is claimed.

