"""Opt-in packaged Batch 06 release bootstrap and Runtime acceptance operations.

Replay provisioning requires a signed app bundle with reviewed public trust
configuration. Other operations also require an existing replay checkpoint and
an already-installed signed Runtime candidate. No operation downloads/installs
packages or changes Native Inference routing (ADR-066).
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

from agent.inference.bundled_runtime import BundledRuntimeVerifier, EXE
from agent.inference.gguf_inference import GGUFInferenceService
from agent.inference.runtime import RuntimeRegistry
from agent.inference.runtime_activation_composition import (
    build_runtime_activation_controller,
)
from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner
from agent.inference.runtime_consent_provider import RuntimeConsentCandidateProvider
from scripts.runtime_batch06_preflight import (
    RuntimeBatch06PreflightError,
    _read_bundled_config,
    _verify_app_bundle_code_signature,
    verify_runtime_batch06_preflight,
)


class RuntimeBatch06AcceptanceError(RuntimeError):
    """A real packaged Runtime acceptance operation did not meet its gate."""


def exercise_activation_and_rollback(
    controller: Any,
    *,
    runtime_id: str,
    version: str,
) -> dict[str, object]:
    """Run signed health/capability probes, activate, then restore the prior LKG."""
    if not isinstance(runtime_id, str) or not runtime_id.strip():
        raise RuntimeBatch06AcceptanceError("runtime_acceptance_identity_invalid")
    if not isinstance(version, str) or not version.strip():
        raise RuntimeBatch06AcceptanceError("runtime_acceptance_version_invalid")

    try:
        initial_recovery = controller.recover()
    except Exception as exc:
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_initial_recovery_failed"
        ) from exc
    if initial_recovery not in {"active", "rolled_back", "deactivated"}:
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_initial_recovery_result_invalid"
        )

    before = controller.status()
    previous = before.get("active_runtime")
    if (
        not isinstance(previous, dict)
        or not isinstance(previous.get("runtime_id"), str)
        or not isinstance(previous.get("version"), str)
        or previous["runtime_id"] != runtime_id
        or previous["version"] == version
        or before.get("rollback_available") is not True
    ):
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_requires_distinct_candidate_and_healthy_lkg_backup"
        )

    activation_committed = False
    try:
        activation = controller.activate(runtime_id=runtime_id, version=version)
        activation_committed = True
        if (
            not isinstance(activation, dict)
            or activation.get("status") != "active"
            or activation.get("runtime_id") != runtime_id
            or activation.get("version") != version
        ):
            raise RuntimeBatch06AcceptanceError(
                "runtime_acceptance_activation_result_invalid"
            )
        active_status = controller.status()
        active = active_status.get("active_runtime")
        if active != {"runtime_id": runtime_id, "version": version}:
            raise RuntimeBatch06AcceptanceError(
                "runtime_acceptance_active_pointer_mismatch"
            )

        rollback = controller.rollback()
        restored_status = controller.status()
        if restored_status.get("active_runtime") != previous:
            raise RuntimeBatch06AcceptanceError(
                "runtime_acceptance_rollback_restore_mismatch"
            )
        activation_committed = False
        return {
            "status": "runtime_activation_probe_rollback_verified",
            "runtime_id": runtime_id,
            "tested_version": version,
            "initial_recovery_result": initial_recovery,
            "previous_active_runtime": previous,
            "activation": activation,
            "rollback": rollback,
            "restored_active_runtime": restored_status["active_runtime"],
            "health_and_capability_probes": "passed_by_activation_transaction",
            "native_inference_routing_changed": False,
        }
    except Exception as exc:
        if activation_committed:
            try:
                controller.rollback()
            except Exception as rollback_exc:
                raise RuntimeBatch06AcceptanceError(
                    "runtime_acceptance_failed_and_safety_rollback_failed"
                ) from rollback_exc
        if isinstance(exc, RuntimeBatch06AcceptanceError):
            raise
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_activation_or_rollback_failed"
        ) from exc


def verify_fresh_process_recovery(controller: Any) -> dict[str, object]:
    """Run recovery in this process; invoke the command after a packaged relaunch."""
    try:
        result = controller.recover()
        status = controller.status()
    except Exception as exc:
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_recovery_failed"
        ) from exc
    if result not in {"active", "rolled_back", "deactivated"}:
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_recovery_result_invalid"
        )
    if status.get("recovery_status") != result:
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_recovery_status_mismatch"
        )
    return {
        "status": "runtime_fresh_process_recovery_verified",
        "recovery_result": result,
        "active_runtime": status.get("active_runtime"),
        "rollback_available": status.get("rollback_available") is True,
        "native_inference_routing_changed": False,
    }


def run_bundled_inference_smoke(
    *,
    app_bundle: Path,
    model_path: Path,
    prompt: str,
    max_tokens: int = 16,
    threads: int = 4,
    gpu_layers: int = 0,
    context_size: int = 4096,
) -> dict[str, object]:
    """Verify the ADR-066 bundled engine and require a real non-empty GGUF response."""
    try:
        canonical_bundle = app_bundle.resolve(strict=True)
        _verify_app_bundle_code_signature(canonical_bundle)
        executable = canonical_bundle / EXE
        registry = RuntimeRegistry(executable)
        verification = BundledRuntimeVerifier(
            canonical_bundle,
            registry.executable_path,
        ).verify()
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_bundled_inference_verification_failed"
        ) from exc
    if (
        not verification.verified
        or not verification.signature_verified
        or not verification.artifact_digest_verified
        or not verification.architecture_verified
        or not verification.executable_is_bundled
        or registry.executable_path is None
    ):
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_bundled_inference_runtime_unverified"
        )

    try:
        generation = asyncio.run(
            GGUFInferenceService(registry).generate(
                model_path=str(model_path),
                prompt=prompt,
                max_tokens=max_tokens,
                threads=threads,
                gpu_layers=gpu_layers,
                context_size=context_size,
            )
        )
    except Exception as exc:
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_real_model_inference_failed"
        ) from exc
    response = generation.get("response") if isinstance(generation, dict) else None
    if (
        not isinstance(generation, dict)
        or generation.get("status") != "completed"
        or not isinstance(response, str)
        or not response.strip()
    ):
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_real_model_response_empty"
        )
    encoded_response = response.encode("utf-8", errors="strict")
    return {
        "status": "adr_066_real_model_inference_verified",
        "runtime_id": generation.get("runtime_id"),
        "model_id": generation.get("model_id"),
        "model_size_bytes": generation.get("model_size_bytes"),
        "response_characters": len(response),
        "response_sha256": hashlib.sha256(encoded_response).hexdigest(),
        "bundle_signature_verified": verification.signature_verified,
        "artifact_digest_verified": verification.artifact_digest_verified,
        "architecture_verified": verification.architecture_verified,
        "executable_is_bundled": verification.executable_is_bundled,
        "runtime_acquisition_enabled": False,
        "native_inference_routing_changed": False,
    }


def provision_replay_checkpoint(
    *,
    app_bundle: Path,
    app_state_root: Path,
) -> dict[str, object]:
    """Explicitly create the sequence-zero checkpoint for a signed bundle trust domain."""
    try:
        canonical_bundle = app_bundle.resolve(strict=True)
        _verify_app_bundle_code_signature(canonical_bundle)
        config = _read_bundled_config(app_bundle)
        if (
            not app_state_root.is_absolute()
            or app_state_root.is_symlink()
            or not app_state_root.is_dir()
        ):
            raise RuntimeBatch06AcceptanceError(
                "runtime_acceptance_app_state_root_unavailable"
            )
        canonical_state_root = app_state_root.resolve(strict=True)
        owner = RuntimeManifestReplayStateOwner(
            canonical_state_root,
            trust_domain=config.trust_store.trust_domain,
        )
        store = owner.provision()
        state = store.load()
    except RuntimeBatch06AcceptanceError:
        raise
    except (
        OSError,
        RuntimeBatch06PreflightError,
        RuntimeError,
        TypeError,
        ValueError,
    ) as exc:
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_replay_checkpoint_provision_failed"
        ) from exc
    if state.highest_sequence != 0 or state.last_payload_sha256 is not None:
        raise RuntimeBatch06AcceptanceError(
            "runtime_acceptance_replay_checkpoint_initial_state_invalid"
        )
    return {
        "status": "replay_checkpoint_provisioned",
        "trust_domain": config.trust_store.trust_domain,
        "highest_sequence": state.highest_sequence,
        "state_mutated": True,
        "manifest_fetched": False,
        "existing_checkpoint_overwritten": False,
        "app_bundle_code_signature": "verified_integrity_not_team_identity_or_notarization",
    }


def _build_release_controller(
    *,
    app_bundle: Path,
    app_state_root: Path,
    app_version: str,
    runtime_id: str,
):
    """Verify release inputs, then compose only the existing signed release path."""
    preflight = verify_runtime_batch06_preflight(
        app_bundle=app_bundle,
        app_state_root=app_state_root,
        app_version=app_version,
    )
    canonical_bundle = app_bundle.resolve(strict=True)
    config_path = (
        canonical_bundle
        / "Contents"
        / "Resources"
        / "runtime-acquisition-config.json"
    )
    # This process uses the exact bounded resource from the already signature-
    # verified app bundle. No caller-inherited trust config is consulted.
    raw_config = config_path.read_text(encoding="utf-8")
    os.environ["MYAGENT_RUNTIME_ACQUISITION_CONFIG"] = raw_config
    os.environ["MYAGENT_APP_STATE_ROOT"] = str(app_state_root.resolve(strict=True))
    provider = RuntimeConsentCandidateProvider(app_version=app_version)
    target = provider.activation_target()
    controller = build_runtime_activation_controller(
        candidate_provider=provider,
        target=target,
        primary_runtime_id=runtime_id,
    )
    return preflight, controller


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--operation",
        choices=("provision-replay", "activate-rollback", "recover", "inference-smoke"),
        required=True,
    )
    parser.add_argument("--app-bundle", type=Path, required=True)
    parser.add_argument("--app-state-root", type=Path)
    parser.add_argument("--app-version")
    parser.add_argument("--runtime-id", default="llama.cpp-cli")
    parser.add_argument("--version")
    parser.add_argument("--model-path", type=Path)
    parser.add_argument("--prompt")
    parser.add_argument("--max-tokens", type=int, default=16)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--gpu-layers", type=int, default=0)
    parser.add_argument("--context-size", type=int, default=4096)
    parser.add_argument("--confirm-provision-replay", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.operation == "provision-replay":
            if args.app_state_root is None:
                raise RuntimeBatch06AcceptanceError(
                    "runtime_acceptance_app_state_root_required"
                )
            if not args.confirm_provision_replay:
                raise RuntimeBatch06AcceptanceError(
                    "runtime_acceptance_explicit_replay_confirmation_required"
                )
            result = provision_replay_checkpoint(
                app_bundle=args.app_bundle,
                app_state_root=args.app_state_root,
            )
        elif args.operation == "inference-smoke":
            if args.model_path is None or not isinstance(args.prompt, str) or not args.prompt.strip():
                raise RuntimeBatch06AcceptanceError(
                    "runtime_acceptance_model_path_and_prompt_required"
                )
            result = run_bundled_inference_smoke(
                app_bundle=args.app_bundle,
                model_path=args.model_path,
                prompt=args.prompt,
                max_tokens=args.max_tokens,
                threads=args.threads,
                gpu_layers=args.gpu_layers,
                context_size=args.context_size,
            )
        elif args.operation == "inference-smoke":
            if args.model_path is None or not isinstance(args.prompt, str) or not args.prompt.strip():
                raise RuntimeBatch06AcceptanceError(
                    "runtime_acceptance_model_path_and_prompt_required"
                )
            result = run_bundled_inference_smoke(
                app_bundle=args.app_bundle,
                model_path=args.model_path,
                prompt=args.prompt,
                max_tokens=args.max_tokens,
                threads=args.threads,
                gpu_layers=args.gpu_layers,
                context_size=args.context_size,
            )
        else:
            if args.app_state_root is None:
                raise RuntimeBatch06AcceptanceError(
                    "runtime_acceptance_app_state_root_required"
                )
            if not isinstance(args.app_version, str) or not args.app_version.strip():
                raise RuntimeBatch06AcceptanceError(
                    "runtime_acceptance_app_version_required"
                )
            if args.operation == "activate-rollback" and not args.version:
                raise RuntimeBatch06AcceptanceError(
                    "runtime_acceptance_version_required"
                )
            preflight, controller = _build_release_controller(
                app_bundle=args.app_bundle,
                app_state_root=args.app_state_root,
                app_version=args.app_version,
                runtime_id=args.runtime_id,
            )
            if args.operation == "activate-rollback":
                result = exercise_activation_and_rollback(
                    controller,
                    runtime_id=args.runtime_id,
                    version=args.version,
                )
            else:
                result = verify_fresh_process_recovery(controller)
            result["release_policy_preflight"] = preflight["status"]
    except (
        OSError,
        RuntimeBatch06AcceptanceError,
        RuntimeBatch06PreflightError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
        print(f"runtime Batch 06 acceptance rejected: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
