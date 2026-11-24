# Unified Model Inventory Contract v1

**Status:** T1 ACCEPTED; developer-local validation PASS (2026-11-24)  
**Scope:** T1 of Local AI Setup — Model-to-Runtime Integration Audit & Completion  
**Canonical API:** GET /api/v1/native-inference/models/inventory

## 1. Purpose

Provide one read-only, source-aware inventory for models stored in MYAGENT's managed model store and models already present in a local Ollama daemon.

The contract unifies identity and presentation fields without pretending the providers use the same storage or lifecycle:

- Hugging Face model packages remain files/packages under the managed model store and are identified by repository plus immutable Hub commit revision.
- Ollama models remain owned by the external local Ollama daemon and are identified by the daemon model name/tag, optionally strengthened by the daemon-reported SHA-256 digest.
- Local imports or legacy managed artifacts without verified Hugging Face provenance remain local_file; they are not relabeled as Hugging Face models based on filenames.

This endpoint performs discovery only. It does not download, pull, inspect model weights, install/activate a Runtime, create a Provider, or enable inference.

## 2. Canonical response

The following JSON illustrates the shape only; it is not a claim about installed models or live provider state.

```json
{
  "schema_version": 1,
  "models": [
    {
      "inventory_id": "hugging_face:org/model@<40-character-commit>#weights/model.safetensors",
      "source": {
        "kind": "hugging_face",
        "model_id": "org/model",
        "revision": "<40-character-commit>",
        "artifact_id": "weights/model.safetensors",
        "trust_tier": "user_supplied"
      },
      "storage": {
        "kind": "managed_model_store",
        "artifact": {
          "kind": "managed_file",
          "path": "<backend-owned-managed-path>",
          "model_name": null
        }
      },
      "model": {
        "format": "safetensors",
        "architecture": null,
        "task": "text_generation",
        "size_bytes": 123
      },
      "inspection": {
        "status": "not_inspected",
        "reason_code": "FORMAT_INSPECTION_NOT_RUN",
        "format": "safetensors",
        "architecture": null,
        "task": "text_generation"
      },
      "metadata": {},
      "lifecycle": {
        "present": true,
        "download_started": false,
        "generation_enabled": false,
        "ready": false
      }
    },
    {
      "inventory_id": "ollama:llama3.2:latest@sha256:<64-character-digest>",
      "source": {
        "kind": "ollama",
        "model_id": "llama3.2:latest",
        "revision": "sha256:<64-character-digest>",
        "artifact_id": null,
        "trust_tier": "user_supplied"
      },
      "storage": {
        "kind": "ollama_daemon",
        "artifact": {
          "kind": "ollama_daemon_model",
          "path": null,
          "model_name": "llama3.2:latest"
        }
      },
      "model": {
        "format": "gguf",
        "architecture": null,
        "task": null,
        "size_bytes": 123
      },
      "inspection": {
        "status": "not_inspected",
        "reason_code": "OLLAMA_SOURCE_METADATA_ONLY",
        "format": "gguf",
        "architecture": null,
        "task": null
      },
      "metadata": {},
      "lifecycle": {
        "present": true,
        "download_started": false,
        "generation_enabled": false,
        "ready": false
      }
    }
  ],
  "providers": {
    "hugging_face": {
      "status": "available",
      "storage_kind": "managed_model_store"
    },
    "ollama": {
      "status": "available",
      "storage_kind": "ollama_daemon",
      "reason_code": null
    }
  },
  "generation_enabled": false
}
```

## 3. Identity and provenance

### Hugging Face

- source.kind = hugging_face.
- source.model_id is the validated Hub owner/repository ID.
- source.revision is the immutable 40-character commit SHA recorded by the completed managed package manifest.
- source.artifact_id is the selected package-relative artifact when the inventory row represents a specific file. It is null for a package-level identity without a selected primary artifact.
- inventory_id is deterministic: hugging_face:<repo>@<revision>[#<artifact_id>].
- Legacy local files without repository/revision provenance remain local_file.

### Ollama

- source.kind = ollama; source.model_id is the exact validated name/tag returned by the local daemon.
- source.revision and the identity suffix are populated only when Ollama reports a syntactically valid sha256:<64 hex> digest. The digest is provider-reported identity metadata, not a MYAGENT verification result.
- Without a valid digest, inventory_id = ollama:<model_id>.
- storage.kind = ollama_daemon; no managed filesystem path is fabricated.
- details.family, parameter size and quantization remain descriptive metadata. They do not establish model architecture, inference task, compatibility or readiness.

### Storage is not source identity

source.kind identifies where the model comes from; storage.kind identifies who owns its current payload. In particular, an Ollama model is not a managed GGUF file merely because its internal model format is reported as GGUF.

## 4. Model metadata and inspection

- format, architecture, task and size_bytes are nullable/unknown when the source has no reliable value. The format string unknown is used when format is unavailable.
- Hugging Face task metadata may come from the pinned revision's source metadata. A single source-declared architecture may be surfaced; multiple architecture declarations remain unknown unless a format inspector resolves them. No task is inferred from a model name, repository slug, filename or tag.
- Ollama details.format may be carried when present. Family is retained under metadata.details.family; it is not promoted to architecture.
- Inspection states are not_inspected, inspected, incomplete, unsupported, and unresolved.
- Ollama /api/tags metadata alone is reported as not_inspected / OLLAMA_SOURCE_METADATA_ONLY; it is not a format-parser or runnable-model inspection.
- Provider metadata is filtered to bounded, explicitly allowed descriptive fields.

## 5. Provider availability and partial failure

- providers.hugging_face.status reports whether the managed inventory source was read successfully; it does not mean a remote Hub request was made.
- providers.ollama.status is available or unavailable.
- If Ollama is unavailable, its provider entry contains OLLAMA_DISCOVERY_UNAVAILABLE, and valid managed Hugging Face/local entries are still returned. No placeholder Ollama models are inserted.
- The existing GET /models and GET /ollama/models routes remain available for backward compatibility.

## 6. Lifecycle and security invariants

- Inventory is read-only; download_started, generation_enabled, and ready remain false in this response.
- trust_tier=user_supplied is provenance classification, not cryptographic publisher verification.
- Presence in inventory is not inspection, compatibility, installability, managed installation, activation or readiness.
- The API never returns a client-selected filesystem path and never accepts model metadata from the client as authoritative.
- Ollama's loopback-only discovery boundary remains in force.
- Duplicate canonical identities and malformed Hugging Face source identities fail closed rather than silently merging distinct models.

## 7. Compatibility and migration

The canonical route is additive. Existing callers of /models and /ollama/models remain backward compatible. T2 now routes Downloaded Models Runtime Discovery through this inventory and validates source kind, canonical model ID, revision, artifact ID and task. T3 remains responsible for compatibility resolution and recommendations; it must continue to consume the source-aware identity rather than assuming that every model has a managed filesystem path.

## 8. T1 implementation status

Implemented source:
- Typed source-aware inventory item and normalization contract.
- Stable Hugging Face repository/revision/artifact identity and Ollama name/digest identity.
- Aggregated read-only inventory endpoint with independent Ollama availability.
- Regression tests for normalization, unknown task/architecture preservation, duplicate identity, provider outage and API aggregation.

**Validation:** developer-local Ruff passed; the focused/regression Backend suite passed 89/89; targeted compileall and git diff --check completed without diagnostics on corrected main. T1 is accepted within the inventory contract and read-only aggregation scope. See docs/history/VALIDATION_LOG.md.
