"""Host-mediated, two-phase Runtime Extension model-adapter execution."""
from __future__ import annotations

import asyncio
import json
from typing import Any

from agent.inference.runtime_extension_host import (
    MODEL_ADAPTER_ABI,
    RuntimeExtensionError,
    RuntimeExtensionHost,
    parse_runtime_extension_manifest,
)
from agent.inference.runtime_extension_package import parse_runtime_extension_package
from agent.inference.runtime_extension_package_store import (
    RuntimeExtensionPackageStore,
)
from agent.inference.runtime_extension_runtime import (
    RuntimeExtensionModelAdapterBinding,
    RuntimeExtensionStateError,
    RuntimeExtensionStateStore,
)


_MAX_PROMPT_CHARS = 100_000
_MAX_RESPONSE_CHARS = 100_000
_MAX_PHASE_JSON_BYTES = 256 * 1024
_REQUEST_TIMEOUT_SECONDS = 180


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def _decode_guest_json(payload: bytes) -> dict[str, Any]:
    if not isinstance(payload, bytes) or not 1 <= len(payload) <= _MAX_PHASE_JSON_BYTES:
        raise RuntimeExtensionError("model_adapter_guest_output_size_invalid")
    try:
        value = json.loads(
            payload.decode("utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                ValueError("non_finite_number")
            ),
        )
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise RuntimeExtensionError("model_adapter_guest_output_invalid") from exc
    if not isinstance(value, dict):
        raise RuntimeExtensionError("model_adapter_guest_output_invalid")
    return value


def _encode_phase(value: dict[str, Any]) -> bytes:
    try:
        payload = json.dumps(
            value, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise RuntimeExtensionError("model_adapter_input_invalid") from exc
    if len(payload) > _MAX_PHASE_JSON_BYTES:
        raise RuntimeExtensionError("model_adapter_input_size_invalid")
    return payload


def _validate_prepared(
    value: dict[str, Any], prompt: str, options: dict[str, Any]
) -> tuple[str, dict[str, Any]]:
    if set(value) != {"prompt", "options"}:
        raise RuntimeExtensionError("model_adapter_prepare_schema_invalid")
    transformed_prompt = value["prompt"]
    proposed = value["options"]
    if (
        not isinstance(transformed_prompt, str)
        or not transformed_prompt.strip()
        or len(transformed_prompt) > _MAX_PROMPT_CHARS
        or "\x00" in transformed_prompt
        or not isinstance(proposed, dict)
        or not set(proposed).issubset({"max_tokens", "threads", "gpu_layers", "context_size"})
    ):
        raise RuntimeExtensionError("model_adapter_prepare_output_invalid")
    bounded = dict(options)
    for key, candidate in proposed.items():
        original = options.get(key)
        if (
            type(candidate) is not int
            or type(original) is not int
            or candidate < (0 if key == "gpu_layers" else 1)
            or candidate > original
        ):
            raise RuntimeExtensionError("model_adapter_generation_option_escalation")
        bounded[key] = candidate
    return transformed_prompt, bounded


class RuntimeExtensionModelAdapterExecutor:
    """Re-admit immutable packages and run prepare/driver/finalize under host authority."""

    def __init__(
        self,
        *,
        host: RuntimeExtensionHost,
        state_store: RuntimeExtensionStateStore,
        package_store: RuntimeExtensionPackageStore,
    ) -> None:
        if not isinstance(host, RuntimeExtensionHost):
            raise TypeError("runtime_extension_host_required")
        if not isinstance(state_store, RuntimeExtensionStateStore):
            raise TypeError("runtime_extension_state_store_required")
        if not isinstance(package_store, RuntimeExtensionPackageStore):
            raise TypeError("runtime_extension_package_store_required")
        self._host = host
        self._state_store = state_store
        self._package_store = package_store

    def _revalidate(
        self,
        binding: RuntimeExtensionModelAdapterBinding,
        runtime: Any,
        active_runtime_getter: Any,
    ):
        current = active_runtime_getter()
        if current is None or (
            current[0].runtime_id,
            current[0].version,
            current[0].target,
            current[0].candidate_fingerprint,
        ) != (
            runtime.runtime_id,
            runtime.version,
            runtime.target,
            runtime.candidate_fingerprint,
        ):
            raise RuntimeExtensionStateError("model_adapter_runtime_identity_changed")
        if self._state_store.is_revoked(binding.extension_id):
            raise RuntimeExtensionStateError("extension_revoked")
        grants = self._state_store.granted_capabilities(
            binding.extension_id,
            binding.extension_version,
            binding.publisher_id,
            binding.signing_key_id,
            binding.module_sha256,
        )
        if "inference.model_adapter" not in grants:
            raise RuntimeExtensionStateError("extension_model_adapter_consent_required")
        return grants

    async def generate(
        self,
        *,
        runtime: Any,
        executable: Any,
        adapter: Any,
        model_path: Any,
        prompt: str,
        options: dict[str, Any],
        model_format: str,
        task: str,
        active_runtime_getter: Any,
    ) -> dict[str, Any]:
        binding = await asyncio.to_thread(
            self._state_store.model_adapter_binding,
            runtime.runtime_id,
            runtime.version,
            runtime.target,
            runtime.candidate_fingerprint,
            model_format,
            task,
        )
        if binding is None:
            return await adapter.generate(
                executable=executable, model_path=model_path, prompt=prompt, options=options
            )

        async def run() -> dict[str, Any]:
            package_bytes = await asyncio.to_thread(self._package_store.get, binding.package_sha256)
            package = await asyncio.to_thread(parse_runtime_extension_package, package_bytes)
            if (
                package.manifest_payload is None
                or package.signature_envelope.get("key_id") != binding.signing_key_id
            ):
                raise RuntimeExtensionStateError("model_adapter_package_identity_changed")
            manifest = await asyncio.to_thread(
                parse_runtime_extension_manifest, package.manifest_payload
            )
            if (
                manifest.extension_id != binding.extension_id
                or manifest.version != binding.extension_version
                or manifest.publisher_id != binding.publisher_id
                or manifest.module_sha256 != binding.module_sha256
                or manifest.model_adapter is None
                or manifest.model_adapter.abi != MODEL_ADAPTER_ABI
                or model_format not in manifest.model_adapter.supported_formats
                or task not in manifest.model_adapter.supported_tasks
            ):
                raise RuntimeExtensionStateError("model_adapter_manifest_identity_changed")
            grants = await asyncio.to_thread(
                self._revalidate, binding, runtime, active_runtime_getter
            )
            extension = await asyncio.to_thread(
                self._host.admit,
                manifest_payload=package.manifest_payload,
                signature_envelope=package.signature_envelope,
                module=package.module,
                granted_capabilities=grants,
            )
            if extension.signing_key_id != binding.signing_key_id:
                raise RuntimeExtensionStateError("model_adapter_signing_key_changed")
            grants = await asyncio.to_thread(
                self._revalidate, binding, runtime, active_runtime_getter
            )
            if "inference.model_adapter" not in grants:
                raise RuntimeExtensionStateError("extension_model_adapter_consent_required")

            runtime_info = {
                "runtime_id": runtime.runtime_id,
                "version": runtime.version,
                "candidate_fingerprint": runtime.candidate_fingerprint,
            }
            prepared_bytes = await self._host.invoke(
                extension,
                input_payload=_encode_phase({
                    "abi": MODEL_ADAPTER_ABI,
                    "phase": "prepare",
                    "model_format": model_format,
                    "task": task,
                    "prompt": prompt,
                    "options": options,
                    "runtime": runtime_info,
                }),
                required_capability="inference.model_adapter",
            )
            prepared_prompt, prepared_options = _validate_prepared(
                _decode_guest_json(prepared_bytes), prompt, options
            )
            grants = await asyncio.to_thread(self._revalidate, binding, runtime, active_runtime_getter)
            if "inference.model_adapter" not in grants:
                raise RuntimeExtensionStateError("extension_model_adapter_consent_required")
            result = await adapter.generate(
                executable=executable,
                model_path=model_path,
                prompt=prepared_prompt,
                options=prepared_options,
            )
            if not isinstance(result, dict) or not isinstance(result.get("response"), str):
                raise RuntimeExtensionError("managed_runtime_inference_response_invalid")
            await asyncio.to_thread(self._revalidate, binding, runtime, active_runtime_getter)
            finalized = await self._host.invoke(
                extension,
                input_payload=_encode_phase({
                    "abi": MODEL_ADAPTER_ABI,
                    "phase": "finalize",
                    "response": result["response"],
                    "runtime": runtime_info,
                }),
                required_capability="inference.model_adapter",
            )
            output = _decode_guest_json(finalized)
            if (
                set(output) != {"response"}
                or not isinstance(output["response"], str)
                or len(output["response"]) > _MAX_RESPONSE_CHARS
                or "\x00" in output["response"]
            ):
                raise RuntimeExtensionError("model_adapter_finalize_output_invalid")
            return {**result, "response": output["response"]}

        try:
            return await asyncio.wait_for(run(), timeout=_REQUEST_TIMEOUT_SECONDS)
        except TimeoutError as exc:
            raise RuntimeExtensionError("model_adapter_request_timeout") from exc
