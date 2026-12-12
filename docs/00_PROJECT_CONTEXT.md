## 2026-12-12 — Batch F ComfyUI node package acquisition/publication (SOURCE COMMITTED; LOCAL VALIDATION PENDING)

Added the existing UMRP one-use consent binding for an exact ComfyUI Runtime plus node-package closure and a package installer that acquires immutable GitHub source files by pinned revision, checks each declared size/SHA-256, atomically publishes inert package directories under a cross-process lock, and re-verifies the complete closure. No Custom Node Python is imported or executed; process isolation and Driver/API integration remain pending. Local validation is pending.


undefined