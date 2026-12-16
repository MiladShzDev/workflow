"""Fail-closed binding between explicit user app-launch intent and proposals.

The model proposes an application name, but the registered Desktop request is the
source of user intent. This module extracts only a narrow, explicit launch
command from the latest User turn and compares it with the proposed target.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Iterable

_ENGLISH_LAUNCH = re.compile(
    r"(?:please\s+)?(?:open|launch|start)\s+(?:the\s+)?(.+?)"
    r"(?:\s+(?:app|application))?[.!?؟]*",
    re.IGNORECASE,
)
_PERSIAN_LAUNCH = re.compile(
    r"(?:لطفاً\s+)?(?:برنامه\s+)?(.+?)\s+(?:را|رو)\s+(?:باز|اجرا)\s+کن[.!؟]*"
)
_PERSIAN_COMPOUND_LAUNCH = re.compile(
    r"(?:لطفاً\s+)?(?:برنامه\s+)?(.+?)\s+(?:را|رو)\s+(?:باز|اجرا)\s+کن"
    r"\s+و\s+.+[.!؟]*"
)
_ENGLISH_COMPOUND_LAUNCH = re.compile(
    r"(?:please\s+)?(?:open|launch|start)\s+(?:the\s+)?(.+?)"
    r"(?:\s+(?:app|application))?\s+and\s+.+[.!?]*",
    re.IGNORECASE,
)
_USER_TURN = re.compile(
    r"(?:^|\n)User:\s*(.*?)(?=\n\n(?:Assistant|User):|\Z)",
    re.DOTALL,
)
_CONTROL_OR_PATH = re.compile(r"[\x00-\x1f/\\]")


_CATALOG_LOCK = threading.RLock()
_INSTALLED_APPLICATION_NAMES: dict[str, str | None] = {}


def _catalog_key(value: str) -> str | None:
    if not isinstance(value, str):
        return None
    normalized = " ".join(value.replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ").casefold().split())
    return normalized or None


def replace_installed_application_catalog(applications: Iterable[tuple[str, str]]) -> None:
    """Atomically replace exact installed-app name/bundle mappings in memory."""
    updated: dict[str, str | None] = {}
    for name, bundle_id in applications:
        if (
            not isinstance(name, str) or not name.strip() or len(name) > 256
            or "/" in name or "\\" in name
            or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in name)
            or not isinstance(bundle_id, str)
            or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]{0,255}", bundle_id) is None
        ):
            continue
        for candidate in (name, bundle_id):
            key = _catalog_key(candidate)
            if key is None:
                continue
            existing = updated.get(key)
            if key not in updated:
                updated[key] = bundle_id
            elif existing != bundle_id:
                updated[key] = None
    with _CATALOG_LOCK:
        _INSTALLED_APPLICATION_NAMES.clear()
        _INSTALLED_APPLICATION_NAMES.update(updated)


def installed_application_catalog_size() -> int:
    with _CATALOG_LOCK:
        return len({value for value in _INSTALLED_APPLICATION_NAMES.values() if value is not None})


def installed_application_name_is_ambiguous(value: str) -> bool:
    normalized = _normalize_name(value)
    key = _catalog_key(normalized) if normalized is not None else None
    if key is None:
        return False
    with _CATALOG_LOCK:
        return key in _INSTALLED_APPLICATION_NAMES and _INSTALLED_APPLICATION_NAMES[key] is None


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
        "ویرایش متن": "textedit",
        "visual studio code": "visual studio code",
        "vscode": "visual studio code",
    }
    normalized = aliases.get(name, name)
    # Accept only exact canonical IDs already present in the trusted map.
    for application_id in _CANONICAL_APPLICATION_IDS.values():
        if normalized == application_id.casefold():
            return application_id.casefold()
    catalog_key = _catalog_key(normalized)
    if catalog_key is not None:
        with _CATALOG_LOCK:
            installed_bundle_id = _INSTALLED_APPLICATION_NAMES.get(catalog_key)
        if installed_bundle_id is not None:
            return installed_bundle_id.casefold()
    return normalized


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
    match = _ENGLISH_COMPOUND_LAUNCH.fullmatch(normalized_message)
    if match is None:
        match = _PERSIAN_COMPOUND_LAUNCH.fullmatch(normalized_message)
    if match is None:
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
    if expected is None or actual is None:
        return False
    expected_bundle_id = application_id_for_name(expected)
    actual_bundle_id = application_id_for_name(proposed_application)
    if expected_bundle_id is not None and actual_bundle_id is not None:
        return expected_bundle_id.casefold() == actual_bundle_id.casefold()
    return expected == actual

_FOCUS_ENGLISH = (
    re.compile(r"(?:please\s+)?focus\s+(?:the\s+)?(.+?)(?:\s+(?:app|application))?[.!?]*", re.IGNORECASE),
    re.compile(r"(?:please\s+)?bring\s+(?:the\s+)?(.+?)(?:\s+(?:app|application))?\s+to\s+the\s+front[.!?]*", re.IGNORECASE),
)
_FOCUS_PERSIAN = (
    re.compile(r"(?:برنامه\s+)?(.+?)\s+را\s+(?:فعال|فوکوس)\s+کن[.!؟]*"),
    re.compile(r"(?:برنامه\s+)?(.+?)\s+را\s+بیار\s+جلو[.!؟]*"),
    re.compile(r"پنجره\s+(.+?)\s+را\s+بیار\s+جلو[.!؟]*"),
)
_COMPOUND_LAUNCH_FOCUS_ENGLISH = re.compile(
    r"(?:please\s+)?(?:open|launch|start)\s+(?:the\s+)?(.+?)"
    r"(?:\s+(?:app|application))?\s+and\s+(?:then\s+)?"
    r"(?:focus\s+(?:it|the\s+same\s+app)|bring\s+(?:it|the\s+same\s+app)\s+to\s+the\s+front)[.!?]*",
    re.IGNORECASE,
)
_COMPOUND_LAUNCH_FOCUS_PERSIAN = re.compile(
    r"(?:لطفاً\s+)?(?:برنامه\s+)?(.+?)\s+(?:را|رو)\s+(?:باز|اجرا)\s+کن"
    r"\s+و\s+(?:(?:آن|همان)\s+را\s+)?(?:فعال|فوکوس)\s+کن[.!؟]*"
)
_PERSIAN_COMPOUND_LAUNCH_FOCUS_INTERACTION = re.compile(
    r"(?:لطفاً\s+)?(?:برنامه\s+)?(.+?)\s+(?:را|رو)\s+(?:باز|اجرا)\s+کن"
    r"\s+و\s+(?:داخل|در)\s+پنجره(?:‌ی|\s+ی)?\s+برنامه\s+"
    r"(?:را\s+)?(?:focus|فوکوس)\s+کن\s+و\s+"
    r"(?:بنویس?|تایپ کن|وارد کن)\s+.+",
    re.IGNORECASE,
)
_OBSERVE_ENGLISH = (
    re.compile(r"(?:please\s+)?(?:read|inspect|observe)\s+(?:the\s+)?(?:(?:currently\s+)?visible\s+)?(?:ui\s+text|text|ui)\s+(?:in|of)\s+(?:the\s+)?(.+?)(?:\s*\(application\s+bundle\s+id:\s*[A-Za-z0-9.-]+\))?(?:\s+(?:app|application))?[.!?]*", re.IGNORECASE),
    re.compile(r"(?:please\s+)?(?:inspect|observe)\s+(?:the\s+)?(.+?)(?:\s+(?:app|application))?\s+ui[.!?]*", re.IGNORECASE),
)
_OBSERVE_PERSIAN = (
    re.compile(r"(?:متن|محتوای)\s+(?:پنجره\s+)?(?:برنامه\s+)?(.+?)\s+را\s+بخوان[.!؟]*"),
    re.compile(r"(?:رابط\s+کاربری|صفحه|پنجره)\s+(.+?)\s+را\s+(?:مشاهده|بررسی)\s+کن[.!؟]*"),
)
_PERSIAN_COMPOUND_INTERACTION = re.compile(
    r"(?:لطفاً\s+)?(?:برنامه\s+)?(.+?)\s+(?:را|رو)\s+(?:باز|اجرا)\s+کن"
    r"\s+و\s+(?:داخل آن|در آن|توی آن)\s+(?:بنویس?|تایپ کن|وارد کن|کلیک کن|انتخاب کن)\b.+",
)
_ENGLISH_COMPOUND_INTERACTION = re.compile(
    r"(?:please\s+)?(?:open|launch|start)\s+(?:the\s+)?(.+?)"
    r"(?:\s+(?:app|application))?\s+and\s+"
    r"(?:type|write|enter|paste|click|select)\b.+",
    re.IGNORECASE,
)
_PERSIAN_DIRECT_INTERACTION = re.compile(
    r"(?:لطفاً\s+)?(?:در|داخل|توی)\s+(.+?)\s+"
    r"(?:بنویس|تایپ کن|وارد کن|کلیک کن|انتخاب کن)\b.+",
)
_ENGLISH_DIRECT_INTERACTION = re.compile(
    r"(?:please\s+)?(?:type|write|enter|paste|click|select)\b.+?"
    r"\s+(?:in|into)\s+(?:the\s+)?(.+?)(?:\s+(?:app|application))?[.!?]*",
    re.IGNORECASE,
)
_BUNDLE_TO_NAME = {
    "com.apple.textedit": "textedit",
    "com.apple.calculator": "calculator",
    "com.apple.finder": "finder",
    "com.apple.safari": "safari",
    "com.microsoft.vscode": "visual studio code",
}
_CANONICAL_APPLICATION_IDS = {
    "com.apple.textedit": "com.apple.TextEdit",
    "com.apple.calculator": "com.apple.calculator",
    "com.apple.finder": "com.apple.finder",
    "com.apple.safari": "com.apple.Safari",
    "com.microsoft.vscode": "com.microsoft.VSCode",
}

def application_id_for_name(value: str) -> str | None:
    """Resolve one exact, unambiguous application name to its bundle ID."""
    normalized = _normalize_name(value)
    if normalized is None:
        return None
    key = _catalog_key(normalized)
    if key is not None:
        with _CATALOG_LOCK:
            if key in _INSTALLED_APPLICATION_NAMES:
                return _INSTALLED_APPLICATION_NAMES[key]
    canonical_ids = {
        application_id.casefold(): application_id
        for application_id in _CANONICAL_APPLICATION_IDS.values()
    }
    if normalized in canonical_ids:
        return canonical_ids[normalized]
    matches = [
        application_id
        for application_id, name in _BUNDLE_TO_NAME.items()
        if name == normalized
    ]
    return _CANONICAL_APPLICATION_IDS[matches[0]] if len(matches) == 1 else None


def requested_task_postcondition(task: str) -> dict[str, str] | None:
    """Derive one verifiable app end-state only from an exact user task directive."""
    if not isinstance(task, str) or not task.strip():
        return None
    request_prompt = task if latest_user_turn(task) is not None else f"User: {task}"
    user_task = latest_user_turn(request_prompt)
    if user_task is None:
        return None
    normalized_task = user_task.strip()
    if (
        not normalized_task
        or "\n" in normalized_task
        or ";" in normalized_task
        or re.search(r"[.!?]\s+\S", normalized_task)
        or re.search(
            r"\b(?:then|after that|and then)\b|سپس|بعد از آن",
            normalized_task,
            re.IGNORECASE,
        )
    ):
        return None

    has_conjunction = (
        re.search(r"\band\b|(?:^|\s)و(?:\s|$)", normalized_task, re.IGNORECASE)
        is not None
    )
    focused_target = requested_focus_application(request_prompt)
    if focused_target is not None:
        normalized_directive = normalized_task.rstrip(".!?").strip()
        compound_focus = (
            _COMPOUND_LAUNCH_FOCUS_ENGLISH.fullmatch(normalized_directive) is not None
            or _COMPOUND_LAUNCH_FOCUS_PERSIAN.fullmatch(normalized_directive) is not None
        )
        if has_conjunction and not compound_focus:
            return None
        condition = "application_focused"
        target = focused_target
        required_tool = None
    else:
        # Do not derive a weaker app-only condition from a multi-action Task.
        if has_conjunction:
            return None
        observed_target = requested_observation_application(request_prompt)
        if observed_target is not None:
            condition = "application_focused"
            target = observed_target
            required_tool = "observe_application"
        else:
            if requested_compound_interaction_application(request_prompt) is not None:
                return None
            launched_target = requested_application(request_prompt)
            if launched_target is None:
                return None
            condition = "application_running"
            target = launched_target
            required_tool = None

    application_id = application_id_for_name(target)
    if application_id is None:
        return None
    postcondition = {"condition": condition, "application_id": application_id}
    if required_tool is not None:
        postcondition["required_tool"] = required_tool
    return postcondition

def _explicit_target(request_prompt: str, patterns: tuple[re.Pattern, ...]) -> str | None:
    message = latest_user_turn(request_prompt)
    if message is None:
        return None
    normalized = " ".join(message.split())
    matches = [pattern.fullmatch(normalized) for pattern in patterns]
    matched = [match.group(1).strip() for match in matches if match is not None]
    if len(matched) != 1:
        return None
    return _normalize_name(matched[0])


def requested_focus_application(request_prompt: str) -> str | None:
    """Resolve an explicit focus command, including a same-target compound launch."""
    explicit = _explicit_target(request_prompt, _FOCUS_ENGLISH + _FOCUS_PERSIAN)
    if explicit is not None:
        return explicit
    message = latest_user_turn(request_prompt)
    if message is None:
        return None
    normalized = " ".join(message.split())
    match = _COMPOUND_LAUNCH_FOCUS_ENGLISH.fullmatch(normalized)
    if match is None:
        match = _COMPOUND_LAUNCH_FOCUS_PERSIAN.fullmatch(normalized)
    if match is None:
        match = _PERSIAN_COMPOUND_LAUNCH_FOCUS_INTERACTION.fullmatch(normalized)
    return _normalize_name(match.group(1)) if match is not None else None


def proposal_matches_focus_intent(request_prompt: str, proposed_application: str) -> bool:
    expected = requested_focus_application(request_prompt)
    actual = _normalize_name(proposed_application)
    return expected is not None and actual is not None and expected == actual


def requested_observation_application(request_prompt: str) -> str | None:
    """Resolve the leading explicit observation directive for one application."""
    message = latest_user_turn(request_prompt)
    if message is None:
        return None
    normalized = " ".join(message.split())
    # Observation requests commonly append read-only/safety constraints after
    # the target sentence. Bind the application from that first directive,
    # rather than requiring the entire multi-paragraph user turn to match.
    first_sentence = re.match(r"^(.+?[.!?])(?:\s|$)", normalized)
    directive = first_sentence.group(1) if first_sentence is not None else normalized
    return _explicit_target(f"User: {directive}", _OBSERVE_ENGLISH + _OBSERVE_PERSIAN)


def requested_compound_interaction_application(request_prompt: str) -> str | None:
    """Resolve the explicitly named app in a launch-then-interact request."""
    message = latest_user_turn(request_prompt)
    if message is None:
        return None
    normalized = " ".join(message.split())
    match = _ENGLISH_COMPOUND_INTERACTION.fullmatch(normalized)
    if match is None:
        match = _PERSIAN_COMPOUND_INTERACTION.fullmatch(normalized)
    if match is None:
        match = _PERSIAN_COMPOUND_LAUNCH_FOCUS_INTERACTION.fullmatch(normalized)
    if match is None:
        match = _ENGLISH_DIRECT_INTERACTION.fullmatch(normalized)
    if match is None:
        match = _PERSIAN_DIRECT_INTERACTION.fullmatch(normalized)
    return _normalize_name(match.group(1)) if match is not None else None


_GLOBAL_DISCOVERY_PERSIAN = (
    re.compile(r"(?:فهرست|لیست).{0,100}برنامه(?:‌های|های)\s+در\s+حال\s+اجرا", re.IGNORECASE),
    re.compile(r"عنوان\s+پنجره(?:‌های|های).{0,80}(?:قابل\s+مشاهده|نمایان)", re.IGNORECASE),
)
_GLOBAL_DISCOVERY_ENGLISH = (
    re.compile(r"\b(?:list|show)\b.{0,100}\brunning\s+(?:apps|applications)\b", re.IGNORECASE),
    re.compile(r"\bvisible\s+window\s+titles?\b", re.IGNORECASE),
)

_GLOBAL_DISCOVERY_TARGET_ENGLISH = re.compile(
    r"\b(?:for|of|in)\s+(?:the\s+)?"
    r"(?!each\b|all\b|every\b|them\b|running\b|apps?\b|applications?\b|windows?\b|titles?\b)"
    r"([A-Za-z][A-Za-z0-9._ -]{1,63}?)(?=\s*(?:[.!?,;:]|$))",
    re.IGNORECASE,
)
_GLOBAL_DISCOVERY_TARGET_PERSIAN = re.compile(
    r"(?:برای|از|در)\s+(?:برنامه\s+)?"
    r"(?!همه\b|تمام\b|هر\b|آن‌ها\b|آنها\b)"
    r"([A-Za-z0-9._-]{2,64}|[\u0600-\u06FF]{2,32})(?=\s*(?:[.!؟،؛]|$))",
    re.IGNORECASE,
)


def requested_running_application_discovery(request_prompt: str) -> bool:
    """Recognize only an explicit global running-app/window-title inventory request."""
    message = latest_user_turn(request_prompt)
    if message is None:
        return False
    normalized = " ".join(message.split())
    persian = all(pattern.search(normalized) for pattern in _GLOBAL_DISCOVERY_PERSIAN)
    english = all(pattern.search(normalized) for pattern in _GLOBAL_DISCOVERY_ENGLISH)
    if not (persian or english):
        return False
    # A global inventory request cannot be combined with target-specific
    # launch/focus or direct interaction intent.
    if requested_application(request_prompt) is not None:
        return False
    if requested_focus_application(request_prompt) is not None:
        return False
    if requested_compound_interaction_application(request_prompt) is not None:
        return False
    if requested_observation_application(request_prompt) is not None:
        return False
    if _GLOBAL_DISCOVERY_TARGET_ENGLISH.search(normalized) is not None:
        return False
    if _GLOBAL_DISCOVERY_TARGET_PERSIAN.search(normalized) is not None:  # noqa: SIM103
        return False
    return True


def proposal_matches_running_application_discovery_intent(request_prompt: str) -> bool:
    return requested_running_application_discovery(request_prompt)


def proposal_matches_observation_intent(request_prompt: str, proposed_application_id: str, window_id=None) -> bool:
    # Model-supplied window selectors are not trusted discovery evidence. The
    # observer itself selects and verifies the unique focused window.
    if window_id is not None:
        return False
    expected = (
        requested_observation_application(request_prompt)
        or requested_compound_interaction_application(request_prompt)
    )
    if not isinstance(proposed_application_id, str):
        return False
    actual = _BUNDLE_TO_NAME.get(proposed_application_id.strip().casefold())
    return expected is not None and actual is not None and expected == actual



# PRESS_KEY is intentionally narrower than a general keyboard/shortcut API.
# These values mirror PointerKeyboardBoundary's existing allowlist.
_ALLOWED_PRESS_KEYS = frozenset({
    "return", "enter", "tab", "escape", "esc", "space", "delete",
    "backspace", "up", "down", "left", "right", "home", "end",
    "pageup", "pagedown",
})
_KEY_ALIASES = {
    "page up": "pageup",
    "page down": "pagedown",
    "esc": "escape",
}


def _normalize_key(value: str) -> str | None:
    if not isinstance(value, str):
        return None
    key = " ".join(value.strip().casefold().split())
    key = _KEY_ALIASES.get(key, key)
    return key if key in _ALLOWED_PRESS_KEYS else None


_PRESS_ENGLISH = re.compile(
    r"(?:please\s+)?press\s+(?:the\s+)?"
    r"(return|enter|tab|escape|esc|space|delete|backspace|up|down|left|right|home|end|page\s+up|page\s+down)"
    r"\s+(?:key\s+)?(?:in|on)\s+(?:the\s+)?(.+?)"
    r"(?:\s+(?:app|application))?[.!?]*",
    re.IGNORECASE,
)
_PRESS_PERSIAN = re.compile(
    r"(?:کلید\s+)?(return|enter|tab|escape|esc|space|delete|backspace|up|down|left|right|home|end|page\s+up|page\s+down)"
    r"\s+را\s+در\s+(.+?)\s+فشار\s+بده[.!؟]*",
    re.IGNORECASE,
)
_PRESS_AMBIGUOUS_TARGET = re.compile(r"(?:\s+(?:and|or)\s+|\s*&\s*|[,،;؛]|\s+و\s+)", re.IGNORECASE)


def requested_press_key_intent(request_prompt: str) -> tuple[str, str] | None:
    """Resolve one explicit, single-key request and its exact target application."""
    message = latest_user_turn(request_prompt)
    if message is None:
        return None
    normalized = " ".join(message.split())
    match = _PRESS_ENGLISH.fullmatch(normalized)
    if match is None:
        match = _PRESS_PERSIAN.fullmatch(normalized)
    if match is None:
        return None
    key = _normalize_key(match.group(1))
    raw_target = match.group(2).strip()
    # A conjunction/list separator means the User named multiple possible
    # applications; never collapse that phrase into one synthetic target.
    if _PRESS_AMBIGUOUS_TARGET.search(raw_target):
        return None
    target = _normalize_name(raw_target)
    if key is None or target is None:
        return None
    return key, target


def proposal_matches_press_key_intent(
    request_prompt: str, proposed_key: str, proposed_application: str
) -> bool:
    expected = requested_press_key_intent(request_prompt)
    actual_key = _normalize_key(proposed_key)
    actual_application = _normalize_name(proposed_application)
    return (
        expected is not None
        and actual_key is not None
        and actual_application is not None
        and expected == (actual_key, actual_application)
    )


def _requested_semantic_interaction_application(
    request_prompt: str, *, english_verbs: frozenset[str], persian_verbs: frozenset[str]
) -> str | None:
    """Resolve one explicit action verb and its application; mixed intent fails closed."""
    message = latest_user_turn(request_prompt)
    if message is None:
        return None
    normalized = " ".join(message.split())
    compound = _ENGLISH_COMPOUND_INTERACTION.fullmatch(normalized)
    if compound is not None:
        action = re.search(r"\band\s+(type|write|enter|paste|click|select)\b", normalized, re.IGNORECASE)
        if action is not None and action.group(1).casefold() in english_verbs:
            return _normalize_name(compound.group(1))
    direct = _ENGLISH_DIRECT_INTERACTION.fullmatch(normalized)
    if direct is not None:
        action = re.match(r"(?:please\s+)?(type|write|enter|paste|click|select)\b", normalized, re.IGNORECASE)
        if action is not None and action.group(1).casefold() in english_verbs:
            return _normalize_name(direct.group(1))
    persian_compound = _PERSIAN_COMPOUND_INTERACTION.fullmatch(normalized)
    if persian_compound is not None:
        action = re.search(r"(بنویس|تایپ کن|وارد کن|کلیک کن|انتخاب کن)\b", normalized)
        if action is not None and action.group(1) in persian_verbs:
            return _normalize_name(persian_compound.group(1))
    persian_direct = _PERSIAN_DIRECT_INTERACTION.fullmatch(normalized)
    if persian_direct is not None:
        action = re.search(r"(بنویس|تایپ کن|وارد کن|کلیک کن|انتخاب کن)\b", normalized)
        if action is not None and action.group(1) in persian_verbs:
            return _normalize_name(persian_direct.group(1))
    return None


def _semantic_target_application(target: object) -> str | None:
    if not isinstance(target, dict):
        return None
    application_id = target.get("application_id")
    if not isinstance(application_id, str):
        return None
    return _BUNDLE_TO_NAME.get(application_id.strip().casefold())


def proposal_matches_semantic_click_intent(request_prompt: str, target: object) -> bool:
    expected = _requested_semantic_interaction_application(
        request_prompt, english_verbs=frozenset({"click", "select"}),
        persian_verbs=frozenset({"کلیک کن", "انتخاب کن"}),
    )
    actual = _semantic_target_application(target)
    return expected is not None and actual is not None and expected == actual


def proposal_matches_semantic_tab_intent(request_prompt: str, target: object) -> bool:
    actual = _semantic_target_application(target)
    return actual is not None and proposal_matches_press_key_intent(request_prompt, "tab", actual)


def proposal_matches_semantic_type_text_intent(request_prompt: str, target: object) -> bool:
    expected = _requested_semantic_interaction_application(
        request_prompt, english_verbs=frozenset({"type", "write", "enter"}),
        persian_verbs=frozenset({"بنویس", "تایپ کن", "وارد کن"}),
    )
    actual = _semantic_target_application(target)
    return expected is not None and actual is not None and expected == actual


_IMPORT_ENGLISH = re.compile(
    r"(?:please\s+)?(?:import|open|send|put|write|paste)\s+"
    r"(?:this|the\s+(?:text|content|file|payload))\s+"
    r"(?:into|in)\s+(?:the\s+)?(.+?)"
    r"(?:\s+(?:app|application))?[.!?]*",
    re.IGNORECASE,
)
_IMPORT_PERSIAN = re.compile(
    r"(?:این|محتوا|متن|فایل)\s+را\s+در\s+(.+?)\s+(?:وارد|باز|قرار)\s+کن[.!؟]*",
)


def requested_import_application(request_prompt: str) -> str | None:
    """Resolve an explicit import/open-into request; generic launch intent is insufficient."""
    message = latest_user_turn(request_prompt)
    if message is None:
        return None
    normalized = " ".join(message.split())
    match = _IMPORT_ENGLISH.fullmatch(normalized)
    if match is None:
        match = _IMPORT_PERSIAN.fullmatch(normalized)
    if match is None:
        return None
    return _normalize_name(match.group(1))


def proposal_matches_import_intent(request_prompt: str, proposed_application: str) -> bool:
    expected = requested_import_application(request_prompt)
    actual = _normalize_name(proposed_application)
    return expected is not None and actual is not None and expected == actual


_SENSITIVE_PRESS_KEYS = frozenset({"return", "enter", "delete", "backspace"})


def press_key_requires_stronger_confirmation(key: str) -> bool:
    """Identify keys withheld until a distinct high-risk confirmation UI exists."""
    normalized = _normalize_key(key)
    return normalized in _SENSITIVE_PRESS_KEYS
