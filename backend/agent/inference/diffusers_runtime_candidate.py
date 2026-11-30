"""Exact, non-installable identity for a reviewed or acquired Diffusers wheelhouse."""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path

from agent.inference.diffusers_pypi_acquisition import DiffusersPyPiReleaseSet
from agent.inference.diffusers_wheelhouse_contract import (
    DiffusersWheelhouseContract,
    DiffusersWheelhouseContractError,
    DiffusersWheelhousePackage,
)

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_MAX_MARKER_BYTES = 1024 * 1024


class DiffusersRuntimeCandidateError(ValueError):
    """An acquired Diffusers wheelhouse cannot form an exact candidate."""


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise DiffusersRuntimeCandidateError("diffusers_candidate_duplicate_json_key")
        result[key] = value
    return result


def _digest_file(path: Path, expected_size: int, *, max_size: int) -> str:
    if path.is_symlink():
        raise DiffusersRuntimeCandidateError("diffusers_candidate_file_unsafe")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    digest = hashlib.sha256()
    received = 0
    try:
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, "rb") as stream:
            metadata = os.fstat(stream.fileno())
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size != expected_size or expected_size > max_size:
                raise DiffusersRuntimeCandidateError("diffusers_candidate_file_size_mismatch")
            while chunk := stream.read(1024 * 1024):
                received += len(chunk)
                if received > expected_size:
                    raise DiffusersRuntimeCandidateError("diffusers_candidate_file_size_mismatch")
                digest.update(chunk)
    except DiffusersRuntimeCandidateError:
        raise
    except OSError as exc:
        raise DiffusersRuntimeCandidateError("diffusers_candidate_file_unavailable") from exc
    if received != expected_size:
        raise DiffusersRuntimeCandidateError("diffusers_candidate_file_size_mismatch")
    return digest.hexdigest()



def _read_bounded_file(path: Path, *, max_size: int) -> bytes:
    if path.is_symlink():
        raise DiffusersRuntimeCandidateError("diffusers_candidate_file_unsafe")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, "rb") as stream:
            metadata = os.fstat(stream.fileno())
            if not stat.S_ISREG(metadata.st_mode) or not 1 <= metadata.st_size <= max_size:
                raise DiffusersRuntimeCandidateError("diffusers_candidate_file_invalid")
            payload = stream.read(max_size + 1)
    except DiffusersRuntimeCandidateError:
        raise
    except OSError as exc:
        raise DiffusersRuntimeCandidateError("diffusers_candidate_file_unavailable") from exc
    if len(payload) != metadata.st_size or len(payload) > max_size:
        raise DiffusersRuntimeCandidateError("diffusers_candidate_file_size_mismatch")
    return payload


@dataclass(frozen=True, slots=True)
class DiffusersDirectUpstreamCandidate:
    """Candidate fingerprint bound to every exact wheel and its downloaded bytes."""

    python_version: str
    wheelhouse_id: str
    packages: tuple[tuple[str, str, int, str], ...]
    candidate_fingerprint: str

    @classmethod
    def from_release_set(
        cls, release_set: DiffusersPyPiReleaseSet
    ) -> DiffusersDirectUpstreamCandidate:
        """Create a review identity from bounded official PyPI metadata, before download."""
        if not isinstance(release_set, DiffusersPyPiReleaseSet):
            raise DiffusersRuntimeCandidateError("diffusers_candidate_release_set_invalid")
        try:
            contract = DiffusersWheelhouseContract.validate(
                python_version=release_set.python_version,
                packages=tuple(DiffusersWheelhousePackage.from_mapping({
                    "project": wheel.project, "version": wheel.version,
                    "filename": wheel.filename, "url": wheel.url,
                    "size_bytes": wheel.size_bytes, "sha256": wheel.sha256,
                    "requires_python": wheel.requires_python,
                    "requires_dist": list(wheel.requires_dist),
                }) for wheel in release_set.wheels),
            )
        except (DiffusersWheelhouseContractError, TypeError, ValueError) as exc:
            raise DiffusersRuntimeCandidateError("diffusers_candidate_release_set_invalid") from exc
        if (
            contract.wheelhouse_fingerprint != release_set.wheelhouse_fingerprint
            or not 1 <= len(release_set.wheels) <= 128
        ):
            raise DiffusersRuntimeCandidateError("diffusers_candidate_release_set_invalid")
        packages = [
            (wheel.project, wheel.version, wheel.size_bytes, wheel.sha256)
            for wheel in sorted(release_set.wheels, key=lambda item: item.filename)
        ]
        identity = {
            "schema": "myagent.diffusers-direct-upstream-candidate.v1",
            "source": "https://pypi.org",
            "artifact_host": "https://files.pythonhosted.org",
            "runtime_id": "diffusers",
            "target": {"os": "darwin", "architecture": "arm64", "backend": "metal"},
            "python_implementation": "cpython",
            "python_version": release_set.python_version,
            "wheelhouse_id": release_set.wheelhouse_fingerprint,
            "packages": [
                {"project": name, "version": version, "size_bytes": size, "sha256": digest}
                for name, version, size, digest in packages
            ],
            "trust_status": "pypi_release_metadata_only",
        }
        encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
        return cls(
            python_version=release_set.python_version,
            wheelhouse_id=release_set.wheelhouse_fingerprint,
            packages=tuple(packages),
            candidate_fingerprint=hashlib.sha256(encoded).hexdigest(),
        )

    @classmethod
    def from_acquired_wheelhouse(
        cls,
        release_set: DiffusersPyPiReleaseSet,
        *,
        wheelhouse_root: str | os.PathLike[str],
        acquisition_result: dict[str, object],
    ) -> DiffusersDirectUpstreamCandidate:
        if not isinstance(release_set, DiffusersPyPiReleaseSet) or not isinstance(acquisition_result, dict):
            raise DiffusersRuntimeCandidateError("diffusers_candidate_input_invalid")
        expected_result = {
            "wheelhouse_id": release_set.wheelhouse_fingerprint,
            "byte_verification_status": "verified_against_pypi_release_metadata",
            "trust_status": "pypi_release_metadata_only",
            "publisher_identity_verified": False,
            "signed_candidate_bound": False,
            "installable": False,
            "installation_status": "not_installed",
        }
        if any(acquisition_result.get(key) != value for key, value in expected_result.items()):
            raise DiffusersRuntimeCandidateError("diffusers_candidate_acquisition_mismatch")
        if not 1 <= len(release_set.wheels) <= 128 or not _SHA256.fullmatch(release_set.wheelhouse_fingerprint):
            raise DiffusersRuntimeCandidateError("diffusers_candidate_release_set_invalid")
        try:
            contract = DiffusersWheelhouseContract.validate(
                python_version=release_set.python_version,
                packages=tuple(DiffusersWheelhousePackage.from_mapping({
                    "project": wheel.project, "version": wheel.version,
                    "filename": wheel.filename, "url": wheel.url,
                    "size_bytes": wheel.size_bytes, "sha256": wheel.sha256,
                    "requires_python": wheel.requires_python,
                    "requires_dist": list(wheel.requires_dist),
                }) for wheel in release_set.wheels),
            )
        except (DiffusersWheelhouseContractError, TypeError, ValueError) as exc:
            raise DiffusersRuntimeCandidateError("diffusers_candidate_release_set_invalid") from exc
        if contract.wheelhouse_fingerprint != release_set.wheelhouse_fingerprint:
            raise DiffusersRuntimeCandidateError("diffusers_candidate_wheelhouse_fingerprint_mismatch")

        root = Path(wheelhouse_root).expanduser()
        if not root.is_absolute() or root.is_symlink() or not root.is_dir():
            raise DiffusersRuntimeCandidateError("diffusers_candidate_storage_unsafe")
        folder = root / release_set.wheelhouse_fingerprint
        if folder.is_symlink() or not folder.is_dir():
            raise DiffusersRuntimeCandidateError("diffusers_candidate_wheelhouse_unavailable")
        if os.name != "nt" and folder.stat().st_mode & 0o077:
            raise DiffusersRuntimeCandidateError("diffusers_candidate_permissions_rejected")

        expected_names = {wheel.filename for wheel in release_set.wheels}
        try:
            if {item.name for item in folder.iterdir()} != expected_names | {"verification.json"}:
                raise DiffusersRuntimeCandidateError("diffusers_candidate_contents_mismatch")
            marker_path = folder / "verification.json"
            marker_bytes = _read_bounded_file(marker_path, max_size=_MAX_MARKER_BYTES)
        except DiffusersRuntimeCandidateError:
            raise
        except OSError as exc:
            raise DiffusersRuntimeCandidateError("diffusers_candidate_verification_unavailable") from exc
        try:
            marker = json.loads(
                marker_bytes.decode("utf-8", errors="strict"),
                object_pairs_hook=_unique_object,
                parse_constant=lambda _value: (_ for _ in ()).throw(ValueError("non_finite_json")),
            )
        except (UnicodeError, ValueError, TypeError, RecursionError) as exc:
            raise DiffusersRuntimeCandidateError("diffusers_candidate_verification_invalid") from exc
        if (
            not isinstance(marker, dict)
            or set(marker) != {
                "schema", "wheelhouse_fingerprint", "python_version", "packages",
                "byte_verification_status", "trust_status", "publisher_identity_verified",
                "signed_candidate_bound", "installable", "installation_status",
            }
            or marker.get("schema") != "myagent.diffusers-wheelhouse-byte-verification.v1"
            or marker.get("wheelhouse_fingerprint") != release_set.wheelhouse_fingerprint
            or marker.get("python_version") != release_set.python_version
            or marker.get("byte_verification_status") != "verified_against_pypi_release_metadata"
            or marker.get("trust_status") != "pypi_release_metadata_only"
            or marker.get("publisher_identity_verified") is not False
            or marker.get("signed_candidate_bound") is not False
            or marker.get("installable") is not False
            or marker.get("installation_status") != "not_installed"
            or not isinstance(marker.get("packages"), list)
            or len(marker["packages"]) != len(release_set.wheels)
        ):
            raise DiffusersRuntimeCandidateError("diffusers_candidate_verification_invalid")

        marker_by_name: dict[str, dict[str, object]] = {}
        for item in marker["packages"]:
            if not isinstance(item, dict) or not isinstance(item.get("filename"), str) or item["filename"] in marker_by_name:
                raise DiffusersRuntimeCandidateError("diffusers_candidate_verification_invalid")
            marker_by_name[item["filename"]] = item

        packages: list[tuple[str, str, int, str]] = []
        for wheel in sorted(release_set.wheels, key=lambda item: item.filename):
            item = marker_by_name.get(wheel.filename)
            if (
                item is None
                or item.get("project") != wheel.project
                or item.get("version") != wheel.version
                or item.get("size_bytes") != wheel.size_bytes
                or item.get("expected_sha256") != wheel.sha256
                or item.get("actual_sha256") != wheel.sha256
                or item.get("digest_match") is not True
            ):
                raise DiffusersRuntimeCandidateError("diffusers_candidate_wheel_identity_mismatch")
            actual = _digest_file(folder / wheel.filename, wheel.size_bytes, max_size=256 * 1024 * 1024)
            if actual != wheel.sha256:
                raise DiffusersRuntimeCandidateError("diffusers_candidate_wheel_digest_mismatch")
            packages.append((wheel.project, wheel.version, wheel.size_bytes, actual))

        identity = {
            "schema": "myagent.diffusers-direct-upstream-candidate.v1",
            "source": "https://pypi.org",
            "artifact_host": "https://files.pythonhosted.org",
            "runtime_id": "diffusers",
            "target": {"os": "darwin", "architecture": "arm64", "backend": "metal"},
            "python_implementation": "cpython",
            "python_version": release_set.python_version,
            "wheelhouse_id": release_set.wheelhouse_fingerprint,
            "packages": [
                {"project": name, "version": version, "size_bytes": size, "sha256": digest}
                for name, version, size, digest in packages
            ],
            "trust_status": "pypi_release_metadata_only",
        }
        encoded = json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
        return cls(
            python_version=release_set.python_version,
            wheelhouse_id=release_set.wheelhouse_fingerprint,
            packages=tuple(packages),
            candidate_fingerprint=hashlib.sha256(encoded).hexdigest(),
        )

    @property
    def installable(self) -> bool:
        return False

    def to_dict(self) -> dict[str, object]:
        return {
            "schema": "myagent.diffusers-direct-upstream-candidate.v1",
            "source_kind": "direct_upstream_pypi",
            "runtime_id": "diffusers",
            "target": {"os": "darwin", "architecture": "arm64", "backend": "metal"},
            "python_implementation": "cpython",
            "python_version": self.python_version,
            "wheelhouse_id": self.wheelhouse_id,
            "packages": [
                {"project": name, "version": version, "size_bytes": size, "sha256": digest}
                for name, version, size, digest in self.packages
            ],
            "candidate_fingerprint": self.candidate_fingerprint,
            "trust_status": "pypi_release_metadata_only",
            "publisher_identity_verified": False,
            "signed_candidate_bound": False,
            "installable": False,
            "installation_status": "not_installed",
        }
