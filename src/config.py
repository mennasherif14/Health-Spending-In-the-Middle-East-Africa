"""Load config.yaml and resolve every path relative to the project root."""
from __future__ import annotations

from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = PROJECT_ROOT / "config.yaml"


def load_config(path: Path | str | None = None) -> dict:
    """Read the YAML config and add absolute paths under cfg['abs']."""
    path = Path(path) if path else CONFIG_FILE
    with open(path, encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    cfg["abs"] = {key: PROJECT_ROOT / value for key, value in cfg["paths"].items()}
    return cfg


def ensure_dirs(cfg: dict) -> None:
    """Create every output folder named in the config (idempotent)."""
    for key, p in cfg["abs"].items():
        folder = p.parent if p.suffix else p
        folder.mkdir(parents=True, exist_ok=True)
