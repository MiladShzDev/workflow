"""Read-only Batch 06 release-input preflight for a packaged macOS app.

This command verifies the app-bundled trust configuration, the already-provisioned
anti-replay checkpoint, the currently published signed manifest, the exact local
host target, and the presence of signed probe policies for every compatible
candidate dependency closure. It never provisions state, installs/activates a
runtime, executes a probe, or changes inference routing.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from agent.inference.runtime_catalog import TrustedRuntimeCatalogResolver
from agent.inference.runtime_manifest_contract import RuntimeManifestContract
from agent.inference.runtime_manifest_fetcher import RuntimeAcquisitionConfig
from agent.inference.runtime_manifest_trust import RuntimeManifestReplayStateOwner
from agent.inference.runtime_manifest_v2_loader import TrustedRuntimeManifestV2
from agent.inference.runtime_packages import PlatformCapabilityDetector
from agent.inference.system_profiler import SystemProfiler


class RuntimeBatch06PreflightError(ValueError):
    """A packaged Runtime release does not satisfy the read-only preflight."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise RuntimeBatch06PreflightError("runtime_release_config_duplicate_key")
        result[key] = value
    return result


def _read_bundled_config(app_bundle: Path) -> RuntimeAcquisitionConfig:
    try:
        if app_bundle.is_symlink() or not app_bundle.is_dir():
            raise RuntimeBatch06PreflightError("runtime_release_app_bundle_invalid")
        # Resolve platform aliases such as macOS /var -> /private/var while
        # still rejecting a symlink at the bundle path itself.
        app_bundle = app_bundle.resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise RuntimeBatch06PreflightError(
            "runtime_release_app_bundle_invalid"
        ) from exc
    contents = app_bundle / "Contents"
    resources = contents / "Resources"
    config_path = resources / "runtime-acquisition-config.json"
    if (
        contents.is_symlink()
        or not contents.is_dir()
        or resources.is_symlink()
        or not resources.is_dir()
        or config_path.is_symlink()
        or not config_path.is_file()
    ):
        raise RuntimeBatch06PreflightError(
            "runtime_release_config_resource_unavailable"
        )
    try:
        raw = config_path.read_bytes()
    except OSError as exc:
        raise RuntimeBatch06PreflightError("runtime_release_config_unreadable") from exc
    if not raw or len(raw) > 65536:
        raise RuntimeBatch06PreflightError("runtime_release_config_size_invalid")
    try:
        document = json.loads(
            raw.decode("utf-8", errors="strict"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                RuntimeBatch06PreflightError("runtime_release_config_non_finite_number")
            ),
        )
        if not isinstance(document, dict):
            raise RuntimeBatch06PreflightError("runtime_release_config_must_be_object")
        config = RuntimeAcquisitionConfig.from_mapping(document)
        if config.trust_store.trust_domain.startswith("myagent-debug-"):
            raise RuntimeBatch06PreflightError(
                "runtime_release_development_trust_domain_forbidden"
            )
        return config
    except RuntimeBatch06PreflightError:
        raise
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        TypeError,
        ValueError,
        RecursionError,
    ) as exc:
        raise RuntimeBatch06PreflightError("runtime_release_config_invalid") from exc


def _verify_app_bundle_code_signature(app_bundle: Path) -> None:
    """Verify the sealed app bundle with the platform codesign verifier."""
    if sys.platform != "darwin":
        raise RuntimeBatch06PreflightError(
            "runtime_release_signature_verification_host_unsupported"
        )
    try:
        result = subprocess.run(
            [
                "/usr/bin/codesign",
                "--verify",
                "--deep",
                "--strict",
                "--verbose=2",
                str(app_bundle),
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=30,
            check=False,
            close_fds=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeBatch06PreflightError(
            "runtime_release_app_bundle_signature_unavailable"
        ) from exc
    if result.returncode != 0:
        raise RuntimeBatch06PreflightError(
            "runtime_release_app_bundle_signature_invalid"
        )


def verify_runtime_batch06_preflight(
    *,
    app_bundle: Path,
    app_state_root: Path,
    app_version: str,
    capabilities: tuple[str, ...] = ("gguf-inference",),
) -> dict[str, Any]:
    """Verify actual release inputs without provisioning or mutating replay state."""
    if not isinstance(app_version, str) or not app_version.strip():
        raise RuntimeBatch06PreflightError("runtime_release_app_version_unavailable")
    # Parse release-owned configuration before requiring local replay state so
    # malformed config is reported deterministically and no state path is touched.
    try:
        canonical_bundle = app_bundle.resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise RuntimeBatch06PreflightError(
            "runtime_release_app_bundle_invalid"
        ) from exc
    _verify_app_bundle_code_signature(canonical_bundle)
    config = _read_bundled_config(app_bundle)

    try:
        if (
            not app_state_root.is_absolute()
            or app_state_root.is_symlink()
            or not app_state_root.is_dir()
        ):
            raise RuntimeBatch06PreflightError(
                "runtime_release_app_state_root_unavailable"
            )
        # macOS commonly exposes temporary paths through /var, a symlink to
        # /private/var. Canonicalize ancestors rather than rejecting that alias.
        app_state_root = app_state_root.resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as exc:
        raise RuntimeBatch06PreflightError(
            "runtime_release_app_state_root_unavailable"
        ) from exc

    replay_owner = RuntimeManifestReplayStateOwner(
        app_state_root,
        trust_domain=config.trust_store.trust_domain,
    )
    try:
        replay_store = replay_owner.open_existing()
        replay_state = replay_store.load()
    except Exception as exc:
        raise RuntimeBatch06PreflightError(
            "runtime_release_replay_checkpoint_unavailable"
        ) from exc

    try:
        fetched = config.fetch_manifest()
        verified = config.trust_store.create_verifier().verify(
            fetched.payload,
            fetched.envelope,
            replay_state=replay_state,
        )
        contract = RuntimeManifestContract.from_json_bytes(
            fetched.payload,
            allowed_hosts=config.allowed_hosts,
        )
    except Exception as exc:
        raise RuntimeBatch06PreflightError(
            "runtime_release_signed_manifest_rejected"
        ) from exc

    profile = SystemProfiler().profile_system(
        storage_path=app_state_root.parent
    )
    target = PlatformCapabilityDetector.detect_profile(
        profile,
        metal_supported=SystemProfiler._metal_support(),
    )
    trusted_manifest = TrustedRuntimeManifestV2(
        verified=verified,
        contract=contract,
    )
    resolution = TrustedRuntimeCatalogResolver().resolve(
        trusted_manifest,
        target=(
            target.os_name,
            target.architecture,
            target.backend,
            target.abi,
        ),
        app_version=app_version,
        capabilities=capabilities,
    )
    if not resolution.candidates:
        raise RuntimeBatch06PreflightError("runtime_release_no_compatible_candidates")

    policy_package_count = 0
    for candidate in resolution.candidates:
        if not candidate.review_metadata_complete:
            raise RuntimeBatch06PreflightError(
                "runtime_release_review_metadata_incomplete"
            )
        for package in candidate.dependency_closure:
            if package.probe_policy is None:
                raise RuntimeBatch06PreflightError(
                    "runtime_release_signed_probe_policy_missing"
                )
            policy_package_count += 1

    if sys.platform == "darwin":
        memory_isolation = "not_provided_on_darwin"
    elif sys.platform == "win32":
        memory_isolation = "windows_job_object_per_process_and_job_memory_limits"
    else:
        memory_isolation = "unsupported_host_for_packaged_runtime_acceptance"
    return {
        "status": "release_policy_inputs_verified",
        "runtime_acquisition_enabled": False,
        "state_mutated": False,
        "trust_domain": config.trust_store.trust_domain,
        "manifest_sequence": verified.manifest_sequence,
        "manifest_sha256": verified.payload_sha256,
        "target": {
            "os": target.os_name,
            "architecture": target.architecture,
            "backend": target.backend,
            "abi": target.abi,
        },
        "compatible_candidate_count": len(resolution.candidates),
        "signed_probe_policy_package_count": policy_package_count,
        "app_bundle_code_signature": "verified_integrity_not_team_identity_or_notarization",
        "runtime_artifact_bytes": "not_checked_by_this_preflight",
        "runtime_probe_execution": "not_checked_by_this_preflight",
        "macos_hard_memory_isolation": memory_isolation,
        "managed_runtime_inference_routing": False,
        "inference_readiness": "separate_adr_066_bundled_engine_gate",
        "batch06_acceptance": "pending_packaged_install_probe_rollback_and_inference",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-bundle", type=Path, required=True)
    parser.add_argument("--app-state-root", type=Path, required=True)
    parser.add_argument("--app-version", required=True)
    parser.add_argument(
        "--capability",
        action="append",
        dest="capabilities",
        help=(
            "Required capability; repeat for multiple capabilities "
            "(default: gguf-inference)."
        ),
    )
    args = parser.parse_args(argv)
    try:
        result = verify_runtime_batch06_preflight(
            app_bundle=args.app_bundle,
            app_state_root=args.app_state_root,
            app_version=args.app_version,
            capabilities=tuple(args.capabilities or ("gguf-inference",)),
        )
    except (OSError, RuntimeBatch06PreflightError, TypeError, ValueError) as exc:
        print(f"runtime Batch 06 preflight rejected: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
