from __future__ import annotations

from typing import Any, Mapping

WEB_INTERACTION_KEY = "web_interaction"
WEB_INTERACTION_VERSION = 2
SUPPORTED_WEB_INTERACTION_VERSIONS = frozenset({1, WEB_INTERACTION_VERSION})
SUPPORTED_SUBMIT_ACTIONS = frozenset({"click", "enter"})
SUPPORTED_RESPONSE_MODES = frozenset({"last_visible_text"})

_SELECTOR_LIMIT = 512
_SELECTOR_COUNT_LIMIT = 16


class WebInteractionValidationError(ValueError):
    """Raised when a declarative Web provider interaction contract is invalid."""


def normalize_web_interaction_configuration(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise WebInteractionValidationError("web_interaction must be an object")

    allowed = {
        "version",
        "input_selectors",
        "submit_selectors",
        "submit_action",
        "response_selectors",
        "response_mode",
        "discovery",
        "confidence",
        "evidence",
    }
    unknown = set(value) - allowed
    if unknown:
        raise WebInteractionValidationError(
            f"Unsupported web_interaction fields: {sorted(unknown)}"
        )

    version = value.get("version", 1)
    if version not in SUPPORTED_WEB_INTERACTION_VERSIONS:
        raise WebInteractionValidationError(
            f"Unsupported web_interaction version: {version}"
        )

    discovery = value.get("discovery")
    if version == WEB_INTERACTION_VERSION:
        if discovery not in {"behavioral", "extractor_behavioral"}:
            raise WebInteractionValidationError(
                "web_interaction.version 2 requires behavioral or extractor_behavioral discovery"
            )
        confidence = value.get("confidence")
        if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise WebInteractionValidationError(
                "web_interaction.confidence must be a number between 0 and 1"
            )
        evidence = value.get("evidence")
        if not isinstance(evidence, Mapping):
            raise WebInteractionValidationError(
                "web_interaction.evidence must be an object"
            )

    input_selectors = _normalize_selectors(
        value.get("input_selectors", ()), "input_selectors"
    )
    submit_selectors = _normalize_selectors(
        value.get("submit_selectors", ()), "submit_selectors"
    )
    response_selectors = _normalize_selectors(
        value.get("response_selectors", ()), "response_selectors"
    )

    submit_action = value.get("submit_action", "click")
    if submit_action not in SUPPORTED_SUBMIT_ACTIONS:
        raise WebInteractionValidationError(
            f"Unsupported submit_action: {submit_action}"
        )

    response_mode = value.get("response_mode", "last_visible_text")
    if response_mode not in SUPPORTED_RESPONSE_MODES:
        raise WebInteractionValidationError(
            f"Unsupported response_mode: {response_mode}"
        )

    if not input_selectors:
        raise WebInteractionValidationError(
            "web_interaction.input_selectors must contain at least one selector"
        )
    if submit_action == "click" and not submit_selectors:
        raise WebInteractionValidationError(
            "web_interaction.submit_selectors must contain at least one selector for click action"
        )
    if not response_selectors:
        raise WebInteractionValidationError(
            "web_interaction.response_selectors must contain at least one selector"
        )

    normalized = {
        "version": version,
        "input_selectors": input_selectors,
        "submit_selectors": submit_selectors,
        "submit_action": submit_action,
        "response_selectors": response_selectors,
        "response_mode": response_mode,
    }
    if version == WEB_INTERACTION_VERSION:
        normalized.update(
            {
                "discovery": discovery,
                "confidence": float(value["confidence"]),
                "evidence": dict(value["evidence"]),
            }
        )
    return normalized


def validate_provider_configuration(
    provider_type: str,
    configuration: Mapping[str, Any],
) -> None:
    if not isinstance(configuration, Mapping):
        raise ValueError("Provider configuration must be an object")

    interaction = configuration.get(WEB_INTERACTION_KEY)
    if interaction is not None:
        if provider_type != "web":
            raise ValueError(
                "web_interaction configuration is supported only for web providers"
            )
        normalize_web_interaction_configuration(interaction)


def _normalize_selectors(value: Any, field_name: str) -> list[str]:
    if not isinstance(value, (list, tuple)):
        raise WebInteractionValidationError(
            f"web_interaction.{field_name} must be a list of strings"
        )
    if len(value) > _SELECTOR_COUNT_LIMIT:
        raise WebInteractionValidationError(
            f"web_interaction.{field_name} exceeds selector limit"
        )

    normalized: list[str] = []
    for selector in value:
        if not isinstance(selector, str) or not selector.strip():
            raise WebInteractionValidationError(
                f"web_interaction.{field_name} must contain non-empty strings"
            )
        selector = selector.strip()
        if len(selector) > _SELECTOR_LIMIT:
            raise WebInteractionValidationError(
                f"web_interaction.{field_name} selector is too long"
            )
        normalized.append(selector)
    return normalized
