import unittest

from agent.inference.mlx_lm_wheelhouse_contract import (
    MlxLmWheelhouseContract,
    MlxLmWheelhouseContractError,
    MlxLmWheelhousePackage,
)


def package(
    project: str,
    version: str,
    filename: str,
    *,
    requires_dist: tuple[str, ...] = (),
    requires_python: str = ">=3.10",
) -> MlxLmWheelhousePackage:
    return MlxLmWheelhousePackage(
        project=project,
        version=version,
        filename=filename,
        url=f"https://files.pythonhosted.org/packages/aa/bb/{filename}",
        size_bytes=1024,
        sha256="a" * 64,
        requires_python=requires_python,
        requires_dist=requires_dist,
    )


class MlxLmWheelhouseContractTests(unittest.TestCase):
    def test_accepts_complete_cpython_314_metal_dependency_closure(self):
        packages = (
            package(
                "mlx-lm",
                "0.32.2",
                "mlx_lm-0.32.2-py3-none-any.whl",
                requires_dist=("mlx>=0.32.2; platform_system == 'Darwin'",),
                requires_python=">=3.11",
            ),
            package(
                "mlx",
                "0.32.5",
                "mlx-0.32.5-cp314-cp314-macosx_14_0_arm64.whl",
            ),
        )

        contract = MlxLmWheelhouseContract.validate(
            python_version="3.14",
            packages=packages,
        )

        self.assertTrue(contract.dependency_closure_complete)
        self.assertEqual(
            contract.to_dict()["target"],
            {"os": "darwin", "architecture": "arm64", "backend": "metal"},
        )
        self.assertEqual(
            {item.project for item in contract.packages},
            {"mlx-lm", "mlx"},
        )

    def test_rejects_missing_active_dependency(self):
        packages = (
            package(
                "mlx-lm",
                "0.32.2",
                "mlx_lm-0.32.2-py3-none-any.whl",
                requires_dist=("mlx>=0.32.2; platform_system == 'Darwin'",),
            ),
        )

        with self.assertRaisesRegex(
            MlxLmWheelhouseContractError,
            "wheelhouse_dependency_missing",
        ):
            MlxLmWheelhouseContract.validate(
                python_version="3.14",
                packages=packages,
            )

    def test_rejects_incompatible_native_wheel_tag(self):
        packages = (
            package(
                "mlx-lm",
                "0.32.2",
                "mlx_lm-0.32.2-py3-none-any.whl",
                requires_dist=("mlx>=0.32.2; platform_system == 'Darwin'",),
            ),
            package(
                "mlx",
                "0.32.5",
                "mlx-0.32.5-cp313-cp313-macosx_14_0_arm64.whl",
            ),
        )

        with self.assertRaisesRegex(
            MlxLmWheelhouseContractError,
            "wheelhouse_wheel_tag_incompatible",
        ):
            MlxLmWheelhouseContract.validate(
                python_version="3.14",
                packages=packages,
            )

    def test_rejects_wrong_pinned_root_version(self):
        packages = (
            package(
                "mlx-lm",
                "0.32.1",
                "mlx_lm-0.32.1-py3-none-any.whl",
            ),
        )

        with self.assertRaisesRegex(
            MlxLmWheelhouseContractError,
            "wheelhouse_root_package_missing_or_mismatched",
        ):
            MlxLmWheelhouseContract.validate(
                python_version="3.14",
                packages=packages,
            )


if __name__ == "__main__":
    unittest.main()
