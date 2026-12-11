"""Stage F - Analysis on the final panel (constant US$, 10-year change, trends)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def ten_year_change(panel: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Change in constant-dollar spending per person between end-10 and end.
    Uses observed values only: if either end point is interpolated or missing,
    the change is reported as unavailable (NaN) with a reason - never 0."""
    end = cfg["years"]["ten_year_change_end"]
    start = end - 10
    col = f"che_pc_const_usd_{cfg['years']['constant_dollar_base_year']}"
    rows = []
    for iso, g in panel.groupby("iso3"):
        g = g.set_index("year")
        def val(y):
            if y not in g.index or pd.isna(g.at[y, col]):
                return np.nan, "missing"
            return g.at[y, col], g.at[y, f"{col}_source"]
        v0, s0 = val(start)
        v1, s1 = val(end)
        ok = not (np.isnan(v0) or np.isnan(v1)) and "interpolated" not in (s0, s1)
        reason = "" if ok else ("end point interpolated" if "interpolated" in (s0, s1) else "end point missing")
        rows.append({"iso3": iso, "country": g["country_name"].iloc[0], "wb_region": g["wb_region"].iloc[0],
                     f"value_{start}": v0, f"value_{end}": v1, "source_start": s0, "source_end": s1,
                     "abs_change": v1 - v0 if ok else np.nan,
                     "pct_change": (v1 / v0 - 1) * 100 if ok else np.nan,
                     "cagr_pct": ((v1 / v0) ** (1 / 10) - 1) * 100 if ok else np.nan,
                     "unavailable_reason": reason})
    return pd.DataFrame(rows).sort_values("pct_change", ascending=False, na_position="last").reset_index(drop=True)


def regional_trends(panel: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    col = f"che_pc_const_usd_{cfg['years']['constant_dollar_base_year']}"
    agg = panel.groupby(["wb_region", "year"]).agg(
        countries_with_spending=(col, "count"),
        median_che_pc_const_usd=(col, "median"),
        median_gghe_share_che=("gghe_share_che", "median"),
        median_life_expectancy=("life_expectancy", "median"),
        median_under5_mortality=("under5_mortality", "median"),
    ).reset_index()
    return agg


def latest_year_cross_section(panel: pd.DataFrame, column: str, min_share: float = 0.8) -> tuple[int, pd.DataFrame]:
    """Latest year in which at least min_share of the countries report `column`."""
    n = panel["iso3"].nunique()
    cov = panel.groupby("year")[column].count() / n
    year = int(cov[cov >= min_share].index.max())
    return year, panel[(panel["year"] == year) & panel[column].notna()]


def spending_outcome_correlation(panel: pd.DataFrame, year: int, cfg: dict) -> dict:
    col = f"che_pc_const_usd_{cfg['years']['constant_dollar_base_year']}"
    d = panel[(panel["year"] == year) & panel[col].notna() & panel["life_expectancy"].notna()]
    return {"year": year, "n": len(d),
            "pearson_log_spending_vs_le": float(np.corrcoef(np.log10(d[col]), d["life_expectancy"])[0, 1]),
            "pearson_linear_spending_vs_le": float(np.corrcoef(d[col], d["life_expectancy"])[0, 1])}
