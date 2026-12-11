"""Offline pipeline: python main.py  (runs every stage from the saved raw data).

Stages (in order)                      module
  verify      hash check of raw files  src/manifest.py
  load        read raw snapshots        src/read_raw.py
  profile     data quality report       src/profiling.py
  transform   tidy reshaping            src/transform.py
  clean       cleaning + rejected       src/cleaning.py, src/country_mapping.py
  integrate   WB x WHO (+ Wikipedia)    src/integration.py
  analyze     constant $, 10-yr change  src/analysis.py
  validate    >= 8 PASS/FAIL checks     src/validation.py
  visualize   6 pandas figures          src/visualization.py
  publish     final dataset + reports   src/publish.py, src/reports.py

After each stage the in-memory state is saved to data/interim/state_after_<stage>.pkl
so one stage can be re-run from saved data, e.g. after changing max_gap_years:
    python main.py --from-stage clean
"""
from __future__ import annotations

import logging
import pickle
import socket
import time

import pandas as pd

from . import analysis, cleaning, integration, profiling, publish, reports, transform, validation, visualization
from .config import PROJECT_ROOT, ensure_dirs, load_config
from .country_mapping import apply_scope, build_reference
from .manifest import verify_manifest
from .read_raw import parse_wikipedia_tables, read_wb_zip, read_who_countries, read_who_pages, select_raw_files
from .tracking import ChangeLog, Rejects

log = logging.getLogger("pipeline")
STAGES = ["verify", "load", "profile", "transform", "clean", "integrate", "analyze", "validate", "visualize", "publish"]
VALUE_COLS = validation.VALUE_COLS


class OfflineGuard:
    """Makes any accidental network call fail loudly during the offline run."""

    def __enter__(self):
        self._orig = socket.socket.connect

        def blocked(*a, **k):
            raise RuntimeError("network access attempted during the OFFLINE pipeline")
        socket.socket.connect = blocked
        return self

    def __exit__(self, *exc):
        socket.socket.connect = self._orig


# ------------------------------------------------------------------ stages
def stage_verify(s, cfg):
    s["hash_results"] = verify_manifest(cfg["abs"]["manifest"])
    bad = [r for r in s["hash_results"] if not r["ok"]]
    log.info("hash check: %d files, %d mismatches", len(s["hash_results"]), len(bad))
    if bad:
        for b in bad:
            log.error("RAW FILE CHANGED: %s - %s", b["file"], b["reason"])
        raise SystemExit("Raw files do not match MANIFEST.csv - stopping (raw is sacred).")


def stage_load(s, cfg):
    sel = select_raw_files(cfg)
    s["selected"] = sel
    s["wb_raw"] = {col: read_wb_zip(p, cfg) for col, p in sel["worldbank"].items()}
    s["who_raw"] = {col: read_who_pages(paths) for col, paths in sel["who"].items()}
    s["who_countries"] = read_who_countries(sel["who_countries"])
    s["wiki"] = parse_wikipedia_tables(sel["wikipedia"], cfg)
    first = next(iter(s["wb_raw"].values()))
    names = first["data"][["Country Code", "Country Name"]].rename(columns={"Country Code": "iso3", "Country Name": "wb_name"})
    s["ref"] = build_reference(first["countries"], names, s["who_countries"], cfg)
    log.info("reference table: %d codes, %d aggregates, %d in scope", len(s["ref"]), int(s["ref"]["is_aggregate"].sum()),
             int(s["ref"]["in_scope"].sum()))


def stage_profile(s, cfg):
    prof = []
    for col, r in s["wb_raw"].items():
        d = r["data"]
        years = [c for c in d.columns if c.isdigit()]
        p = profiling.profile(d, f"World Bank {r['indicator']['INDICATOR_CODE'].iloc[0]} ({col}) - raw wide file",
                              "Country Code", None, key_cols=["Country Code"], value_cols=None)
        cells = d[years]
        p["extra"] = {
            "metadata_lines_skipped": r["skiprows"], "year_columns": f"{years[0]}-{years[-1]} ({len(years)})",
            "cells": int(cells.size), "empty_cells": int(cells.isna().sum().sum()),
            "empty_cells_pct": round(float(cells.isna().sum().sum() / cells.size * 100), 2),
            "entirely_empty_year_columns": [y for y in years if cells[y].isna().all()],
            "aggregate_rows": int(d["Country Code"].map(s["ref"].set_index("iso3")["is_aggregate"]).sum()),
            "negative_values": int((cells < 0).sum().sum()),
            "value_stats": cells.stack().describe().round(3).to_dict(),
            "unit": r["indicator"]["INDICATOR_NAME"].iloc[0],
            "source_org": r["indicator"]["SOURCE_ORGANIZATION"].iloc[0],
            "last_updated": r["metadata_lines"].get("Last Updated Date"),
        }
        prof.append(p)
    for col, d in s["who_raw"].items():
        p = profiling.profile(d.drop(columns=["source_file"]), f"WHO {d['IndicatorCode'].iloc[0]} ({col}) - API records",
                              "SpatialDim", "TimeDim", key_cols=["SpatialDim", "TimeDim", "Dim1"],
                              value_cols=["NumericValue"], category_cols=["SpatialDimType", "Dim1", "ParentLocation"])
        p["extra"] = {"invalid_numeric": int(d["NumericValue"].isna().sum()),
                      "negative_values": int((d["NumericValue"] < 0).sum()),
                      "value_text_with_interval": int(d["Value"].astype(str).str.contains(r"\[").sum()),
                      "last_modified_dates": sorted(d["Date"].unique().tolist())}
        prof.append(p)
    w = s["wiki"]["who"]
    p = profiling.profile(w, "Wikipedia WHO table (Table 2) - scraped rows", "location", "year", key_cols=["location"],
                          value_cols=["ppp_value"], category_cols=["year_raw"])
    p["extra"] = {"rows_with_non_numeric_value": int(w["ppp_value"].isna().sum()), **s["wiki"]["info"]}
    prof.append(p)
    s["profiles_raw"] = prof


def stage_transform(s, cfg):
    s["changelog"], s["rejects"] = ChangeLog(), Rejects()
    s["wb_long"], s["reshape_info"], invalid = {}, [], []
    for col, r in s["wb_raw"].items():
        long, info = transform.reshape_wb(r, col, s["changelog"])
        s["wb_long"][col] = long
        invalid.append(info.pop("invalid_dates"))
        s["reshape_info"].append(info)
    s["who_long"] = {}
    for col, raw in s["who_raw"].items():
        long, inv = transform.reshape_who(raw, col, s["changelog"])
        s["who_long"][col] = long
        invalid.append(inv)
    s["invalid_dates"] = pd.concat(invalid, ignore_index=True)


def stage_clean(s, cfg):
    cl, rj = s["changelog"], s["rejects"]
    s["ref"] = apply_scope(s["ref"], cfg)       # scope settings are read again here
    log.info("scope: %d countries in scope", int(s["ref"]["in_scope"].sum()))
    defl = s["wb_long"].pop("deflator", None)
    if defl is not None:
        s["wb_deflator_long"] = defl
    s["deflator"] = cleaning.us_deflator(s["wb_deflator_long"], cfg, cl)
    wb_all = pd.concat(s["wb_long"].values(), ignore_index=True)
    wb_all["raw_ref"] = ("wb:" + wb_all["indicator_code"] + ":" + wb_all["source_file"] + ":line=" +
                         wb_all["wb_csv_line"].astype(str) + ":col=" + wb_all["year"].astype(str))
    s["wb_clean"] = cleaning.clean_wb(wb_all, s["ref"], cfg, cl, rj)
    who_all = pd.concat(s["who_long"].values(), ignore_index=True)
    who_all["raw_ref"] = "who:" + who_all["indicator_code"] + ":Id=" + who_all["who_id"].astype(str) + ":" + who_all["source_file"]
    s["who_clean"] = cleaning.clean_who(who_all, s["ref"], cfg, cl, rj)
    aliases = pd.read_csv(PROJECT_ROOT / cfg["cleaning"]["alias_file"])
    review = pd.read_csv(PROJECT_ROOT / cfg["cleaning"]["manual_review_file"])
    s["wiki_clean"], s["fuzzy"] = cleaning.clean_wiki(s["wiki"]["who"], s["ref"], aliases, review, cfg, cl, rj)
    s["aliases"], s["review"] = aliases, review


def stage_integrate(s, cfg):
    cl = s["changelog"]
    wb_cy = integration.to_country_year(s["wb_clean"], "wb", "raw_ref")
    who_cy = integration.to_country_year(s["who_clean"], "who", "raw_ref")
    merged, st_main = integration.merge_checked(wb_cy, who_cy, "World Bank", "WHO", how="outer", validate="one_to_one")
    merged = merged.rename(columns={"_merge": "merge_status"})
    merged["merge_status"] = merged["merge_status"].astype(str).map({"both": "both", "left_only": "wb_only", "right_only": "who_only"})
    thr = cfg["integration"]["disagreement_threshold_pct"]
    s["comparison"] = integration.compare_sources(merged, VALUE_COLS, thr)
    panel = integration.choose_preferred(merged, VALUE_COLS, cfg, cl)
    panel, s["imputation"] = cleaning.apply_gap_rule(panel.sort_values(["iso3", "year"]).reset_index(drop=True),
                                                     VALUE_COLS, cfg, cl)
    ref = s["ref"].set_index("iso3")
    panel.insert(1, "country_name", panel["iso3"].map(ref["wb_name"]))
    panel.insert(2, "who_name", panel["iso3"].map(ref["who_name"]))
    panel.insert(3, "wb_region", panel["iso3"].map(ref["wb_region"]))
    panel, st_wiki, s["wiki_comparison"] = integration.add_wikipedia(panel, s["wiki_clean"], thr)
    st_wiki["wiki_rows_in"] = len(s["wiki_clean"])
    flags = s["comparison"][s["comparison"]["flag_gt_threshold"]].groupby(["iso3", "year"])["indicator"].apply(
        lambda x: ";".join(sorted(x))).rename("wb_who_diff_gt10pct").reset_index()
    panel = panel.merge(flags, on=["iso3", "year"], how="left", validate="one_to_one")
    s["panel"] = panel
    s["merge_stats"] = [st_main, st_wiki]
    s["wb_cy"], s["who_cy"] = wb_cy, who_cy


def check_year_settings(cfg):
    y = cfg["years"]
    if not y["start"] <= y["constant_dollar_base_year"] <= y["end"]:
        raise SystemExit(f"config: constant_dollar_base_year {y['constant_dollar_base_year']} must be inside {y['start']}-{y['end']}")
    if not y["start"] + 10 <= y["ten_year_change_end"] <= y["end"]:
        log.warning("config: ten_year_change_end %s needs data 10 years earlier inside %s-%s; the 10-year change will be unavailable",
                    y["ten_year_change_end"], y["start"], y["end"])


def stage_analyze(s, cfg):
    check_year_settings(cfg)
    base = cfg["years"]["constant_dollar_base_year"]
    s["panel"] = integration.add_constant_dollars(s["panel"], s["deflator"], base, s["changelog"])
    s["ten_year"] = analysis.ten_year_change(s["panel"], cfg)
    s["trends"] = analysis.regional_trends(s["panel"], cfg)
    const = f"che_pc_const_usd_{base}"
    both = s["panel"][s["panel"][const].notna() & s["panel"]["life_expectancy"].notna()]
    s["scatter_year"], _ = analysis.latest_year_cross_section(both, const)
    s["correlation"] = analysis.spending_outcome_correlation(s["panel"], s["scatter_year"], cfg)
    s["share_year"], s["share_cross"] = analysis.latest_year_cross_section(s["panel"], "gghe_share_che")
    s["final"] = publish.final_columns(s["panel"], cfg)
    s["reconciliation"] = publish.reconciliation(s, cfg)


def stage_validate(s, cfg):
    ctx = {"hash_results": s["hash_results"], "ref": s["ref"], "imputation": s["imputation"],
           "merge_stats": s["merge_stats"], "reconciliation": s["reconciliation"],
           "rejected": {src: s["rejects"].frame(src) for src in ("WB", "WHO", "Wikipedia")}}
    s["validation"] = validation.run_checks(s["final"], ctx, cfg)
    n_fail = int((~s["validation"]["passed"]).sum())
    log.info("validation: %d checks, %d passed, %d failed", len(s["validation"]), len(s["validation"]) - n_fail, n_fail)


def stage_visualize(s, cfg):
    fd = cfg["abs"]["figures_dir"]
    base = cfg["years"]["constant_dollar_base_year"]
    const = f"che_pc_const_usd_{base}"
    p = s["panel"]
    figs = {}
    countries = [cfg["scope"]["focus_country"]] + cfg["scope"]["neighbours"]
    figs["fig1"] = visualization.fig1_egypt_neighbours(p, countries, const, base, fd / "fig1_egypt_neighbours_spending_line.png")
    cross = p[(p["year"] == s["scatter_year"]) & p[const].notna() & p["life_expectancy"].notna()]
    visualization.fig2_scatter_log(cross, const, base, s["scatter_year"], fd / "fig2_life_expectancy_vs_spending_log_scatter.png",
                                   s["correlation"]["pearson_log_spending_vs_le"])
    figs["fig2"] = cross
    figs["fig3"] = visualization.fig3_gov_share(s["share_cross"], s["share_year"], fd / "fig3_government_share_latest_barh.png")
    y0, y1 = cfg["years"]["start"], cfg["years"]["end"]
    before = {}
    for col, r in s["wb_raw"].items():
        if col == "deflator":
            continue
        yrs = [str(y) for y in range(y0, y1 + 1) if str(y) in r["data"].columns]
        before[col] = float(r["data"][yrs].isna().sum().sum() / r["data"][yrs].size * 100)
    after = {c: float(s["final"][c].isna().mean() * 100) for c in before}
    figs["fig4"] = visualization.fig4_missing(pd.Series(before), pd.Series(after), fd / "fig4_missing_share_before_after_barh.png",
                                              len(s["wb_raw"]["che_pc_usd"]["data"]), s["final"]["iso3"].nunique(), f"{y0}-{y1}")
    raw_che = s["wb_raw"]["che_pc_usd"]["data"]
    raw_vals = raw_che[[c for c in raw_che.columns if c.isdigit()]].stack()
    figs["fig5"] = visualization.fig5_main_column(raw_vals, s["final"]["che_pc_usd"].dropna(),
                                                  fd / "fig5_che_pc_usd_before_after_box.png")
    fin = s["final"]
    per = {}
    for c in VALUE_COLS:
        wb = fin[f"wb_{c}"].notna()
        who = fin[f"who_{c}"].notna() if f"who_{c}" in fin else pd.Series(False, index=fin.index)
        per[c] = {"matched (WB and WHO)": int((wb & who).sum()), "World Bank only": int((wb & ~who).sum()),
                  "WHO only": int((~wb & who).sum()), "missing in both": int((~wb & ~who).sum())}
    s["merge_per_indicator"] = pd.DataFrame(per).T
    figs["fig6"] = visualization.fig6_merge(s["merge_stats"][0], s["merge_per_indicator"], fd / "fig6_main_merge_match_bar.png")
    s["figs"] = figs


def stage_publish(s, cfg):
    publish.write_outputs(s, cfg)
    reports.write_all(s, cfg)
    reports.run_summary(s, cfg)


FUNCS = {name: globals()[f"stage_{name}"] for name in STAGES}


def state_path(cfg, stage):
    return cfg["abs"]["interim_dir"] / f"state_after_{stage}.pkl"


def run(from_stage: str = "verify", only: str | None = None) -> dict:
    cfg = load_config()
    ensure_dirs(cfg)
    t0 = time.monotonic()
    start = STAGES.index(from_stage)
    if start == 0:
        s = {}
    else:
        prev = STAGES[start - 1]
        with open(state_path(cfg, prev), "rb") as fh:
            s = pickle.load(fh)
        log.info("loaded saved state after stage '%s' (%s)", prev, state_path(cfg, prev).name)
    stages = STAGES[start:start + 1] if only else STAGES[start:]
    with OfflineGuard():
        for name in stages:
            ts = time.monotonic()
            log.info("---- stage %s ----", name)
            FUNCS[name](s, cfg)
            with open(state_path(cfg, name), "wb") as fh:
                pickle.dump(s, fh)
            log.info("---- stage %s done in %.1fs ----", name, time.monotonic() - ts)
    log.info("PIPELINE FINISHED in %.1fs", time.monotonic() - t0)
    return s
