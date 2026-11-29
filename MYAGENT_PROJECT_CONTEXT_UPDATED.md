## 2026-11-29 — Desktop inventory-unavailable regression assertion corrected (RERUN PENDING)

Developer-reported focused Flutter validation returned 143 passes and one failure. The failing assertion incorrectly expected the visible Install label to disappear when inventory was unavailable; production code already keeps the action disabled by setting its callback to null. The widget regression now checks all 30 Install callbacks are null while cards show Inventory unavailable and never Not installed. Test commit: `e2fb347800b120a603655e8da1afe43fbe134986`. Analyzer reported 83 info-level diagnostics and no warning/error diagnostics. Flutter rerun, formatter/diff-check and live restart verification remain pending; installation persistence is not yet operationally accepted.

