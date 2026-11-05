"""Fail-closed binding between explicit user app-launch intent and proposals.

The model proposes an application name, but the registered Desktop request is the
source of user intent. This module extracts only a narrow, explicit launch
command from the latest User turn and compares it with the proposed target.
"""
from __future__ import annotations

import re


_ENGLISH_LAUNCH = re.compile(
    r"(?:please\s+)?(?:open|launch|start)\s+(?:the\s+)?(.+?)"
    r"(?:\s+(?:app|application))?[.!?؟]*",
    re.IGNORECASE,
)
_PERSIAN_LAUNCH = re.compile(
    r"(?:لطفاً\s+)?(?:برنامه\s+)?(.+?)\s+(?:را|رو)\s+(?:باز|اجرا)\s+کن[.!؟]*"
)
_USER_TURN = re.compile(
    r"(?:^|\n)User:\s*(.*?)(?=\n\n(?:Assistant|User):|\Z)",
    re.DOTALL,
)
_CONTROL_OR_PATH = re.compile(r"[\x00-\x1f/\\]")


def _normalize_name(value: str) -> str | None:
    if not isinstance(value, str):
        return None
    name = value.strip().strip(" \t\r\n.,،؛:!?؟\"'“”")
    if name.lower().endswith(".app"):
        name = name[:-4].strip()
    if not name or len(name) > 128 or _CONTROL_OR_PATH.search(name):
        return None
    name = " ".join(name.replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ").casefold().split())
    aliases = {
        "ماشین حساب": "calculator",
        "ماشین جساب": "calculator",
        "حسابگر": "calculator",
        "calculator": "calculator",
        "textedit": "textedit",
        "ویرایشگر متن": "textedit",
    }
    return aliases.get(name, name)


def latest_user_turn(request_prompt: str) -> str | None:
    """Return the final Desktop-registered User turn, excluding appended policy."""
    if not isinstance(request_prompt, str) or not request_prompt.strip():
        return None
    matches = list(_USER_TURN.finditer(request_prompt))
    if not matches:
        return None
    message = matches[-1].group(1)
    for marker in ("\n\nCOMPUTER USE OUTPUT CONTRACT", "\n\nCOMPUTER USE"):
        if marker in message:
            message = message.split(marker, 1)[0]
    return message.strip() or None


def requested_application(request_prompt: str) -> str | None:
    """Resolve an explicit English/Persian app-launch command; ambiguity fails closed."""
    message = latest_user_turn(request_prompt)
    if message is None:
        return None
    normalized_message = " ".join(message.split())
    match = _ENGLISH_LAUNCH.fullmatch(normalized_message)
    if match is None:
        match = _PERSIAN_LAUNCH.fullmatch(normalized_message)
    if match is None:
        return None
    target = match.group(1).strip()
    target = re.sub(r"\s+(?:app|application)$", "", target, flags=re.IGNORECASE)
    return _normalize_name(target)


def proposal_matches_launch_intent(request_prompt: str, proposed_application: str) -> bool:
    expected = requested_application(request_prompt)
    actual = _normalize_name(proposed_application)
    return expected is not None and actual is not None and expected == actual
