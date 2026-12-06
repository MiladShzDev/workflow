"""Safely extract a GGUF chat template as inert text for compatibility review.

This tool never evaluates Jinja, imports model code, or loads tensor payloads.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from agent.inference.gguf_parser import GGUFMetadataParser, GGUFParseError


def _write_new_file(path: Path, content: bytes) -> None:
    if path.is_symlink() or path.exists():
        raise ValueError("template_output_must_not_already_exist")
    if not path.parent.is_dir():
        raise ValueError("template_output_parent_must_exist")
    fd, temporary_name = tempfile.mkstemp(
        prefix=".gguf-chat-template-", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        if os.name == "posix":
            os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    else:
        temporary.unlink(missing_ok=True)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--output-template", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = GGUFMetadataParser().extract_chat_template(args.model)
        _write_new_file(
            args.output_template, result.template.encode("utf-8")
        )
    except (GGUFParseError, OSError, ValueError) as exc:
        print(f"GGUF chat-template inspection rejected: {exc}", file=sys.stderr)
        return 2

    print(json.dumps({
        "status": "template_extracted_for_manual_review",
        "model": result.path,
        "gguf_version": result.version,
        "template_output": str(args.output_template),
        "template_utf8_bytes": result.utf8_bytes,
        "template_sha256": result.sha256,
        "literal_json_schema_mentions": result.template.count("json_schema"),
        "template_executed": False,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
