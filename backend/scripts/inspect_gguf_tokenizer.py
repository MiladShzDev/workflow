"""Extract a bounded, inert tokenizer sample from a GGUF file."""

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
        raise ValueError("tokenizer_output_must_not_already_exist")
    if not path.parent.is_dir():
        raise ValueError("tokenizer_output_parent_must_exist")
    fd, temporary_name = tempfile.mkstemp(
        prefix=".gguf-tokenizer-sample-", dir=path.parent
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
    parser.add_argument("--output-json", required=True, type=Path)
    parser.add_argument(
        "--token-id", action="append", default=[], type=int,
        help="Additional vocabulary ID to include; repeat as needed (maximum 48).",
    )
    args = parser.parse_args(argv)
    try:
        result = GGUFMetadataParser().extract_tokenizer_sample(
            args.model, tuple(args.token_id)
        )
        token_map = dict(result.token_samples)
        payload = {
            "status": "tokenizer_sample_extracted_for_manual_review",
            "model": result.path,
            "gguf_version": result.version,
            "tokenizer_model": result.tokenizer_model,
            "vocab_count": result.vocab_count,
            "special_token_ids": dict(result.special_token_ids),
            "special_tokens": {
                name: token_map[token_id]
                for name, token_id in result.special_token_ids
            },
            "add_bos_token": result.add_bos_token,
            "add_eos_token": result.add_eos_token,
            "sample_tokens": [
                {"id": token_id, "text": token}
                for token_id, token in result.token_samples
            ],
            "template_executed": False,
            "tensor_payload_read": False,
        }
        encoded = (
            json.dumps(payload, ensure_ascii=True, indent=2) + "\n"
        ).encode("utf-8")
        _write_new_file(args.output_json, encoded)
    except (GGUFParseError, OSError, ValueError) as exc:
        print(f"GGUF tokenizer inspection rejected: {exc}", file=sys.stderr)
        return 2

    print(json.dumps({
        "status": payload["status"],
        "model": result.path,
        "output_json": str(args.output_json),
        "vocab_count": result.vocab_count,
        "sample_count": len(result.token_samples),
        "special_token_count": len(result.special_token_ids),
        "output_bytes": len(encoded),
        "tokenizer_sample_written": True,
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
