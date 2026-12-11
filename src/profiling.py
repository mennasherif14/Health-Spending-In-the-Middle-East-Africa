"""Stage B - Data profiling. All numbers are measured on the loaded data."""
from __future__ import annotations

import pandas as pd


def profile(df: pd.DataFrame, name: str, country_col: str | None, year_col: str | None,
            key_cols: list[str] | None = None, value_cols: list[str] | None = None,
            category_cols: list[str] | None = None) -> dict:
    miss = df.isna().sum()
    p = {
        "name": name,
        "rows": len(df),
        "columns": df.shape[1],
        "dtypes": df.dtypes.astype(str).value_counts().to_dict(),
        "missing": pd.DataFrame({"missing": miss, "pct": (miss / max(len(df), 1) * 100).round(2)}),
        "duplicate_rows": int(df.astype(str).duplicated().sum()),
        "duplicate_keys": int(df.duplicated(key_cols).sum()) if key_cols else None,
        "unique_countries": int(df[country_col].nunique()) if country_col else None,
        "year_range": (int(df[year_col].min()), int(df[year_col].max())) if year_col and len(df) else None,
        "categories": {c: df[c].astype("string").fillna("<NA>").value_counts().to_dict() for c in (category_cols or [])},
        "stats": df[value_cols].describe().T.round(3) if value_cols else None,
    }
    return p


def _md_table(df: pd.DataFrame, index: bool = True) -> str:
    d = df.reset_index() if index else df
    cols = [str(c) for c in d.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in d.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.values) + " |")
    return "\n".join(lines)


def profile_markdown(p: dict, show_all_missing: bool = False) -> str:
    out = [f"### {p['name']}", "",
           f"- Rows x columns: **{p['rows']} x {p['columns']}**",
           f"- Data types: {p['dtypes']}",
           f"- Fully duplicated rows: {p['duplicate_rows']}"]
    if p["duplicate_keys"] is not None:
        out.append(f"- Duplicate keys: {p['duplicate_keys']}")
    if p["unique_countries"] is not None:
        out.append(f"- Unique country/entity codes: {p['unique_countries']}")
    if p["year_range"]:
        out.append(f"- Year coverage: {p['year_range'][0]}-{p['year_range'][1]}")
    for c, vc in p["categories"].items():
        out.append(f"- Categories in `{c}`: {vc}")
    m = p["missing"]
    m = m if show_all_missing else m[m["missing"] > 0]
    out += ["", "Missing values per column" + ("" if show_all_missing else " (columns with at least one missing value)") + ":", ""]
    out.append(_md_table(m) if len(m) else "_no missing values_")
    if p["stats"] is not None:
        out += ["", "Summary statistics:", "", _md_table(p["stats"])]
    return "\n".join(out) + "\n"


md_table = _md_table
