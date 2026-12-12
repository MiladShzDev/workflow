"""UMRP orchestration for the ComfyUI node-package set lifecycle.

The service joins a freshly resolved signed ComfyUI Runtime candidate to an
application-owned immutable node-admission catalog. It deliberately publishes
only inert package files; it never activates or executes Custom Nodes.
"""
from __future__ import annotations

import asyncio
import os
import stat
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from threading import Event

from agent.inference.comfyui_catalog import (
    ComfyUICatalogError,
    ComfyUINodeAdmissionCatalog,
)
from agent.inference.comfyui_package_installer import (
    ComfyUINodePackageInstallError,
    ComfyUINodePackageSetInstaller,
)
from agent.inference.comfyui_umrp_binding import (
    ComfyUIRuntimeNodeSetPlanBinding,
    ComfyUIUMRPBindingError,
    build_comfyui_node_set_consent_review,
)
from agent.inference.runtime_consent_workflow import (
    RuntimeConsentDecisionStore,
    RuntimeConsentReview,
)


class ComfyUIUMRPServiceError(RuntimeError):
    """Stable fail-closed error from ComfyUI Runtime/node-set orchestration."""

    def __init__(self, code: str) -> None:
        self.code = code
        self.operation_error_code = (
            "RUNTIME_INSTALL_CANCELLED"
            if code == "COMFYUI_NODE_PACKAGE_INSTALL_CANCELLED"
            else code.upper()
        )
        super().__init__(code)


@dataclass(frozen=True, slots=True)
class ComfyUIUMRPReviewContext:
    """Server-held context for one short-lived review session."""

    runtime_version: str
    root_package_ids: tuple[str, ...]
    binding: ComfyUIRuntimeNodeSetPlanBinding
    review: RuntimeConsentReview


class ComfyUIUMRPService:
    """Compose existing Runtime trust, consent, operation and package authorities."""

    def __init__(
        self,
        *,
        candidate_provider,
        node_catalog: ComfyUINodeAdmissionCatalog,
        package_store_root: Path,
    ) -> None:
        if (
            candidate_provider is None
            or not callable(getattr(candidate_provider, "resolve_trusted_candidate", None))
            or not isinstance(node_catalog, ComfyUINodeAdmissionCatalog)
            or not isinstance(package_store_root, Path)
        ):
            raise ComfyUIUMRPServiceError("COMFYUI_UMRP_SERVICE_CONFIGURATION_INVALID")
        self._provider = candidate_provider
        self._catalog = node_catalog
        self._package_store_root = package_store_root

    def _resolve_binding(
        self,
        runtime_version: str,
        root_package_ids: tuple[str, ...],
    ) -> ComfyUIRuntimeNodeSetPlanBinding:
        if (
            not isinstance(runtime_version, str)
            or not runtime_version
            or len(runtime_version) > 128
            or not isinstance(root_package_ids, tuple)
        ):
            raise ComfyUIUMRPServiceError("COMFYUI_UMRP_REVIEW_INPUT_INVALID")
        try:
            candidate = self._provider.resolve_trusted_candidate(
                "comfyui", runtime_version
            )
            plan = self._catalog.resolve_package_set(root_package_ids)
            return ComfyUIRuntimeNodeSetPlanBinding.resolve(
                candidate=candidate,
                expected_runtime_id="comfyui",
                node_package_set_plan=plan,
            )
        except (ComfyUICatalogError, ComfyUIUMRPBindingError) as exc:
            raise ComfyUIUMRPServiceError(getattr(exc, "code", "COMFYUI_UMRP_BINDING_FAILED")) from exc
        except Exception as exc:
            code = str(exc).strip().lower()
            if not code or len(code) > 96 or not code.replace("_", "").isalnum():
                code = "comfyui_runtime_candidate_unavailable"
            raise ComfyUIUMRPServiceError(code) from exc

    def create_review(
        self,
        *,
        runtime_version: str,
        root_package_ids: tuple[str, ...],
    ) -> tuple[RuntimeConsentReview, ComfyUIUMRPReviewContext]:
        binding = self._resolve_binding(runtime_version, root_package_ids)
        try:
            review = build_comfyui_node_set_consent_review(binding, self._catalog)
        except ComfyUIUMRPBindingError as exc:
            raise ComfyUIUMRPServiceError(exc.code) from exc
        context = ComfyUIUMRPReviewContext(
            runtime_version=runtime_version,
            root_package_ids=root_package_ids,
            binding=binding,
            review=review,
        )
        return review, context

    def resolve_current(
        self,
        context: ComfyUIUMRPReviewContext,
    ) -> RuntimeConsentReview | None:
        if not isinstance(context, ComfyUIUMRPReviewContext):
            raise ComfyUIUMRPServiceError("COMFYUI_UMRP_REVIEW_CONTEXT_INVALID")
        _binding = self._resolve_binding(
            context.runtime_version,
            context.root_package_ids,
        )
        try:
            current = build_comfyui_node_set_consent_review(_binding, self._catalog)
        except ComfyUIUMRPBindingError as exc:
            raise ComfyUIUMRPServiceError(exc.code) from exc
        return current if current == context.review else None

    def _ensure_package_store(self) -> None:
        root = self._package_store_root
        parent = root.parent
        try:
            parent_info = parent.lstat()
            if (
                not stat.S_ISDIR(parent_info.st_mode)
                or stat.S_ISLNK(parent_info.st_mode)
                or (os.name != "nt" and stat.S_IMODE(parent_info.st_mode) & 0o077)
                or (hasattr(os, "getuid") and parent_info.st_uid != os.getuid())
            ):
                raise ComfyUIUMRPServiceError("COMFYUI_NODE_PACKAGE_STORE_INVALID")
            if root.is_symlink():
                raise ComfyUIUMRPServiceError("COMFYUI_NODE_PACKAGE_STORE_INVALID")
            if not root.exists():
                root.mkdir(mode=0o700)
            info = root.lstat()
            if (
                not stat.S_ISDIR(info.st_mode)
                or stat.S_ISLNK(info.st_mode)
                or (os.name != "nt" and stat.S_IMODE(info.st_mode) & 0o077)
                or (hasattr(os, "getuid") and info.st_uid != os.getuid())
            ):
                raise ComfyUIUMRPServiceError("COMFYUI_NODE_PACKAGE_STORE_INVALID")
        except ComfyUIUMRPServiceError:
            raise
        except OSError as exc:
            raise ComfyUIUMRPServiceError("COMFYUI_NODE_PACKAGE_STORE_UNAVAILABLE") from exc

    async def install_approved(
        self,
        *,
        context: ComfyUIUMRPReviewContext,
        decision_id: str,
        decision_store: RuntimeConsentDecisionStore,
        cancel_event: Event,
        progress: Callable[[dict[str, object]], None],
    ) -> dict[str, object]:
        if (
            not isinstance(context, ComfyUIUMRPReviewContext)
            or not isinstance(decision_store, RuntimeConsentDecisionStore)
            or not callable(getattr(cancel_event, "is_set", None))
            or not callable(progress)
        ):
            raise ComfyUIUMRPServiceError("COMFYUI_UMRP_INSTALL_INPUT_INVALID")
        current = await asyncio.to_thread(self.resolve_current, context)
        if current is None:
            raise ComfyUIUMRPServiceError("COMFYUI_UMRP_REVIEW_STALE")
        self._ensure_package_store()
        installer = ComfyUINodePackageSetInstaller(self._package_store_root)
        try:
            return await installer.install_approved(
                catalog=self._catalog,
                binding=context.binding,
                reviewed=context.review,
                current=current,
                decision_id=decision_id,
                decision_store=decision_store,
                cancel_event=cancel_event,
                progress=progress,
            )
        except ComfyUINodePackageInstallError as exc:
            raise ComfyUIUMRPServiceError(exc.code) from exc
        finally:
            await installer.close()
