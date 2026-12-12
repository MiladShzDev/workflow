# Batch F — ComfyUI model-family-neutral workflow execution composition

**Architecture:** ADR-144 — Universal Video Model-Family Driver Architecture
**Branch:** `main`
**Status:** SOURCE COMMITTED; DEVELOPER-LOCAL VALIDATION PENDING

## Delivered source

- `backend/agent/inference/comfyui_workflow_execution.py` composes the existing immutable workflow catalog, node-package verifier, live read-only node inventory, managed-artifact resolver, typed compiler and bounded execution API.
- Each request selects one exact application-owned template ID/version. Raw caller workflow JSON is not accepted.
- The service verifies the template's complete approved package closure from the immutable package store, discovers the live node inventory, resolves the template against measured installed identities and exact socket schemas, resolves every managed model/input/output reference, compiles the typed graph, and submits only the compiled result.
- Output nodes and output task kind are checked again after execution. Image templates may return only image artifacts; video templates may return only video artifacts.
- The service is model-family neutral: family-specific behavior is supplied by reviewed, versioned MYAGENT templates and package records rather than engine-specific execution code.
- Focused tests cover the composed image path, task mismatch, output-node/kind mismatch, missing artifact records and owned-client cleanup.

## Deliberate boundary

No production family templates or package records are populated by this increment. It does not install Custom Nodes, supervise or sandbox the ComfyUI process, integrate UMRP consent/installation, register image/video Drivers, or expose Provider/API/Chat routes. It creates the reusable orchestration path; production capability still requires the managed Runtime, package lifecycle, process isolation, family-specific reviewed templates and end-to-end acceptance.

## Validation

Developer-local validation is pending. No unittest, Ruff, compileall, ComfyUI process smoke test, model inference or visual acceptance is claimed.


### Local validation feedback correction

The first developer-local run exposed stale test fixture metadata: the workflow template fixture omitted its required immutable `workflow_id`. The fixture now carries the exact workflow ID and import/style findings from the same run are corrected. Re-run the focused ComfyUI unittest, Ruff, compileall and diff checks before treating this correction as validated.
