"""Negative controls: each validation check must FAIL when its rule is broken."""
import pandas as pd
import pytest

from src.config import load_config
from src.validation import VALUE_COLS, run_checks

CFG = load_config()
CONST = f"che_pc_const_usd_{CFG['years']['constant_dollar_base_year']}"


def good_final():
    rows = []
    for iso in ("EGY", "SDN"):
        for y in (2021, 2022):
            r = {"iso3": iso, "year": y, CONST: 100.0, "wiki_che_pc_ppp": float("nan")}
            for c, v in zip(VALUE_COLS, [100.0, 300.0, 40.0, 5.0, 70.0, 20.0]):
                r[c], r[f"{c}_source"], r[f"{c}_raw_ref"] = v, "WB", "wb:x"
            rows.append(r)
    f = pd.DataFrame(rows)
    f["iso3"] = f["iso3"].astype("str")
    return f


def ctx():
    ref = pd.DataFrame({"iso3": ["EGY", "SDN"], "in_scope": [True, True]})
    stats = {"left": {"duplicate_keys": 0}, "right": {"duplicate_keys": 0}, "both": 4, "left_only": 0, "right_only": 0, "rows_after": 4}
    rec = pd.DataFrame({"source": ["WB"], "indicator": ["x"], "raw_records": [10], "rejected_records": [6],
                        "kept_records": [4], "kept_records_in_final": [4]})
    return {"hash_results": [{"ok": True}], "ref": ref, "merge_stats": [stats], "reconciliation": rec,
            "imputation": pd.DataFrame(columns=["iso3", "year", "column", "gap_years", "left_year", "right_year"]),
            "rejected": {"WB": pd.DataFrame({"reject_reason": ["out_of_scope_region"]})}}


def result(df, c=None):
    v = run_checks(df, c or ctx(), CFG)
    return dict(zip(v["check"], v["passed"]))


def test_all_pass_on_good_data():
    assert all(result(good_final()).values())


@pytest.mark.parametrize("mutate, check", [
    (lambda f: f.assign(che_pc_usd=f["che_pc_usd"].where(f.index != 0, -5.0)), "spending_not_negative"),
    (lambda f: f.assign(gghe_share_che=f["gghe_share_che"].where(f.index != 0, 120.0)), "shares_between_0_and_100"),
    (lambda f: pd.concat([f, f.iloc[[0]]], ignore_index=True), "unique_country_year"),
    (lambda f: f.assign(iso3=f["iso3"].where(f.index != 0, "XXX")), "valid_iso3_in_scope"),
    (lambda f: f.assign(year=f["year"].where(f.index != 0, 1990)), "year_in_window"),
    (lambda f: f.assign(life_expectancy=f["life_expectancy"].where(f.index != 0, 150.0)), "outcomes_plausible"),
    (lambda f: f.assign(che_pc_usd_raw_ref=f["che_pc_usd_raw_ref"].where(f.index != 0, None)), "every_value_traceable"),
])
def test_check_detects_violation(mutate, check):
    assert result(mutate(good_final()))[check] is False


def test_reconciliation_and_hash_failures():
    c = ctx()
    c["reconciliation"].loc[0, "rejected_records"] = 5
    c["hash_results"] = [{"ok": False}]
    r = result(good_final(), c)
    assert r["row_count_reconciliation"] is False and r["raw_hashes_match_manifest"] is False


def test_gap_rule_violation_detected():
    c = ctx()
    c["imputation"] = pd.DataFrame({"iso3": ["EGY"], "year": [2022], "column": ["che_pc_usd"], "gap_years": [4],
                                    "left_year": [2020], "right_year": [2025]})
    assert result(good_final(), c)["gap_fill_max_3_years_interior_only"] is False
