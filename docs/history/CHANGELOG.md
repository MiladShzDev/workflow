## 2026-11-29 — Correct Desktop inventory-unavailable widget regression assertion

- Developer-local Flutter output reported 143 passing tests and one failure because the test expected the visible `Install` label to disappear when inventory was unavailable.
- The production UI already disables all Install actions in that state (`canInstall` includes the inventory-available guard and each button receives a null callback); disabled buttons intentionally remain visible.
- Updated the widget regression to assert that all 30 Install buttons have null `onPressed` callbacks, while preserving the unavailable/not-installed status assertions.
- Test correction commit: `e2fb347800b120a603655e8da1afe43fbe134986`. Flutter rerun and live restart verification are pending.

