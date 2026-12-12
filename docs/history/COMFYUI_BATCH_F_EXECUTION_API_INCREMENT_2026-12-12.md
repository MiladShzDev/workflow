# Batch F — ComfyUI execution API transport increment

**Architecture:** ADR-144 — Universal Video Model-Family Driver Architecture  
**Branch:** `main`  
**Status:** SOURCE COMMITTED; DEVELOPER-LOCAL VALIDATION PENDING

## Delivered source

- `backend/agent/inference/comfyui_execution_api.py` adds a bounded execution transport for compiler-produced `CompiledComfyUIWorkflow` values.
- The transport is restricted to numeric loopback endpoints and requires an injected process-ownership verifier before every API request.
- The only execution endpoints are `POST /prompt`, exact `GET /history/{prompt_id}`, `POST /interrupt`, and `GET /view` with `type=output`. Redirects and other paths are rejected.
- Execution is serialized per client, the compiled graph and response/output sizes are bounded, output references are checked against declared output-node IDs, and downloaded bytes are checked against supported image/video signatures and SHA-256.
- Output references reject traversal, absolute paths, backslashes, symlink-like path components, and non-output media locations.
- `backend/tests/test_comfyui_execution_api.py` adds focused tests for loopback/process ownership, path traversal, output-node binding, success state, media signatures and the compiled-graph submission path.

## Deliberate boundary

This increment does not start or supervise the ComfyUI process, install or execute Custom Nodes, create an OS sandbox, populate production node-package/workflow catalogs, qualify model-family/host combinations, register a Video Driver, or expose an image/video API/Chat route. It is the bounded API transport layer for the subsequent MYAGENT-owned process, workflow, Runtime and Driver composition. No production image/video support claim is made by this increment.

## Validation

Developer-local validation is pending. No local unittest, Ruff, compileall, ComfyUI process smoke test, model inference or visual acceptance is claimed.
