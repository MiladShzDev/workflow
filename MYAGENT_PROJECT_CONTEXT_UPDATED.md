# MYAGENT — Project Documentation

این فایل **نقطه ورود رسمی (canonical entrypoint)** مستندات پروژه است.

## Documentation Architecture

مرجع کامل مستندات در `docs/00_PROJECT_CONTEXT.md` قرار دارد.

```text
docs/
├── 00_PROJECT_CONTEXT.md
├── 01_PRODUCT_VISION.md
├── 02_SYSTEM_ARCHITECTURE.md
├── 03_ARCHITECTURE_DECISIONS.md
├── backend/
├── desktop/
├── protocols/
├── roadmap/
└── history/
```

## وضعیت فعلی

**Phase 10 — Desktop Task History & Execution Detail Integration**

Latest validated security milestone:
- Filesystem descriptor-relative hardening — **PASS**
- Implementation: `88e7295768505e1ade766256d75a161ee8fee75b`
- Final validation head: `188ca686c156ec100bbd64d075da648002e08d28`
- Backend CI: `34822238499` — **success**
- Validation evidence: `docs/history/PHASE10_FILESYSTEM_DESCRIPTOR_RELATIVE_VALIDATION.md`
- Status document: `docs/roadmap/PHASE10_FILESYSTEM_SECURITY_STATUS.md`

The validation preserved the strict `ActionRegistry` contract; stale test doubles were aligned with the canonical `Action` base class rather than weakening production validation.

Other validated Phase 10 boundaries include ProviderService parsing/rejection/polling/request identity, TaskService request identity/history, AIWebView lifecycle and bridge ownership, WorkspaceService/Workspace Explorer contracts, Task API provider selection, RequestState fail-closed response handling, RequestStore atomic persistence/durability, and multi-provider aggregation identity/provider-set validation.

## Canonical Architecture

`User → Flutter Desktop UI → WebView Provider UI → Flutter Bridge → FastAPI Backend → Agent Core → Local Agent → Workspace`

Execution boundary:

`LLM Output → Semantic Layer → ActionProtocol → ActionValidator → ActionExecutor → Workspace`

No raw provider output is executed directly and provider code does not directly mutate the Workspace.

## Current next step

Complete canonical documentation synchronization for the filesystem security milestone, run the resulting CI validation, then finalize and merge PR #3 only after the documentation-inclusive head is green.
