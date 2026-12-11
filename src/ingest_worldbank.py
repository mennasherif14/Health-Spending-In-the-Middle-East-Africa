"""Stage A (online) - download World Development Indicators bulk CSV files.

Each WDI indicator is published as a zip containing:
  API_<code>_DS2_en_csv_v2_<n>.csv            data (4 metadata lines above the header, one column per year)
  Metadata_Country_API_<code>_...csv           Region / IncomeGroup per code (empty Region = aggregate)
  Metadata_Indicator_API_<code>_...csv         indicator definition and source organisation
The zip is saved byte-for-byte (raw is never edited) with a dated file name.
"""
from __future__ import annotations

import io
import logging
import zipfile
from pathlib import Path

from .http_client import get, make_session
from .manifest import make_entry, utc_now_iso

log = logging.getLogger(__name__)


def count_data_rows(zip_bytes: bytes, header_marker: str) -> tuple[int, str]:
    """Count data rows below the real header and read the 'Last Updated Date' line."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        name = next(n for n in zf.namelist() if n.startswith("API_"))
        lines = zf.read(name).decode("utf-8-sig").splitlines()
    header_idx = next(i for i, ln in enumerate(lines) if ln.startswith(f'"{header_marker}"'))
    last_updated = next((ln.split(",")[1].strip('"') for ln in lines[:header_idx] if ln.startswith('"Last Updated Date"')), "")
    rows = sum(1 for ln in lines[header_idx + 1:] if ln.strip())
    return rows, last_updated


def download_indicators(cfg: dict, stamp: str, refresh: bool = False) -> list[dict]:
    wb = cfg["worldbank"]
    out_dir: Path = cfg["abs"]["raw_dir"] / "worldbank"
    out_dir.mkdir(parents=True, exist_ok=True)
    session = make_session(cfg["wikipedia"]["user_agent"], cfg["who"]["max_retries"], cfg["who"]["backoff_factor"])

    codes = list(wb["indicators"].values()) + [wb["deflator"]["code"]]
    entries = []
    for code in codes:
        existing = sorted(out_dir.glob(f"wb_{code}_*.zip"))
        if existing and not refresh:
            log.info("World Bank %s: raw snapshot already present (%s) - not downloading again", code, existing[-1].name)
            continue
        url = wb["download_url"].format(code=code)
        retrieved = utc_now_iso()
        resp = get(session, url, timeout=cfg["who"]["timeout_seconds"])
        if not zipfile.is_zipfile(io.BytesIO(resp.content)):
            raise RuntimeError(f"World Bank download for {code} is not a zip file (got {resp.headers.get('Content-Type')})")
        path = out_dir / f"wb_{code}_{stamp}.zip"
        if path.exists():
            raise FileExistsError(f"{path} exists; raw files are never overwritten")
        path.write_bytes(resp.content)
        rows, last_updated = count_data_rows(resp.content, wb["header_marker"])
        notes = f"WDI bulk CSV zip for {code}; Last Updated Date in file = {last_updated}; data + Metadata_Country + Metadata_Indicator"
        entries.append(make_entry(path, url, retrieved, rows, notes))
        log.info("Saved %s (%d data rows)", path.name, rows)
    return entries
