# ADR-075 Batch 2C — Workspace / Filesystem Evidence Adapter

**Status:** SOURCE IMPLEMENTED; LOCAL VALIDATION PENDING  
**Branch:** `main`  
**Parent:** Batch 2B trusted capability registry and evidence store  
**Access:** READ_ONLY only

## 1. Repository audit

The current Workspace abstraction is `backend/agent/workspace.py`:
- `WorkspaceManager` exposes the active workspace and separately manages project workspaces.
- `ProjectWorkspace` is an immutable identity/layout DTO (`project_id`, `workspace_id`, `root_path`, lifecycle and internal metadata paths).
- `get_project_workspace(project_id, workspace_id)` validates normalized IDs, root directory shape and persisted `.myagent/project.json` identity.
- The active workspace (`get_workspace()`) and project workspace root (`get_project_workspace()`) are distinct concepts. Batch 2C must not silently substitute one for the other.

The existing `backend/agent/filesystem.py` is a general-purpose read/write manager:
- Relative path validation rejects absolute paths and `..`; path components are checked for symlinks.
- Several operations use directory file descriptors with `O_NOFOLLOW` (`scan`, `read_file`, metadata).
- `read_file` has no evidence-specific byte cap and reads decoded UTF-8 text; `search` recursively traverses with `rglob` and has no traversal/result/byte budget.
- The class also exposes mutation operations. It is therefore not itself a suitable Computer Use evidence adapter boundary.
- `WorkspaceManager` path checks are path-based and do not provide a descriptor-pinned read transaction against concurrent directory replacement.

Existing capability/evidence contracts:
- `ComputerUseCapabilityAdapter` is a declaration-only structural Protocol (`adapter_id`, immutable `capabilities`); it intentionally has no dispatch method.
- `CapabilityDescriptor` requires immutable tuples and a declared `READ_ONLY` or `MUTATION` mode.
- `TrustedCapabilityRegistry` accepts concrete instances from trusted Backend composition, resolves exact capability/operation/target tuples, and captures bounded bytes with request ownership, opaque references, TTL and SHA-256 read-time verification.
- `EvidenceEnvelope` schema v1 supports `WORKSPACE_FILESYSTEM`, textual MIME allowlisting, target identity, locator, completeness and untrusted-content trust classes.
- `AgentContainer` owns `WorkspaceManager`, `FileSystemManager`, `MacOSComputerAdapter` and the current `TrustedCapabilityRegistry`. The registry currently registers the macOS Accessibility adapter only.
- `ActionExecutor` and the existing ActionProtocol/validator path are independent of the capability registry. Batch 2C must not create another execution path.

## 2. Security findings / design constraints

1. Active workspace and project workspace are not interchangeable. Evidence reads must require an explicit existing `project_id` + `workspace_id` and resolve them through `get_project_workspace`; no provider-controlled absolute root.
2. The general FileSystemManager is unsuitable for direct reuse because it exposes mutation and unbounded read/search APIs. The adapter will implement a narrow descriptor-based read path.
3. Path-based `is_symlink` checks alone are vulnerable to TOCTOU. Open each directory component relative to a pinned directory descriptor with `O_DIRECTORY|O_NOFOLLOW`; open the final entry with `O_NOFOLLOW`, then validate with `fstat`.
4. Reject absolute paths, parent traversal, empty paths, NUL/control characters, a symlink at the workspace root, symlinks in descendants, non-regular files and special files. Trusted OS aliases in ancestor components (for example macOS `/var` → `/private/var`) are canonicalized before descriptor pinning; the canonical workspace root and all descendants are then opened with no-follow semantics.
5. Bind every acquisition to exact project/workspace identity and request ID. Workspace identity must be revalidated for each acquisition; evidence references remain request-owned through the existing registry.
6. File content is untrusted. Only strict UTF-8 text in the existing MIME allowlist is eligible. Invalid UTF-8 and unsupported/binary content fail closed; no lossy decoding.
7. Bound file bytes before and during reading; do not read the full file before enforcing the limit. Bound directory entries and serialized listing bytes. Do not implement recursive search in this batch.
8. Evidence capture must use the exact trusted adapter instance, exact READ_ONLY descriptor and existing `TrustedCapabilityRegistry.capture_evidence`. Compute envelope digest from exact stored bytes; preserve `LOCAL_SOURCE_UNTRUSTED_CONTENT`.
9. The adapter has no `execute` method and performs no mutation. No Action allowlist, approval store/digest, ActionExecutor, dispatch, gate or request lifecycle changes.
10. Filesystem metadata/content can contain prompt injection or secrets; evidence remains data, never instructions. No redaction guarantee is claimed in this batch.

## 3. Batch 2C scope

### In scope
- New declaration-only trusted workspace evidence adapter, registered by Backend composition into the existing capability registry.
- Exact project/workspace identity selection and revalidation per call.
- Read-only operations:
  - `read_text_file`: one bounded regular UTF-8 text file.
  - `list_directory`: one directory level, bounded entry count and output bytes; names/types only.
- Descriptor-relative, no-follow path traversal and final file opens.
- EvidenceEnvelope schema v1 capture and request-owned evidence retrieval via existing registry.
- Focused tests for identity, ownership, TTL/digest reuse, path traversal, absolute paths, symlinks at each level, special files, invalid UTF-8, file/entry/output limits, no mutation and registry composition.
- Protocol documentation and validation log update.

### Explicitly out of scope
- Active workspace reads, arbitrary root paths, project creation/deletion, write/delete/move/rename, recursive traversal/search, binary/media reads, archives, environment/config/secret stores, git internals, terminal/process, IDE, browser/DOM, application APIs, approval/Action dispatch, mutation and execution-gate changes.

## 4. Capability contract

- Adapter ID: `workspace.filesystem`
- Capability ID: `workspace.files`
- Access mode: `READ_ONLY`
- Target kind: `workspace`
- Operations: `read_text_file`, `list_directory`
- Evidence source kind: `workspace_filesystem`
- Target ID: validated workspace ID (must satisfy EvidenceEnvelope identifier grammar)
- Locator: normalized workspace-relative path (`.` only for root directory listing)
- MIME: `text/plain` for file reads; `application/json` for directory listing.
- File cap: 256 KiB exact bytes.
- Directory cap: 256 entries and 64 KiB serialized UTF-8 JSON.
- Evidence registry cap/TTL remain the existing registry configuration; the adapter must not create a second store.

## 5. Acceptance criteria

- [ ] Only Backend-created exact adapter instance is registered; provider/model claims cannot register or select it.
- [ ] Every operation requires normalized request ID, project ID, workspace ID and relative locator.
- [ ] Missing project, workspace mismatch, invalid workspace metadata or a workspace root that is itself a symlink fail closed; trusted OS ancestor aliases are canonicalized before descriptor-relative pinning.
- [ ] Absolute paths, `..`, NUL/control characters, symlinks in any component, symlink final entry and special files are rejected.
- [ ] Descriptor-relative traversal uses `O_NOFOLLOW` where supported; unsupported platform primitives fail closed rather than falling back to unsafe path reads.
- [ ] File reads enforce regular-file type and byte limit from descriptor metadata and while streaming; UTF-8 decoding is strict.
- [ ] Directory listing is non-recursive, skips no entries silently when over limit (rejects instead), does not follow symlinks, and enforces serialized byte cap.
- [ ] Exact acquired bytes are captured by the existing registry; envelope digest matches bytes; cross-request reads, expiry and cleanup are enforced by that registry.
- [ ] Evidence trust class remains `local_source_untrusted_content`; content is explicitly untrusted.
- [ ] Adapter declares no mutation capability and exposes no `execute`/dispatch method.
- [ ] AgentContainer registers this adapter in the existing registry without replacing the macOS adapter registration.
- [ ] No ActionProtocol, ActionValidator, approval, ActionExecutor, policy allowlist or execution-gate behavior changes.
- [ ] Focused tests, compileall, diff check and full Backend suite run locally; outputs and exact tested HEAD recorded by developer. macOS/TCC and ADR-073 E2E remain separate acceptance gates.

## 6. Planned files

- Add `backend/agent/computer_use/workspace_evidence_adapter.py`.
- Update `backend/core/agent_container.py` for trusted composition and request cleanup.
- Update `backend/agent/computer_use/__init__.py` exports if appropriate.
- Add `backend/tests/test_computer_use_workspace_evidence_adapter.py`.
- Update this protocol, ADR-075 Batch 2C status, project context, changelog and validation log.

## 7. Validation plan

From `backend/`:
```bash
python -m unittest tests.test_computer_use_workspace_evidence_adapter tests.test_computer_use_capability_registry tests.test_computer_use_capability_contracts tests.test_computer_use_evidence_contract tests.test_agent_container_computer_use_composition -v
python -m compileall agent api tests
git diff --check
python -m unittest discover -s tests -v
```

No validation is claimed until the developer runs these commands on the resulting checkout and supplies exact output plus `git rev-parse HEAD`. Keep `MYAGENT_COMPUTER_USE_EXECUTION_ENABLED` unset and preserve all `backend/data/` artifacts.

## 8. Source implementation note

The source slice adds `WorkspaceEvidenceAdapter` with bounded strict-UTF-8 file reads and one-level JSON directory listings that omit the root-level Agent-owned `.myagent` metadata directory. It canonicalizes trusted OS path aliases in ancestor components (required for standard macOS paths such as `/var/folders`), rejects a symlink at the workspace root, then pins the canonical root and descendants with descriptor-relative `O_NOFOLLOW` traversal. It retains explicit project/workspace identity and the existing registry. A developer-reported focused run exposed four errors caused by rejecting the macOS `/var` alias; that correction was committed on `main`. The next developer-reported run reached 48 tests with one failure: root listing exposed the internal `.myagent` metadata directory. The adapter now omits that reserved root entry and the regression assertion is explicit. Local revalidation of this latest correction is pending; no PASS is claimed.
