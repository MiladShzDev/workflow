import json
import unittest

from agent.inference.runtime_manifest_contract import (
    RuntimeManifestContract,
    RuntimeManifestContractError,
)


class RuntimeManifestContractTests(unittest.TestCase):
    def package(self, **overrides):
        package = {
            "runtime_id": "llama.cpp-cli",
            "version": "1.2.3",
            "release_id": "release-123",
            "os": "darwin",
            "architecture": "arm64",
            "backend": "cpu",
            "abi": "macos-arm64",
            "minimum_app_version": "1.0.0",
            "artifact_url": "https://downloads.example.test/runtime.zip",
            "archive": {
                "format": "zip",
                "size_bytes": 1024,
                "unpacked_size_bytes": 2048,
                "sha256": "a" * 64,
                "max_entries": 20,
                "allow_symlinks": False,
            },
            "entrypoint": {"path": "bin/runtime", "kind": "native_executable"},
            "resources": {
                "minimum_ram_bytes": 1024 * 1024 * 1024,
                "download_bytes": 1024,
                "unpacked_bytes": 2048,
                "rollback_reserve_bytes": 4096,
            },
            "dependencies": [],
            "required_capabilities": [],
        }
        package.update(overrides)
        return package

    def manifest(self, *packages):
        return {"schema_version": 2, "packages": list(packages or (self.package(),))}

    def parse(self, document, **kwargs):
        return RuntimeManifestContract.from_dict(
            document, allowed_hosts={"downloads.example.test"}, **kwargs
        )

    def test_valid_manifest_produces_frozen_typed_contract(self):
        contract = self.parse(self.manifest())
        package = contract.packages[0]
        self.assertEqual(contract.schema_version, 2)
        self.assertEqual(package.version, "1.2.3")
        self.assertEqual(package.archive.sha256, "a" * 64)
        self.assertEqual(package.entrypoint.path, "bin/runtime")
        self.assertEqual(package.resources.download_bytes, package.archive.size_bytes)
        with self.assertRaises((AttributeError, TypeError)):
            package.version = "9.9.9"

    def test_json_bytes_parser_accepts_valid_utf8_json(self):
        raw = json.dumps(self.manifest(), separators=(",", ":")).encode("utf-8")
        parsed = RuntimeManifestContract.from_json_bytes(
            raw, allowed_hosts={"downloads.example.test"}
        )
        self.assertEqual(parsed.packages[0].runtime_id, "llama.cpp-cli")

    def test_json_bytes_parser_rejects_malformed_duplicate_and_oversized_input(self):
        for raw, kwargs in (
            (b'{"schema_version":2,', {}),
            (b'{"schema_version":2,"schema_version":2,"packages":[]}', {}),
            (b'{"schema_version":2,"packages":[]}', {"max_payload_bytes": 10}),
            (b'\xff', {}),
        ):
            with self.subTest(raw=raw), self.assertRaises((RuntimeManifestContractError, ValueError)):
                RuntimeManifestContract.from_json_bytes(
                    raw, allowed_hosts={"downloads.example.test"}, **kwargs
                )

    def test_rejects_missing_required_fields_and_boolean_schema_version(self):
        incomplete = self.package()
        del incomplete["entrypoint"]
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(incomplete))
        with self.assertRaises(RuntimeManifestContractError):
            self.parse({"schema_version": True, "packages": [self.package()]})

    def test_rejects_unsupported_schema_and_unknown_fields(self):
        with self.assertRaises(RuntimeManifestContractError):
            self.parse({"schema_version": 3, "packages": [self.package()]})
        payload = self.manifest()
        payload["surprise"] = True
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(payload)
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(self.package(untrusted_extra=True)))

    def test_rejects_bool_float_negative_and_over_limit_sizes(self):
        for value in (True, 1.5, -1, 8 * 1024**3 + 1):
            with self.subTest(value=value), self.assertRaises(RuntimeManifestContractError):
                self.parse(self.manifest(self.package(
                    archive={**self.package()["archive"], "size_bytes": value},
                    resources={**self.package()["resources"], "download_bytes": value},
                )))

    def test_parser_rejects_attempt_to_raise_hard_payload_limit(self):
        with self.assertRaises(ValueError):
            RuntimeManifestContract.from_json_bytes(
                b'{"schema_version":2,"packages":[]}',
                allowed_hosts={"downloads.example.test"},
                max_payload_bytes=2 * 1024 * 1024 + 1,
            )

    def test_rejects_bad_digest_archive_and_symlinks(self):
        variants = (
            {"archive": {**self.package()["archive"], "sha256": "g" * 64}},
            {"archive": {**self.package()["archive"], "format": "rar"}},
            {"archive": {**self.package()["archive"], "allow_symlinks": True}},
            {"archive": {**self.package()["archive"], "max_entries": 100001}},
        )
        for override in variants:
            with self.subTest(override=override), self.assertRaises(RuntimeManifestContractError):
                self.parse(self.manifest(self.package(**override)))

    def test_rejects_entrypoint_traversal_absolute_and_windows_paths(self):
        for path in ("", "/bin/runtime", "../runtime", "bin/../../runtime", "C:/runtime", "bin\\runtime", "%2e%2e/runtime"):
            with self.subTest(path=path), self.assertRaises(RuntimeManifestContractError):
                self.parse(self.manifest(self.package(
                    entrypoint={"path": path, "kind": "native_executable"}
                )))

    def test_rejects_unknown_entrypoint_kind_and_inconsistent_resource_sizes(self):
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(self.package(
                entrypoint={"path": "bin/runtime", "kind": "shell_command"}
            )))
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(self.package(
                resources={**self.package()["resources"], "unpacked_bytes": 999}
            )))

    def test_accepts_linux_cpu_and_cuda_targets(self):
        for backend in ("cpu", "cuda"):
            with self.subTest(backend=backend):
                package = self.package(
                    runtime_id="vllm" if backend == "cuda" else "onnxruntime",
                    os="linux",
                    architecture="x86_64",
                    backend=backend,
                    abi="linux-x86_64",
                )
                parsed = self.parse(self.manifest(package))
                self.assertEqual(parsed.packages[0].target, (
                    "linux", "x86_64", backend, "linux-x86_64"
                ))

    def test_rejects_cuda_on_macos_and_metal_outside_macos(self):
        invalid_targets = (
            {"os": "darwin", "architecture": "arm64", "backend": "cuda", "abi": "macos-arm64"},
            {"os": "linux", "architecture": "x86_64", "backend": "metal", "abi": "linux-x86_64"},
            {"os": "windows", "architecture": "x86_64", "backend": "metal", "abi": "windows-x64"},
        )
        for target in invalid_targets:
            with self.subTest(target=target), self.assertRaises(RuntimeManifestContractError):
                self.parse(self.manifest(self.package(**target)))

    def test_rejects_untrusted_url_and_non_https(self):
        for url, hosts in (
            ("http://downloads.example.test/runtime.zip", {"downloads.example.test"}),
            ("https://attacker.example/runtime.zip", {"downloads.example.test"}),
            ("https://user@downloads.example.test/runtime.zip", {"downloads.example.test"}),
            ("https://downloads.example.test:8443/runtime.zip", {"downloads.example.test"}),
        ):
            with self.subTest(url=url), self.assertRaises(RuntimeManifestContractError):
                RuntimeManifestContract.from_dict(
                    self.manifest(self.package(artifact_url=url)), allowed_hosts=hosts
                )

    def test_rejects_invalid_versions_and_mutable_latest_alias(self):
        for version in ("latest", "1", "01.2.3", "1.2.3.4", "1.2.x"):
            with self.subTest(version=version), self.assertRaises(RuntimeManifestContractError):
                self.parse(self.manifest(self.package(version=version)))

    def test_rejects_duplicate_package_identity_and_dependency(self):
        p = self.package()
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(p, dict(p)))
        dep = {"runtime_id": "libx", "version": "1.0.0", "required": True}
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(self.package(dependencies=[dep, dep])))

    def test_resolves_exact_required_dependency_closure(self):
        root = self.package(dependencies=[
            {"runtime_id": "libx", "version": "2.0.0", "required": True}
        ])
        dependency = self.package(
            runtime_id="libx", version="2.0.0", release_id="libx-2",
            entrypoint={"path": "bin/libx", "kind": "platform_launcher"},
        )
        contract = self.parse(self.manifest(root, dependency))
        self.assertEqual(len(contract.packages), 2)

    def test_rejects_missing_or_incompatible_required_dependency(self):
        root = self.package(dependencies=[
            {"runtime_id": "libx", "version": "2.0.0", "required": True}
        ])
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(root))
        other_target = self.package(
            runtime_id="libx", version="2.0.0", release_id="libx-2",
            os="windows", architecture="x86_64", backend="cpu", abi="windows-x64",
            entrypoint={"path": "bin/libx.exe", "kind": "native_executable"},
        )
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(root, other_target))

    def test_rejects_dependency_cycles(self):
        a = self.package(dependencies=[
            {"runtime_id": "libx", "version": "2.0.0", "required": True}
        ])
        b = self.package(
            runtime_id="libx", version="2.0.0", release_id="libx-2",
            dependencies=[{"runtime_id": "llama.cpp-cli", "version": "1.2.3", "required": True}],
            entrypoint={"path": "bin/libx", "kind": "native_executable"},
        )
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(a, b))

    def test_optional_missing_dependency_does_not_claim_required_closure(self):
        p = self.package(dependencies=[
            {"runtime_id": "optional-lib", "version": "1.0.0", "required": False}
        ])
        contract = self.parse(self.manifest(p))
        self.assertFalse(contract.packages[0].dependencies[0].required)

    def test_compatibility_requires_exact_target_minimum_app_and_capabilities(self):
        p = self.package(required_capabilities=["avx2"])
        contract = self.parse(self.manifest(p))
        self.assertEqual(len(contract.compatible_packages(
            os_name="darwin", architecture="arm64", backend="cpu", abi="macos-arm64",
            app_version="1.2.0", capabilities={"avx2"},
        )), 1)
        for args in (
            {"os_name": "windows", "architecture": "arm64", "backend": "cpu", "abi": "macos-arm64",
             "app_version": "1.2.0", "capabilities": {"avx2"}},
            {"os_name": "darwin", "architecture": "arm64", "backend": "cpu", "abi": "macos-arm64",
             "app_version": "0.9.9", "capabilities": {"avx2"}},
            {"os_name": "darwin", "architecture": "arm64", "backend": "cpu", "abi": "macos-arm64",
             "app_version": "1.2.0", "capabilities": set()},
        ):
            self.assertEqual(contract.compatible_packages(**args), ())

    def test_signed_review_metadata_is_optional_but_required_for_installability(self):
        legacy = self.parse(self.manifest(self.package())).packages[0]
        self.assertFalse(legacy.review_metadata_complete)

        reviewed = self.parse(self.manifest(self.package(
            license_id="Apache-2.0",
            source_url="https://github.com/example/llama.cpp",
            source_revision="a" * 40,
            provenance_url="https://github.com/example/llama.cpp/attestations/123",
        ))).packages[0]
        self.assertTrue(reviewed.review_metadata_complete)
        self.assertEqual(reviewed.license_id, "Apache-2.0")
        self.assertEqual(reviewed.source_revision, "a" * 40)

    def test_rejects_non_immutable_review_source_revision(self):
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(self.package(
                source_revision="main",
            )))

    def test_signed_model_compatibility_profile_is_parsed_and_bound_to_package(self):
        profile = {
            "formats": ["gguf"],
            "architectures": ["llama", "mistral"],
            "tasks": ["text_generation"],
            "capabilities": [
                "model.format.gguf",
                "model.task.text_generation",
            ],
        }
        package = self.parse(
            self.manifest(self.package(model_compatibility=profile))
        ).packages[0]
        self.assertEqual(package.model_compatibility.formats, ("gguf",))
        self.assertEqual(package.model_compatibility.architectures, ("llama", "mistral"))
        self.assertEqual(package.model_compatibility.tasks, ("text_generation",))

    def test_signed_model_compatibility_accepts_new_format_and_task_ids(self):
        profile = {
            "formats": ["diffusers"],
            "architectures": ["video_transformer_v2"],
            "tasks": ["video_generation"],
            "capabilities": [
                "model.format.diffusers",
                "model.task.video_generation",
                "model.task.video_generation.temporal_attention",
            ],
        }
        package = self.parse(
            self.manifest(self.package(model_compatibility=profile))
        ).packages[0]
        self.assertEqual(package.model_compatibility.formats, ("diffusers",))
        self.assertEqual(package.model_compatibility.tasks, ("video_generation",))

    def test_signed_model_compatibility_profile_rejects_unknown_or_incomplete_claims(self):
        valid = {
            "formats": ["gguf"],
            "architectures": ["llama"],
            "tasks": ["text_generation"],
            "capabilities": [
                "model.format.gguf",
                "model.task.text_generation",
            ],
        }
        invalid = (
            {**valid, "formats": ["Bad Format"]},
            {**valid, "architectures": ["bad architecture"]},
            {**valid, "tasks": ["Bad Task"]},
            {**valid, "capabilities": ["model.format.gguf"]},
            {**valid, "extra": True},
        )
        for profile in invalid:
            with self.subTest(profile=profile), self.assertRaises(RuntimeManifestContractError):
                self.parse(self.manifest(self.package(model_compatibility=profile)))

    def test_signed_probe_policy_is_parsed_with_bounded_arguments_and_environment(self):
        policy = {
            "health_arguments": ["--health"],
            "capability_arguments": ["--capabilities", "--format=json"],
            "timeout_seconds": 5.5,
            "environment": {"LANG": "C", "PATH": "/usr/bin"},
        }
        package = self.parse(self.manifest(self.package(probe_policy=policy))).packages[0]
        self.assertEqual(package.probe_policy.health_arguments, ("--health",))
        self.assertEqual(
            package.probe_policy.capability_arguments,
            ("--capabilities", "--format=json"),
        )
        self.assertEqual(package.probe_policy.environment, (("LANG", "C"), ("PATH", "/usr/bin")))
        self.assertEqual(package.probe_policy.timeout_seconds, 5.5)

    def test_signed_probe_policy_rejects_invalid_bounds_and_unapproved_environment(self):
        valid = {
            "health_arguments": ["--health"],
            "capability_arguments": ["--capabilities"],
            "timeout_seconds": 5,
            "environment": {},
        }
        invalid = (
            {**valid, "health_arguments": []},
            {**valid, "health_arguments": ["--health" + chr(0) + "bad"]},
            {**valid, "capability_arguments": ["x"] * 65},
            {**valid, "timeout_seconds": True},
            {**valid, "timeout_seconds": 30.1},
            {**valid, "environment": {"LD_PRELOAD": "/tmp/evil.so"}},
            {**valid, "environment": {"PATH": "x" * 4097}},
            {**valid, "unexpected": True},
        )
        for policy in invalid:
            with self.subTest(policy=policy), self.assertRaises(RuntimeManifestContractError):
                self.parse(self.manifest(self.package(probe_policy=policy)))

    def test_probe_policy_is_optional_for_legacy_signed_manifests(self):
        package = self.parse(self.manifest()).packages[0]
        self.assertIsNone(package.probe_policy)

    def test_semver_compatibility_respects_prerelease_precedence(self):
        contract = self.parse(self.manifest(self.package(minimum_app_version="1.0.0-rc.2")))
        common = {
            "os_name": "darwin", "architecture": "arm64", "backend": "cpu", "abi": "macos-arm64",
            "capabilities": set(),
        }
        self.assertEqual(contract.compatible_packages(app_version="1.0.0-rc.1", **common), ())
        self.assertEqual(len(contract.compatible_packages(app_version="1.0.0-rc.3", **common)), 1)
        self.assertEqual(len(contract.compatible_packages(app_version="1.0.0", **common)), 1)

    def test_rejects_target_backend_mismatch_and_duplicate_capability(self):
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(self.package(os="windows", backend="metal")))
        with self.assertRaises(RuntimeManifestContractError):
            self.parse(self.manifest(self.package(required_capabilities=["avx2", "avx2"])))


    def test_signed_python_environment_contract_parses_complete_bounded_wheelhouse(self):
        environment = {
            "implementation": "cpython",
            "version": "3.14",
            "wheelhouse_path": "python/wheelhouse",
            "venv_path": "python/venv",
            "max_installed_bytes": 1024**3,
            "wheels": [
                {
                    "project": "numpy",
                    "version": "2.3.1",
                    "filename": "numpy-2.3.1-cp314-cp314-macosx_14_0_arm64.whl",
                    "sha256": "b" * 64,
                    "size_bytes": 4096,
                },
                {
                    "project": "packaging",
                    "version": "25.0",
                    "filename": "packaging-25.0-py3-none-any.whl",
                    "sha256": "c" * 64,
                    "size_bytes": 2048,
                },
            ],
        }
        archive = {
            **self.package()["archive"],
            "size_bytes": 6144,
            "unpacked_size_bytes": 6144,
        }
        resources = {
            **self.package()["resources"],
            "download_bytes": 6144,
            "unpacked_bytes": 6144,
        }
        package = self.parse(
            self.manifest(
                self.package(
                    archive=archive,
                    resources=resources,
                    python_environment=environment,
                    entrypoint={
                        "path": "python/venv/bin/python",
                        "kind": "platform_launcher",
                    },
                )
            )
        ).packages[0]
        self.assertEqual(package.python_environment.implementation, "cpython")
        self.assertEqual(package.python_environment.version, "3.14")
        self.assertEqual(
            [wheel.project for wheel in package.python_environment.wheels],
            ["numpy", "packaging"],
        )
        self.assertEqual(package.python_environment.wheels[0].sha256, "b" * 64)

    def test_signed_python_environment_rejects_unsafe_or_incomplete_wheelhouses(self):
        valid = {
            "implementation": "cpython",
            "version": "3.14",
            "wheelhouse_path": "python/wheelhouse",
            "venv_path": "python/venv",
            "max_installed_bytes": 1024**3,
            "wheels": [{
                "project": "numpy",
                "version": "2.3.1",
                "filename": "numpy-2.3.1-py3-none-any.whl",
                "sha256": "b" * 64,
                "size_bytes": 1024,
            }],
        }
        invalid = (
            {**valid, "implementation": "pypy"},
            {**valid, "wheels": [{**valid["wheels"][0], "project": "pip"}]},
            {**valid, "version": "3.14.1"},
            {**valid, "wheelhouse_path": "../wheelhouse"},
            {**valid, "venv_path": "../venv"},
            {**valid, "max_installed_bytes": 8 * 1024**3 + 1},
            {**valid, "wheelhouse_path": "/tmp/wheelhouse"},
            {**valid, "wheels": []},
            {**valid, "wheels": [valid["wheels"][0], valid["wheels"][0]]},
            {
                **valid,
                "wheels": [
                    valid["wheels"][0],
                    {**valid["wheels"][0], "project": "numpy-extra"},
                ],
            },
            {**valid, "wheels": [{**valid["wheels"][0], "filename": "../numpy.whl"}]},
            {**valid, "wheels": [{**valid["wheels"][0], "sha256": "g" * 64}]},
            {**valid, "wheels": [{**valid["wheels"][0], "size_bytes": True}]},
            {**valid, "wheels": [{**valid["wheels"][0], "size_bytes": 2 * 1024**3 + 1}]},
            {**valid, "unexpected": True},
        )
        for environment in invalid:
            with (
                self.subTest(environment=environment),
                self.assertRaises(RuntimeManifestContractError),
            ):
                self.parse(
                    self.manifest(
                        self.package(
                            python_environment=environment,
                            entrypoint={
                                "path": "python/venv/bin/python",
                                "kind": "platform_launcher",
                            },
                        )
                    )
                )

    def test_python_wheelhouse_accepts_cuda_sized_dependency_closure(self):
        environment = {
            "implementation": "cpython",
            "version": "3.14",
            "wheelhouse_path": "wheelhouse",
            "venv_path": "venv",
            "max_installed_bytes": 8 * 1024**3,
            "wheels": [
                {
                    "project": f"package-{index}",
                    "version": "1.0",
                    "filename": f"package_{index}-1.0-py3-none-any.whl",
                    "sha256": "a" * 64,
                    "size_bytes": 2 * 1024**3 if index == 0 else 1024**3,
                }
                for index in range(2)
            ],
        }
        archive = {
            **self.package()["archive"],
            "size_bytes": 3 * 1024**3,
            "unpacked_size_bytes": 3 * 1024**3,
        }
        resources = {
            **self.package()["resources"],
            "download_bytes": 3 * 1024**3,
            "unpacked_bytes": 3 * 1024**3,
        }
        package = self.parse(
            self.manifest(
                self.package(
                    archive=archive,
                    resources=resources,
                    python_environment=environment,
                    entrypoint={
                        "path": "venv/bin/python",
                        "kind": "platform_launcher",
                    },
                )
            )
        ).packages[0]
        self.assertEqual(
            sum(wheel.size_bytes for wheel in package.python_environment.wheels),
            3 * 1024**3,
        )
        self.assertEqual(package.python_environment.max_installed_bytes, 8 * 1024**3)

    def test_python_environment_rejects_expanded_archive_plus_venv_over_limit(self):
        environment = {
            "implementation": "cpython",
            "version": "3.14",
            "wheelhouse_path": "wheelhouse",
            "venv_path": "venv",
            "max_installed_bytes": 8 * 1024**3,
            "wheels": [{
                "project": "numpy",
                "version": "2.3.1",
                "filename": "numpy-2.3.1-py3-none-any.whl",
                "sha256": "a" * 64,
                "size_bytes": 1024,
            }],
        }
        archive = {
            **self.package()["archive"],
            "unpacked_size_bytes": 9 * 1024**3,
        }
        resources = {
            **self.package()["resources"],
            "unpacked_bytes": 9 * 1024**3,
        }
        with self.assertRaisesRegex(
            RuntimeManifestContractError,
            "python_environment_total_unpacked_size_limit",
        ):
            self.parse(
                self.manifest(
                    self.package(
                        archive=archive,
                        resources=resources,
                        python_environment=environment,
                        entrypoint={
                            "path": "venv/bin/python",
                            "kind": "platform_launcher",
                        },
                    )
                )
            )

    def test_python_wheelhouse_rejects_total_above_six_gibibytes(self):
        environment = {
            "implementation": "cpython",
            "version": "3.14",
            "wheelhouse_path": "wheelhouse",
            "venv_path": "venv",
            "max_installed_bytes": 8 * 1024**3,
            "wheels": [
                {
                    "project": f"package-{index}",
                    "version": "1.0",
                    "filename": f"package_{index}-1.0-py3-none-any.whl",
                    "sha256": "a" * 64,
                    "size_bytes": 2 * 1024**3,
                }
                for index in range(4)
            ],
        }
        with self.assertRaisesRegex(
            RuntimeManifestContractError, "python_wheelhouse_size_limit"
        ):
            self.parse(
                self.manifest(
                    self.package(
                        python_environment=environment,
                        entrypoint={
                            "path": "venv/bin/python",
                            "kind": "platform_launcher",
                        },
                    )
                )
            )

if __name__ == "__main__":
    unittest.main()
