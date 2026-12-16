"""Read-only, bounded discovery client for a MYAGENT-owned local ComfyUI API.

This module intentionally does not submit workflows, execute nodes, install
extensions, or treat discovered node metadata as execution authorization.
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import math
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Self
from urllib.parse import urlsplit

import httpx


class ComfyUIApiError(RuntimeError):
    """Stable error raised while inspecting the local ComfyUI API."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ComfyUINodeDescriptor:
    """Read-only projection of one node class advertised by /object_info."""

    class_type: str
    display_name: str | None
    category: str | None
    required_inputs: tuple[str, ...]
    optional_inputs: tuple[str, ...]
    required_input_types: tuple[tuple[str, str], ...]
    optional_input_types: tuple[tuple[str, str], ...]
    required_input_schema_json: tuple[tuple[str, str], ...]
    optional_input_schema_json: tuple[tuple[str, str], ...]
    output_types: tuple[str, ...]
    output_node: bool


@dataclass(frozen=True, slots=True)
class ComfyUINodeInventory:
    """Bounded node-schema inventory; it is not an executable allowlist."""

    nodes: tuple[ComfyUINodeDescriptor, ...]

    @property
    def class_types(self) -> tuple[str, ...]:
        return tuple(node.class_type for node in self.nodes)


class ComfyUIReadOnlyApiClient:
    """Read a fixed set of ComfyUI metadata endpoints over loopback only."""

    MAX_RESPONSE_BYTES = 16 * 1024 * 1024
    MAX_NODE_CLASSES = 4096
    MAX_INPUTS_PER_NODE = 256
    MAX_OUTPUTS_PER_NODE = 128
    _TOKEN = re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")

    def __init__(
        self,
        base_url: str,
        *,
        client: httpx.AsyncClient | None = None,
        timeout_seconds: float = 5.0,
    ) -> None:
        self.base_url = self._validate_base_url(base_url)
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not 0.1 <= timeout_seconds <= 30
        ):
            raise ValueError("comfyui_api_timeout_invalid")
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(float(timeout_seconds)),
            trust_env=False,
            follow_redirects=False,
            limits=httpx.Limits(max_connections=4, max_keepalive_connections=2),
        )
        self._closed = False
        self._request_lock = asyncio.Semaphore(2)

    @staticmethod
    def _validate_base_url(value: str) -> str:
        if (
            not isinstance(value, str)
            or not value
            or len(value) > 256
            or value != value.strip()
            or any(ord(char) < 33 for char in value)
        ):
            raise ValueError("comfyui_api_endpoint_invalid")
        try:
            parsed = urlsplit(value)
            address = ipaddress.ip_address(parsed.hostname or "")
            port = parsed.port
        except (ValueError, TypeError):
            raise ValueError("comfyui_api_endpoint_invalid") from None
        if (
            parsed.scheme != "http"
            or not address.is_loopback
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in ("", "/")
            or parsed.query
            or parsed.fragment
            or port is None
            or not 1 <= port <= 65535
        ):
            raise ValueError("comfyui_api_endpoint_invalid")
        host = address.compressed if address.version == 4 else f"[{address.compressed}]"
        return f"http://{host}:{port}"

    async def _get_json(self, path: str) -> Any:
        if self._closed:
            raise ComfyUIApiError("COMFYUI_API_CLIENT_CLOSED")
        if path not in {"/object_info", "/system_stats", "/queue"} and not (
            path.startswith("/history/")
            and self._TOKEN.fullmatch(path.removeprefix("/history/"))
        ):
            raise ComfyUIApiError("COMFYUI_API_PATH_NOT_ALLOWED")
        async with self._request_lock:
            try:
                async with self._client.stream(
                    "GET", self.base_url + path, headers={"Accept": "application/json"}
                ) as response:
                    if response.is_redirect:
                        raise ComfyUIApiError("COMFYUI_API_REDIRECT_REJECTED")
                    if response.status_code != 200:
                        raise ComfyUIApiError("COMFYUI_API_UNAVAILABLE")
                    content_length = response.headers.get("content-length")
                    if content_length is not None:
                        try:
                            if int(content_length) > self.MAX_RESPONSE_BYTES:
                                raise ComfyUIApiError("COMFYUI_API_RESPONSE_TOO_LARGE")
                        except ValueError:
                            raise ComfyUIApiError("COMFYUI_API_RESPONSE_INVALID") from None
                    chunks: list[bytes] = []
                    total = 0
                    async for chunk in response.aiter_bytes():
                        total += len(chunk)
                        if total > self.MAX_RESPONSE_BYTES:
                            raise ComfyUIApiError("COMFYUI_API_RESPONSE_TOO_LARGE")
                        chunks.append(chunk)
            except ComfyUIApiError:
                raise
            except (httpx.HTTPError, OSError, TimeoutError) as exc:
                raise ComfyUIApiError("COMFYUI_API_UNAVAILABLE") from exc
        try:
            value = json.loads(b"".join(chunks))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ComfyUIApiError("COMFYUI_API_RESPONSE_INVALID") from None
        return value

    @classmethod
    def _validate_metadata_value(cls, value: Any, *, depth: int = 0) -> None:
        if depth > 4:
            raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
        if value is None or type(value) is bool:
            return
        if type(value) is int:
            if abs(value) > 2**53:
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            return
        if type(value) is float:
            if not math.isfinite(value):
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            return
        if isinstance(value, str):
            if len(value) > 1024 or "\x00" in value:
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            return
        if isinstance(value, list):
            if len(value) > 256:
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            for item in value:
                cls._validate_metadata_value(item, depth=depth + 1)
            return
        if isinstance(value, dict):
            if len(value) > 64 or any(
                not isinstance(key, str) or not cls._TOKEN.fullmatch(key)
                for key in value
            ):
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            for item in value.values():
                cls._validate_metadata_value(item, depth=depth + 1)
            return
        raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")

    @classmethod
    def _parse_input_definition(cls, definition: Any) -> tuple[str, str]:
        if (
            not isinstance(definition, (list, tuple))
            or not 1 <= len(definition) <= 2
        ):
            raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
        declared_type = definition[0]
        if isinstance(declared_type, str) and cls._TOKEN.fullmatch(declared_type):
            socket_type = declared_type
            combo_options: tuple[str, ...] = ()
        elif (
            isinstance(declared_type, list)
            and 1 <= len(declared_type) <= 512
            and all(
                isinstance(option, str)
                and 1 <= len(option) <= 256
                and "\x00" not in option
                for option in declared_type
            )
            and len(set(declared_type)) == len(declared_type)
        ):
            socket_type = "COMBO"
            combo_options = tuple(declared_type)
        else:
            raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")

        if socket_type == "COMBO" and not combo_options:
            raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
        config = definition[1] if len(definition) == 2 else {}
        if not isinstance(config, dict) or len(config) > 32:
            raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
        cls._validate_metadata_value(config)

        numeric_fields = ("min", "max", "step")
        for field in numeric_fields:
            if field not in config:
                continue
            value = config[field]
            if (
                socket_type not in {"INT", "FLOAT"}
                or isinstance(value, bool)
                or not isinstance(value, (int, float))
                or (isinstance(value, float) and not math.isfinite(value))
                or (socket_type == "INT" and type(value) is not int)
            ):
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
        if (
            "min" in config and "max" in config
            and config["min"] > config["max"]
        ) or ("step" in config and config["step"] <= 0):
            raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")

        default = config.get("default")
        if default is not None:
            valid_default = (
                (socket_type == "COMBO" and default in combo_options)
                or (socket_type == "STRING" and isinstance(default, str))
                or (socket_type == "INT" and type(default) is int)
                or (
                    socket_type == "FLOAT"
                    and type(default) in (int, float)
                    and math.isfinite(float(default))
                )
                or (socket_type == "BOOLEAN" and type(default) is bool)
                or socket_type not in {"COMBO", "STRING", "INT", "FLOAT", "BOOLEAN"}
            )
            if not valid_default:
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            if socket_type in {"INT", "FLOAT"} and (
                ("min" in config and default < config["min"])
                or ("max" in config and default > config["max"])
            ):
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            if socket_type in {"INT", "FLOAT"} and "step" in config:
                try:
                    base = Decimal(str(config.get("min", 0)))
                    offset = Decimal(str(default)) - base
                    if offset % Decimal(str(config["step"])) != 0:
                        raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
                except (InvalidOperation, ArithmeticError):
                    raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID") from None

        schema = {
            "socket_type": socket_type,
            "combo_options": list(combo_options),
            "config": config,
        }
        try:
            encoded = json.dumps(
                schema, ensure_ascii=False, allow_nan=False,
                separators=(",", ":"), sort_keys=True,
            )
        except (TypeError, ValueError):
            raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID") from None
        if len(encoded.encode("utf-8")) > 8192:
            raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
        return socket_type, encoded

    @classmethod
    def parse_node_inventory(cls, payload: Any) -> ComfyUINodeInventory:
        if not isinstance(payload, dict) or not 1 <= len(payload) <= cls.MAX_NODE_CLASSES:
            raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
        nodes: list[ComfyUINodeDescriptor] = []
        for class_type, spec in payload.items():
            if (
                not isinstance(class_type, str)
                or not cls._TOKEN.fullmatch(class_type)
                or not isinstance(spec, dict)
            ):
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            inputs = spec.get("input", {})
            if not isinstance(inputs, dict):
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            required = inputs.get("required", {})
            optional = inputs.get("optional", {})
            if (
                not isinstance(required, dict)
                or not isinstance(optional, dict)
                or len(required) > cls.MAX_INPUTS_PER_NODE
                or len(optional) > cls.MAX_INPUTS_PER_NODE
            ):
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            input_types: list[tuple[tuple[str, str], ...]] = []
            input_schemas: list[tuple[tuple[str, str], ...]] = []
            for group in (required, optional):
                parsed_group: list[tuple[str, str]] = []
                parsed_schemas: list[tuple[str, str]] = []
                for name, definition in group.items():
                    if not isinstance(name, str) or not cls._TOKEN.fullmatch(name):
                        raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
                    socket_type, schema_json = cls._parse_input_definition(definition)
                    parsed_group.append((name, socket_type))
                    parsed_schemas.append((name, schema_json))
                input_types.append(tuple(sorted(parsed_group)))
                input_schemas.append(tuple(sorted(parsed_schemas)))
            outputs = spec.get("output", [])
            if (
                not isinstance(outputs, list)
                or len(outputs) > cls.MAX_OUTPUTS_PER_NODE
                or any(
                    not isinstance(item, str)
                    or not item
                    or len(item) > 128
                    for item in outputs
                )
            ):
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            display_name = spec.get("display_name")
            category = spec.get("category")
            if (
                display_name is not None
                and (not isinstance(display_name, str) or len(display_name) > 256)
            ) or (
                category is not None
                and (not isinstance(category, str) or len(category) > 256)
            ):
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            output_node = spec.get("output_node", False)
            if type(output_node) is not bool:
                raise ComfyUIApiError("COMFYUI_NODE_SCHEMA_INVALID")
            nodes.append(ComfyUINodeDescriptor(
                class_type=class_type,
                display_name=display_name,
                category=category,
                required_inputs=tuple(sorted(required)),
                optional_inputs=tuple(sorted(optional)),
                required_input_types=input_types[0],
                optional_input_types=input_types[1],
                required_input_schema_json=input_schemas[0],
                optional_input_schema_json=input_schemas[1],
                output_types=tuple(outputs),
                output_node=output_node,
            ))
        nodes.sort(key=lambda item: item.class_type)
        return ComfyUINodeInventory(nodes=tuple(nodes))

    async def get_node_inventory(self) -> ComfyUINodeInventory:
        """Return the node schemas advertised by this exact local ComfyUI process."""
        return self.parse_node_inventory(await self._get_json("/object_info"))

    async def get_system_stats(self) -> dict[str, Any]:
        """Return a bounded system-stats object without interpreting it as readiness."""
        value = await self._get_json("/system_stats")
        if not isinstance(value, dict) or len(value) > 64:
            raise ComfyUIApiError("COMFYUI_API_RESPONSE_INVALID")
        return value

    async def get_queue(self) -> dict[str, Any]:
        """Return the bounded queue envelope; individual jobs remain opaque."""
        value = await self._get_json("/queue")
        if not isinstance(value, dict) or set(value) - {"queue_running", "queue_pending"}:
            raise ComfyUIApiError("COMFYUI_API_RESPONSE_INVALID")
        for key in ("queue_running", "queue_pending"):
            items = value.get(key)
            if not isinstance(items, list) or len(items) > 256:
                raise ComfyUIApiError("COMFYUI_API_RESPONSE_INVALID")
        return value

    async def get_history(self, prompt_id: str) -> dict[str, Any]:
        """Read one exact prompt history record; prompt_id is never treated as a path."""
        if (
            not isinstance(prompt_id, str)
            or not self._TOKEN.fullmatch(prompt_id)
        ):
            raise ComfyUIApiError("COMFYUI_API_PROMPT_ID_INVALID")
        value = await self._get_json("/history/" + prompt_id)
        if not isinstance(value, dict) or len(value) > 2:
            raise ComfyUIApiError("COMFYUI_API_RESPONSE_INVALID")
        return value

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._owns_client:
            await self._client.aclose()

    async def __aenter__(self) -> Self:
        if self._closed:
            raise ComfyUIApiError("COMFYUI_API_CLIENT_CLOSED")
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        await self.close()
