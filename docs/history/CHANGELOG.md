## 2026-11-30 — Correct Mach-O dependency resolution in Diffusers wheelhouse audit (SOURCE + TEST COMMITTED; LOCAL VALIDATION PENDING)

- Fixed native audit classification of dylib self install IDs: query otool -D and omit only the leading otool -L entry matching the file's own LC_ID_DYLIB.
- Parse LC_RPATH and resolve @loader_path / @rpath dependencies against the extracted wheel tree. Preserve unresolved absolute external dependencies as blockers.
- Add per-dependency resolution details and regression coverage for Delocate-style install IDs, rpath parsing, wheel-bundled libraries and unresolved absolute paths.
- Developer-reported pre-fix audit generated SPDX/native output for 49 packages and 66 Mach-O binaries; its native unresolved list is superseded by this parser correction and must be regenerated.
- License review remains open: Torch has 61 license/notice files; tokenizers has no license files or License / License-Expression value in the generated SPDX metadata record.
- Source commits: afc8ba22, ce0b81b0; test commits: 99485adb, 61cdc49a, a7df5dbc. Local tests/Ruff/compileall/diff-check and fresh audit are pending.

---

