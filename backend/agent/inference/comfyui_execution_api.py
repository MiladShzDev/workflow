"""Bounded execution client for native ComfyUI workflows.

The client is bound to a caller-verified local process identity and loopback
endpoint. It never accepts an endpoint URL from an API caller.
"""
from __future__ import annotations

import asyncio
import hashlib
import ipaddress
import json
import re
import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Self
from urllib.parse import urlsplit

import httpx

from agent.inference.comfyui_workflow_compiler import (
    CompiledComfyUIWorkflow,
)


class ComfyUIExecutionError(RuntimeError):
    """Stable failure from bounded local ComfyUI workflow execution."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ComfyUIExecutionArtifact:
    """One bounded output downloaded from an exact compiled output node."""

    node_id: str
    kind: str
    filename: str
    media_type: str
    data: bytes
    sha256: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.node_id, str)
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", self.node_id)
            or self.kind not in {"image", "video"}
            or not isinstance(self.filename, str)
            or not re.fullmatch(r"[A-Za-z0-9_.-]{1,255}", self.filename)
            or self.filename in {".", ".."}
            or self.media_type not in {
                "image/png", "image/jpeg", "image/webp", "image/gif",
                "video/mp4", "video/webm",
            }
            or not isinstance(self.data, bytes)
            or not 16 <= len(self.data) <= 512 * 1024 * 1024
            or hashlib.sha256(self.data).hexdigest() != self.sha256
        ):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_ARTIFACT_INVALID")


class ComfyUIExecutionApiClient:
    """Execute one workflow at a time against a verified local ComfyUI process."""

    MAX_PROMPT_BYTES = 16 * 1024 * 1024
    MAX_RESPONSE_BYTES = 512 * 1024 * 1024
    MAX_OUTPUTS = 64
    MAX_TIMEOUT_SECONDS = 6 * 60 * 60
    _TOKEN = re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")
    _FILENAME = re.compile(r"[A-Za-z0-9_.-]{1,255}\Z")

    def __init__(
        self,
        base_url: str,
        *,
        execution_lease: asyncio.Lock,
        owned_process_check: Callable[[], bool] | None = None,
        process_binding_check: Callable[[], bool] | None = None,
        client: httpx.AsyncClient | None = None,
        request_timeout_seconds: float = 15.0,
    ) -> None:
        if (owned_process_check is None) == (process_binding_check is None):
            raise TypeError("exactly_one_comfyui_process_binding_check_required")
        binding_check = (
            process_binding_check
            if process_binding_check is not None
            else owned_process_check
        )
        if not callable(binding_check):
            raise TypeError("comfyui_process_binding_check_required")
        if not isinstance(execution_lease, asyncio.Lock):
            raise TypeError("comfyui_execution_lease_required")
        self.base_url = self._validate_base_url(base_url)
        if (
            isinstance(request_timeout_seconds, bool)
            or not isinstance(request_timeout_seconds, (int, float))
            or not 0.1 <= request_timeout_seconds <= 60
        ):
            raise ValueError("comfyui_execution_timeout_invalid")
        self._process_binding_check = binding_check
        self._legacy_owned_process_check = owned_process_check is not None
        # Compatibility for the existing managed-process composition contract.
        self._owned_process_check = owned_process_check
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(float(request_timeout_seconds)),
            trust_env=False,
            follow_redirects=False,
            limits=httpx.Limits(max_connections=2, max_keepalive_connections=1),
        )
        self._client_id = uuid.uuid4().hex
        self._execution_lock = execution_lease
        self._closed = False
        self._quarantined = False

    @staticmethod
    def _validate_base_url(value: str) -> str:
        if not isinstance(value, str) or len(value) > 256:
            raise ValueError("comfyui_execution_endpoint_invalid")
        try:
            parsed = urlsplit(value)
            address = ipaddress.ip_address(parsed.hostname or "")
            port = parsed.port
        except (TypeError, ValueError):
            raise ValueError("comfyui_execution_endpoint_invalid") from None
        if (
            not isinstance(value, str)
            or len(value) > 256
            or parsed.scheme != "http"
            or not address.is_loopback
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or port is None
            or not 1 <= port <= 65535
        ):
            raise ValueError("comfyui_execution_endpoint_invalid")
        host = address.compressed if address.version == 4 else f"[{address.compressed}]"
        return f"http://{host}:{port}"

    def _assert_process_binding(self) -> None:
        if self._closed:
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_CLIENT_CLOSED")
        if self._quarantined:
            raise ComfyUIExecutionError(
                "COMFYUI_EXECUTION_CLIENT_QUARANTINED"
            )
        try:
            bound = self._process_binding_check()
        except Exception as exc:
            code = (
                "COMFYUI_OWNED_PROCESS_VERIFICATION_FAILED"
                if self._legacy_owned_process_check
                else "COMFYUI_PROCESS_BINDING_VERIFICATION_FAILED"
            )
            raise ComfyUIExecutionError(code) from exc
        if bound is not True:
            code = (
                "COMFYUI_OWNED_PROCESS_NOT_VERIFIED"
                if self._legacy_owned_process_check
                else "COMFYUI_PROCESS_BINDING_NOT_VERIFIED"
            )
            raise ComfyUIExecutionError(code)

    def _assert_owned_process(self) -> None:
        """Backward-compatible alias for existing managed-process callers."""
        self._assert_process_binding()

    async def _request_json(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        history_path = (
            method == "GET"
            and path.startswith("/history/")
            and self._TOKEN.fullmatch(path.removeprefix("/history/")) is not None
        )
        queue_path = method == "GET" and path == "/queue"
        if (
            not history_path
            and not queue_path
            and (method, path) != ("POST", "/prompt")
        ):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_API_PATH_REJECTED")
        await asyncio.to_thread(self._assert_process_binding)
        try:
            async with self._client.stream(
                method,
                self.base_url + path,
                json=payload,
                headers={"Accept": "application/json"},
            ) as response:
                if response.is_redirect:
                    raise ComfyUIExecutionError("COMFYUI_EXECUTION_REDIRECT_REJECTED")
                if response.status_code != 200:
                    raise ComfyUIExecutionError("COMFYUI_EXECUTION_API_FAILED")
                chunks: list[bytes] = []
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > 16 * 1024 * 1024:
                        raise ComfyUIExecutionError(
                            "COMFYUI_EXECUTION_RESPONSE_TOO_LARGE"
                        )
                    chunks.append(chunk)
        except ComfyUIExecutionError:
            raise
        except (httpx.HTTPError, OSError, TimeoutError) as exc:
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_API_UNAVAILABLE") from exc
        try:
            result = json.loads(b"".join(chunks))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_RESPONSE_INVALID") from None
        if not isinstance(result, dict):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_RESPONSE_INVALID")
        return result

    async def _post_command(
        self,
        path: str,
        *,
        payload: dict[str, Any],
    ) -> None:
        """Send a bounded ComfyUI command whose success response may be empty."""
        if (
            path not in {"/queue", "/interrupt"}
            or not isinstance(payload, dict)
            or len(payload) > 4
        ):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_API_PATH_REJECTED")
        await asyncio.to_thread(self._assert_process_binding)
        try:
            async with self._client.stream(
                "POST",
                self.base_url + path,
                json=payload,
                headers={"Accept": "application/json"},
            ) as response:
                if response.is_redirect:
                    raise ComfyUIExecutionError(
                        "COMFYUI_EXECUTION_REDIRECT_REJECTED"
                    )
                if response.status_code != 200:
                    raise ComfyUIExecutionError("COMFYUI_EXECUTION_API_FAILED")
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > 64 * 1024:
                        raise ComfyUIExecutionError(
                            "COMFYUI_EXECUTION_RESPONSE_TOO_LARGE"
                        )
        except ComfyUIExecutionError:
            raise
        except (httpx.HTTPError, OSError, TimeoutError) as exc:
            raise ComfyUIExecutionError(
                "COMFYUI_EXECUTION_API_UNAVAILABLE"
            ) from exc

    @classmethod
    def _queue_contains_prompt(
        cls,
        queue: Mapping[str, Any],
        prompt_id: str,
    ) -> bool:
        if (
            not isinstance(queue, Mapping)
            or set(queue) - {"queue_running", "queue_pending"}
        ):
            raise ComfyUIExecutionError(
                "COMFYUI_EXECUTION_CANCELLATION_STATE_INVALID"
            )
        for field in ("queue_running", "queue_pending"):
            entries = queue.get(field)
            if not isinstance(entries, list) or len(entries) > 256:
                raise ComfyUIExecutionError(
                    "COMFYUI_EXECUTION_CANCELLATION_STATE_INVALID"
                )
            for entry in entries:
                if (
                    not isinstance(entry, list)
                    or len(entry) < 2
                    or not isinstance(entry[1], str)
                    or cls._TOKEN.fullmatch(entry[1]) is None
                ):
                    raise ComfyUIExecutionError(
                        "COMFYUI_EXECUTION_CANCELLATION_STATE_INVALID"
                    )
                if entry[1] == prompt_id:
                    return True
        return False

    async def cancel_prompt(
        self,
        prompt_id: str,
        *,
        timeout_seconds: float = 5.0,
        poll_interval_seconds: float = 0.1,
    ) -> bool:
        """Cancel one exact ComfyUI job and confirm it left the active/pending queue.

        Queue deletion handles a not-yet-started job; targeted interruption handles
        a running job. A successful return proves queue absence, not OS-process or
        asynchronous accelerator-kernel termination.
        """
        if (
            not isinstance(prompt_id, str)
            or self._TOKEN.fullmatch(prompt_id) is None
            or isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 0.1 <= timeout_seconds <= 30
            or isinstance(poll_interval_seconds, bool)
            or not isinstance(poll_interval_seconds, (int, float))
            or not 0.05 <= poll_interval_seconds <= 1
        ):
            raise ComfyUIExecutionError(
                "COMFYUI_EXECUTION_CANCELLATION_INPUT_INVALID"
            )

        loop = asyncio.get_running_loop()
        deadline = loop.time() + float(timeout_seconds)

        async def bounded(awaitable):
            remaining = deadline - loop.time()
            if remaining <= 0:
                raise TimeoutError
            return await asyncio.wait_for(awaitable, timeout=remaining)

        try:
            await bounded(self._post_command(
                "/queue", payload={"delete": [prompt_id]},
            ))
            await bounded(self._post_command(
                "/interrupt", payload={"prompt_id": prompt_id},
            ))
            while True:
                queue = await bounded(self._request_json("GET", "/queue"))
                if not self._queue_contains_prompt(queue, prompt_id):
                    return True
                await bounded(asyncio.sleep(float(poll_interval_seconds)))
        except TimeoutError as exc:
            raise ComfyUIExecutionError(
                "COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED"
            ) from exc

    async def _download_output(
        self, *, filename: str, subfolder: str, expected_kind: str
    ) -> tuple[str, bytes]:
        invalid_subfolder = (
            not isinstance(subfolder, str)
            or len(subfolder) > 512
            or subfolder.startswith("/")
            or "\\" in subfolder
            or "\x00" in subfolder
            or (
                bool(subfolder)
                and any(part in {"", ".", ".."} for part in subfolder.split("/"))
            )
        )
        if (
            not isinstance(filename, str)
            or self._FILENAME.fullmatch(filename) is None
            or filename in {".", ".."}
            or invalid_subfolder
        ):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_REFERENCE_INVALID")
        await asyncio.to_thread(self._assert_process_binding)
        try:
            async with self._client.stream(
                "GET",
                self.base_url + "/view",
                params={"filename": filename, "subfolder": subfolder, "type": "output"},
                headers={
                    "Accept": (
                        "image/png,image/jpeg,image/webp,image/gif,"
                        "video/mp4,video/webm"
                    )
                },
            ) as response:
                if response.is_redirect:
                    raise ComfyUIExecutionError("COMFYUI_EXECUTION_REDIRECT_REJECTED")
                if response.status_code != 200:
                    raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_UNAVAILABLE")
                chunks: list[bytes] = []
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > self.MAX_RESPONSE_BYTES:
                        raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_TOO_LARGE")
                    chunks.append(chunk)
                data = b"".join(chunks)
                media_type = response.headers.get("content-type", "").split(";", 1)[0].lower()
        except ComfyUIExecutionError:
            raise
        except (httpx.HTTPError, OSError, TimeoutError) as exc:
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_UNAVAILABLE") from exc
        self._validate_media(data, media_type, expected_kind)
        return media_type, data

    @staticmethod
    def _validate_media(data: bytes, media_type: str, expected_kind: str) -> None:
        signatures = {
            "image/png": data.startswith(b"\x89PNG\r\n\x1a\n"),
            "image/jpeg": data.startswith(b"\xff\xd8\xff"),
            "image/webp": len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP",
            "image/gif": data.startswith((b"GIF87a", b"GIF89a")),
            "video/mp4": len(data) >= 12 and data[4:8] == b"ftyp",
            "video/webm": data.startswith(b"\x1aE\xdf\xa3"),
        }
        if (
            media_type not in signatures
            or not signatures[media_type]
            or (expected_kind == "image" and not media_type.startswith("image/"))
            or (expected_kind == "video" and not media_type.startswith("video/"))
        ):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_MEDIA_INVALID")

    @classmethod
    def _collect_output_references(
        cls, history_record: dict[str, Any], output_node_ids: tuple[str, ...]
    ) -> tuple[tuple[str, str, str, str], ...]:
        outputs = history_record.get("outputs")
        status = history_record.get("status")
        if not isinstance(outputs, dict) or not isinstance(status, dict):
            return ()
        if status.get("completed") is not True:
            return ()
        if status.get("status_str") != "success":
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_WORKFLOW_FAILED")
        references: list[tuple[str, str, str, str]] = []
        for node_id in output_node_ids:
            node_output = outputs.get(node_id)
            if not isinstance(node_output, dict):
                raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_NODE_MISSING")
            for field, kind in (("images", "image"), ("videos", "video"), ("gifs", "video")):
                entries = node_output.get(field, [])
                if not isinstance(entries, list) or len(entries) > cls.MAX_OUTPUTS:
                    raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_INVALID")
                for item in entries:
                    if not isinstance(item, dict) or item.get("type") != "output":
                        raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_INVALID")
                    filename = item.get("filename")
                    subfolder = item.get("subfolder", "")
                    if (
                        not isinstance(filename, str)
                        or cls._FILENAME.fullmatch(filename) is None
                        or filename in {".", ".."}
                        or not isinstance(subfolder, str)
                        or len(subfolder) > 512
                        or subfolder.startswith("/")
                        or "\\" in subfolder
                        or "\x00" in subfolder
                        or (
                            subfolder
                            and any(
                                part in {"", ".", ".."}
                                for part in subfolder.split("/")
                            )
                        )
                    ):
                        raise ComfyUIExecutionError(
                            "COMFYUI_EXECUTION_OUTPUT_REFERENCE_INVALID"
                        )
                    references.append((node_id, kind, filename, subfolder))
                    if len(references) > cls.MAX_OUTPUTS:
                        raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_LIMIT_EXCEEDED")
        if not references:
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_MISSING")
        return tuple(references)

    async def _interrupt(self, prompt_id: str) -> bool:
        """Compatibility name for the exact-request cancellation boundary."""
        return await self.cancel_prompt(prompt_id)

    @classmethod
    def _validate_prompt_graph(
        cls, graph: Mapping[str, Any], output_node_ids: tuple[str, ...], task: str
    ) -> dict[str, Any]:
        """Validate the bounded ComfyUI API graph without imposing app-owned node catalogs."""
        if (
            not isinstance(graph, Mapping)
            or not graph
            or len(graph) > 4096
            or not isinstance(output_node_ids, tuple)
            or not output_node_ids
            or len(output_node_ids) > cls.MAX_OUTPUTS
            or not isinstance(task, str)
            or task not in {"image", "video"}
            or any(
                not isinstance(node_id, str)
                or re.fullmatch(r"[A-Za-z0-9_-]{1,64}", node_id) is None
                for node_id in output_node_ids
            )
            or len(set(output_node_ids)) != len(output_node_ids)
        ):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_INPUT_INVALID")
        normalized: dict[str, Any] = {}
        for node_id, node in graph.items():
            if (
                not isinstance(node_id, str)
                or re.fullmatch(r"[A-Za-z0-9_-]{1,64}", node_id) is None
                or not isinstance(node, Mapping)
                or not isinstance(node.get("class_type"), str)
                or not node["class_type"].strip()
                or len(node["class_type"]) > 256
                or any(ord(char) < 32 for char in node["class_type"])
                or not isinstance(node.get("inputs"), Mapping)
                or len(node["inputs"]) > 512
            ):
                raise ComfyUIExecutionError("COMFYUI_EXECUTION_GRAPH_INVALID")
            normalized[node_id] = dict(node)
        if any(node_id not in normalized for node_id in output_node_ids):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_OUTPUT_NODE_MISSING")
        try:
            encoded = json.dumps(
                normalized, ensure_ascii=False, allow_nan=False,
                separators=(",", ":"), sort_keys=True,
            ).encode("utf-8")
        except (TypeError, ValueError, RecursionError) as exc:
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_GRAPH_INVALID") from exc
        if not encoded or len(encoded) > cls.MAX_PROMPT_BYTES:
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_GRAPH_TOO_LARGE")
        return normalized

    async def execute(
        self,
        workflow: CompiledComfyUIWorkflow,
        *,
        timeout_seconds: int,
        poll_interval_seconds: float = 0.5,
    ) -> tuple[ComfyUIExecutionArtifact, ...]:
        """Execute an application-compiled workflow through the shared transport."""
        if type(workflow) is not CompiledComfyUIWorkflow:
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_INPUT_INVALID")
        return await self.execute_prompt_graph(
            workflow.to_prompt_graph(),
            task=workflow.task,
            output_node_ids=workflow.output_node_ids,
            timeout_seconds=timeout_seconds,
            poll_interval_seconds=poll_interval_seconds,
        )

    async def execute_prompt_graph(
        self,
        graph: Mapping[str, Any],
        *,
        task: str,
        output_node_ids: tuple[str, ...],
        timeout_seconds: int,
        poll_interval_seconds: float = 0.5,
    ) -> tuple[ComfyUIExecutionArtifact, ...]:
        """Submit a user-selected native ComfyUI API graph without app catalog admission."""
        if (
            type(timeout_seconds) is not int
            or not 1 <= timeout_seconds <= self.MAX_TIMEOUT_SECONDS
            or isinstance(poll_interval_seconds, bool)
            or not isinstance(poll_interval_seconds, (int, float))
            or not 0.1 <= poll_interval_seconds <= 5
        ):
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_INPUT_INVALID")
        graph = self._validate_prompt_graph(graph, output_node_ids, task)
        try:
            await asyncio.wait_for(self._execution_lock.acquire(), timeout=1)
        except TimeoutError as exc:
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_RESOURCE_BUSY") from exc
        submitted = False
        try:
            response = await self._request_json(
                "POST", "/prompt",
                payload={"prompt": graph, "client_id": self._client_id},
            )
            prompt_id = response.get("prompt_id")
            node_errors = response.get("node_errors", {})
            if (
                not isinstance(prompt_id, str)
                or self._TOKEN.fullmatch(prompt_id) is None
                or not isinstance(node_errors, dict)
                or node_errors
            ):
                raise ComfyUIExecutionError("COMFYUI_EXECUTION_SUBMISSION_REJECTED")
            submitted = True
            try:
                async with asyncio.timeout(timeout_seconds):
                    history_record = None
                    while history_record is None:
                        history = await self._request_json(
                            "GET", f"/history/{prompt_id}"
                        )
                        candidate = history.get(prompt_id)
                        if candidate is not None:
                            if not isinstance(candidate, dict):
                                raise ComfyUIExecutionError(
                                    "COMFYUI_EXECUTION_HISTORY_INVALID"
                                )
                            refs = self._collect_output_references(
                                candidate, output_node_ids
                            )
                            if refs:
                                if any(item[1] != task for item in refs):
                                    raise ComfyUIExecutionError(
                                        "COMFYUI_EXECUTION_OUTPUT_KIND_MISMATCH"
                                    )
                                history_record = refs
                        if history_record is None:
                            await asyncio.sleep(float(poll_interval_seconds))
                    artifacts: list[ComfyUIExecutionArtifact] = []
                    for node_id, kind, filename, subfolder in history_record:
                        media_type, data = await self._download_output(
                            filename=filename,
                            subfolder=subfolder,
                            expected_kind=kind,
                        )
                        artifacts.append(ComfyUIExecutionArtifact(
                            node_id=node_id,
                            kind=kind,
                            filename=filename,
                            media_type=media_type,
                            data=data,
                            sha256=hashlib.sha256(data).hexdigest(),
                        ))
                    return tuple(artifacts)
            except TimeoutError as exc:
                raise ComfyUIExecutionError(
                    "COMFYUI_EXECUTION_DEADLINE_EXCEEDED"
                ) from exc
        except asyncio.CancelledError:
            if submitted:
                try:
                    await asyncio.shield(self._interrupt(prompt_id))
                except ComfyUIExecutionError as cancel_error:
                    self._quarantined = True
                    raise ComfyUIExecutionError(
                        "COMFYUI_EXECUTION_CANCELLATION_UNCONFIRMED"
                    ) from cancel_error
            raise
        except ComfyUIExecutionError:
            if submitted:
                try:
                    await self._interrupt(prompt_id)
                except ComfyUIExecutionError:
                    # Keep the original workflow failure, but block later submissions
                    # because the previous remote job's terminal state is unknown.
                    self._quarantined = True
            raise
        except Exception:
            if submitted:
                try:
                    await self._interrupt(prompt_id)
                except ComfyUIExecutionError:
                    self._quarantined = True
            raise
        finally:
            self._execution_lock.release()

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> Self:
        if self._closed:
            raise ComfyUIExecutionError("COMFYUI_EXECUTION_CLIENT_CLOSED")
        await asyncio.to_thread(self._assert_process_binding)
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        await self.close()
