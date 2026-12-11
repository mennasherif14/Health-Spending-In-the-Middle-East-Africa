"""Stage G - Validation. Each check is EXECUTED on the data and returns
name, passed (True/False), failing_rows (count) and an example of a failing row.
reports/validation_report.md is written from these results."""
from __future__ import annotations

import re

import pandas as pd

VALUE_COLS = ["che_pc_usd", "che_pc_ppp", "gghe_share_che", "che_gdp_pct", "life_expectancy", "under5_mortality"]


def _result(name, rule, failing: pd.DataFrame | int, example_cols=None):
    if isinstance(failing, int):
        n, ex = failing, ""
    else:
        n = len(failing)
        ex = failing[example_cols].head(3).to_dict("records") if (n and example_cols) else ""
    return {"check": name, "rule": rule, "passed": n == 0, "failing_rows": n, "example": str(ex)[:300]}


def run_checks(final: pd.DataFrame, ctx: dict, cfg: dict) -> pd.DataFrame:
    res = []
    vr = cfg["valid_ranges"]
    const = f"che_pc_const_usd_{cfg['years']['constant_dollar_base_year']}"

    # 1 raw files unchanged
    bad = [r for r in ctx["hash_results"] if not r["ok"]]
    res.append(_result("raw_hashes_match_manifest", "SHA-256 of every raw file == MANIFEST.csv", len(bad)))

    # 2 unique country-year
    res.append(_result("unique_country_year", "no duplicate (iso3, year) in final dataset",
                       final[final.duplicated(["iso3", "year"], keep=False)], ["iso3", "year"]))

    # 3 valid ISO3 codes, in scope
    scope = set(ctx["ref"].loc[ctx["ref"]["in_scope"], "iso3"])
    bad = final[~final["iso3"].astype(str).str.fullmatch(r"[A-Z]{3}") | ~final["iso3"].isin(scope)]
    res.append(_result("valid_iso3_in_scope", "iso3 is 3 capital letters and an in-scope country of the mapping table",
                       bad, ["iso3", "year"]))

    # 4 spending not negative
    sp = final[[c for c in ["che_pc_usd", "che_pc_ppp", const, "wiki_che_pc_ppp"] if c in final]]
    bad = final[(sp < vr["spending_min"]).any(axis=1)]
    res.append(_result("spending_not_negative", "all spending columns >= 0 (missing allowed)", bad, ["iso3", "year", "che_pc_usd"]))

    # 5 shares in [0, 100]
    sh = final[["gghe_share_che", "che_gdp_pct"]]
    bad = final[((sh < vr["share_min"]) | (sh > vr["share_max"])).any(axis=1)]
    res.append(_result("shares_between_0_and_100", "gghe_share_che and che_gdp_pct within [0, 100]", bad,
                       ["iso3", "year", "gghe_share_che"]))

    # 6 years valid
    y0, y1 = cfg["years"]["start"], cfg["years"]["end"]
    bad = final[~final["year"].between(y0, y1)]
    res.append(_result("year_in_window", f"year is an integer in {y0}-{y1}", bad, ["iso3", "year"]))

    # 7 outcomes plausible
    bad = final[(final["life_expectancy"] < vr["life_expectancy_min"]) | (final["life_expectancy"] > vr["life_expectancy_max"])
                | (final["under5_mortality"] < vr["under5_min"]) | (final["under5_mortality"] > vr["under5_max"])]
    res.append(_result("outcomes_plausible", f"life expectancy {vr['life_expectancy_min']}-{vr['life_expectancy_max']} years; "
                       f"under-5 mortality {vr['under5_min']}-{vr['under5_max']} per 1,000", bad,
                       ["iso3", "year", "life_expectancy"]))

    # 8 missing-value rule: no filled run longer than max_gap and no extrapolation
    imp = ctx["imputation"]
    max_gap = cfg["cleaning"]["max_gap_years"]
    too_long = imp[imp["gap_years"] > max_gap] if len(imp) else imp
    outside = imp[(imp["year"] <= imp["left_year"]) | (imp["year"] >= imp["right_year"])] if len(imp) else imp
    res.append(_result("gap_fill_max_3_years_interior_only",
                       f"every interpolated cell lies strictly inside a gap of <= {max_gap} years",
                       pd.concat([too_long, outside]), ["iso3", "year", "column", "gap_years"]))

    # 9 interpolated cells are flagged; zero is never used for missing
    unflagged = 0
    for c in VALUE_COLS:
        filled = imp[imp["column"] == c][["iso3", "year"]] if len(imp) else pd.DataFrame(columns=["iso3", "year"])
        m = final.merge(filled, on=["iso3", "year"])
        unflagged += int((m[f"{c}_source"] != "interpolated").sum())
        unflagged += int((final[c].notna() & final[f"{c}_source"].isna()).sum())
    res.append(_result("every_value_has_source_flag", "each non-missing value has a source flag; filled cells flagged 'interpolated'",
                       unflagged))

    # 10 merge cardinality
    bad = 0
    for st in ctx["merge_stats"]:
        bad += st["left"]["duplicate_keys"] + st["right"]["duplicate_keys"]
        bad += 0 if st["both"] + st["left_only"] + st["right_only"] == st["rows_after"] else 1
    res.append(_result("merge_keys_one_to_one", "every merge had unique keys on both sides and both+left_only+right_only = rows",
                       bad))

    # 11 no duplicate full rows
    res.append(_result("no_duplicate_rows", "no fully identical rows in the final dataset",
                       final[final.astype(str).duplicated(keep=False)], ["iso3", "year"]))

    # 12 row-count reconciliation
    rec = ctx["reconciliation"]
    bad = rec[rec["raw_records"] != rec["rejected_records"] + rec["kept_records"]]
    res.append(_result("row_count_reconciliation", "raw records = rejected records + kept records, for every source and indicator",
                       bad, ["source", "indicator"]))

    # 13 kept records all reach the final dataset
    bad = rec[rec["kept_records"] != rec["kept_records_in_final"]]
    res.append(_result("kept_records_reach_final", "every kept (non-rejected) record appears as a final cell", bad,
                       ["source", "indicator", "kept_records", "kept_records_in_final"]))

    # 14 rejected rows all have a reason
    miss = sum(int(r["reject_reason"].isna().sum() + (r["reject_reason"].astype(str).str.strip() == "").sum())
               for r in ctx["rejected"].values())
    res.append(_result("rejected_rows_have_reason", "every rejected row has a non-empty reject_reason", miss))

    # 15 dtypes
    expected = {"iso3": r"^(str|string|object)", "year": r"^int64$"}
    expected.update({c: r"^float64$" for c in VALUE_COLS + [const]})
    wrong = [c for c, pat in expected.items() if not re.match(pat, str(final[c].dtype))]
    res.append(_result("dtype_consistency", f"iso3 text, year int64, numeric columns float64 (wrong: {wrong})", len(wrong)))

    # 16 traceability
    bad = 0
    for c in VALUE_COLS:
        bad += int((final[c].notna() & final[f"{c}_raw_ref"].isna()).sum())
    res.append(_result("every_value_traceable", "each non-missing value has a raw_ref pointing to its raw record or interpolation", bad))

    return pd.DataFrame(res)
