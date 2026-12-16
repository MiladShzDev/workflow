"""Read-only evidence adapter for Agent-managed processes and terminal results.

The adapter never starts, signals, or controls a process. RUN_PROCESS remains
an independently gated Computer Use action and is not enabled by this module.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import re

from agent.computer_use.capability import CapabilityAccessMode, CapabilityDescriptor
from agent.computer_use.capability_registry import TrustedCapabilityRegistry
from agent.computer_use.evidence import (
    EvidenceCompleteness,
    EvidenceEnvelope,
    EvidenceSourceKind,
)
from agent.process_manager import (
    ManagedProcessSnapshot,
    ProcessManager,
    TerminalResultSnapshot,
)


_REQUEST_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,255}$")


class ProcessEvidenceAdapter:
    """Expose bounded request-owned process metadata and terminal output evidence."""

    ADAPTER_ID = "process.manager"
    CAPABILITY_ID = "process.terminal"
    MAX_EVIDENCE_BYTES = 32 * 1024

    def __init__(
        self,
        process_manager: ProcessManager,
        registry: TrustedCapabilityRegistry,
    ) -> None:
        self._process_manager = process_manager
        self._registry = registry

    @property
    def adapter_id(self) -> str:
        return self.ADAPTER_ID

    @property
    def capabilities(self) -> tuple[CapabilityDescriptor, ...]:
        return (
            CapabilityDescriptor(
                capability_id=self.CAPABILITY_ID,
                operations=("list_managed_processes", "read_terminal_results"),
                target_kinds=("request",),
                access_mode=CapabilityAccessMode.READ_ONLY,
            ),
        )

    @staticmethod
    def _request_id(value: str) -> str:
        if not isinstance(value, str) or not _REQUEST_ID.fullmatch(value):
            raise ValueError("A normalized request identity is required")
        return value

    def _capture(
        self,
        *,
        request_id: str,
        operation: str,
        locator: str,
        payload: dict,
        completeness: EvidenceCompleteness,
    ) -> EvidenceEnvelope:
        content = json.dumps(
            payload,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        if not content or len(content) > self.MAX_EVIDENCE_BYTES:
            raise ValueError("process evidence exceeds the serialized byte limit")
        return self._registry.capture_evidence(
            self,
            capability_id=self.CAPABILITY_ID,
            operation=operation,
            request_id=request_id,
            source_kind=EvidenceSourceKind.PROCESS_TERMINAL,
            target_kind="request",
            target_id=request_id,
            locator=locator,
            observed_at=datetime.now(timezone.utc).isoformat(),
            content=content,
            content_type="application/json",
            completeness=completeness,
        )

    def list_managed_processes(self, *, request_id: str) -> EvidenceEnvelope:
        """Capture metadata for this request's active ProcessManager children only."""
        request_id = self._request_id(request_id)
        processes = self._process_manager.snapshot_active_processes(request_id)
        if (
            not isinstance(processes, tuple)
            or len(processes) > ProcessManager.MAX_CONCURRENT_PROCESSES
            or any(not isinstance(item, ManagedProcessSnapshot) for item in processes)
        ):
            raise ValueError("managed process snapshot is invalid or exceeds its limit")
        payload = {
            "processes": [
                {
                    "process_id": item.process_id,
                    "executable": item.executable,
                    "state": item.state,
                    "started_at": item.started_at,
                }
                for item in processes
            ]
        }
        return self._capture(
            request_id=request_id,
            operation="list_managed_processes",
            locator="managed-processes",
            payload=payload,
            completeness=EvidenceCompleteness.COMPLETE,
        )

    def read_terminal_results(self, *, request_id: str) -> EvidenceEnvelope:
        """Capture recent bounded stdout/stderr excerpts from this request only."""
        request_id = self._request_id(request_id)
        results = self._process_manager.read_terminal_results(request_id)
        if (
            not isinstance(results, tuple)
            or len(results) > ProcessManager.MAX_TERMINAL_RESULTS_PER_REQUEST
            or any(not isinstance(item, TerminalResultSnapshot) for item in results)
        ):
            raise ValueError("terminal result snapshot is invalid or exceeds its limit")
        payload = {
            "results": [
                {
                    "process_id": item.process_id,
                    "executable": item.executable,
                    "return_code": item.return_code,
                    "stdout": item.stdout,
                    "stderr": item.stderr,
                    "timed_out": item.timed_out,
                    "cancelled": item.cancelled,
                    "output_truncated": item.output_truncated,
                    "completed_at": item.completed_at,
                }
                for item in results
            ]
        }
        completeness = (
            EvidenceCompleteness.TRUNCATED
            if any(item.output_truncated for item in results)
            else EvidenceCompleteness.COMPLETE
        )
        return self._capture(
            request_id=request_id,
            operation="read_terminal_results",
            locator="managed-terminal-results",
            payload=payload,
            completeness=completeness,
        )

    def read_evidence(self, *, request_id: str, content_ref: str) -> bytes | None:
        return self._registry.read_evidence(
            request_id=request_id,
            content_ref=content_ref,
        )
