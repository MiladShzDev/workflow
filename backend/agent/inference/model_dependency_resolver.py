"""Model dependency rule selection."""
from __future__ import annotations

_REPOSITORY_RULES = {
    "off-grid-ai/Wan2.2-TI2V-5B-GGUF": ("vae", "text_encoder"),
}
_ARCHITECTURE_RULES = {
    "wan2.2_ti2v": ("vae", "text_encoder"),
    "wan2.2-ti2v": ("vae", "text_encoder"),
}


def architecture_rule_names(repo_id: str, architecture: str | None) -> tuple[str, ...]:
    if repo_id in _REPOSITORY_RULES:
        return _REPOSITORY_RULES[repo_id]
    normalized = (architecture or "").strip().casefold().replace(" ", "_")
    if normalized in _ARCHITECTURE_RULES:
        return _ARCHITECTURE_RULES[normalized]
    if "wan2.2" in repo_id.casefold() and "ti2v" in repo_id.casefold():
        return ("vae", "text_encoder")
    return ()
