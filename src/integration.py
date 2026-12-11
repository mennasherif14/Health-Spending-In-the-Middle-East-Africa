"""Stage E - Integration of World Bank and WHO (and comparison with Wikipedia).

Main merge: WB country-year table  <outer join>  WHO country-year table
on the key (iso3, year). Before merging we check that
  * both key columns exist and have the same dtype on both sides,
  * the key is unique on each side (one row per country-year),
  * which ISO3 codes appear on one side only;
then pandas.merge(..., validate="one_to_one", indicator=True) re-checks the
cardinality and tells us, row by row, whether it came from both sources or one.
Row counts before and after every merge go to reports/integration_report.md.
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)
KEY = ["iso3", "year"]


def to_country_year(long: pd.DataFrame, prefix: str, ref_col: str) -> pd.DataFrame:
    """Indicators into columns: one row per country-year, '<prefix>_<indicator>'."""
    wide = long.pivot(index=KEY, columns="indicator", values="value")
    wide.columns = [f"{prefix}_{c}" for c in wide.columns]
    refs = long.pivot(index=KEY, columns="indicator", values=ref_col)
    refs.columns = [f"{prefix}_{c}_raw_ref" for c in refs.columns]
    return wide.join(refs).reset_index()


def check_keys(df: pd.DataFrame, name: str) -> dict:
    missing = [k for k in KEY if k not in df.columns]
    if missing:
        raise KeyError(f"{name}: merge keys missing {missing}")
    dups = int(df.duplicated(KEY).sum())
    nulls = int(df[KEY].isna().any(axis=1).sum())
    return {"table": name, "rows": len(df), "unique_keys": int(len(df) - dups), "duplicate_keys": dups,
            "null_keys": nulls, "iso3_dtype": str(df["iso3"].dtype), "year_dtype": str(df["year"].dtype),
            "countries": int(df["iso3"].nunique()), "years": f"{df['year'].min()}-{df['year'].max()}"}


def merge_checked(left: pd.DataFrame, right: pd.DataFrame, lname: str, rname: str, how: str,
                  validate: str) -> tuple[pd.DataFrame, dict]:
    kl, kr = check_keys(left, lname), check_keys(right, rname)
    for k in KEY:
        if left[k].dtype != right[k].dtype:
            raise TypeError(f"key {k} dtype differs: {left[k].dtype} vs {right[k].dtype}")
    if kl["duplicate_keys"] or kr["duplicate_keys"] or kl["null_keys"] or kr["null_keys"]:
        raise ValueError(f"merge keys not unique / not complete: {kl} {kr}")
    only_l = sorted(set(left["iso3"]) - set(right["iso3"]))
    only_r = sorted(set(right["iso3"]) - set(left["iso3"]))
    merged = left.merge(right, on=KEY, how=how, validate=validate, indicator="_merge")
    counts = merged["_merge"].value_counts()
    stats = {"left": kl, "right": kr, "how": how, "validate": validate,
             "rows_after": len(merged), "both": int(counts.get("both", 0)),
             "left_only": int(counts.get("left_only", 0)), "right_only": int(counts.get("right_only", 0)),
             "iso3_only_in_left": only_l, "iso3_only_in_right": only_r}
    assert stats["both"] + stats["left_only"] + stats["right_only"] == len(merged)
    log.info("merge %s x %s (%s): %d + %d rows -> %d (both=%d, %s only=%d, %s only=%d)", lname, rname, how,
             len(left), len(right), len(merged), stats["both"], lname, stats["left_only"], rname, stats["right_only"])
    return merged, stats


def compare_sources(merged: pd.DataFrame, columns: list[str], threshold: float) -> pd.DataFrame:
    """Long table of every country-year where both WB and WHO report a value."""
    rows = []
    for col in columns:
        a, b = f"wb_{col}", f"who_{col}"
        if a not in merged or b not in merged:
            continue
        both = merged[merged[a].notna() & merged[b].notna()]
        diff = (both[a] - both[b]) / both[b].replace(0, np.nan) * 100
        rows.append(pd.DataFrame({"iso3": both["iso3"], "year": both["year"], "indicator": col,
                                  "wb_value": both[a], "who_value": both[b], "pct_diff_wb_vs_who": diff,
                                  "flag_gt_threshold": diff.abs() > threshold}))
    return pd.concat(rows, ignore_index=True)


def choose_preferred(merged: pd.DataFrame, columns: list[str], cfg: dict, changelog) -> pd.DataFrame:
    """One analytical column per indicator: the preferred source, else the other one."""
    out = merged.copy()
    prefs = cfg["integration"]["preferred_source"]
    for col in columns:
        first = prefs[col].lower()
        second = "who" if first == "wb" else "wb"
        a, b = f"{first}_{col}", f"{second}_{col}"
        va = out[a] if a in out else pd.Series(np.nan, index=out.index)
        vb = out[b] if b in out else pd.Series(np.nan, index=out.index)
        ra = out[f"{a}_raw_ref"] if f"{a}_raw_ref" in out else pd.Series(pd.NA, index=out.index, dtype="string")
        rb = out[f"{b}_raw_ref"] if f"{b}_raw_ref" in out else pd.Series(pd.NA, index=out.index, dtype="string")
        out[col] = va.where(va.notna(), vb)
        src = pd.Series(pd.NA, index=out.index, dtype="string")
        src[va.notna()] = first.upper()
        src[va.isna() & vb.notna()] = second.upper()
        out[f"{col}_source"] = src
        out[f"{col}_raw_ref"] = ra.astype("string").where(va.notna(), rb.astype("string"))
        fallback = int((va.isna() & vb.notna()).sum())
        changelog.add("I1", "integrate", "WB+WHO", col, f"use {first.upper()} (preferred); fall back to {second.upper()} when missing",
                      int(out[col].notna().sum()), before=f"{fallback} cells from fallback source", after=f"{col}_source column")
    return out


def add_wikipedia(panel: pd.DataFrame, wiki: pd.DataFrame, threshold: float) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    w = wiki[["iso3", "year", "ppp_value", "wiki_row"]].rename(columns={"ppp_value": "wiki_che_pc_ppp"})
    w["year"] = w["year"].astype(int)
    w["wiki_raw_ref"] = "wiki:row=" + w["wiki_row"].astype(str)
    w = w.drop(columns="wiki_row")
    merged, stats = merge_checked(panel, w, "WB+WHO panel", "Wikipedia", how="left", validate="one_to_one")
    merged = merged.drop(columns="_merge")
    comp = merged[merged["wiki_che_pc_ppp"].notna()][["iso3", "year", "wiki_che_pc_ppp", "wb_che_pc_ppp"]].copy()
    comp["pct_diff_wiki_vs_wb"] = (comp["wiki_che_pc_ppp"] - comp["wb_che_pc_ppp"]) / comp["wb_che_pc_ppp"] * 100
    comp["flag_gt_threshold"] = comp["pct_diff_wiki_vs_wb"].abs() > threshold
    merged = merged.merge(comp[["iso3", "year", "pct_diff_wiki_vs_wb"]], on=KEY, how="left", validate="one_to_one")
    unmatched = sorted(set(w["iso3"]) - set(merged.loc[merged["wiki_che_pc_ppp"].notna(), "iso3"]))
    stats["wiki_rows_without_panel_row"] = unmatched
    return merged, stats, comp


def add_constant_dollars(panel: pd.DataFrame, deflator: pd.Series, base_year: int, changelog) -> pd.DataFrame:
    """constant US$ (base year prices) = current US$ x deflator[base] / deflator[year]."""
    out = panel.copy()
    factor = deflator[base_year] / out["year"].map(deflator)
    col = f"che_pc_const_usd_{base_year}"
    out[col] = out["che_pc_usd"] * factor
    out[f"{col}_source"] = out["che_pc_usd_source"]
    changelog.add("A1", "analysis", "WB deflator", col,
                  f"che_pc_usd x US GDP deflator[{base_year}] / deflator[year]", int(out[col].notna().sum()),
                  before=f"EGY 2013 current = {out.loc[(out.iso3=='EGY')&(out.year==2013),'che_pc_usd'].round(2).tolist()}",
                  after=f"constant = {out.loc[(out.iso3=='EGY')&(out.year==2013),col].round(2).tolist()}")
    return out
