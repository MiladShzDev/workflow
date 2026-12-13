# ADR-144 — Universal ComfyUI Video Model-Family Driver

## Decision

Use one application-owned ComfyUI video Driver registered through the existing `VideoGenerationExecutionRegistry`. The Driver is model-family-neutral at its dispatch boundary; the existing managed inventory and versioned ComfyUI workflow catalog determine whether a particular model revision can execute.

## Architecture

```text
VideoExecutionRequest
        |
        v
VideoGenerationExecutionRegistry
        |
        v
ComfyUIVideoDriver (one universal adapter)
        |
        +--> ComfyUI Process Supervisor readiness authority
        |
        +--> MYAGENT managed artifact inventory
        |
        v
ComfyUIWorkflowExecutionService.execute_compatible()
        |
        +--> exact model architecture + task + artifact format + mode
        +--> reviewed versioned workflow template
        +--> verified node-package dependency closure
        +--> live ComfyUI node/socket inventory
        +--> managed artifact resolver + digest checks
        +--> typed workflow compiler
        +--> bounded ComfyUI execution API
        +--> common video output inspector
        |
        v
One provenance-bound VideoExecutionResult
```

## Family-neutral descriptor semantics

The existing immutable Driver descriptor accepts the singleton wildcard `*` for:

- model architecture;
- artifact format;
- workflow mode;
- artifact roles;
- scalar parameter names.

The wildcard is not permitted for task or host target. A wildcard descriptor only means that the Driver can receive arbitrary model-family identifiers. It does not bypass exact template resolution or imply universal model compatibility.

## Dispatch and failure behavior

1. The registry selects exactly one Driver using its registration-time descriptor snapshot.
2. The Driver calls the injected process-readiness authority; the app composition MUST bind this to `ComfyUIProcessSupervisor`.
3. The Driver resolves the exact primary model reference and complete artifact-record mapping from the app-owned MYAGENT inventory.
4. The shared workflow service resolves exactly one compatible template and runs the existing package, node-schema, artifact, compiler, execution and output-inspection gates.
5. The current video result contract supports one payload. Zero or multiple outputs are rejected.
6. The Driver returns exact request model/runtime/host/Driver/artifact provenance and inspected video dimensions, timing and media type.

No caller-supplied ComfyUI workflow JSON, node code, filesystem path or package identity crosses this boundary.

## Scope and non-goals

The Backend production-composition seam is now source-implemented. It binds the Driver to one process supervisor, requires the workflow execution client to use that supervisor's ownership predicate, checks that discovery and execution share the attested loopback endpoint, and binds launch plans to the exact request Runtime identity. The app registration hook requires the release-owned node-admission catalog and an explicitly supported Host execution posture. The native XPC Host still advertises no usable launch capability, production workflow/package records remain empty, and the hook is not invoked by default. Custom Nodes and model-backed generation remain unavailable.

## Validation

**Status:** source committed; developer-local focused tests, Ruff, compileall and diff-check pending. No model-backed inference PASS is claimed.


## Exact Runtime identity binding

The ComfyUI video Driver MUST require a non-null `VideoRuntimeIdentity` whose Runtime ID matches the registered ComfyUI Runtime and whose target matches the request host target. The process-readiness callback receives the complete immutable `VideoExecutionRequest`, allowing the application-owned supervisor composition to bind launch/readiness to that exact Runtime identity and host target. A Driver descriptor wildcard MUST NOT weaken Runtime identity or host-target matching. Missing Runtime identity is rejected before process readiness or workflow dispatch.


## Production composition binding

`ComfyUIVideoDriverComposition` is the only supported app-owned bridge between the reusable Driver and process/workflow authorities. It rejects a workflow execution client whose process-ownership predicate is not bound to the exact supervisor, endpoint drift between read-only discovery and execution clients, Runtime version/candidate-fingerprint drift in the launch plan, and a process attestation whose endpoint differs from the clients' configured endpoint. The app registration hook also requires the exact release-owned node-admission catalog and an explicitly advertised execution mode. No Host or production catalog is synthesized by this contract.
