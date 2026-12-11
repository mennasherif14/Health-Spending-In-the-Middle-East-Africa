"""Stage C - Cleaning. Every removed record goes to data/rejected/ with a reason,
every rule is written to reports/cleaning_changelog.csv.

Missing-value policy (written policy required by the brief)
-----------------------------------------------------------
1. An empty cell in the World Bank year columns, or a year absent from the WHO
   API, is a MISSING value (NaN). It is never replaced by 0.
2. A gap is filled only if it is INTERIOR (observed values on both sides) and
   no longer than cleaning.max_gap_years (3) consecutive years; the fill is a
   straight line between the two observed neighbours (linear interpolation).
3. Leading/trailing gaps and gaps of 4+ years stay missing: no extrapolation.
4. Every filled cell is flagged '<column>_source = interpolated' and listed in
   data/interim/imputation_log.csv; observed values are never overwritten.
5. Filling is done on the combined (WB+WHO) series after integration, so a
   year that one source reports is never interpolated from the other.
"""
from __future__ import annotations

import logging
import math

import numpy as np
import pandas as pd

from .country_mapping import match_names
from .tracking import example

log = logging.getLogger(__name__)

SPENDING_COLS = ["che_pc_usd", "che_pc_ppp"]
SHARE_COLS = ["gghe_share_che", "che_gdp_pct"]


def _range_rule(cfg: dict) -> str:
    v = cfg["valid_ranges"]
    return (f"spending < {v['spending_min']}, shares outside {v['share_min']}-{v['share_max']}, life expectancy outside "
            f"{v['life_expectancy_min']}-{v['life_expectancy_max']}, U5MR outside {v['under5_min']}-{v['under5_max']}")


def invalid_mask(df: pd.DataFrame, cfg: dict) -> pd.Series:
    """True where a value is outside its valid range for its indicator."""
    vr = cfg["valid_ranges"]
    v, ind = df["value"], df["indicator"]
    bad = pd.Series(False, index=df.index)
    bad |= ind.isin(SPENDING_COLS) & (v < vr["spending_min"])
    bad |= ind.isin(SHARE_COLS) & ((v < vr["share_min"]) | (v > vr["share_max"]))
    bad |= (ind == "life_expectancy") & ((v < vr["life_expectancy_min"]) | (v > vr["life_expectancy_max"]))
    bad |= (ind == "under5_mortality") & ((v < vr["under5_min"]) | (v > vr["under5_max"]))
    bad |= ~np.isfinite(v)
    return bad


def _reject(df, mask, source, reason, step, rejects, changelog, column, rule, cols):
    rows = df[mask]
    rejects.add(source, rows, reason, step)
    changelog.add(step, "clean", source, column, rule, len(rows), before=example(rows, cols), after="moved to data/rejected")
    return df[~mask]


# ------------------------------------------------------------------ World Bank
def clean_wb(long: pd.DataFrame, ref: pd.DataFrame, cfg: dict, changelog, rejects) -> pd.DataFrame:
    cols = ["iso3", "wb_name", "indicator", "year", "value"]
    empty = long["value"].isna()
    changelog.add("C0", "clean", "WB", "value", "empty year cells are missing values (not records); kept as NaN, never 0",
                  int(empty.sum()), before="\"\"", after="NaN")
    df = long[~empty].copy()
    r = ref.set_index("iso3")
    df = _reject(df, df["iso3"].map(r["is_aggregate"]).fillna(True).astype(bool), "WB", "regional_or_income_aggregate", "C1",
                 rejects, changelog, "iso3", "Region empty in Metadata_Country -> aggregate (e.g. AFE, ARB, WLD)", cols)
    excluded = df["iso3"].isin(cfg["scope"]["exclude_iso3"])
    df = _reject(df, excluded, "WB", "excluded_by_config", "C2a", rejects, changelog, "iso3",
                 f"scope.exclude_iso3 = {cfg['scope']['exclude_iso3']}", cols)
    df = _reject(df, ~df["iso3"].map(r["in_scope"]).fillna(False).astype(bool), "WB", "out_of_scope_region", "C2b", rejects,
                 changelog, "iso3", f"World Bank region not in {cfg['scope']['regions']}", cols)
    y0, y1 = cfg["years"]["start"], cfg["years"]["end"]
    df = _reject(df, ~df["year"].between(y0, y1), "WB", "outside_year_window", "C3", rejects, changelog, "year",
                 f"keep {y0}-{y1}", cols)
    df = _reject(df, invalid_mask(df, cfg), "WB", "invalid_value", "C4", rejects, changelog, "value",
                 _range_rule(cfg), cols)
    dup = df.duplicated(["iso3", "indicator", "year"], keep="first")
    df = _reject(df, dup, "WB", "duplicate_country_indicator_year", "C5", rejects, changelog, "iso3+indicator+year",
                 "keep first occurrence", cols)
    return df.reset_index(drop=True)


def us_deflator(long_defl: pd.DataFrame, cfg: dict, changelog) -> pd.Series:
    """US GDP deflator series (index = year), used only to build constant US$."""
    c = cfg["worldbank"]["deflator"]["country"]
    s = long_defl[(long_defl["iso3"] == c) & long_defl["value"].notna()].set_index("year")["value"].sort_index()
    base = cfg["years"]["constant_dollar_base_year"]
    if base not in s.index:
        raise ValueError(f"US deflator has no value for base year {base}")
    changelog.add("C6", "clean", "WB", "NY.GDP.DEFL.ZS", f"keep only {c} row of the deflator file (reference series, not panel data)",
                  len(s), before=f"{len(long_defl)} cells", after=f"{len(s)} US values {s.index.min()}-{s.index.max()}")
    return s


# ------------------------------------------------------------------ WHO
def clean_who(long: pd.DataFrame, ref: pd.DataFrame, cfg: dict, changelog, rejects) -> pd.DataFrame:
    cols = ["who_id", "iso3", "indicator", "year", "sex", "spatial_type", "value"]
    df = long.copy()
    df = _reject(df, df["spatial_type"] != "COUNTRY", "WHO", "non_country_aggregate", "W1", rejects, changelog,
                 "SpatialDimType", "keep SpatialDimType == COUNTRY (drop REGION, WORLDBANKINCOMEGROUP, GLOBAL)", cols)
    sexed = df["sex"].notna() & (df["sex"] != cfg["who"]["both_sexes_code"])
    df = _reject(df, sexed, "WHO", "sex_specific_record", "W2", rejects, changelog, "Dim1",
                 f"indicators with a SEX dimension: keep {cfg['who']['both_sexes_code']} only", cols)
    for dim, keep_values in (cfg["who"].get("keep_dimension_values") or {}).items():
        sub = df[dim].notna() & ~df[dim].isin(keep_values)
        df = _reject(df, sub, "WHO", f"subgroup_record_{dim}", "W2b", rejects, changelog, dim,
                     f"extra dimension {dim}: keep {keep_values} (national total), drop sub-groups", cols + [dim])
    r = ref.set_index("iso3")
    unknown = ~df["iso3"].isin(ref["iso3"])
    df = _reject(df, unknown, "WHO", "country_code_not_in_world_bank", "W3a", rejects, changelog, "SpatialDim",
                 "WHO code has no World Bank counterpart", cols)
    excluded = df["iso3"].isin(cfg["scope"]["exclude_iso3"])
    df = _reject(df, excluded, "WHO", "excluded_by_config", "W3b", rejects, changelog, "SpatialDim",
                 f"scope.exclude_iso3 = {cfg['scope']['exclude_iso3']}", cols)
    df = _reject(df, ~df["iso3"].map(r["in_scope"]).fillna(False).astype(bool), "WHO", "out_of_scope_region", "W3c",
                 rejects, changelog, "SpatialDim", "World Bank region of the code not in scope", cols)
    df = _reject(df, df["value"].isna(), "WHO", "missing_value", "W4", rejects, changelog, "NumericValue",
                 "record without NumericValue", cols)
    # the text Value must agree with NumericValue (rounded to the printed decimals)
    decimals = df["Value"].astype("string").str.extract(r"^\s*-?\d+(?:\.(\d+))?")[0].str.len().fillna(0).astype(int)
    tol = 0.5 * np.power(10.0, -decimals) + 1e-9
    mismatch = (df["value_parsed"] - df["value"]).abs() > tol
    changelog.add("W5", "clean", "WHO", "Value vs NumericValue",
                  "regex-parsed text Value must equal NumericValue within rounding; NumericValue is used",
                  int(mismatch.sum()), before=example(df, ["Value", "value"]), after="no change (check only)")
    y0, y1 = cfg["years"]["start"], cfg["years"]["end"]
    df = _reject(df, ~df["year"].between(y0, y1), "WHO", "outside_year_window", "W6", rejects, changelog, "TimeDim",
                 f"keep {y0}-{y1} (API $filter already applied)", cols)
    df = _reject(df, invalid_mask(df, cfg), "WHO", "invalid_value", "W7", rejects, changelog, "NumericValue",
                 _range_rule(cfg), cols)
    key = ["iso3", "indicator", "year"]
    dup = df.duplicated(key, keep="first")
    conflicting = df[df.duplicated(key, keep=False)].groupby(key)["value"].nunique().gt(1).sum()
    if conflicting:
        log.warning("WHO: %d duplicated keys carry DIFFERENT values - check the indicator structure", conflicting)
    df = _reject(df, dup, "WHO", "duplicate_country_indicator_year", "W8", rejects, changelog, "SpatialDim+TimeDim",
                 "keep first occurrence", cols)
    return df.reset_index(drop=True)


# ------------------------------------------------------------------ Wikipedia
def clean_wiki(wiki: pd.DataFrame, ref: pd.DataFrame, aliases: pd.DataFrame, review: pd.DataFrame,
               cfg: dict, changelog, rejects) -> tuple[pd.DataFrame, pd.DataFrame]:
    cols = ["wiki_row", "location", "ppp_raw", "year"]
    df = wiki.copy()
    changed = df["location_raw"] != df["location"]
    changelog.add("K1", "clean", "Wikipedia", "Location", "strip footnote marks like [a] / [1] and non-breaking spaces",
                  int(changed.sum()), before=example(df[changed], ["location_raw"]), after=example(df[changed], ["location"]))
    parsed = df["ppp_raw"].astype(str) != df["ppp_value"].map(lambda x: "" if pd.isna(x) else f"{x:,.0f}")
    changelog.add("K2", "clean", "Wikipedia", "PPP $", "remove thousands separators; '..'/empty -> NaN (not 0)",
                  int(df["ppp_raw"].str.contains(",").sum()), before=example(df[df["ppp_raw"].str.contains(",")], ["ppp_raw"]),
                  after=example(df[df["ppp_raw"].str.contains(",")], ["ppp_value"]))
    matches = match_names(df["location"], ref, aliases, review, cfg)
    df = df.join(matches[["iso3", "method", "score", "decision"]].rename(columns={"method": "match_method", "score": "match_score"}))
    for method, n in matches["method"].value_counts().items():
        changelog.add("K3", "clean", "Wikipedia", "Location", f"country name -> ISO3 via {method}", int(n),
                      before=example(matches[matches["method"] == method], ["source_name"]),
                      after=example(matches[matches["method"] == method], ["iso3"]))
    df = _reject(df, df["match_method"] == "fuzzy_needs_review", "Wikipedia", "fuzzy_match_pending_review", "K4",
                 rejects, changelog, "Location", "fuzzy score in review band and no manual decision", cols)
    df = _reject(df, df["iso3"].isna(), "Wikipedia", "no_country_match", "K5", rejects, changelog, "Location",
                 "no exact, alias or accepted fuzzy match", cols)
    r = ref.set_index("iso3")
    df = _reject(df, df["iso3"].isin(cfg["scope"]["exclude_iso3"]), "Wikipedia", "excluded_by_config", "K6a", rejects,
                 changelog, "iso3", f"scope.exclude_iso3 = {cfg['scope']['exclude_iso3']}", cols)
    df = _reject(df, ~df["iso3"].map(r["in_scope"]).fillna(False).astype(bool), "Wikipedia", "out_of_scope_region", "K6b",
                 rejects, changelog, "iso3", "country outside Middle East & Africa", cols)
    y0, y1 = cfg["years"]["start"], cfg["years"]["end"]
    df = _reject(df, ~df["year"].between(y0, y1), "Wikipedia", "outside_year_window", "K6c", rejects, changelog, "Year",
                 f"keep {y0}-{y1}", cols)
    df = _reject(df, df["ppp_value"].isna(), "Wikipedia", "missing_value", "K7", rejects, changelog, "PPP $",
                 "no numeric value", cols)
    df = _reject(df, df["ppp_value"] < cfg["valid_ranges"]["spending_min"], "Wikipedia", "invalid_value", "K8", rejects,
                 changelog, "PPP $", "spending < 0", cols)
    dup = df.duplicated(["iso3"], keep="first")
    df = _reject(df, dup, "Wikipedia", "duplicate_country", "K9", rejects, changelog, "iso3", "keep first", cols)
    return df.reset_index(drop=True), matches


# ------------------------------------------------------------------ gap rule
def interior_gap_runs(years_observed: list[int]) -> list[tuple[int, int, int, int]]:
    """Return (gap_start, gap_end, left_year, right_year) for each interior run of missing years."""
    obs = sorted(set(years_observed))
    runs = []
    for left, right in zip(obs, obs[1:]):
        if right - left > 1:
            runs.append((left + 1, right - 1, left, right))
    return runs


def apply_gap_rule(panel: pd.DataFrame, columns: list[str], cfg: dict, changelog) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Linear interpolation of interior gaps of <= max_gap_years, on existing rows only."""
    max_gap = int(cfg["cleaning"]["max_gap_years"])
    out = panel.copy()
    log_rows, skipped = [], 0
    for col in columns:
        src_col = f"{col}_source"
        for iso, grp in out.groupby("iso3"):
            obs = grp[grp[col].notna()]
            series = obs.set_index("year")[col]
            for g0, g1, left, right in interior_gap_runs(series.index.tolist()):
                length = g1 - g0 + 1
                if length > max_gap:
                    skipped += 1
                    continue
                for y in range(g0, g1 + 1):
                    idx = grp.index[grp["year"] == y]
                    if len(idx) == 0:          # no row for this country-year: do not create one
                        continue
                    w = (y - left) / (right - left)
                    val = series[left] + w * (series[right] - series[left])
                    out.loc[idx, col] = val
                    out.loc[idx, src_col] = "interpolated"
                    out.loc[idx, f"{col}_raw_ref"] = f"interpolated:{left}-{right}"
                    log_rows.append({"iso3": iso, "year": y, "column": col, "gap_years": length,
                                     "left_year": left, "left_value": series[left],
                                     "right_year": right, "right_value": series[right], "filled_value": val})
    imputation = pd.DataFrame(log_rows, columns=["iso3", "year", "column", "gap_years", "left_year", "left_value",
                                                 "right_year", "right_value", "filled_value"])
    ex = imputation.iloc[0] if len(imputation) else None
    changelog.add("C7", "clean", "WB+WHO", ", ".join(columns),
                  f"linear interpolation of interior gaps <= {max_gap} years; {skipped} longer gaps left missing",
                  len(imputation),
                  before="" if ex is None else f"{ex.iso3} {ex.year} {ex.column}=NaN",
                  after="" if ex is None else f"{ex.filled_value:.2f} (between {ex.left_year} and {ex.right_year})")
    return out, imputation
