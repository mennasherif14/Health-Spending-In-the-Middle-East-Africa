"""Trace a final row back to its raw records and every change-log step.

    python main.py --trace EGY 2015
    python main.py --trace-random 3 [--seed 7]

Reads only files produced by the pipeline (data/final, data/interim, reports)
and the raw files themselves - never the network.
"""
from __future__ import annotations

import csv
import json
import zipfile

import pandas as pd

from .config import PROJECT_ROOT
from .read_raw import find_header_line

VALUE_COLS = ["che_pc_usd", "che_pc_ppp", "gghe_share_che", "che_gdp_pct", "life_expectancy", "under5_mortality"]


def _raw_wb_cell(ref: str, cfg: dict) -> str:
    # wb:<code>:<zip file>:line=<n>:col=<year>
    _, code, fname, line, col = ref.split(":")
    line_no, year = int(line.split("=")[1]), col.split("=")[1]
    with zipfile.ZipFile(cfg["abs"]["raw_dir"] / "worldbank" / fname) as zf:
        name = next(n for n in zf.namelist() if n.startswith("API_"))
        text = zf.read(name).decode("utf-8-sig")
    lines = text.splitlines()
    hdr = find_header_line(lines, cfg["worldbank"]["header_marker"], 25)
    header = next(csv.reader([lines[hdr]]))
    row = next(csv.reader([lines[line_no - 1]]))
    value = row[header.index(year)]
    return f"{fname} -> {name}, CSV line {line_no}: {row[0]} / {row[1]} / {row[3]}, column '{year}' = {value!r}"


def _raw_who_record(ref: str, cfg: dict) -> str:
    # who:<code>:Id=<id>:<page file>
    _, code, idpart, fname = ref.split(":")
    rid = int(idpart.split("=")[1])
    payload = json.loads((cfg["abs"]["raw_dir"] / "who" / fname).read_text(encoding="utf-8"))
    rec = next(r for r in payload["value"] if r["Id"] == rid)
    keep = {k: rec[k] for k in ("Id", "IndicatorCode", "SpatialDimType", "SpatialDim", "TimeDim", "Dim1", "Dim3",
                                "Value", "NumericValue", "Date") if k in rec}
    return f"{fname}: {keep}"


def _f(v) -> str:
    return "missing" if v is None or pd.isna(v) else f"{float(v):.6g}"


def trace_row(iso3: str, year: int, cfg: dict) -> str:
    final = pd.read_csv(cfg["abs"]["final_dir"] / "health_indicators_by_country_year.csv")
    row = final[(final["iso3"] == iso3) & (final["year"] == year)]
    if row.empty:
        return f"{iso3} {year}: not in the final dataset"
    r = row.iloc[0]
    out = [f"=== TRACE {iso3} {year} ({r['country_name']}) ===", f"merge_status = {r['merge_status']}"]
    changelog = pd.read_csv(cfg["abs"]["reports_dir"] / "cleaning_changelog.csv")
    imp = pd.read_csv(cfg["abs"]["interim_dir"] / "imputation_log.csv")
    for c in VALUE_COLS:
        ref = r[f"{c}_raw_ref"]
        out.append(f"\n- {c} = {_f(r[c])}  (source {r[f'{c}_source']})")
        if isinstance(ref, str) and ref.startswith("wb:"):
            out.append("    raw: " + _raw_wb_cell(ref, cfg))
        elif isinstance(ref, str) and ref.startswith("who:"):
            out.append("    raw: " + _raw_who_record(ref, cfg))
        elif isinstance(ref, str) and ref.startswith("interpolated"):
            out.append("    " + imp[(imp.iso3 == iso3) & (imp.year == year) & (imp.column == c)].to_string(index=False))
        wb_v = r.get(f"wb_{c}")
        who_v = r.get(f"who_{c}") if f"who_{c}" in r else None
        out.append(f"    WB value = {_f(wb_v)}; WHO value = {_f(who_v)}")
    if isinstance(r.get("wiki_raw_ref"), str):
        wiki = pd.read_csv(cfg["abs"]["interim_dir"] / "wikipedia_who_table_clean.csv")
        w = wiki[wiki["iso3"] == iso3].iloc[0]
        out.append(f"\n- wiki_che_pc_ppp = {r['wiki_che_pc_ppp']} from Wikipedia WHO table row {w['wiki_row']}: "
                   f"'{w['location_raw']}' '{w['ppp_raw']}' '{w['year_raw']}' (matched by {w['match_method']})")
    steps = ["T1 (melt years to rows)" , "T2 (WHO dates to UTC; year from TimeDim)", "C0-C5 / W1-W8 (record passed every WB/WHO filter)",
             "I1 (preferred source chosen per indicator)", "C7 (gap rule checked)", f"A1 (constant {cfg['years']['constant_dollar_base_year']} US$)"]
    out.append("\nChange-log steps applied to this row: " + "; ".join(steps))
    applied = changelog[changelog["step"].isin(["T1", "T2", "I1", "C7", "A1"])][["step", "source", "column", "rule"]]
    out.append(applied.drop_duplicates("step").to_string(index=False))
    return "\n".join(out)


def trace_main(cfg: dict, single, n_random, seed) -> int:
    if single:
        print(trace_row(single[0].upper(), int(single[1]), cfg))
        return 0
    final = pd.read_csv(cfg["abs"]["final_dir"] / "health_indicators_by_country_year.csv")
    for _, r in final.sample(n_random, random_state=seed).iterrows():
        print(trace_row(r["iso3"], int(r["year"]), cfg))
        print()
    return 0
