from __future__ import annotations

import copy
import hashlib
import json
import unittest

from packaging.markers import default_environment

from scripts import audit_comfyui_macos_resolution as audit

HOST = {
    "os": "darwin",
    "architecture": "arm64",
    "python_implementation": "cpython",
    "python_version": "3.13",
    "python_full_version": "3.13.18",
    "python_soabi": "cpython-313-darwin",
    "macos_version": "27.2.1",
    "packaging_version": audit.PACKAGING_VERSION,
    "pip_version": "pip 25.0 from /test/venv",
}


def _marker_environment() -> dict[str, str]:
    value = default_environment()
    value.update(
        {
            "implementation_name": "cpython",
            "implementation_version": "3.13.18",
            "python_full_version": "3.13.18",
            "python_version": "3.13",
            "sys_platform": "darwin",
            "platform_system": "Darwin",
            "platform_machine": "arm64",
            "os_name": "posix",
        }
    )
    return value


def _root_version(raw: str) -> str:
    requirement = audit.Requirement(raw)
    exact = [
        item.version
        for item in requirement.specifier
        if item.operator in {"==", "==="} and "*" not in item.version
    ]
    if exact:
        return exact[0]
    lower_bounds = [
        item.version for item in requirement.specifier if item.operator in {">=", ">"}
    ]
    return max(lower_bounds, key=audit.Version) if lower_bounds else "1.0"


def _wheel(name: str, version: str = "1.0") -> dict:
    filename = f"{name.replace('-', '_')}-{version}-py3-none-any.whl"
    return {
        "project": name,
        "version": version,
        "filename": filename,
        "url": f"https://files.pythonhosted.org/packages/aa/{filename}",
        "sha256": "a" * 64,
        "is_direct": False,
        "requested": True,
        "requires_python": ">=3.10",
        "requires_dist": [],
    }


def _seal(evidence: dict) -> dict:
    value = copy.deepcopy(evidence)
    value.pop("evidence_sha256", None)
    canonical = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    value["evidence_sha256"] = hashlib.sha256(canonical).hexdigest()
    return value


def _evidence() -> dict:
    roots = list(audit.EXPECTED_ROOTS)
    requirements = [audit.Requirement(item) for item in roots]
    packages = [
        _wheel(audit.canonicalize_name(item.name), _root_version(raw))
        for raw, item in zip(roots, requirements, strict=True)
    ]
    packages[0]["requires_dist"] = [
        "transitive-lib[feature]>=1; python_version >= '3.12'"
    ]
    transitive = _wheel("transitive-lib")
    transitive["requested"] = False
    transitive["requires_dist"] = ["leaf-lib>=1; extra == 'feature'"]
    leaf = _wheel("leaf-lib")
    leaf["requested"] = False
    packages.extend([transitive, leaf])
    return _seal(
        {
            "schema": "myagent.comfyui-target-host-resolution-evidence.v1",
            "runtime_id": "comfyui",
            "source": {
                "repository": "Comfy-Org/ComfyUI",
                "version": "0.46.4",
                "commit": audit.COMFYUI_COMMIT,
                "requirements_path": "requirements.txt",
                "requirements_sha256": audit.REQUIREMENTS_SHA256,
                "root_requirements": roots,
                "root_count": len(roots),
            },
            "target": HOST,
            "profile": "stable-pypi",
            "index_policy": {
                "primary_index": "https://pypi.org/simple",
                "allowed_wheel_host": "files.pythonhosted.org",
                "extra_indexes": [],
                "fallback": False,
            },
            "resolver": {
                "marker_environment": _marker_environment(),
                "ordered_supported_tags": ["py3-none-any"],
                "binary_only": True,
                "source_builds_allowed": False,
                "downloaded_packages_executed": False,
                "network_used_for_resolution": True,
            },
            "packages": packages,
            "package_count": len(packages),
            "pip_resolution_completed": True,
        }
    )


class ComfyUIResolutionAuditTests(unittest.TestCase):
    def _audit(self, evidence: dict) -> dict:
        return audit.audit_evidence(
            evidence,
            actual_host=HOST,
            marker_env=_marker_environment(),
            supported_tags={"py3-none-any"},
        )

    def test_audits_complete_transitive_closure_and_extra_markers(self):
        result = self._audit(_evidence())
        self.assertTrue(result["dependency_closure_complete"])
        self.assertEqual(result["package_count"], 30)
        self.assertEqual(
            result["dependency_edges"],
            [
                {"from": "comfyui-frontend-package", "to": "transitive-lib"},
                {"from": "transitive-lib", "to": "leaf-lib"},
            ],
        )
        self.assertFalse(result["wheel_bytes_downloaded_and_verified"])
        self.assertFalse(result["runtime_installable"])

    def test_rejects_missing_transitive_dependency(self):
        evidence = _evidence()
        evidence["packages"] = [
            item for item in evidence["packages"] if item["project"] != "leaf-lib"
        ]
        evidence["package_count"] = len(evidence["packages"])
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_DEPENDENCY_CLOSURE_INCOMPLETE",
        ):
            self._audit(_seal(evidence))

    def test_rejects_unreachable_orphan_package(self):
        evidence = _evidence()
        orphan = _wheel("orphan-lib")
        orphan["requested"] = False
        evidence["packages"].append(orphan)
        evidence["package_count"] = len(evidence["packages"])
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_DEPENDENCY_GRAPH_ORPHAN_PACKAGE",
        ):
            self._audit(_seal(evidence))

    def test_rejects_direct_root_set_mismatch(self):
        evidence = _evidence()
        evidence["packages"][0]["requested"] = False
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_DIRECT_ROOT_SET_MISMATCH",
        ):
            self._audit(_seal(evidence))

    def test_rejects_direct_url_artifact_flag(self):
        evidence = _evidence()
        evidence["packages"][0]["is_direct"] = True
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_DIRECT_URL_ARTIFACT_REJECTED",
        ):
            self._audit(_seal(evidence))

    def test_rejects_modified_pinned_root_list_even_with_new_fingerprint(self):
        evidence = _evidence()
        evidence["source"]["root_requirements"][0] = "different-package"
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_PINNED_SOURCE_IDENTITY_MISMATCH",
        ):
            self._audit(_seal(evidence))

    def test_rejects_evidence_fingerprint_tampering(self):
        evidence = _evidence()
        evidence["packages"][0]["version"] = "2.0"
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_RESOLUTION_FINGERPRINT_MISMATCH",
        ):
            self._audit(evidence)

    def test_rejects_target_substitution(self):
        evidence = _evidence()
        evidence["target"]["python_version"] = "3.12"
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_RESOLUTION_TARGET_MISMATCH",
        ):
            self._audit(_seal(evidence))

    def test_rejects_python_abi_substitution(self):
        evidence = _evidence()
        evidence["target"]["python_soabi"] = "cpython-312-darwin"
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_RESOLUTION_TARGET_MISMATCH",
        ):
            self._audit(_seal(evidence))

    def test_rejects_missing_wheel_tag_compatibility(self):
        evidence = _evidence()
        evidence["resolver"]["ordered_supported_tags"] = ["cp313-cp313-win_amd64"]
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_RESOLUTION_TAGS_MISMATCH",
        ):
            self._audit(_seal(evidence))

    def test_rejects_direct_url_dependency_metadata(self):
        evidence = _evidence()
        evidence["packages"][0]["requires_dist"] = [
            "unsafe-lib @ https://example.invalid/unsafe.whl"
        ]
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_DIRECT_URL_DEPENDENCY_REJECTED",
        ):
            self._audit(_seal(evidence))

    def test_rejects_malformed_resolver_section(self):
        evidence = _evidence()
        evidence["resolver"] = []
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_RESOLUTION_POLICY_INVALID",
        ):
            self._audit(_seal(evidence))

    def test_rejects_non_pypi_artifact_host(self):
        evidence = _evidence()
        evidence["packages"][0]["url"] = (
            "https://example.invalid/packages/" + evidence["packages"][0]["filename"]
        )
        with self.assertRaisesRegex(
            audit.ComfyUIResolutionAuditError,
            "COMFYUI_RESOLUTION_ARTIFACT_IDENTITY_INVALID",
        ):
            self._audit(_seal(evidence))


if __name__ == "__main__":
    unittest.main()
