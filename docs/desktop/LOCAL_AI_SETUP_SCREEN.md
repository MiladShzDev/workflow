## 2026-11-29 — Inventory-unavailable Install affordance and regression coverage

When the managed Runtime inventory endpoint cannot be read, each card displays **Inventory unavailable** and does not claim **Not installed**. The **Install** button remains visible to preserve the fixed card layout, but is disabled: the `canInstall` predicate requires `installedInventoryAvailable == true`, and the button receives a null `onPressed` callback otherwise. This prevents a user from initiating an installation based on an unknown inventory state.

A developer-reported widget run exposed an incorrect test expectation that the button label should disappear. The regression now checks all 30 keyed Install buttons for a null callback. Test correction commit: `e2fb347800b120a603655e8da1afe43fbe134986`. Flutter rerun and live restart verification remain pending.

---
