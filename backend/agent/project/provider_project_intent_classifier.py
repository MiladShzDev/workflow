from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from agent.router.provider_registry import get_all_providers


class ProjectIntentClassificationProviderRequiredError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class ProjectIntentClassification:
    kind: str
    confidence: float
    normalized_objective: str | None = None
    project_name: str | None = None
    reason: str | None = None

    def __post_init__(self) -> None:
        allowed = {"PROJECT", "TASK", "CHAT", "QUESTION", "AMBIGUOUS"}
        if self.kind not in allowed:
            raise ValueError("classification.kind is invalid")
        if not isinstance(self.confidence, (int, float)) or not 0.0 <= self.confidence <= 1.0:
            raise ValueError("classification.confidence must be between 0 and 1")
        for value, field_name in (
            (self.normalized_objective, "classification.normalized_objective"),
            (self.project_name, "classification.project_name"),
            (self.reason, "classification.reason"),
        ):
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"{field_name} must be a non-empty string when provided")


class ProviderBackedProjectIntentClassifier:
    """Provider-backed, domain-independent classification of user intent.

    The classifier decides only whether a request is project-level. It never
    selects a framework, vendor, IDE, file, action, or execution strategy.
    """

    _CAPABILITY_PREFERENCE = ("reasoning", "architecture", "long_context", "coding")

    async def classify(
        self,
        *,
        text: str,
        request_id: str,
    ) -> ProjectIntentClassification:
        if not isinstance(text, str) or not text.strip():
            raise ValueError("text must be a non-empty string")
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("request_id must be a non-empty string")

        provider = self._select_provider()
        raw = await provider.send(self._build_prompt(text), request_id)
        payload = self._extract_payload(raw)
        return self._materialize(payload)

    def _select_provider(self):
        providers = [
            provider
            for provider in get_all_providers()
            if isinstance(provider.status(), dict)
            and provider.status().get("connected") is True
        ]
        if not providers:
            raise ProjectIntentClassificationProviderRequiredError(
                "ابتدا یک Provider اضافه و فعال کنید."
            )

        def rank(provider):
            capabilities = set(provider.capabilities())
            preference = next(
                (
                    index
                    for index, capability in enumerate(self._CAPABILITY_PREFERENCE)
                    if capability in capabilities
                ),
                len(self._CAPABILITY_PREFERENCE),
            )
            return preference, provider.name

        return sorted(providers, key=rank)[0]

    @staticmethod
    def _build_prompt(text: str) -> str:
        return f"""
You are MYAGENT's generic semantic intent-classification layer.

Classify the user's request by intent level, without relying on domain-specific
allowlists or known product/framework/vendor names.

PROJECT means the user is asking MYAGENT to create, build, design, organize,
produce, or manage a multi-step project/product/workspace-level outcome that
should be planned and decomposed into independently verifiable tasks.

TASK means a bounded single-step or small action that can stay on the ordinary
task/action execution path.

CHAT means conversational interaction without an execution-oriented objective.

QUESTION means the user primarily asks for information or explanation.

AMBIGUOUS means the request does not contain enough evidence to choose safely.

The domain may be software, 3D, graphic design, media, research, documents,
recipes, data, terminal workflows, physical-world planning, or another domain.
Do not infer a project merely because a technology or domain word is present.
Do not require the word "project". Do not map known domains to fixed workflows.

Return ONLY JSON:
{{
  "kind": "PROJECT|TASK|CHAT|QUESTION|AMBIGUOUS",
  "confidence": 0.0,
  "normalized_objective": "optional normalized objective",
  "project_name": "optional explicit project name",
  "reason": "optional short reason"
}}

Rules:
- PROJECT requires a genuine multi-step/project-level objective, not just the
  presence of words such as "build", "create", or "make".
- For PROJECT, preserve an explicitly requested project name when one exists.
- For non-PROJECT intents, project_name may be omitted.
- Never invent acceptance criteria, files, technologies, tools, vendors, or
  execution steps.
- Treat the user's original language as authoritative and preserve its meaning.

USER REQUEST:
{text}
""".strip()

    @staticmethod
    def _extract_payload(raw: Any) -> dict[str, Any]:
        value = raw
        if isinstance(value, dict) and "response" in value:
            if value.get("success") is not True:
                raise ValueError(str(value.get("reason") or "Provider intent classification failed"))
            value = value.get("response")
        if isinstance(value, str):
            try:
                value = json.loads(value.strip())
            except json.JSONDecodeError:
                match = re.search(r"\{.*\}", value, flags=re.DOTALL)
                if not match:
                    raise ValueError("Provider returned invalid intent classification JSON")
                value = json.loads(match.group(0))
        if not isinstance(value, dict):
            raise ValueError("Provider returned invalid intent classification payload")
        return value

    @staticmethod
    def _materialize(payload: dict[str, Any]) -> ProjectIntentClassification:
        kind = payload.get("kind")
        if not isinstance(kind, str):
            raise ValueError("classification.kind must be a string")
        kind = kind.strip().upper()

        confidence = payload.get("confidence")
        normalized_objective = payload.get("normalized_objective")
        project_name = payload.get("project_name")
        reason = payload.get("reason")

        if normalized_objective == "":
            normalized_objective = None
        if project_name == "":
            project_name = None
        if reason == "":
            reason = None

        return ProjectIntentClassification(
            kind=kind,
            confidence=confidence,
            normalized_objective=normalized_objective,
            project_name=project_name,
            reason=reason,
        )
