"""Read the saved raw snapshots (offline). Nothing here touches the network,
and nothing writes to data/raw/ - raw files are opened read-only.
"""
from __future__ import annotations

import io
import json
import logging
import re
import zipfile
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup

from .config import PROJECT_ROOT
from .manifest import read_manifest
from .text_features import parse_number, strip_footnotes

log = logging.getLogger(__name__)


# ------------------------------------------------------------------ file selection
def select_raw_files(cfg: dict) -> dict:
    """Pick, for every source item, the newest dated snapshot listed in MANIFEST.csv.
    Only files that are in the manifest (i.e. hashed) are ever used."""
    files = [PROJECT_ROOT / e["file"] for e in read_manifest(cfg["abs"]["manifest"])]
    if not files:
        raise FileNotFoundError("MANIFEST.csv is empty or missing - run `python ingest.py` once (online)")

    def newest(pattern: str) -> list[Path]:
        rx = re.compile(pattern)
        matches = [f for f in files if rx.fullmatch(f.name)]
        if not matches:
            raise FileNotFoundError(f"no raw file in the manifest matches {pattern}")
        stamps = sorted({rx.fullmatch(f.name).group("stamp") for f in matches})
        return sorted(f for f in matches if rx.fullmatch(f.name).group("stamp") == stamps[-1])

    sel = {"worldbank": {}, "who": {}}
    for col, code in list(cfg["worldbank"]["indicators"].items()) + [("deflator", cfg["worldbank"]["deflator"]["code"])]:
        sel["worldbank"][col] = newest(rf"wb_{re.escape(code)}_(?P<stamp>\d{{8}})\.zip")[0]
    for col, code in cfg["who"]["indicators"].items():
        sel["who"][col] = newest(rf"who_{re.escape(code)}_(?P<stamp>\d{{8}})_p\d{{3}}\.json")
    sel["who_countries"] = newest(r"who_DIMENSION_COUNTRY_(?P<stamp>\d{8})\.json")[0]
    slug = cfg["wikipedia"]["page_url"].rstrip("/").split("/")[-1]
    sel["wikipedia"] = newest(rf"wikipedia_{re.escape(slug)}_(?P<stamp>\d{{8}})\.html")[0]
    return sel


# ------------------------------------------------------------------ World Bank
def find_header_line(lines: list[str], marker: str, max_scan: int) -> int:
    """Index of the line whose first cell is the header marker ('Country Name').
    The header is FOUND, not assumed to be line 4, so a change in the number of
    metadata lines cannot silently shift the columns."""
    for i, line in enumerate(lines[:max_scan]):
        first = line.split(",", 1)[0].strip().strip('"').lstrip("\ufeff")
        if first == marker:
            return i
    raise ValueError(f"header line starting with {marker!r} not found in the first {max_scan} lines")


def read_wb_zip(path: Path, cfg: dict) -> dict:
    wb = cfg["worldbank"]
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        data_name = next(n for n in names if n.startswith("API_"))
        ctry_name = next(n for n in names if n.startswith("Metadata_Country"))
        ind_name = next(n for n in names if n.startswith("Metadata_Indicator"))
        text = zf.read(data_name).decode("utf-8-sig")
        lines = text.splitlines()
        skip = find_header_line(lines, wb["header_marker"], wb["max_header_scan_lines"])
        metadata_lines = {ln.split(",")[0].strip('"'): ln.split(",")[1].strip('"')
                          for ln in lines[:skip] if ln.strip()}
        data = pd.read_csv(io.StringIO(text), skiprows=skip, dtype={"Country Code": "str"})
        countries = pd.read_csv(io.BytesIO(zf.read(ctry_name)), encoding="utf-8-sig")
        indicator = pd.read_csv(io.BytesIO(zf.read(ind_name)), encoding="utf-8-sig")
    # the data lines end with a trailing comma -> an empty 'Unnamed: NN' column
    empty_cols = [c for c in data.columns if c.startswith("Unnamed")]
    data = data.drop(columns=empty_cols)
    countries = countries.drop(columns=[c for c in countries.columns if c.startswith("Unnamed")])
    indicator = indicator.drop(columns=[c for c in indicator.columns if c.startswith("Unnamed")])
    log.info("WB %s: header found on line %d (skipped %d metadata lines), shape %s, dropped %s",
             path.name, skip + 1, skip, data.shape, empty_cols)
    return {"data": data, "countries": countries, "indicator": indicator, "skiprows": skip,
            "metadata_lines": metadata_lines, "data_member": data_name, "file": path.name}


# ------------------------------------------------------------------ WHO
def read_who_pages(paths: list[Path]) -> pd.DataFrame:
    frames = []
    for p in paths:
        payload = json.loads(p.read_text(encoding="utf-8"))
        df = pd.DataFrame(payload["value"])
        df["source_file"] = p.name
        frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    log.info("WHO %s: %d records from %d page files", out["IndicatorCode"].iloc[0], len(out), len(paths))
    return out


def read_who_countries(path: Path) -> pd.DataFrame:
    return pd.DataFrame(json.loads(path.read_text(encoding="utf-8"))["value"])


# ------------------------------------------------------------------ Wikipedia
def _table_after_heading(soup: BeautifulSoup, heading_text: str):
    for h in soup.find_all(["h2", "h3"]):
        if h.get_text(" ", strip=True) == heading_text:
            return h.find_next("table", class_="wikitable"), h
    raise ValueError(f"section heading {heading_text!r} not found on the cached page")


def _rows(table) -> tuple[list[str], list[list[str]], list]:
    trs = table.find_all("tr")
    header = [strip_footnotes(c.get_text(" ", strip=True)) for c in trs[0].find_all(["th", "td"])]
    body, links = [], []
    for tr in trs[1:]:
        cells = tr.find_all(["th", "td"])
        if not cells:
            continue
        body.append([c.get_text(" ", strip=True) for c in cells])
        a = cells[0].find("a")
        links.append(a.get("title") if a else None)
    return header, body, links


def parse_wikipedia_tables(path: Path, cfg: dict) -> dict:
    w = cfg["wikipedia"]
    soup = BeautifulSoup(path.read_bytes(), "lxml")

    who_table, _ = _table_after_heading(soup, w["table_section_heading"])
    oecd_table, _ = _table_after_heading(soup, w["rejected_table_heading"])

    header, body, links = _rows(who_table)
    caption = who_table.find("caption")
    who = pd.DataFrame(body, columns=["location_raw", "ppp_raw", "year_raw"])
    who.insert(0, "wiki_row", range(1, len(who) + 1))
    who["link_title"] = links
    who["location"] = who["location_raw"].map(strip_footnotes)
    who["ppp_value"] = who["ppp_raw"].map(parse_number)
    who["year"] = pd.to_numeric(who["year_raw"].map(strip_footnotes), errors="coerce").astype("Int64")

    o_header, o_body, _ = _rows(oecd_table)
    oecd = pd.DataFrame(o_body, columns=o_header)

    footer = soup.find(id="footer-info-lastmod")
    last_edit = footer.get_text(" ", strip=True) if footer else ""
    info = {
        "who_caption": strip_footnotes(caption.get_text(" ", strip=True)) if caption else "",
        "who_header": header,
        "oecd_caption": strip_footnotes(oecd_table.find("caption").get_text(" ", strip=True)) if oecd_table.find("caption") else "",
        "oecd_header": o_header,
        "last_edit_text": last_edit,
        "n_tables_on_page": len(soup.find_all("table", class_="wikitable")),
        "footnote_marks_in_who_table": sum(len(re.findall(r"\[[^\]]+\]", " ".join(r))) for r in body),
        "sup_tags_in_who_table": len(who_table.find_all("sup")),
        "sup_tags_in_oecd_table": len(oecd_table.find_all("sup")),
    }
    log.info("Wikipedia: WHO table %d rows, OECD table %d rows (OECD not used)", len(who), len(oecd))
    return {"who": who, "oecd": oecd, "info": info}
