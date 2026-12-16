# Phase 23.1 — Project Preparation Transaction — Local Validation

## Scope

Phase 23.1 introduces the atomic project-preparation transaction boundary for project/workspace bootstrap. The transaction preserves the existing mutation authorities, snapshots project metadata, records workspace ownership, restores metadata on failure, removes only a workspace created by the transaction, and fails closed if rollback itself fails.

PR: #231  
Branch: `phase23-batch23-1-project-preparation-transaction`  
Validated implementation head: `9d406ef4867ac509987d35238a7f0d5dfd30297c`

## Local validation

Validation was executed locally from the repository's `backend` directory. The initial `cd backend` command was unnecessary because the shell was already in `backend`; it emitted a harmless directory-not-found message and did not prevent the validation commands from running.

```bash
python -m unittest \\
  tests.test_project_preparation_transaction \\
  tests.test_project_bootstrap_integrator \\
  tests.test_project_lifecycle_composer \\
  tests.test_project_workspace_contract \\
  tests.test_project_lifecycle

python -m compileall -q agent api core main.py

git diff --check
```

Result:

- **41/41 tests PASS**
- `compileall`: **PASS**
- `git diff --check`: **PASS**
- One non-fatal Python 3.14 `ResourceWarning` was emitted during temporary-directory cleanup; it did not affect test success.
- Local developer-machine validation is the acceptance authority.

## Regression coverage

The validation covers the new transaction directly plus the relevant bootstrap integrator, lifecycle composer, workspace contract and lifecycle/checkpoint regressions. The compatibility path of `ProjectBootstrapIntegrator.bootstrap()` remains intentionally outside the mutation change in this batch.

## Status

**PASS — Phase 23.1 locally validated and squash-merged to `main`. Merge commit: `11438574c2635b87ab34813812f78101957aed65`. Documentation closure completed on the merge-closure branch; GitHub Actions is not acceptance evidence.**
