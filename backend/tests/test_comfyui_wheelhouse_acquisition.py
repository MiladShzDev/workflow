from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from collections import namedtuple
from pathlib import Path
from unittest.mock import patch

import httpx

from agent.inference.comfyui_wheelhouse_acquisition import (
    ComfyUIWheelhouseAcquirer,
    ComfyUIWheelhouseAcquisitionError,
)


def _fingerprint(value: dict[str, object], field: str) -> str:
    payload = dict(value)
    payload.pop(field, None)
    encoded = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode()
    return hashlib.sha256(encoded).hexdigest()


class _MockAsyncStream(httpx.AsyncByteStream):
    def __init__(self, payload: bytes):
        self._payload = payload

    async def __aiter__(self):
        yield self._payload

    async def aclose(self):
        return None


def _fixtures(payload: bytes = b"wheel-bytes"):
    digest = hashlib.sha256(payload).hexdigest()
    filename = "demo_package-1.0.0-py3-none-any.whl"
    wheel_url = "https://files.pythonhosted.org/packages/test/" + filename
    evidence = {
        "schema": "myagent.comfyui-target-host-resolution-evidence.v1",
        "runtime_id": "comfyui",
        "profile": "stable-pypi",
        "source": {"commit": "4fcb66254e833ef1f22a81f8bcdd033b57579618"},
        "target": {
            "os": "darwin",
            "architecture": "arm64",
            "python_implementation": "cpython",
            "python_version": "3.13",
            "python_full_version": "3.13.1",
            "python_soabi": "cpython-313-darwin",
            "macos_version": "15.0",
        },
        "packages": [
            {
                "project": "demo-package",
                "version": "1.0.0",
                "filename": filename,
                "url": wheel_url,
                "sha256": digest,
                "is_direct": False,
                "requested": True,
            }
        ],
        "package_count": 1,
        "wheel_bytes_downloaded_and_verified": False,
        "evidence_sha256": "a" * 64,
    }
    audit = {
        "schema": "myagent.comfyui-resolution-closure-audit.v1",
        "input_evidence_sha256": evidence["evidence_sha256"],
        "package_count": 1,
        "root_packages": ["demo-package"],
        "dependency_edges": [],
        "dependency_closure_complete": True,
        "wheel_bytes_downloaded_and_verified": False,
        "runtime_installable": False,
        "audited_at": "2026-12-18T00:00:00+00:00",
    }
    audit["audit_fingerprint"] = _fingerprint(audit, "audit_fingerprint")
    return evidence, audit, payload, filename, wheel_url, digest


VersionInfo = namedtuple("VersionInfo", "major minor micro releaselevel serial")


class ComfyUIWheelhouseAcquirerTests(unittest.IsolatedAsyncioTestCase):
    def test_request_timeout_accepts_slow_wheel_transfers(self):
        self.assertEqual(ComfyUIWheelhouseAcquirer()._timeout, 300.0)
        self.assertEqual(
            ComfyUIWheelhouseAcquirer(timeout_seconds=300)._timeout,
            300.0,
        )
        self.assertEqual(
            ComfyUIWheelhouseAcquirer(timeout_seconds=600)._timeout,
            600.0,
        )

    def test_request_timeout_rejects_invalid_values(self):
        for value in (0, -1, 601, True, "300"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                ComfyUIWheelhouseAcquirer(timeout_seconds=value)

    def _host_patches(self):
        return (
            patch(
                "agent.inference.comfyui_wheelhouse_acquisition.sys.platform", "darwin"
            ),
            patch(
                "agent.inference.comfyui_wheelhouse_acquisition.sys.version_info",
                VersionInfo(3, 13, 1, "final", 0),
            ),
            patch(
                "agent.inference.comfyui_wheelhouse_acquisition.platform.machine",
                return_value="arm64",
            ),
            patch(
                "agent.inference.comfyui_wheelhouse_acquisition.platform.mac_ver",
                return_value=("15.0", ("", "", ""), ""),
            ),
            patch(
                "agent.inference.comfyui_wheelhouse_acquisition.platform.python_implementation",
                return_value="CPython",
            ),
            patch(
                "agent.inference.comfyui_wheelhouse_acquisition.platform.python_version",
                return_value="3.13.1",
            ),
            patch(
                "agent.inference.comfyui_wheelhouse_acquisition.sysconfig.get_config_var",
                return_value="cpython-313-darwin",
            ),
        )

    def _write_inputs(self, root: Path, evidence, audit):
        evidence_path = root / "resolution-evidence.json"
        audit_path = root / "closure-audit.json"
        evidence_path.write_text(json.dumps(evidence), encoding="utf-8")
        audit_path.write_text(json.dumps(audit), encoding="utf-8")
        return evidence_path, audit_path

    async def test_downloads_and_verifies_wheel_bytes_without_install_authority(self):
        evidence, audit, payload, filename, wheel_url, digest = _fixtures()
        metadata_url = "https://pypi.org/pypi/demo-package/1.0.0/json"

        def handler(request):
            if str(request.url) == metadata_url:
                return httpx.Response(
                    200,
                    json={
                        "urls": [
                            {
                                "filename": filename,
                                "packagetype": "bdist_wheel",
                                "yanked": False,
                                "url": wheel_url,
                                "digests": {"sha256": digest},
                                "size": len(payload),
                            }
                        ]
                    },
                )
            if str(request.url) == wheel_url:
                return httpx.Response(200, stream=_MockAsyncStream(payload))
            raise AssertionError(f"unexpected URL: {request.url}")

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            follow_redirects=False,
            trust_env=False,
        )
        self.addAsyncCleanup(client.aclose)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence_path, audit_path = self._write_inputs(root, evidence, audit)
            patches = self._host_patches()
            with (
                patches[0],
                patches[1],
                patches[2],
                patches[3],
                patches[4],
                patches[5],
                patches[6],
                patch(
                    "agent.inference.comfyui_wheelhouse_acquisition.audit_evidence",
                    return_value=audit,
                ),
            ):
                result = await ComfyUIWheelhouseAcquirer(client=client).acquire(
                    evidence_path,
                    audit_path,
                    destination_root=root / "store",
                    consent=True,
                )
            self.assertEqual(result["package_count"], 1)
            self.assertEqual(
                result["byte_verification_status"],
                "verified_against_pypi_release_metadata",
            )
            self.assertEqual(result["trust_status"], "pypi_release_metadata_only")
            self.assertFalse(result["publisher_identity_verified"])
            self.assertFalse(result["installable"])
            self.assertEqual(
                (Path(result["wheelhouse_path"]) / "wheels" / filename).read_bytes(),
                payload,
            )

    async def test_resumes_only_previously_verified_wheels(self):
        evidence, audit, first_payload, first_filename, first_url, first_digest = (
            _fixtures()
        )
        second_payload = b"second-wheel-bytes"
        second_filename = "second_package-1.0.0-py3-none-any.whl"
        second_url = "https://files.pythonhosted.org/packages/test/" + second_filename
        second_digest = hashlib.sha256(second_payload).hexdigest()
        evidence["packages"].append(
            {
                "project": "second-package",
                "version": "1.0.0",
                "filename": second_filename,
                "url": second_url,
                "sha256": second_digest,
                "is_direct": False,
                "requested": False,
            }
        )
        evidence["package_count"] = 2
        audit["package_count"] = 2
        audit["root_packages"] = ["demo-package"]
        audit["audit_fingerprint"] = _fingerprint(audit, "audit_fingerprint")
        metadata = {
            "https://pypi.org/pypi/demo-package/1.0.0/json": (
                first_filename,
                first_url,
                first_digest,
                len(first_payload),
            ),
            "https://pypi.org/pypi/second-package/1.0.0/json": (
                second_filename,
                second_url,
                second_digest,
                len(second_payload),
            ),
        }
        payloads = {first_url: first_payload, second_url: second_payload}
        wheel_downloads = {first_url: 0, second_url: 0}

        def handler(request):
            request_url = str(request.url)
            if request_url in metadata:
                filename, url, digest, size = metadata[request_url]
                return httpx.Response(
                    200,
                    json={
                        "urls": [
                            {
                                "filename": filename,
                                "packagetype": "bdist_wheel",
                                "yanked": False,
                                "url": url,
                                "digests": {"sha256": digest},
                                "size": size,
                            }
                        ]
                    },
                )
            if request_url in payloads:
                wheel_downloads[request_url] += 1
                return httpx.Response(
                    200, stream=_MockAsyncStream(payloads[request_url])
                )
            raise AssertionError(f"unexpected URL: {request.url}")

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler),
            follow_redirects=False,
            trust_env=False,
        )
        self.addAsyncCleanup(client.aclose)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence_path, audit_path = self._write_inputs(root, evidence, audit)
            patches = self._host_patches()
            stop_after_first = {"value": False}

            def cancel_after_first(event):
                if event["stage"] == "wheel_verified":
                    stop_after_first["value"] = True

            with (
                patches[0],
                patches[1],
                patches[2],
                patches[3],
                patches[4],
                patches[5],
                patches[6],
                patch(
                    "agent.inference.comfyui_wheelhouse_acquisition.audit_evidence",
                    return_value=audit,
                ),
                self.assertRaisesRegex(
                    ComfyUIWheelhouseAcquisitionError, "ACQUISITION_CANCELLED"
                ),
            ):
                await ComfyUIWheelhouseAcquirer(client=client).acquire(
                    evidence_path,
                    audit_path,
                    destination_root=root / "store",
                    consent=True,
                    progress_callback=cancel_after_first,
                    cancelled=lambda: stop_after_first["value"],
                )

            partial_wheel = next(
                (root / "store").glob(
                    ".comfyui-wheelhouse-*.partial/wheels/" + first_filename
                )
            )
            self.assertEqual(partial_wheel.read_bytes(), first_payload)
            self.assertEqual(wheel_downloads[first_url], 1)
            self.assertEqual(wheel_downloads[second_url], 0)

            reused_events = []
            with (
                patches[0],
                patches[1],
                patches[2],
                patches[3],
                patches[4],
                patches[5],
                patches[6],
                patch(
                    "agent.inference.comfyui_wheelhouse_acquisition.audit_evidence",
                    return_value=audit,
                ),
            ):
                result = await ComfyUIWheelhouseAcquirer(client=client).acquire(
                    evidence_path,
                    audit_path,
                    destination_root=root / "store",
                    consent=True,
                    progress_callback=reused_events.append,
                )

            self.assertEqual(result["package_count"], 2)
            self.assertIn("wheel_reused", [event["stage"] for event in reused_events])
            self.assertEqual(wheel_downloads[first_url], 1)
            self.assertEqual(wheel_downloads[second_url], 1)
            self.assertEqual(
                (
                    Path(result["wheelhouse_path"]) / "wheels" / first_filename
                ).read_bytes(),
                first_payload,
            )
            self.assertEqual(
                (
                    Path(result["wheelhouse_path"]) / "wheels" / second_filename
                ).read_bytes(),
                second_payload,
            )

    async def test_rejects_digest_mismatch_and_removes_partial_wheel(self):
        evidence, audit, payload, filename, wheel_url, digest = _fixtures()
        metadata_url = "https://pypi.org/pypi/demo-package/1.0.0/json"

        def handler(request):
            if str(request.url) == metadata_url:
                return httpx.Response(
                    200,
                    json={
                        "urls": [
                            {
                                "filename": filename,
                                "packagetype": "bdist_wheel",
                                "yanked": False,
                                "url": wheel_url,
                                "digests": {"sha256": digest},
                                "size": len(payload),
                            }
                        ]
                    },
                )
            return httpx.Response(200, stream=_MockAsyncStream(b"tampered!!!"))

        client = httpx.AsyncClient(
            transport=httpx.MockTransport(handler), trust_env=False
        )
        self.addAsyncCleanup(client.aclose)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence_path, audit_path = self._write_inputs(root, evidence, audit)
            patches = self._host_patches()
            with (
                patches[0],
                patches[1],
                patches[2],
                patches[3],
                patches[4],
                patches[5],
                patches[6],
                patch(
                    "agent.inference.comfyui_wheelhouse_acquisition.audit_evidence",
                    return_value=audit,
                ),
                self.assertRaisesRegex(
                    ComfyUIWheelhouseAcquisitionError, "DIGEST_MISMATCH"
                ),
            ):
                await ComfyUIWheelhouseAcquirer(client=client).acquire(
                    evidence_path,
                    audit_path,
                    destination_root=root / "store",
                    consent=True,
                )
            partial_dirs = list((root / "store").glob(".comfyui-wheelhouse-*.partial"))
            self.assertEqual(len(partial_dirs), 1)
            wheel_dir = partial_dirs[0] / "wheels"
            self.assertEqual(list(wheel_dir.iterdir()), [])

    async def test_requires_consent_before_reading_or_creating_storage(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(
                ComfyUIWheelhouseAcquisitionError, "EXPLICIT_CONSENT_REQUIRED"
            ):
                await ComfyUIWheelhouseAcquirer().acquire(
                    root / "missing-evidence.json",
                    root / "missing-audit.json",
                    destination_root=root / "store",
                    consent=False,
                )
            self.assertFalse((root / "store").exists())

    async def test_rejects_audit_not_bound_to_the_exact_resolution(self):
        evidence, audit, _payload, _filename, _url, _digest = _fixtures()
        audit["input_evidence_sha256"] = "b" * 64
        audit["audit_fingerprint"] = _fingerprint(audit, "audit_fingerprint")
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence_path, audit_path = self._write_inputs(root, evidence, audit)
            patches = self._host_patches()
            with (
                patches[0],
                patches[1],
                patches[2],
                patches[3],
                patches[4],
                patches[5],
                patches[6],
                patch(
                    "agent.inference.comfyui_wheelhouse_acquisition.audit_evidence",
                    return_value=_fixtures()[1],
                ),
                self.assertRaisesRegex(
                    ComfyUIWheelhouseAcquisitionError, "AUDIT_EVIDENCE_MISMATCH"
                ),
            ):
                await ComfyUIWheelhouseAcquirer().acquire(
                    evidence_path,
                    audit_path,
                    destination_root=root / "store",
                    consent=True,
                )
            self.assertFalse((root / "store").exists())


if __name__ == "__main__":
    unittest.main()
