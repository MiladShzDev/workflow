"""CLI entrypoint for isolated Diffusers offline installation validation."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.inference.diffusers_offline_install_validation import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
