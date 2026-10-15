from __future__ import annotations

import io
import zipfile

import pytest

from agent.domain.artifact_capability import (
    ArtifactCapability,
    ArtifactCapabilityError,
    ArtifactCapabilityRegistry,
    ArtifactContentKind,
    ArtifactDependencyUnavailable,
    ArtifactRequirement,
    default_text_artifact_registry,
    validate_json,
)


def requirement(path: str, format_id: str, *, max_bytes: int = 1024) -> ArtifactRequirement:
    return ArtifactRequirement(
        task_id="task-1",
        artifact_id="artifact-1",
        relative_path=path,
        format_id=format_id,
        max_bytes=max_bytes,
    )


def test_default_registry_validates_registered_text_formats() -> None:
    registry = default_text_artifact_registry()

    assert registry.validate(requirement("README.md", "markdown"), "# Ready\n").media_type == "text/markdown"
    assert registry.validate(requirement("data.json", "json"), '{"ok": true}').size_bytes == 12
    assert registry.validate(requirement("data.csv", "csv"), "name,count\na,1\n").format_id == "csv"


def test_unknown_format_and_extension_mismatch_fail_closed() -> None:
    registry = default_text_artifact_registry()

    with pytest.raises(ArtifactCapabilityError, match="unsupported artifact format"):
        registry.resolve("pdf", "report.pdf")
    with pytest.raises(ArtifactCapabilityError, match="does not match"):
        registry.resolve("json", "report.txt")


def test_malformed_json_and_empty_text_are_rejected() -> None:
    registry = default_text_artifact_registry()

    with pytest.raises(ArtifactCapabilityError, match="valid JSON"):
        registry.validate(requirement("data.json", "json"), '{"broken":')
    with pytest.raises(ArtifactCapabilityError, match="must not be empty"):
        registry.validate(requirement("notes.txt", "text"), "  ")


@pytest.mark.parametrize("path", ["../escape.json", "/tmp/escape.json", "folder/../../escape.json", "C:/outside.json", "folder/file.json/"])
def test_requirement_rejects_workspace_escape(path: str) -> None:
    with pytest.raises(ArtifactCapabilityError, match="workspace-relative"):
        requirement(path, "json")


def test_requirement_rejects_unbounded_size_and_duplicate_checks() -> None:
    with pytest.raises(ArtifactCapabilityError, match="max_bytes"):
        requirement("data.json", "json", max_bytes=64 * 1024 * 1024 + 1)
    with pytest.raises(ArtifactCapabilityError, match="unique and bounded"):
        ArtifactRequirement("task-1", "artifact-1", "data.json", "json", acceptance_checks=("valid", "valid"))


def test_registry_rejects_duplicate_format_and_extension() -> None:
    capability = ArtifactCapability(
        "custom-json",
        (".json",),
        "application/json",
        ArtifactContentKind.TEXT,
        validate_json,
    )
    registry = default_text_artifact_registry()

    with pytest.raises(ArtifactCapabilityError, match="extension already registered"):
        registry.register(capability)
    with pytest.raises(ArtifactCapabilityError, match="format already registered"):
        registry.register(ArtifactCapability(
            "json",
            (".customjson",),
            "application/json",
            ArtifactContentKind.TEXT,
            validate_json,
        ))


def test_missing_dependency_is_an_explicit_failure() -> None:
    registry = ArtifactCapabilityRegistry((
        ArtifactCapability(
            "requires-missing",
            (".missing",),
            "application/x-test",
            ArtifactContentKind.TEXT,
            lambda payload: None,
            required_modules=("module_that_does_not_exist_for_myagent_tests",),
        ),
    ))

    with pytest.raises(ArtifactDependencyUnavailable, match="dependency is unavailable"):
        registry.validate(requirement("file.missing", "requires-missing"), "candidate")


def test_binary_capability_requires_bytes_and_checks_container_structure() -> None:
    registry = default_text_artifact_registry()
    binary_requirement = requirement("bundle.zip", "zip-container")

    with pytest.raises(ArtifactCapabilityError, match="requires bytes"):
        registry.validate(binary_requirement, "not binary")

    with pytest.raises(ArtifactCapabilityError, match="valid ZIP"):
        registry.validate(binary_requirement, b"not a zip file")

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("README.txt", "valid")
    result = registry.validate(binary_requirement, buffer.getvalue())

    assert result.content_kind is ArtifactContentKind.BINARY
    assert result.media_type == "application/zip"


def test_artifact_size_limit_is_enforced_before_validator() -> None:
    registry = default_text_artifact_registry()

    with pytest.raises(ArtifactCapabilityError, match="maximum size"):
        registry.validate(requirement("notes.txt", "text", max_bytes=3), "four")


def test_registry_infers_only_registered_extensions() -> None:
    registry = default_text_artifact_registry()

    assert registry.infer_format("docs/README.MD") == "markdown"
    assert registry.infer_format(r"docs\\README.MD") == "markdown"
    assert registry.infer_format("data.json") == "json"
    assert registry.infer_format("bundle.zip") == "zip-container"
    assert registry.infer_format("src/module.py") is None
    assert registry.infer_format("") is None
