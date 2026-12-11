"""Stage A (online) - query the WHO Global Health Observatory OData API.

* one query per indicator, server-side OData $filter on the year
* pagination with $top / $skip and a stable $orderby=Id
* $count=true on the first call so we can prove every record was downloaded
* timeouts + retries with back-off (src/http_client.py)
Every page response is saved untouched as its own JSON file.
"""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path

from .http_client import get, make_session
from .config import PROJECT_ROOT
from .manifest import make_entry, utc_now_iso

log = logging.getLogger(__name__)


class WHOApiError(RuntimeError):
    pass


def _parse_json(resp, url: str) -> dict:
    try:
        payload = resp.json()
    except ValueError as exc:
        raise WHOApiError(f"WHO API returned non-JSON content for {url}") from exc
    if "value" not in payload:
        raise WHOApiError(f"WHO API response has no 'value' array for {url}: keys={list(payload)[:5]}")
    return payload


def fetch_indicator(session, cfg: dict, code: str, out_dir: Path, stamp: str,
                    page_size: int | None = None, max_records: int | None = None) -> list[dict]:
    who = cfg["who"]
    page_size = page_size or who["page_size"]
    url = f"{who['base_url']}/{code}"
    flt = who["filter_template"].format(start=cfg["years"]["start"], end=cfg["years"]["end"])

    # 1) how many records match the filter?
    count_payload = _parse_json(get(session, url, who["timeout_seconds"],
                                    params={"$filter": flt, "$count": "true", "$top": 0}), url)
    expected = int(count_payload["@odata.count"])
    log.info("WHO %s: %d records match $filter=%s", code, expected, flt)
    if max_records is not None:
        expected = min(expected, max_records)
        log.info("WHO %s: sample mode - downloading only the first %d records", code, expected)
    if expected == 0:
        log.warning("WHO %s returned @odata.count = 0 - indicator listed but empty; nothing saved", code)
        return []

    # 2) page through them
    entries, received, page = [], 0, 1
    while received < expected:
        top = min(page_size, expected - received)
        params = {"$filter": flt, "$orderby": "Id", "$top": top, "$skip": received}
        retrieved = utc_now_iso()
        resp = get(session, url, who["timeout_seconds"], params=params)
        payload = _parse_json(resp, url)
        n = len(payload["value"])
        if n == 0:
            raise WHOApiError(f"{code}: empty page at $skip={received} although {expected} records were announced")
        path = out_dir / f"who_{code}_{stamp}_p{page:03d}.json"
        if path.exists():
            raise FileExistsError(f"{path} exists; raw files are never overwritten")
        path.write_bytes(resp.content)                      # byte-for-byte response
        entries.append(make_entry(path, resp.url, retrieved, n,
                                  f"WHO GHO OData page {page}; $filter={flt}; $orderby=Id; $top={top}; $skip={received}"))
        received += n
        page += 1
        time.sleep(who["pause_between_requests_seconds"])

    if received != expected:
        raise WHOApiError(f"{code}: received {received} records, expected {expected}")
    log.info("WHO %s: %d records in %d page files", code, received, page - 1)
    return entries


def fetch_country_dimension(session, cfg: dict, out_dir: Path, stamp: str) -> dict:
    who = cfg["who"]
    url = f"{who['base_url']}/{who['country_dimension_path']}"
    retrieved = utc_now_iso()
    resp = get(session, url, who["timeout_seconds"])
    payload = _parse_json(resp, url)
    path = out_dir / f"who_DIMENSION_COUNTRY_{stamp}.json"
    path.write_bytes(resp.content)
    return make_entry(path, resp.url, retrieved, len(payload["value"]),
                      "WHO country code -> WHO country name (Title) and WHO region")


def download_all(cfg: dict, stamp: str, refresh: bool = False) -> list[dict]:
    who = cfg["who"]
    out_dir: Path = cfg["abs"]["raw_dir"] / "who"
    out_dir.mkdir(parents=True, exist_ok=True)
    session = make_session(cfg["wikipedia"]["user_agent"], who["max_retries"], who["backoff_factor"])
    entries = []
    if refresh or not list(out_dir.glob("who_DIMENSION_COUNTRY_*.json")):
        entries.append(fetch_country_dimension(session, cfg, out_dir, stamp))
    for code in who["indicators"].values():
        if list(out_dir.glob(f"who_{code}_*_p001.json")) and not refresh:
            log.info("WHO %s: raw snapshot already present - not downloading again", code)
            continue
        entries.extend(fetch_indicator(session, cfg, code, out_dir, stamp))
    return entries


def sample(cfg: dict, n: int) -> Path:
    """Defense demo: download only n records per indicator into data/sample_download/."""
    out_dir: Path = cfg["abs"]["sample_dir"] / "who"
    out_dir.mkdir(parents=True, exist_ok=True)
    session = make_session(cfg["wikipedia"]["user_agent"], cfg["who"]["max_retries"], cfg["who"]["backoff_factor"])
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    for code in cfg["who"]["indicators"].values():
        entries = fetch_indicator(session, cfg, code, out_dir, stamp, page_size=max(1, n // 2), max_records=n)
        recs = []
        for e in entries:
            recs.extend(json.loads((PROJECT_ROOT / e["file"]).read_text(encoding="utf-8"))["value"])
        log.info("Sample %s: %d records, first = %s %s %s", code, len(recs), recs[0]["SpatialDim"], recs[0]["TimeDim"], recs[0]["Value"])
    return out_dir
