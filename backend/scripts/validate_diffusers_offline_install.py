"""CLI entrypoint for isolated Diffusers offline installation validation."""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
main = importlib.import_module("agent.inference.diffusers_offline_install_validation").main


if __name__ == "__main__":
    raise SystemExit(main())
