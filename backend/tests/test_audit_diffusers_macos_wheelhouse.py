from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from scripts.audit_diffusers_macos_wheelhouse import (
    DiffusersWheelhouseAuditError,
    _dependency_relationships,
    _inspect_native_binary,
    _inspect_native_payloads,
    _license_inventory,
    _otool_list_values,
    _otool_rpaths,
    _resolve_native_dependency,
    _safe_member,
    _validate_audit_host,
    audit,
)


class DiffusersWheelhouseAuditTests(unittest.TestCase):
    def _fixture(self, root: Path) -> tuple[Path, Path, Path]:
        wheel_name = "demo_pkg-1.0-py3-none-any.whl"
        wheel_path = root / wheel_name
        metadata = (
            "Metadata-Version: 2.3\n"
            "Name: demo-pkg\n"
            "Version: 1.0\n"
            "Requires-Python: >=3.11\n"
            "License: MIT\n"
            "Classifier: License :: OSI Approved :: MIT License\n"
            "\n"
        )
        with ZipFile(wheel_path, "w") as wheel:
            wheel.writestr("demo_pkg-1.0.dist-info/METADATA", metadata)
            wheel.writestr(
                "demo_pkg-1.0.dist-info/licenses/LICENSE",
                "MIT License\nPermission is hereby granted...\n",
            )
        wheel_bytes = wheel_path.read_bytes()
        wheel_digest = hashlib.sha256(wheel_bytes).hexdigest()
        archive_path = root / "diffusers-macos-arm64-cp314-wheelhouse.zip"
        with ZipFile(archive_path, "w") as archive:
            archive.write(wheel_path, f"wheelhouse/{wheel_name}")
        archive_bytes = archive_path.read_bytes()
        archive_digest = hashlib.sha256(archive_bytes).hexdigest()
        url = f"https://files.pythonhosted.org/packages/aa/{wheel_name}"
        audit_doc = {
            "schema": "myagent.diffusers-macos-arm64-cp314-wheelhouse-audit.v1",
            "runtime_id": "diffusers",
            "target": {
                "os": "darwin",
                "architecture": "arm64",
                "backend": "metal",
                "python_implementation": "cpython",
                "python_version": "3.14",
                "python_full_version": "3.14.6",
                "macos_version": "27.2.1",
            },
            "archive": {
                "filename": archive_path.name,
                "size_bytes": len(archive_bytes),
                "sha256": archive_digest,
            },
            "root_requirements": ["demo-pkg==1.0"],
            "packages": [{
                "project": "demo-pkg",
                "version": "1.0",
                "filename": wheel_name,
                "url": url,
                "sha256": wheel_digest,
                "size_bytes": len(wheel_bytes),
                "requires_python": ">=3.11",
                "requires_dist": [],
            }],
            "package_count": 1,
            "wheelhouse_size_bytes": len(wheel_bytes),
        }
        resolver_doc = {
            "version": "1",
            "install": [{
                "is_direct": False,
                "is_yanked": False,
                "metadata": {
                    "name": "demo-pkg",
                    "version": "1.0",
                    "requires_python": ">=3.11",
                    "requires_dist": [],
                },
                "download_info": {
                    "url": url,
                    "archive_info": {"hashes": {"sha256": wheel_digest}},
                },
            }],
        }
        audit_path = root / "wheelhouse-audit.json"
        resolver_path = root / "pip-resolution-report.json"
        audit_path.write_text(json.dumps(audit_doc), encoding="utf-8")
        resolver_path.write_text(json.dumps(resolver_doc), encoding="utf-8")
        wheel_path.unlink()
        return archive_path, audit_path, resolver_path

    def test_builds_spdx_and_license_inventory_without_native_code(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, resolver = self._fixture(root)
            output = root / "audit-output"
            result = audit(archive, audit_doc, resolver, output)
            self.assertEqual(result["package_count"], 1)
            self.assertTrue(result["target_host_verified"])
            self.assertEqual(result["target"]["os"], "darwin")
            saved_report = json.loads((output / "supply-chain-audit.json").read_text())
            self.assertEqual(saved_report["target"], result["target"])
            self.assertEqual(result["native_review_status"], "no_macho_payload_detected")
            self.assertEqual(result["license_review_status"], "manual_review_required")
            sbom = json.loads((output / "diffusers-wheelhouse.spdx.json").read_text())
            self.assertEqual(sbom["spdxVersion"], "SPDX-2.3")
            self.assertTrue(result["dependency_graph_complete"])
            self.assertEqual(result["dependency_relationship_count"], 0)
            package = sbom["packages"][0]
            self.assertEqual(package["licenseDeclared"], "NOASSERTION")
            comment = json.loads(package["comment"])
            self.assertEqual(len(comment["license_files"]), 1)
            self.assertEqual(comment["license_metadata"]["license"], "MIT")


    def test_accepts_exact_macos_arm64_cpython_target_host(self) -> None:
        host = {
            "os": "darwin",
            "architecture": "arm64",
            "backend": "metal",
            "python_implementation": "cpython",
            "python_version": "3.14",
            "python_full_version": "3.14.6",
            "macos_version": "27.2.1",
        }
        _validate_audit_host(
            host,
            actual_host={key: value for key, value in host.items() if key != "backend"},
        )

    def test_rejects_audit_host_marker_environment_mismatch(self) -> None:
        target = {
            "os": "darwin",
            "architecture": "arm64",
            "backend": "metal",
            "python_implementation": "cpython",
            "python_version": "3.14",
            "python_full_version": "3.14.6",
            "macos_version": "27.2.1",
        }
        actual_host = {
            key: value for key, value in target.items() if key != "backend"
        }
        actual_host["os"] = "linux"
        with self.assertRaisesRegex(
            DiffusersWheelhouseAuditError,
            "wheelhouse_audit_host_mismatch",
        ):
            _validate_audit_host(target, actual_host=actual_host)

    def test_rejects_python_patch_below_builder_minimum(self) -> None:
        target = {
            "os": "darwin",
            "architecture": "arm64",
            "backend": "metal",
            "python_implementation": "cpython",
            "python_version": "3.14",
            "python_full_version": "3.14.5",
            "macos_version": "27.2.1",
        }
        actual_host = {
            key: value for key, value in target.items() if key != "backend"
        }
        with self.assertRaisesRegex(
            DiffusersWheelhouseAuditError,
            "wheelhouse_audit_host_mismatch",
        ):
            _validate_audit_host(target, actual_host=actual_host)

    def test_builds_active_dependency_edges_and_propagates_requested_extras(self) -> None:
        packages = {
            "root": {
                "version": "1.0",
                "requires_dist": ["child[fast]>=2"],
            },
            "child": {
                "version": "2.1",
                "requires_dist": ["fastlib>=1; extra == 'fast'"],
            },
            "fastlib": {
                "version": "1.4",
                "requires_dist": [],
            },
        }
        edges, roots = _dependency_relationships(packages, ["root==1.0"])
        self.assertEqual(roots, {"root"})
        self.assertEqual(
            edges,
            [("child", "fastlib"), ("root", "child")],
        )

    def test_rejects_missing_active_dependency(self) -> None:
        packages = {
            "root": {
                "version": "1.0",
                "requires_dist": ["missing-dependency>=1"],
            },
        }
        with self.assertRaisesRegex(
            DiffusersWheelhouseAuditError,
            "wheelhouse_dependency_closure_incomplete",
        ):
            _dependency_relationships(packages, ["root==1.0"])

    def test_rejects_orphan_package_outside_resolved_dependency_graph(self) -> None:
        packages = {
            "root": {"version": "1.0", "requires_dist": []},
            "orphan": {"version": "1.0", "requires_dist": []},
        }
        with self.assertRaisesRegex(
            DiffusersWheelhouseAuditError,
            "wheelhouse_dependency_graph_orphan_package",
        ):
            _dependency_relationships(packages, ["root==1.0"])

    def test_rejects_dependency_version_outside_declared_specifier(self) -> None:
        packages = {
            "root": {
                "version": "1.0",
                "requires_dist": ["child>=2"],
            },
            "child": {"version": "1.5", "requires_dist": []},
        }
        with self.assertRaisesRegex(
            DiffusersWheelhouseAuditError,
            "wheelhouse_dependency_closure_incomplete",
        ):
            _dependency_relationships(packages, ["root==1.0"])

    def test_accepts_pytorch_sized_license_inventory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wheel_path = Path(directory) / "torch-2.15.0.whl"
            dist_info = "torch-2.15.0.dist-info"
            with ZipFile(wheel_path, "w") as wheel:
                for index in range(61):
                    wheel.writestr(
                        f"{dist_info}/licenses/NOTICE-{index}.txt",
                        "notice",
                    )
            with ZipFile(wheel_path) as wheel:
                records, _ = _license_inventory(wheel, dist_info)
            self.assertEqual(len(records), 61)

    def test_license_file_count_limit_reports_wheel_and_counts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            wheel_path = Path(directory) / "license-heavy.whl"
            dist_info = "demo_pkg-1.0.dist-info"
            with ZipFile(wheel_path, "w") as wheel:
                for index in range(129):
                    wheel.writestr(
                        f"{dist_info}/licenses/NOTICE-{index}.txt",
                        "notice",
                    )
            with (
                ZipFile(wheel_path) as wheel,
                self.assertRaisesRegex(
                    DiffusersWheelhouseAuditError,
                    r"wheel_license_file_count_limit:demo_pkg-1\.0\.dist-info:129>128",
                ),
            ):
                _license_inventory(wheel, dist_info)

    def test_otool_dylib_install_id_is_not_reported_as_dependency(self) -> None:
        def run(command, **_kwargs):
            if command[1:3] == ["-L", "/tmp/libomp.dylib"]:
                return SimpleNamespace(
                    returncode=0,
                    stdout=(
                        "/tmp/libomp.dylib:\n"
                        "    /opt/llvm-openmp/lib/libomp.dylib (compatibility version 1.0.0, current version 1.0.0)\n"
                        "    /usr/lib/libSystem.B.dylib (compatibility version 1.0.0, current version 1.0.0)\n"
                    ),
                )
            if command[1:3] == ["-D", "/tmp/libomp.dylib"]:
                return SimpleNamespace(
                    returncode=0,
                    stdout="/tmp/libomp.dylib:\n    /opt/llvm-openmp/lib/libomp.dylib\n",
                )
            if command[1:3] == ["-l", "/tmp/libomp.dylib"]:
                return SimpleNamespace(returncode=0, stdout="/tmp/libomp.dylib:\n")
            if command[1:3] == ["-archs", "/tmp/libomp.dylib"]:
                return SimpleNamespace(returncode=0, stdout="arm64")
            raise AssertionError(command)

        with (
            patch("scripts.audit_diffusers_macos_wheelhouse.shutil.which", side_effect=lambda name: f"/usr/bin/{name}"),
            patch("scripts.audit_diffusers_macos_wheelhouse.subprocess.run", side_effect=run),
        ):
            result = _inspect_native_binary(Path("/tmp/libomp.dylib"))
        self.assertEqual(result["install_id"], "/opt/llvm-openmp/lib/libomp.dylib")
        self.assertEqual(result["dependencies"], ["/usr/lib/libSystem.B.dylib"])

    def test_otool_list_values_skips_universal_architecture_headers(self) -> None:
        output = (
            "binary:\\n"
            "    /usr/lib/libSystem.B.dylib (compatibility version 1.0.0, current version 1.0.0)\\n"
            "binary (architecture x86_64):\\n"
            "    /usr/lib/libSystem.B.dylib (compatibility version 1.0.0, current version 1.0.0)\\n"
            "binary (architecture arm64):\\n"
            "    /usr/lib/libSystem.B.dylib (compatibility version 1.0.0, current version 1.0.0)\\n"
        )
        self.assertEqual(
            _otool_list_values(output),
            ["/usr/lib/libSystem.B.dylib"] * 3,
        )

    def test_native_dependencies_resolve_independent_of_wheel_member_order(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            wheel_path = root / "demo.whl"
            extension_member = "PIL/_imaging.so"
            library_member = "PIL/.dylibs/libjpeg.dylib"
            with ZipFile(wheel_path, "w") as wheel:
                # The consumer intentionally precedes its linked library.
                wheel.writestr(extension_member, b"\\xfe\\xed\\xfa\\xcfextension")
                wheel.writestr(library_member, b"\\xfe\\xed\\xfa\\xcfdependency")
            with ZipFile(wheel_path) as wheel:
                native_files = [
                    ("demo.whl", extension_member, wheel_path, wheel.getinfo(extension_member)),
                    ("demo.whl", library_member, wheel_path, wheel.getinfo(library_member)),
                ]
                def inspect(path: Path) -> dict:
                    if path.name == "_imaging.so":
                        return {
                            "path": path.name, "status": "inspected",
                            "dependencies": ["@loader_path/.dylibs/libjpeg.dylib"],
                            "install_id": None, "rpaths": [], "architectures": ["arm64"],
                        }
                    return {
                        "path": path.name, "status": "inspected",
                        "dependencies": [], "install_id": "@rpath/libjpeg.dylib",
                        "rpaths": [], "architectures": ["arm64"],
                    }

                with patch(
                    "scripts.audit_diffusers_macos_wheelhouse._inspect_native_binary",
                    side_effect=inspect,
                ):
                    results, unresolved = _inspect_native_payloads(
                        native_files, root / "staging"
                    )

        self.assertEqual(unresolved, [])
        self.assertEqual(
            results[0]["dependency_resolution"],
            [{
                "dependency": "@loader_path/.dylibs/libjpeg.dylib",
                "status": "bundled",
                "resolved_member": library_member,
            }],
        )

    def test_otool_rpaths_extract_lc_rpath_values(self) -> None:
        output = (
            "binary:\n"
            "Load command 1\n"
            "          cmd LC_RPATH\n"
            "      cmdsize 32\n"
            "         path @loader_path (offset 12)\n"
            "Load command 2\n"
            "          cmd LC_RPATH\n"
            "      cmdsize 48\n"
            "         path @loader_path/../Frameworks (offset 12)\n"
        )
        self.assertEqual(
            _otool_rpaths(output),
            ["@loader_path", "@loader_path/../Frameworks"],
        )

    def test_resolves_loader_path_dependency_inside_wheel(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / "PIL" / "_imaging.so"
            library = root / "PIL" / ".dylibs" / "libjpeg.dylib"
            library.parent.mkdir(parents=True)
            binary.parent.mkdir(parents=True, exist_ok=True)
            binary.write_bytes(b"binary")
            library.write_bytes(b"library")
            result = _resolve_native_dependency(
                "@loader_path/.dylibs/libjpeg.dylib", binary, root, [],
            )
        self.assertEqual(result["status"], "bundled")
        self.assertEqual(result["resolved_member"], "PIL/.dylibs/libjpeg.dylib")

    def test_unresolved_absolute_native_dependency_is_retained(self) -> None:
        from scripts.audit_diffusers_macos_wheelhouse import _resolve_native_dependency

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / "torch" / "lib" / "libtorch.dylib"
            binary.parent.mkdir(parents=True)
            binary.write_bytes(b"binary")
            result = _resolve_native_dependency(
                "/opt/llvm-openmp/lib/libomp.dylib", binary, root, [],
            )
        self.assertEqual(result["status"], "unresolved")

    def test_resolves_rpath_dependency_inside_wheel(self) -> None:
        from scripts.audit_diffusers_macos_wheelhouse import _resolve_native_dependency

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / "torch" / "lib" / "libtorch_python.dylib"
            library = root / "torch" / "lib" / "libtorch_cpu.dylib"
            binary.parent.mkdir(parents=True)
            binary.write_bytes(b"binary")
            library.write_bytes(b"library")
            result = _resolve_native_dependency(
                "@rpath/libtorch_cpu.dylib", binary, root, ["@loader_path"],
            )
        self.assertEqual(result["status"], "bundled")
        self.assertEqual(result["resolved_member"], "torch/lib/libtorch_cpu.dylib")


    def test_rejects_builder_requirement_metadata_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, resolver = self._fixture(root)
            document = json.loads(audit_doc.read_text())
            document["packages"][0]["requires_dist"] = ["unreviewed-extra>=1"]
            audit_doc.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(
                DiffusersWheelhouseAuditError,
                "wheelhouse_resolver_mismatch",
            ):
                audit(archive, audit_doc, resolver, root / "audit-output")

    def test_rejects_archive_digest_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, resolver = self._fixture(root)
            document = json.loads(audit_doc.read_text())
            document["archive"]["sha256"] = "0" * 64
            audit_doc.write_text(json.dumps(document), encoding="utf-8")
            with self.assertRaisesRegex(
                DiffusersWheelhouseAuditError,
                "wheelhouse_archive_digest_mismatch",
            ):
                audit(archive, audit_doc, resolver, root / "audit-output")

    def test_enforces_aggregate_wheel_entry_limit(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive, audit_doc, resolver = self._fixture(root)
            with (
                patch(
                    "scripts.audit_diffusers_macos_wheelhouse.MAX_TOTAL_WHEEL_ENTRIES",
                    0,
                ),
                self.assertRaisesRegex(
                    DiffusersWheelhouseAuditError,
                    "wheelhouse_total_entry_limit",
                ),
            ):
                audit(archive, audit_doc, resolver, root / "audit-output")

    def test_rejects_parent_traversal_member(self) -> None:
        class Info:
            filename = "wheelhouse/../outside.whl"
            external_attr = 0
            flag_bits = 0

        with self.assertRaisesRegex(
            DiffusersWheelhouseAuditError,
            "wheelhouse_archive_member_unsafe",
        ):
            _safe_member(Info())


if __name__ == "__main__":
    unittest.main()
