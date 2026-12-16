"""Bounded, local-only inventory of installed macOS application bundles.

Only bundle identifiers and display names are retained in memory. No window
metadata, accessibility tree, documents, or application contents are inspected.
"""
from __future__ import annotations

import logging
import os
import plistlib
import re
import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from xml.parsers.expat import ExpatError

from agent.computer_use.application_intent import replace_installed_application_catalog

logger = logging.getLogger(__name__)

_BUNDLE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,255}\Z")
_MAX_APPLICATIONS = 500
_MAX_DIRECTORIES = 20_000
_MAX_DEPTH = 6
_MAX_SCAN_SECONDS = 8.0


@dataclass(frozen=True)
class InstalledApplication:
    bundle_id: str
    name: str
    bundle_name: str


def _default_roots() -> tuple[Path, ...]:
    return (
        Path("/Applications"),
        Path.home() / "Applications",
        Path("/System/Applications"),
        Path("/System/Library/CoreServices/Applications"),
        Path("/System/Library/CoreServices"),
        Path("/Library/Applications"),
        Path("/opt/homebrew/Applications"),
        Path("/usr/local/Applications"),
        Path("/opt/homebrew/Caskroom"),
        Path("/usr/local/Caskroom"),
    )


def _read_application_bundle(path: Path) -> InstalledApplication | None:
    info_path = path / "Contents" / "Info.plist"
    try:
        if info_path.is_symlink() or not info_path.is_file():
            return None
        if info_path.stat().st_size > 1024 * 1024:
            return None
        with info_path.open("rb") as stream:
            metadata = plistlib.load(stream)
    except (OSError, plistlib.InvalidFileException, ExpatError, ValueError, TypeError):
        return None
    if not isinstance(metadata, dict):
        return None
    bundle_id = metadata.get("CFBundleIdentifier")
    if not isinstance(bundle_id, str) or _BUNDLE_ID.fullmatch(bundle_id) is None:
        return None
    display_name = metadata.get("CFBundleDisplayName")
    if not isinstance(display_name, str) or not display_name.strip():
        display_name = metadata.get("CFBundleName")
    if not isinstance(display_name, str) or not display_name.strip():
        display_name = path.stem
    name = display_name.strip()
    if len(name) > 256 or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in name):
        return None
    return InstalledApplication(
        bundle_id=bundle_id,
        name=name,
        bundle_name=path.stem,
    )


def scan_installed_applications(
    roots: Iterable[Path] | None = None,
    *,
    timeout_seconds: float = _MAX_SCAN_SECONDS,
    max_applications: int = _MAX_APPLICATIONS,
) -> tuple[InstalledApplication, ...]:
    """Enumerate app bundles in known macOS application roots with strict bounds."""
    if not isinstance(timeout_seconds, (int, float)) or isinstance(timeout_seconds, bool) or not 0.1 <= timeout_seconds <= 15:
        raise ValueError("Application catalog timeout must be between 0.1 and 15 seconds")
    if type(max_applications) is not int or not 1 <= max_applications <= _MAX_APPLICATIONS:
        raise ValueError("Application catalog limit is invalid")
    started = time.monotonic()
    deadline = started + timeout_seconds
    pending: list[tuple[Path, int]] = []
    root_paths = tuple(roots) if roots is not None else _default_roots()
    for root in reversed(root_paths):
        try:
            if root.is_dir() and not root.is_symlink():
                pending.append((root, 0))
        except OSError:
            continue

    found: dict[str, InstalledApplication] = {}
    visited = 0
    while pending and visited < _MAX_DIRECTORIES and len(found) < max_applications:
        if time.monotonic() >= deadline:
            break
        directory, depth = pending.pop()
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    if time.monotonic() >= deadline or len(found) >= max_applications:
                        break
                    try:
                        if entry.is_symlink():
                            continue
                        if not entry.is_dir(follow_symlinks=False):
                            continue
                        candidate = Path(entry.path)
                        if entry.name.casefold().endswith(".app"):
                            application = _read_application_bundle(candidate)
                            if application is not None:
                                found.setdefault(application.bundle_id.casefold(), application)
                            continue
                        if depth < _MAX_DEPTH and not entry.name.startswith("."):
                            pending.append((candidate, depth + 1))
                    except OSError:
                        continue
        except OSError:
            continue
        visited += 1

    applications = tuple(sorted(found.values(), key=lambda item: (item.name.casefold(), item.bundle_id.casefold())))
    return applications


def refresh_installed_application_catalog() -> int:
    """Replace the process-local Computer Use name index with a fresh inventory."""
    applications = scan_installed_applications()
    if not applications:
        raise RuntimeError("installed_application_catalog_empty")
    replace_installed_application_catalog(
        (name, application.bundle_id)
        for application in applications
        for name in {application.name, application.bundle_name}
    )
    logger.info("Local installed application catalog refreshed (%s applications)", len(applications))
    return len(applications)
