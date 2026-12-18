"""Generate the pinned ComfyUI source inventory from a local checkout.

Usage:
    python scripts/generate_comfyui_source_inventory.py CHECKOUT_DIR OUTPUT_JSON

CHECKOUT_DIR must be a clean git checkout of the exact pinned commit. Only
tracked regular files are inventoried; test and CI trees are excluded because
the managed runtime never executes them.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPOSITORY = "Comfy-Org/ComfyUI"
VERSION = "0.46.4"
COMMIT = "4fcb66254e833ef1f22a81f8bcdd033b57579618"
EXCLUDED_PREFIXES = (".github/", "tests/", "tests-unit/")
SCHEMA = "myagent.comfyui-source-inventory.v1"


def build_inventory(checkout: Path) -> dict[str, object]:
    head = subprocess.run(
        ["git", "-C", str(checkout), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    if head != COMMIT:
        raise SystemExit(f"checkout is at {head}, expected {COMMIT}")
    listing = subprocess.run(
        ["git", "-C", str(checkout), "ls-files", "-s", "-z"],
        check=True, capture_output=True,
    ).stdout.decode("utf-8")
    files: list[dict[str, object]] = []
    for entry in filter(None, listing.split("\0")):
        meta, path = entry.split("\t", 1)
        mode = meta.split()[0]
        if mode not in {"100644", "100755"}:
            raise SystemExit(f"unsupported tree entry mode {mode}: {path}")
        if path.startswith(EXCLUDED_PREFIXES):
            continue
        data = (checkout / path).read_bytes()
        files.append({
            "path": path,
            "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    files.sort(key=lambda item: item["path"])
    canonical = json.dumps(
        {"commit": COMMIT, "files": files},
        sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("utf-8")
    return {
        "schema": SCHEMA,
        "repository": REPOSITORY,
        "version": VERSION,
        "commit": COMMIT,
        "inventory_fingerprint": hashlib.sha256(canonical).hexdigest(),
        "files": files,
    }


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    inventory = build_inventory(Path(argv[1]))
    Path(argv[2]).write_text(
        json.dumps(inventory, indent=0, sort_keys=True, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    print(f"{len(inventory['files'])} files, fingerprint {inventory['inventory_fingerprint']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
