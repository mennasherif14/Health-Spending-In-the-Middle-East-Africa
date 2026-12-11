"""Raw-file provenance: SHA-256 hashes and data/raw/MANIFEST.csv.

MANIFEST columns (from the course skeleton):
file, source_url, retrieved_at_utc, sha256, rows, notes
"""
from __future__ import annotations

import csv
import hashlib
import logging
from datetime import datetime, timezone
from pathlib import Path

from .config import PROJECT_ROOT

log = logging.getLogger(__name__)
MANIFEST_COLUMNS = ["file", "source_url", "retrieved_at_utc", "sha256", "rows", "notes"]


def sha256_of(path: Path) -> str:
    """Stream the file in 1 MB blocks so large files do not fill memory."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_manifest(manifest_path: Path) -> list[dict]:
    if not manifest_path.exists():
        return []
    with open(manifest_path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_manifest(manifest_path: Path, entries: list[dict]) -> None:
    entries = sorted(entries, key=lambda e: e["file"])
    with open(manifest_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=MANIFEST_COLUMNS)
        writer.writeheader()
        for e in entries:
            writer.writerow({k: e.get(k, "") for k in MANIFEST_COLUMNS})
    log.info("Manifest written: %s (%d files)", manifest_path, len(entries))


def upsert_manifest(manifest_path: Path, new_entries: list[dict]) -> None:
    """Add or replace manifest rows keyed by relative file path."""
    current = {e["file"]: e for e in read_manifest(manifest_path)}
    for e in new_entries:
        current[e["file"]] = e
    write_manifest(manifest_path, list(current.values()))


def make_entry(path: Path, source_url: str, retrieved_at_utc: str, rows: int, notes: str) -> dict:
    return {
        "file": path.relative_to(PROJECT_ROOT).as_posix(),
        "source_url": source_url,
        "retrieved_at_utc": retrieved_at_utc,
        "sha256": sha256_of(path),
        "rows": rows,
        "notes": notes,
    }


def verify_manifest(manifest_path: Path) -> list[dict]:
    """Re-hash every raw file. Returns one result dict per manifest row."""
    results = []
    for e in read_manifest(manifest_path):
        p = PROJECT_ROOT / e["file"]
        if not p.exists():
            results.append({"file": e["file"], "ok": False, "reason": "file missing"})
            continue
        actual = sha256_of(p)
        ok = actual == e["sha256"]
        results.append({"file": e["file"], "ok": ok,
                        "reason": "" if ok else f"hash mismatch (expected {e['sha256'][:12]}..., got {actual[:12]}...)"})
    return results
