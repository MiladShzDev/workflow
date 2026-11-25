

## ADR-119 consolidated developer-local validation — 2026-11-25 (user-provided; latest synchronized main)

The developer fast-forwarded the macOS checkout from `2a85514c0` to documentation-synchronized `b18cbe5de` using `git pull --ff-only origin main`. The following commands were then run against that checkout:

- Focused Backend pytest suite: **152 passed, 20 subtests passed, 1 warning** in 2.60s. The warning is the upstream AnyIO pytest plugin's `PytestRemovedIn10Warning` for the deprecated `_pytest.python.CallSpec2` alias.
- Repository-root `git diff --check d4705ee1ffbc1a114d3502ed48c53b0b0c040c0b..HEAD`: completed with no diagnostics (**PASS**).
- The preceding targeted Ruff 0.17.6 run on source commit `2a85514c08cea9ac18d3485bb14ac78f9841d75e` reported **All checks passed**; targeted compileall on that same source commit completed without diagnostics. The intervening `b18cbe5de` changes were documentation-only.

**Status:** ADR-119 focused source validation is **PASS** across the latest synchronized main checkout. The deprecation warning is non-failing and originates in the installed AnyIO pytest plugin. This does **not** establish operational acceptance: a real signed Extension bound to an active managed Runtime and a model-backed `generate-managed` inference smoke test remain outstanding. Do not mark ADR-119 operationally accepted until that evidence is supplied.
