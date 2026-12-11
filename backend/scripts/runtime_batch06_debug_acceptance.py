"""Opt-in UMRMP Batch 06 acceptance against a developer Debug Backend.

This path is deliberately separate from packaged Release preflight. It accepts
only an external development trust configuration with a dedicated trust-domain
prefix, and still uses the production signature, replay, catalog, install-record,
probe and activation implementations. It never provisions Runtime packages.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

# Direct execution sets sys.path[0] to backend/scripts, not backend. Add the
# backend package root explicitly so the documented `python scripts/...` entry
# point works independently of the caller's working-directory import behavior.
_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from agent.inference.runtime_activation_composition import (
    build_runtime_activation_controller,
)
from agent.inference.runtime_consent_provider import RuntimeConsentCandidateProvider
from agent.inference.video_generation_execution_contract import (
    VideoGenerationExecutionRegistry,
)
from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner
from agent.inference.runtime_registry import RuntimeRecord


class RuntimeBatch06DebugAcceptanceError(RuntimeError):
    """A developer Debug Runtime acceptance operation did not meet its gate."""


_DEBUG_TRUST_DOMAIN_PREFIX = "myagent-debug-"
_MAX_CONFIG_BYTES = 65536


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeBatch06DebugAcceptanceError(
                "runtime_debug_config_duplicate_key"
            )
        result[key] = value
    return result


def _load_debug_acquisition_config(
    config_path: Path,
) -> tuple[RuntimeAcquisitionConfig, str]:
    """Load and validate one immutable snapshot of the external config bytes."""
    try:
        if (
            not config_path.is_absolute()
            or config_path.is_symlink()
            or not config_path.is_file()
        ):
            raise RuntimeBatch06DebugAcceptanceError(
                "runtime_debug_config_path_unsafe"
            )
        canonical_path = config_path.resolve(strict=True)
        repository_root = Path(__file__).resolve().parents[2]
        if canonical_path == repository_root or repository_root in canonical_path.parents:
            raise RuntimeBatch06DebugAcceptanceError(
                "runtime_debug_config_must_be_external"
            )
        raw = canonical_path.read_bytes()
        if not raw or len(raw) > _MAX_CONFIG_BYTES:
            raise RuntimeBatch06DebugAcceptanceError(
                "runtime_debug_config_size_invalid"
            )
        raw_text = raw.decode("utf-8", errors="strict")
        document = json.loads(
            raw_text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                RuntimeBatch06DebugAcceptanceError(
                    "runtime_debug_config_nonfinite_number"
                )
            ),
        )
        config = RuntimeAcquisitionConfig.from_mapping(document)
    except RuntimeBatch06DebugAcceptanceError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError, RecursionError) as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_config_invalid"
        ) from exc

    if not config.trust_store.trust_domain.startswith(_DEBUG_TRUST_DOMAIN_PREFIX):
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_trust_domain_not_isolated"
        )
    return config, raw_text


def load_debug_acquisition_config_text(
    config_path: Path,
    *,
    outside_bundle: Path,
) -> str:
    """Return validated public Debug trust JSON only when it is external to the app bundle."""
    _config, raw_text = _load_debug_acquisition_config(config_path)
    try:
        canonical_config = config_path.resolve(strict=True)
        canonical_bundle = outside_bundle.resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_config_bundle_boundary_invalid"
        ) from exc
    if (
        canonical_config == canonical_bundle
        or canonical_bundle in canonical_config.parents
    ):
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_config_must_be_outside_app_bundle"
        )
    return raw_text


def load_debug_acquisition_config(config_path: Path) -> RuntimeAcquisitionConfig:
    """Load an external, public-key-only development trust configuration."""
    config, _raw_text = _load_debug_acquisition_config(config_path)
    return config


def _validate_state_root(app_state_root: Path) -> Path:
    if (
        not app_state_root.is_absolute()
        or app_state_root.is_symlink()
        or not app_state_root.is_dir()
    ):
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_app_state_root_unavailable"
        )
    try:
        canonical = app_state_root.resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_app_state_root_unavailable"
        ) from exc
    if canonical != app_state_root:
        # Callers must pass the canonical path explicitly; do not silently
        # redirect the replay store or Runtime manager through a path alias.
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_app_state_root_not_canonical"
        )
    return canonical


def provision_debug_replay_checkpoint(
    *,
    config_path: Path,
    app_state_root: Path,
    confirm: bool,
) -> dict[str, object]:
    """Explicitly provision sequence zero; never overwrite an existing checkpoint."""
    if confirm is not True:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_explicit_replay_confirmation_required"
        )
    config = load_debug_acquisition_config(config_path)
    state_root = _validate_state_root(app_state_root)
    try:
        store = RuntimeManifestReplayStateOwner(
            state_root,
            trust_domain=config.trust_store.trust_domain,
        ).provision()
        state = store.load()
    except Exception as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_replay_checkpoint_provision_failed"
        ) from exc
    if state.highest_sequence != 0 or state.last_payload_sha256 is not None:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_replay_checkpoint_initial_state_invalid"
        )
    return {
        "status": "debug_replay_checkpoint_provisioned",
        "trust_domain": config.trust_store.trust_domain,
        "highest_sequence": 0,
        "state_mutated": True,
        "existing_checkpoint_overwritten": False,
    }


def _build_debug_controller(
    *,
    config_path: Path,
    app_state_root: Path,
    app_version: str,
    runtime_id: str,
):
    config, raw_config = _load_debug_acquisition_config(config_path)
    state_root = _validate_state_root(app_state_root)
    if not isinstance(app_version, str) or not app_version.strip():
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_app_version_required"
        )
    if not isinstance(runtime_id, str) or not runtime_id.strip():
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_runtime_id_required"
        )
    if runtime_id != "llama.cpp-cli":
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_primary_runtime_not_supported"
        )

    # The provider consumes the exact validated public configuration. Private
    # signing material is neither accepted by the schema nor read by this tool.
    os.environ["MYAGENT_RUNTIME_ACQUISITION_CONFIG"] = raw_config
    os.environ["MYAGENT_APP_STATE_ROOT"] = str(state_root)
    provider = RuntimeConsentCandidateProvider(app_version=app_version)
    try:
        target = provider.activation_target()
        controller = build_runtime_activation_controller(
            candidate_provider=provider,
            target=target,
            video_driver_registry=VideoGenerationExecutionRegistry(),
            primary_runtime_id=runtime_id,
        )
    except Exception as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_controller_composition_failed"
        ) from exc
    return config, controller


def _runtime_record_identity(record: Any) -> dict[str, object]:
    """Return the complete installed artifact identity without exposing local paths."""
    if not isinstance(record, RuntimeRecord) or record.active is not True:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_active_runtime_identity_unavailable"
        )
    return {
        "runtime_id": record.runtime_id,
        "version": record.version,
        "target": {
            "os_name": record.target.os_name,
            "architecture": record.target.architecture,
            "backend": record.target.backend,
            "abi": record.target.abi,
        },
        "package_sha256": record.package_sha256,
        "manifest_sequence": record.manifest_sequence,
        "manifest_sha256": record.manifest_sha256,
        "candidate_fingerprint": record.candidate_fingerprint,
        "package_directory": record.package_directory,
        "entrypoint": record.entrypoint,
        "installed_at": record.installed_at,
    }


def _active_runtime_identity(controller: Any) -> dict[str, object]:
    """Resolve the exact active RuntimeRecord through the trusted controller."""
    try:
        active = controller.active_runtime()
    except Exception as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_active_runtime_identity_unavailable"
        ) from exc
    if not isinstance(active, tuple) or len(active) != 2:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_active_runtime_identity_unavailable"
        )
    return _runtime_record_identity(active[0])


def exercise_debug_activation_and_rollback(
    controller: Any,
    *,
    runtime_id: str,
    version: str,
) -> dict[str, object]:
    """Exercise signed probes and restore the exact previous installed artifact."""
    if not isinstance(version, str) or not version.strip():
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_version_required"
        )
    try:
        recovery = controller.recover()
        before = controller.status()
        previous = _active_runtime_identity(controller)
    except RuntimeBatch06DebugAcceptanceError:
        raise
    except Exception as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_initial_recovery_failed"
        ) from exc
    if recovery not in {"active", "rolled_back", "deactivated"}:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_initial_recovery_invalid"
        )

    status_previous = before.get("active_runtime")
    if (
        not isinstance(status_previous, dict)
        or status_previous.get("runtime_id") != previous["runtime_id"]
        or status_previous.get("version") != previous["version"]
        or previous.get("runtime_id") != runtime_id
        or not isinstance(previous.get("version"), str)
        or previous.get("version") == version
        or before.get("rollback_available") is not True
    ):
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_requires_distinct_active_lkg_and_candidate"
        )

    committed = False
    try:
        activated = controller.activate(runtime_id=runtime_id, version=version)
        committed = True
        if activated != {
            "status": "active",
            "runtime_id": runtime_id,
            "version": version,
        }:
            raise RuntimeBatch06DebugAcceptanceError(
                "runtime_debug_activation_result_invalid"
            )
        active_identity = _active_runtime_identity(controller)
        active_status = controller.status().get("active_runtime")
        if (
            active_identity.get("runtime_id") != runtime_id
            or active_identity.get("version") != version
            or active_status != {"runtime_id": runtime_id, "version": version}
        ):
            raise RuntimeBatch06DebugAcceptanceError(
                "runtime_debug_active_pointer_mismatch"
            )
        rollback = controller.rollback()
        restored = _active_runtime_identity(controller)
        restored_status = controller.status().get("active_runtime")
        if (
            restored != previous
            or restored_status != {
                "runtime_id": previous["runtime_id"],
                "version": previous["version"],
            }
        ):
            raise RuntimeBatch06DebugAcceptanceError(
                "runtime_debug_rollback_restore_mismatch"
            )
        committed = False
        return {
            "status": "debug_runtime_activation_probe_rollback_verified",
            "runtime_id": runtime_id,
            "tested_version": version,
            "previous_active_runtime": previous,
            "activation": activated,
            "rollback": rollback,
            "restored_active_runtime": restored,
            "health_and_capability_probes": "passed_by_activation_transaction",
        }
    except Exception as exc:
        if committed:
            try:
                controller.rollback()
            except Exception as rollback_exc:
                raise RuntimeBatch06DebugAcceptanceError(
                    "runtime_debug_safety_rollback_failed"
                ) from rollback_exc
        if isinstance(exc, RuntimeBatch06DebugAcceptanceError):
            raise
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_activation_or_rollback_failed"
        ) from exc

def verify_fresh_process_recovery(
    *,
    config_path: Path,
    app_state_root: Path,
    app_version: str,
    runtime_id: str,
) -> dict[str, object]:
    """Run the real FastAPI Backend lifespan in a separate Python process."""
    try:
        config, raw_config = _load_debug_acquisition_config(config_path)
        state_root = _validate_state_root(app_state_root)
        child_env = os.environ.copy()
        child_env["MYAGENT_RUNTIME_ACQUISITION_CONFIG"] = raw_config
        child_env["MYAGENT_APP_STATE_ROOT"] = str(state_root)
        child_env["MYAGENT_APP_VERSION"] = app_version
        child_code = """
import asyncio
import json
from main import app
from scripts.runtime_batch06_debug_acceptance import _runtime_record_identity

async def run():
    async with app.router.lifespan_context(app):
        state = app.state
        controller = getattr(state, "runtime_activation_controller", None)
        status = controller.status() if controller is not None else {}
        active = controller.active_runtime() if controller is not None else None
        active_identity = _runtime_record_identity(active[0]) if active is not None else None
        print(json.dumps({
            "recovery_status": getattr(state, "runtime_activation_recovery_status", None),
            "recovery_error": getattr(state, "runtime_activation_recovery_error", None),
            "active_runtime": active_identity,
            "rollback_available": status.get("rollback_available") is True,
        }, sort_keys=True))

asyncio.run(run())
"""
        result = subprocess.run(
            [sys.executable, "-c", child_code],
            cwd=Path(__file__).resolve().parents[1],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
            close_fds=True,
            env=child_env,
        )
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_fresh_backend_start_failed"
        ) from exc
    if result.returncode != 0:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_fresh_backend_recovery_failed"
        )
    try:
        # The child emits one JSON result after the lifespan has completed startup
        # recovery. Ignore no extra stdout: ambiguous output is a failed evidence run.
        document = json.loads(result.stdout)
    except (json.JSONDecodeError, TypeError) as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_fresh_backend_result_invalid"
        ) from exc
    recovery = document.get("recovery_status") if isinstance(document, dict) else None
    if recovery not in {"active", "rolled_back", "deactivated"}:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_fresh_backend_recovery_not_verified"
        )
    if document.get("recovery_error") is not None:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_fresh_backend_recovery_error"
        )
    return {
        "status": "debug_backend_fresh_process_recovery_verified",
        "trust_domain": config.trust_store.trust_domain,
        "recovery_result": recovery,
        "active_runtime": document.get("active_runtime"),
        "rollback_available": document.get("rollback_available") is True,
    }


def recover_in_fresh_process(
    *,
    config_path: Path,
    app_state_root: Path,
    app_version: str,
    runtime_id: str,
) -> dict[str, object]:
    config, controller = _build_debug_controller(
        config_path=config_path,
        app_state_root=app_state_root,
        app_version=app_version,
        runtime_id=runtime_id,
    )
    try:
        result = controller.recover()
        status = controller.status()
    except Exception as exc:
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_recovery_failed"
        ) from exc
    if (
        result not in {"active", "rolled_back", "deactivated"}
        or status.get("recovery_status") != result
    ):
        raise RuntimeBatch06DebugAcceptanceError(
            "runtime_debug_recovery_result_invalid"
        )
    active = controller.active_runtime()
    active_identity = _runtime_record_identity(active[0]) if active is not None else None
    return {
        "status": "debug_runtime_controller_recovery_verified",
        "trust_domain": config.trust_store.trust_domain,
        "recovery_result": result,
        "active_runtime": active_identity,
        "rollback_available": status.get("rollback_available") is True,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--operation",
        choices=("provision-replay", "activate-rollback", "recover"),
        required=True,
    )
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--app-state-root", type=Path, required=True)
    parser.add_argument("--app-version")
    parser.add_argument("--runtime-id", default="llama.cpp-cli")
    parser.add_argument("--version")
    parser.add_argument("--confirm-provision-replay", action="store_true")
    args = parser.parse_args(argv)

    try:
        if args.operation == "provision-replay":
            result = provision_debug_replay_checkpoint(
                config_path=args.config,
                app_state_root=args.app_state_root,
                confirm=args.confirm_provision_replay,
            )
        else:
            if not isinstance(args.app_version, str) or not args.app_version.strip():
                raise RuntimeBatch06DebugAcceptanceError(
                    "runtime_debug_app_version_required"
                )
            if args.operation == "recover":
                result = recover_in_fresh_process(
                    config_path=args.config,
                    app_state_root=args.app_state_root,
                    app_version=args.app_version,
                    runtime_id=args.runtime_id,
                )
            else:
                if not isinstance(args.version, str) or not args.version.strip():
                    raise RuntimeBatch06DebugAcceptanceError(
                        "runtime_debug_version_required"
                    )
                config, controller = _build_debug_controller(
                    config_path=args.config,
                    app_state_root=args.app_state_root,
                    app_version=args.app_version,
                    runtime_id=args.runtime_id,
                )
                result = exercise_debug_activation_and_rollback(
                    controller,
                    runtime_id=args.runtime_id,
                    version=args.version,
                )
                result["trust_domain"] = config.trust_store.trust_domain
                fresh_recovery = verify_fresh_process_recovery(
                    config_path=args.config,
                    app_state_root=args.app_state_root,
                    app_version=args.app_version,
                    runtime_id=args.runtime_id,
                )
                if fresh_recovery.get("active_runtime") != result.get(
                    "restored_active_runtime"
                ):
                    raise RuntimeBatch06DebugAcceptanceError(
                        "runtime_debug_fresh_backend_active_identity_mismatch"
                    )
                result["fresh_process_recovery"] = fresh_recovery
    except (OSError, RuntimeError, TypeError, ValueError) as exc:
        print(f"runtime Batch 06 Debug acceptance rejected: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
