"""Operation-scoped semantic and visual target resolution for ADR-076 Batch 3.

A resolved target is an opaque, short-lived locator, not Action authorization.
Callers must still pass canonical admission, policy, cancellation and native
pre-dispatch revalidation boundaries.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from agent.computer_use.observation_snapshot_registry import (
    ObservationSnapshotRegistry,
    ObservationTargetBinding,
)
from agent.computer_use.operation_models import ComputerUseOperation
from agent.computer_use.visual_evidence_store import VisualEvidenceStore


class OperationTargetResolutionError(ValueError):
    """A target cannot be safely bound to the approved Operation."""


@dataclass(frozen=True, slots=True)
class SemanticOperationTarget:
    binding_ref: str
    operation_id: str
    operation_digest: str
    approval_id: str
    request_id: str
    conversation_id: str
    source_observation_ref: str
    application_id: str
    window_id: str
    element_id: str
    process_id: int
    process_instance_id: str
    observed_at: str
    role: str
    label: str
    ax_identifier: str | None
    bounds: Mapping[str, float] | None


@dataclass(frozen=True, slots=True)
class VisualOperationTarget:
    binding_ref: str
    operation_id: str
    operation_digest: str
    approval_id: str
    request_id: str
    conversation_id: str
    evidence_ref: str
    evidence_sha256: str
    application_id: str
    window_id: int
    image_width: int
    image_height: int
    window_frame: Mapping[str, float]
    x_pixel: int
    y_pixel: int
    observed_at: str
    expires_at: str
    observation_ref: str | None = None
    ax_window_id: str | None = None
    process_id: int | None = None
    process_instance_id: str | None = None
    ax_observed_at: str | None = None
    coordinate_space_version: str | None = None
    display_origin: Mapping[str, float] | None = None
    backing_scale_x: float | None = None
    backing_scale_y: float | None = None
    normalized_x: float | None = None
    normalized_y: float | None = None


class OperationTargetResolver:
    """Binds AX/visual observations to the exact approved Operation identity."""

    def __init__(
        self,
        observation_registry: ObservationSnapshotRegistry,
        visual_evidence_store: VisualEvidenceStore,
    ) -> None:
        if not isinstance(observation_registry, ObservationSnapshotRegistry):
            raise TypeError("observation_registry must be trusted")
        if not isinstance(visual_evidence_store, VisualEvidenceStore):
            raise TypeError("visual_evidence_store must be trusted")
        self._observations = observation_registry
        self._visual = visual_evidence_store

    @staticmethod
    def matches_approved_semantic_selector(
        operation_record: Mapping[str, Any],
        *,
        sequence: int,
        action_type: str,
        target: SemanticOperationTarget,
    ) -> bool:
        """Require the freshly observed control to match the selector shown before approval."""
        envelope = operation_record.get("envelope")
        plan = envelope.get("action_plan") if isinstance(envelope, Mapping) else None
        if not isinstance(plan, list) or type(sequence) is not int or sequence < 1:
            return False
        if sequence > len(plan):
            return False
        entry = plan[sequence - 1]
        selector = entry.get("target") if isinstance(entry, Mapping) else None
        if (
            not isinstance(entry, Mapping)
            or entry.get("action_type") != action_type
            or not isinstance(selector, Mapping)
            or selector.get("kind") != "semantic_element"
            or selector.get("role") != target.role
        ):
            return False
        label = selector.get("label")
        identifier = selector.get("identifier")
        return (
            isinstance(label, str)
            and isinstance(identifier, str)
            and (not label or label == target.label)
            and (not identifier or identifier == target.ax_identifier)
            and bool(label or identifier)
        )

    def resolve_semantic_target(
        self,
        *,
        operation_record: Mapping[str, Any],
        request_state: Mapping[str, Any],
        conversation_id: str,
        observation_ref: str,
        application_id: str,
        window_id: str,
        element_id: str,
    ) -> SemanticOperationTarget:
        operation_id, digest, request_id, conversation, envelope = self._validate_context(
            operation_record, request_state, conversation_id
        )
        scope = envelope.get("scope")
        allowed = scope.get("application_targets") if isinstance(scope, Mapping) else None
        if not isinstance(allowed, list) or application_id not in allowed:
            raise OperationTargetResolutionError("semantic_target_outside_operation_scope")
        binding = self._observations.bind_target(
            observation_ref,
            request_id=request_id,
            application_id=application_id,
            window_id=window_id,
            element_id=element_id,
        )
        if not isinstance(binding, ObservationTargetBinding):
            raise OperationTargetResolutionError("semantic_target_missing_stale_or_ambiguous")
        payload = {
            "version": "myagent.operation-semantic-target.v1",
            "operation_id": operation_id,
            "operation_digest": digest,
            "approval_id": operation_record.get("approval_id"),
            "request_id": request_id,
            "conversation_id": conversation,
            "observation_ref": binding.observation_ref,
            "application_id": binding.application_id,
            "window_id": binding.window_id,
            "element_id": binding.element_id,
            "process_id": binding.process_id,
            "process_instance_id": binding.process_instance_id,
            "observed_at": binding.observed_at,
            "role": binding.role,
            "label": binding.label,
            "bounds": dict(binding.bounds) if binding.bounds is not None else None,
            "ax_identifier": binding.ax_identifier,
        }
        return SemanticOperationTarget(
            binding_ref=self._digest_ref("semantic-target:v1:", payload),
            operation_id=operation_id,
            operation_digest=digest,
            approval_id=operation_record.get("approval_id"),
            request_id=request_id,
            conversation_id=conversation,
            source_observation_ref=binding.observation_ref,
            application_id=binding.application_id,
            window_id=binding.window_id,
            element_id=binding.element_id,
            process_id=binding.process_id,
            process_instance_id=binding.process_instance_id,
            observed_at=binding.observed_at,
            role=binding.role,
            label=binding.label,
            ax_identifier=binding.ax_identifier,
            bounds=binding.bounds,
        )

    def revalidate_semantic_target(
        self,
        target: SemanticOperationTarget,
        *,
        operation_record: Mapping[str, Any],
        request_state: Mapping[str, Any],
        conversation_id: str,
        live_revalidator: Callable[[ObservationTargetBinding], bool],
    ) -> bool:
        """Require the existing trusted live AX adapter to revalidate immediately before dispatch."""
        if not isinstance(target, SemanticOperationTarget) or not callable(live_revalidator):
            return False
        try:
            operation_id, digest, request_id, conversation, envelope = self._validate_context(
                operation_record, request_state, conversation_id
            )
        except OperationTargetResolutionError:
            return False
        if (operation_id, digest, request_id, conversation, operation_record.get("approval_id")) != (
            target.operation_id, target.operation_digest, target.request_id, target.conversation_id, target.approval_id
        ):
            return False
        scope = envelope.get("scope")
        allowed = scope.get("application_targets") if isinstance(scope, Mapping) else None
        if not isinstance(allowed, list) or target.application_id not in allowed:
            return False
        binding = self._observations.bind_target(
            target.source_observation_ref,
            request_id=target.request_id,
            application_id=target.application_id,
            window_id=target.window_id,
            element_id=target.element_id,
        )
        if not isinstance(binding, ObservationTargetBinding):
            return False
        if (
            binding.process_id != target.process_id
            or binding.process_instance_id != target.process_instance_id
            or binding.observed_at != target.observed_at
            or binding.ax_identifier != target.ax_identifier
            or binding.role != target.role
            or binding.label != target.label
            or (dict(binding.bounds) if binding.bounds is not None else None) != (dict(target.bounds) if target.bounds is not None else None)
        ):
            return False
        semantic_payload = {
            "version": "myagent.operation-semantic-target.v1",
            "operation_id": operation_id,
            "operation_digest": digest,
            "approval_id": target.approval_id,
            "request_id": request_id,
            "conversation_id": conversation,
            "observation_ref": binding.observation_ref,
            "application_id": binding.application_id,
            "window_id": binding.window_id,
            "element_id": binding.element_id,
            "process_id": binding.process_id,
            "process_instance_id": binding.process_instance_id,
            "observed_at": binding.observed_at,
            "role": binding.role,
            "label": binding.label,
            "bounds": dict(binding.bounds) if binding.bounds is not None else None,
            "ax_identifier": binding.ax_identifier,
        }
        if target.binding_ref != self._digest_ref("semantic-target:v1:", semantic_payload):
            return False
        try:
            return live_revalidator(binding) is True
        except Exception:  # noqa: BLE001 — revalidation callbacks must fail closed.
            return False

    def resolve_visual_target(
        self,
        *,
        operation_record: Mapping[str, Any],
        request_state: Mapping[str, Any],
        conversation_id: str,
        evidence_ref: str,
        application_id: str,
        window_id: int,
        x_pixel: int,
        y_pixel: int,
        observation_ref: str | None = None,
        ax_window_id: str | None = None,
    ) -> VisualOperationTarget:
        operation_id, digest, request_id, conversation, envelope = self._validate_context(
            operation_record, request_state, conversation_id
        )
        scope = envelope.get("scope")
        allowed = scope.get("application_targets") if isinstance(scope, Mapping) else None
        visual_policy = envelope.get("visual_observation")
        if (
            not isinstance(application_id, str) or not application_id or len(application_id) > 256
            or type(window_id) is not int or not 0 <= window_id <= 0xffffffff
            or not isinstance(allowed, list)
            or application_id not in allowed
            or not isinstance(visual_policy, Mapping)
            or visual_policy.get("local_capture_allowed") is not True
            or visual_policy.get("remote_provider_disclosure_allowed") is not False
        ):
            raise OperationTargetResolutionError("visual_target_not_authorized_by_operation")
        snapshot = None
        if observation_ref is not None or ax_window_id is not None:
            if (
                not isinstance(observation_ref, str) or not observation_ref
                or not isinstance(ax_window_id, str) or not ax_window_id
                or len(observation_ref) > 128 or len(ax_window_id) > 256
            ):
                raise OperationTargetResolutionError("visual_target_ax_observation_invalid")
            snapshot = self._observations.get(
                observation_ref, request_id=request_id,
                application_id=application_id, window_id=ax_window_id,
            )
            if (
                snapshot is None or snapshot.status != "complete"
                or snapshot.process_id is None or snapshot.process_instance_id is None
                or not self._fresh_observation(snapshot.observed_at)
            ):
                raise OperationTargetResolutionError("visual_target_ax_observation_stale_or_unavailable")
        metadata = self._visual.get_metadata(
            evidence_ref,
            operation_id=operation_id,
            approval_id=operation_record.get("approval_id"),
            request_id=request_id,
            conversation_id=conversation,
            operation_digest=digest,
        )
        if (
            not isinstance(metadata, dict)
            or metadata.get("application_id") != application_id
            or metadata.get("window_id") != window_id
        ):
            raise OperationTargetResolutionError("visual_evidence_missing_stale_or_wrong_scope")
        width, height = metadata.get("width"), metadata.get("height")
        window_frame = metadata.get("window_frame")
        if (
            not isinstance(window_frame, Mapping)
            or set(window_frame) != {"x", "y", "width", "height"}
            or any(type(window_frame.get(key)) not in {int, float} for key in ("x", "y", "width", "height"))
            or any(not math.isfinite(float(window_frame[key])) for key in ("x", "y", "width", "height"))
            or window_frame["width"] <= 0 or window_frame["height"] <= 0
        ):
            raise OperationTargetResolutionError("visual_evidence_capture_frame_missing_or_invalid")
        normalized_frame = {key: float(window_frame[key]) for key in ("x", "y", "width", "height")}
        if (
            type(width) is not int or type(height) is not int
            or type(x_pixel) is not int or type(y_pixel) is not int
            or not 0 <= x_pixel < width or not 0 <= y_pixel < height
        ):
            raise OperationTargetResolutionError("visual_target_coordinates_out_of_bounds")
        backing_scale_x = width / normalized_frame["width"]
        backing_scale_y = height / normalized_frame["height"]
        normalized_x = (x_pixel + 0.5) / width
        normalized_y = (y_pixel + 0.5) / height
        if (
            not math.isfinite(backing_scale_x) or not math.isfinite(backing_scale_y)
            or not 0.05 <= backing_scale_x <= 16
            or not 0.05 <= backing_scale_y <= 16
            or not 0 < normalized_x < 1 or not 0 < normalized_y < 1
        ):
            raise OperationTargetResolutionError("visual_target_coordinate_transform_invalid")
        coordinate_space_version = "macos-cg-global-top-left.v1"
        display_origin = {"x": normalized_frame["x"], "y": normalized_frame["y"]}
        payload = {
            "version": "myagent.operation-visual-target.v1",
            "operation_id": operation_id,
            "operation_digest": digest,
            "approval_id": operation_record.get("approval_id"),
            "request_id": request_id,
            "conversation_id": conversation,
            "evidence_ref": evidence_ref,
            "evidence_sha256": metadata["sha256"],
            "application_id": application_id,
            "window_id": window_id,
            "width": width,
            "height": height,
            "window_frame": normalized_frame,
            "coordinate_space_version": coordinate_space_version,
            "display_origin": display_origin,
            "backing_scale_x": backing_scale_x,
            "backing_scale_y": backing_scale_y,
            "normalized_x": normalized_x,
            "normalized_y": normalized_y,
            "x_pixel": x_pixel,
            "y_pixel": y_pixel,
            "observed_at": metadata["observed_at"],
            "expires_at": metadata["expires_at"],
            "observation_ref": observation_ref,
            "ax_window_id": ax_window_id,
            "process_id": snapshot.process_id if snapshot is not None else None,
            "process_instance_id": snapshot.process_instance_id if snapshot is not None else None,
            "ax_observed_at": snapshot.observed_at if snapshot is not None else None,
        }
        return VisualOperationTarget(
            binding_ref=self._digest_ref("visual-target:v1:", payload),
            operation_id=operation_id,
            operation_digest=digest,
            approval_id=operation_record.get("approval_id"),
            request_id=request_id,
            conversation_id=conversation,
            evidence_ref=evidence_ref,
            evidence_sha256=metadata["sha256"],
            application_id=application_id,
            window_id=window_id,
            image_width=width,
            image_height=height,
            window_frame=normalized_frame,
            x_pixel=x_pixel,
            y_pixel=y_pixel,
            coordinate_space_version=coordinate_space_version,
            display_origin=display_origin,
            backing_scale_x=backing_scale_x,
            backing_scale_y=backing_scale_y,
            normalized_x=normalized_x,
            normalized_y=normalized_y,
            observed_at=metadata["observed_at"],
            expires_at=metadata["expires_at"],
            observation_ref=observation_ref,
            ax_window_id=ax_window_id,
            process_id=snapshot.process_id if snapshot is not None else None,
            process_instance_id=snapshot.process_instance_id if snapshot is not None else None,
            ax_observed_at=snapshot.observed_at if snapshot is not None else None,
        )

    def revalidate_visual_target(
        self,
        target: VisualOperationTarget,
        *,
        operation_record: Mapping[str, Any],
        request_state: Mapping[str, Any],
        conversation_id: str,
        live_window_revalidator: Callable[[str, int], bool],
    ) -> bool:
        """Recheck evidence ownership/freshness and the live native window identity."""
        if not isinstance(target, VisualOperationTarget) or not callable(live_window_revalidator):
            return False
        try:
            operation_id, digest, request_id, conversation, envelope = self._validate_context(
                operation_record, request_state, conversation_id
            )
        except OperationTargetResolutionError:
            return False
        visual_policy = envelope.get("visual_observation")
        scope = envelope.get("scope")
        allowed = scope.get("application_targets") if isinstance(scope, Mapping) else None
        if (
            (operation_id, digest, request_id, conversation) != (
                target.operation_id, target.operation_digest, target.request_id, target.conversation_id
            )
            or operation_record.get("approval_id") != target.approval_id
            or not isinstance(allowed, list) or target.application_id not in allowed
            or not isinstance(visual_policy, Mapping)
            or visual_policy.get("local_capture_allowed") is not True
            or visual_policy.get("remote_provider_disclosure_allowed") is not False
        ):
            return False
        metadata = self._visual.get_metadata(
            target.evidence_ref,
            operation_id=target.operation_id,
            approval_id=target.approval_id,
            request_id=target.request_id,
            conversation_id=target.conversation_id,
            operation_digest=target.operation_digest,
        )
        if not isinstance(metadata, dict):
            return False
        frame = target.window_frame
        if (
            not isinstance(frame, Mapping)
            or set(frame) != {"x", "y", "width", "height"}
            or any(type(frame.get(key)) not in {int, float} for key in ("x", "y", "width", "height"))
            or any(not math.isfinite(float(frame[key])) for key in ("x", "y", "width", "height"))
            or abs(float(frame["x"])) > 100_000
            or abs(float(frame["y"])) > 100_000
            or not 0 < float(frame["width"]) <= 100_000
            or not 0 < float(frame["height"]) <= 100_000
            or type(target.image_width) is not int
            or type(target.image_height) is not int
            or not 1 <= target.image_width <= 4096
            or not 1 <= target.image_height <= 4096
            or target.image_width * target.image_height > 4_194_304
            or type(target.x_pixel) is not int or type(target.y_pixel) is not int
            or not 0 <= target.x_pixel < target.image_width
            or not 0 <= target.y_pixel < target.image_height
        ):
            return False
        normalized_frame = {key: float(frame[key]) for key in ("x", "y", "width", "height")}
        if (
            metadata.get("sha256") != target.evidence_sha256
            or metadata.get("application_id") != target.application_id
            or metadata.get("window_id") != target.window_id
            or metadata.get("width") != target.image_width
            or metadata.get("height") != target.image_height
            or metadata.get("window_frame") != normalized_frame
            or metadata.get("observed_at") != target.observed_at
        ):
            return False
        expected_scale_x = target.image_width / normalized_frame["width"]
        expected_scale_y = target.image_height / normalized_frame["height"]
        expected_origin = {"x": normalized_frame["x"], "y": normalized_frame["y"]}
        expected_normalized_x = (target.x_pixel + 0.5) / target.image_width
        expected_normalized_y = (target.y_pixel + 0.5) / target.image_height
        if (
            target.coordinate_space_version != "macos-cg-global-top-left.v1"
            or not isinstance(target.display_origin, Mapping)
            or dict(target.display_origin) != expected_origin
            or target.backing_scale_x != expected_scale_x
            or target.backing_scale_y != expected_scale_y
            or target.normalized_x != expected_normalized_x
            or target.normalized_y != expected_normalized_y
            or not 0.05 <= expected_scale_x <= 16
            or not 0.05 <= expected_scale_y <= 16
        ):
            return False
        if target.observation_ref is not None:
            if (
                not isinstance(target.ax_window_id, str)
                or type(target.process_id) is not int
                or not isinstance(target.process_instance_id, str)
                or not isinstance(target.ax_observed_at, str)
            ):
                return False
            snapshot = self._observations.get(
                target.observation_ref, request_id=target.request_id,
                application_id=target.application_id, window_id=target.ax_window_id,
            )
            if (
                snapshot is None or snapshot.status != "complete"
                or snapshot.process_id != target.process_id
                or snapshot.process_instance_id != target.process_instance_id
                or snapshot.observed_at != target.ax_observed_at
                or not self._fresh_observation(snapshot.observed_at)
            ):
                return False
        visual_payload = {
            "version": "myagent.operation-visual-target.v1",
            "operation_id": operation_id,
            "operation_digest": digest,
            "approval_id": target.approval_id,
            "request_id": request_id,
            "conversation_id": conversation,
            "evidence_ref": target.evidence_ref,
            "evidence_sha256": metadata["sha256"],
            "application_id": target.application_id,
            "window_id": target.window_id,
            "width": target.image_width,
            "height": target.image_height,
            "window_frame": normalized_frame,
            "coordinate_space_version": target.coordinate_space_version,
            "display_origin": dict(target.display_origin),
            "backing_scale_x": target.backing_scale_x,
            "backing_scale_y": target.backing_scale_y,
            "normalized_x": target.normalized_x,
            "normalized_y": target.normalized_y,
            "x_pixel": target.x_pixel,
            "y_pixel": target.y_pixel,
            "observed_at": metadata["observed_at"],
            "expires_at": metadata["expires_at"],
            "observation_ref": target.observation_ref,
            "ax_window_id": target.ax_window_id,
            "process_id": target.process_id,
            "process_instance_id": target.process_instance_id,
            "ax_observed_at": target.ax_observed_at,
        }
        if target.binding_ref != self._digest_ref("visual-target:v1:", visual_payload):
            return False
        try:
            return live_window_revalidator(target.application_id, target.window_id) is True
        except Exception:  # noqa: BLE001 — live window revalidation must fail closed.
            return False

    def bind_visual_click_target(
        self,
        target: VisualOperationTarget,
        *,
        process_id: int,
        native_ax_target: Mapping[str, Any],
        approved_selector: Mapping[str, Any] | None = None,
    ) -> Mapping[str, str | int | None]:
        """Bind the helper's point hit-test to one unique AX checkbox in the exact snapshot."""
        if (
            not isinstance(target, VisualOperationTarget)
            or not isinstance(target.observation_ref, str)
            or not isinstance(target.ax_window_id, str)
            or type(process_id) is not int or process_id <= 0
            or not isinstance(native_ax_target, Mapping)
            or set(native_ax_target) != {"ax_identifier", "role", "label", "value", "ax_window_id"}
        ):
            raise OperationTargetResolutionError("visual_click_ax_binding_invalid")
        identifier = native_ax_target.get("ax_identifier")
        role = native_ax_target.get("role")
        label = native_ax_target.get("label")
        value = native_ax_target.get("value")
        if (
            not isinstance(identifier, str) or not identifier or len(identifier) > 256
            or role != "AXCheckBox"
            or not isinstance(label, str) or not label or len(label) > 256
            or value not in {"true", "false"}
            or native_ax_target.get("ax_window_id") != target.ax_window_id
            or target.process_id != process_id
        ):
            raise OperationTargetResolutionError("visual_click_ax_binding_mismatch")
        if approved_selector is not None and (
            not isinstance(approved_selector, Mapping)
            or approved_selector.get("kind") != "visual_point"
            or approved_selector.get("role") != role
            or approved_selector.get("label") != label
            or approved_selector.get("identifier") != identifier
        ):
            raise OperationTargetResolutionError(
                "visual_click_ax_target_does_not_match_approved_selector"
            )
        snapshot = self._observations.get(
            target.observation_ref, request_id=target.request_id,
            application_id=target.application_id, window_id=target.ax_window_id,
        )
        if (
            snapshot is None or snapshot.status != "complete"
            or snapshot.process_id != target.process_id
            or snapshot.process_instance_id != target.process_instance_id
            or snapshot.observed_at != target.ax_observed_at
            or not self._fresh_observation(snapshot.observed_at)
        ):
            raise OperationTargetResolutionError("visual_click_ax_snapshot_stale_or_mismatched")
        matches = [item for item in snapshot.elements if item.ax_identifier == identifier]
        if len(matches) != 1:
            raise OperationTargetResolutionError("visual_click_ax_identifier_ambiguous")
        element = matches[0]
        if (
            element.identity_stable is not True or element.element_id != identifier
            or element.role != role or element.label != label
            or element.enabled is not True or element.value != value
        ):
            raise OperationTargetResolutionError("visual_click_ax_target_not_bound_to_snapshot")
        binding = self._observations.bind_target(
            target.observation_ref, request_id=target.request_id,
            application_id=target.application_id, window_id=target.ax_window_id,
            element_id=identifier,
        )
        if binding is None:
            raise OperationTargetResolutionError("visual_click_ax_target_no_longer_unique")
        return {
            "observation_ref": binding.observation_ref,
            "application_id": binding.application_id,
            "window_id": binding.window_id,
            "element_id": binding.element_id,
            "process_id": binding.process_id,
            "process_instance_id": binding.process_instance_id,
            "role": binding.role,
            "label": binding.label,
            "ax_identifier": binding.ax_identifier,
        }

    @staticmethod
    def _fresh_observation(value: str) -> bool:
        try:
            observed = datetime.fromisoformat(value.replace("Z", "+00:00"))  # noqa: FURB162 — retain Python 3.10 ISO-Z compatibility.
            now = datetime.now(timezone.utc)  # noqa: UP017 — retain Python 3.10 compatibility.
            return (
                observed.tzinfo is not None and observed.utcoffset() is not None
                and observed <= now + timedelta(seconds=2)
                and now - observed <= timedelta(seconds=30)
            )
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _validate_context(
        operation_record: Mapping[str, Any],
        request_state: Mapping[str, Any],
        conversation_id: str,
    ) -> tuple[str, str, str, str, Mapping[str, Any]]:
        if not isinstance(operation_record, Mapping) or not isinstance(request_state, Mapping):
            raise OperationTargetResolutionError("trusted_operation_context_missing")
        operation_id = operation_record.get("operation_id")
        digest = operation_record.get("operation_digest")
        request_id = operation_record.get("request_id")
        conversation = operation_record.get("conversation_id")
        policy_version = operation_record.get("policy_version")
        approval_id = operation_record.get("approval_id")
        envelope = operation_record.get("envelope")
        if (
            operation_record.get("status") not in {"approved", "executing"}
            or not isinstance(operation_id, str) or len(operation_id) != 32
            or any(char not in "0123456789abcdef" for char in operation_id)
            or not isinstance(digest, str) or len(digest) != 64
            or not isinstance(request_id, str) or not request_id
            or not isinstance(conversation, str) or conversation != conversation_id
            or not isinstance(policy_version, str)
            or not isinstance(operation_record.get("provider_id"), str) or not operation_record.get("provider_id")
            or not isinstance(operation_record.get("model_id"), str) or not operation_record.get("model_id")
            or not isinstance(approval_id, str) or not approval_id
            or not isinstance(envelope, Mapping)
            or not ComputerUseOperation.verify_digest(
                envelope, policy_version=policy_version, expected_digest=digest
            )
        ):
            raise OperationTargetResolutionError("operation_identity_or_digest_invalid")
        if (
            request_state.get("request_id") != request_id
            or request_state.get("computer_use_operation_id") != operation_id
            or request_state.get("status") != "awaiting_computer_use"
            or request_state.get("computer_use_enabled") is not True
            or request_state.get("provider") != operation_record.get("provider_id")
            or request_state.get("computer_use_model_id") != operation_record.get("model_id")
        ):
            raise OperationTargetResolutionError("request_operation_identity_mismatch")
        if envelope.get("operation_id") != operation_id or envelope.get("request_id") != request_id or envelope.get("conversation_id") != conversation:
            raise OperationTargetResolutionError("operation_envelope_identity_mismatch")
        return operation_id, digest, request_id, conversation, envelope

    @staticmethod
    def _digest_ref(prefix: str, payload: dict[str, Any]) -> str:
        canonical = json.dumps(
            payload, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"), allow_nan=False,
        ).encode("utf-8")
        return prefix + hashlib.sha256(canonical).hexdigest()
