from __future__ import annotations

import hashlib
import unittest

from agent.inference.openvino_wheelhouse_contract import (
    OPENVINO_WHEELHOUSE_ROOTS,
    OpenVinoWheelhouseContract,
    OpenVinoWheelhouseContractError,
    OpenVinoWheelhousePackage,
)


def package(
    project: str,
    version: str,
    filename: str,
    *,
    requires_dist: list[str] | None = None,
    python_version: str = "3.14",
    url_host: str = "files.pythonhosted.org",
) -> OpenVinoWheelhousePackage:
    return OpenVinoWheelhousePackage.from_mapping({
        "project": project,
        "version": version,
        "filename": filename,
        "url": f"https://{url_host}/packages/aa/bb/{filename}",
        "size_bytes": 1024,
        "sha256": hashlib.sha256(filename.encode()).hexdigest(),
        "requires_python": f">={python_version}",
        "requires_dist": requires_dist or [],
    })


def root_packages(*, python_version: str = "3.14") -> tuple[OpenVinoWheelhousePackage, ...]:
    compact = python_version.replace(".", "")
    return (
        package(
            "openvino",
            OPENVINO_WHEELHOUSE_ROOTS["openvino"],
            f"openvino-2026.4.1-22982-cp{compact}-cp{compact}-macosx_11_0_arm64.whl",
            python_version=python_version,
        ),
        package(
            "openvino-tokenizers",
            OPENVINO_WHEELHOUSE_ROOTS["openvino-tokenizers"],
            "openvino_tokenizers-2026.4.1.0-py3-none-macosx_11_0_arm64.whl",
            python_version=python_version,
        ),
        package(
            "openvino-genai",
            OPENVINO_WHEELHOUSE_ROOTS["openvino-genai"],
            f"openvino_genai-2026.4.1.0-2636-cp{compact}-cp{compact}-macosx_11_0_arm64.whl",
            python_version=python_version,
        ),
    )


class OpenVinoWheelhouseContractTests(unittest.TestCase):
    def test_validates_exact_roots_and_emits_non_installable_fingerprint(self):
        contract = OpenVinoWheelhouseContract.validate(
            python_version="3.14", packages=root_packages()
        )
        result = contract.to_dict()
        self.assertTrue(result["dependency_closure_complete"])
        self.assertFalse(result["installable"])
        self.assertEqual(result["trust_status"], "pypi_release_metadata_only")
        self.assertEqual(len(result["wheelhouse_fingerprint"]), 64)
        self.assertEqual(
            [item["project"] for item in result["packages"]],
            ["openvino", "openvino-genai", "openvino-tokenizers"],
        )

    def test_accepts_package_without_published_python_requirement(self):
        roots = list(root_packages())
        roots[0] = package(
            "openvino",
            OPENVINO_WHEELHOUSE_ROOTS["openvino"],
            "openvino-2026.4.1-22982-cp314-cp314-macosx_11_0_arm64.whl",
            requires_dist=["openvino-telemetry==2026.5.0"],
        )
        telemetry = OpenVinoWheelhousePackage.from_mapping({
            "project": "openvino-telemetry",
            "version": "2026.5.0",
            "filename": "openvino_telemetry-2026.5.0-py3-none-any.whl",
            "url": (
                "https://files.pythonhosted.org/packages/aa/bb/"
                "openvino_telemetry-2026.5.0-py3-none-any.whl"
            ),
            "size_bytes": 1024,
            "sha256": hashlib.sha256(
                b"openvino_telemetry-2026.5.0-py3-none-any.whl"
            ).hexdigest(),
            "requires_python": None,
            "requires_dist": [],
        })

        contract = OpenVinoWheelhouseContract.validate(
            python_version="3.14", packages=(*roots, telemetry)
        )

        telemetry_document = next(
            item for item in contract.to_dict()["packages"]
            if item["project"] == "openvino-telemetry"
        )
        self.assertIsNone(telemetry_document["requires_python"])
        self.assertEqual(telemetry_document["requires_dist"], [])

    def test_ignores_requirements_guarded_by_inactive_extras(self):
        roots = list(root_packages())
        roots[1] = package(
            "openvino-tokenizers",
            OPENVINO_WHEELHOUSE_ROOTS["openvino-tokenizers"],
            "openvino_tokenizers-2026.4.1.0-py3-none-macosx_11_0_arm64.whl",
            requires_dist=[
                "openvino~=2026.4.1.dev",
                "transformers[sentencepiece]>=4.36.0; extra == 'transformers'",
                "tiktoken>=0.3.0; extra == 'transformers'",
            ],
        )
        roots[2] = package(
            "openvino-genai",
            OPENVINO_WHEELHOUSE_ROOTS["openvino-genai"],
            "openvino_genai-2026.4.1.0-2636-cp314-cp314-macosx_11_0_arm64.whl",
            requires_dist=[
                "pytest>=6.0; extra == 'testing'",
            ],
        )

        contract = OpenVinoWheelhouseContract.validate(
            python_version="3.14", packages=tuple(roots)
        )
        self.assertTrue(contract.dependency_closure_complete)
        self.assertEqual(len(contract.packages), 3)

    def test_resolves_transitive_graph_and_rejects_unreferenced_packages(self):
        roots = list(root_packages())
        roots[0] = package(
            "openvino",
            OPENVINO_WHEELHOUSE_ROOTS["openvino"],
            "openvino-2026.4.1-22982-cp314-cp314-macosx_11_0_arm64.whl",
            requires_dist=["example-dep>=1.0,<2"],
        )
        dependency = package(
            "example-dep", "1.5",
            "example_dep-1.5-py3-none-any.whl",
        )
        contract = OpenVinoWheelhouseContract.validate(
            python_version="3.14", packages=(*roots, dependency)
        )
        self.assertEqual(len(contract.packages), 4)

        with self.assertRaisesRegex(
            OpenVinoWheelhouseContractError, "unreferenced_package"
        ):
            OpenVinoWheelhouseContract.validate(
                python_version="3.14",
                packages=(*root_packages(), dependency),
            )

    def test_rejects_missing_dependency_and_version_conflict(self):
        roots = list(root_packages())
        roots[0] = package(
            "openvino",
            OPENVINO_WHEELHOUSE_ROOTS["openvino"],
            "openvino-2026.4.1-22982-cp314-cp314-macosx_11_0_arm64.whl",
            requires_dist=["example-dep>=2"],
        )
        with self.assertRaisesRegex(OpenVinoWheelhouseContractError, "dependency_missing"):
            OpenVinoWheelhouseContract.validate(
                python_version="3.14", packages=tuple(roots)
            )

        dependency = package("example-dep", "1.5", "example_dep-1.5-py3-none-any.whl")
        with self.assertRaisesRegex(
            OpenVinoWheelhouseContractError, "dependency_version_mismatch"
        ):
            OpenVinoWheelhouseContract.validate(
                python_version="3.14", packages=(*roots, dependency)
            )

    def test_rejects_wrong_python_abi_and_target(self):
        with self.assertRaisesRegex(OpenVinoWheelhouseContractError, "wheel_tag_incompatible"):
            OpenVinoWheelhouseContract.validate(
                python_version="3.14", packages=root_packages(python_version="3.13")
            )
        with self.assertRaisesRegex(OpenVinoWheelhouseContractError, "python_version_unsupported"):
            OpenVinoWheelhouseContract.validate(
                python_version="3.10", packages=root_packages()
            )

    def test_rejects_untrusted_artifact_origin(self):
        with self.assertRaisesRegex(
            OpenVinoWheelhouseContractError, "artifact_identity_invalid"
        ):
            package(
                "example-dep", "1.0", "example_dep-1.0-py3-none-any.whl",
                url_host="attacker.example",
            )

    def test_fingerprint_is_independent_of_input_order(self):
        packages = root_packages()
        first = OpenVinoWheelhouseContract.validate(
            python_version="3.14", packages=packages
        )
        second = OpenVinoWheelhouseContract.validate(
            python_version="3.14", packages=tuple(reversed(packages))
        )
        self.assertEqual(first.wheelhouse_fingerprint, second.wheelhouse_fingerprint)


if __name__ == "__main__":
    unittest.main()
