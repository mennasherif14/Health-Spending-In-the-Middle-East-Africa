"""Logging to logs/pipeline.log (and the console) with UTC timestamps."""
from __future__ import annotations

import logging
import time
from pathlib import Path

_FORMAT = "%(asctime)sZ | %(levelname)-7s | %(name)-22s | %(message)s"
_DATEFMT = "%Y-%m-%dT%H:%M:%S"


def setup_logging(log_file: Path, level: str = "INFO") -> logging.Logger:
    """Configure the root logger once. All modules use logging.getLogger(__name__)."""
    log_file.parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter(_FORMAT, datefmt=_DATEFMT)
    formatter.converter = time.gmtime  # timestamps in UTC, as the brief requires

    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    for h in list(root.handlers):
        root.removeHandler(h)

    file_handler = logging.FileHandler(log_file, mode="a", encoding="utf-8")
    file_handler.setFormatter(formatter)
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    root.addHandler(file_handler)
    root.addHandler(console)
    return root
