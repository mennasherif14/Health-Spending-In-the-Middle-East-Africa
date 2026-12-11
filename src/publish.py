"""Publishing: final dataset, data dictionary, mapping table, rejected files,
interim files, change log; plus the row-count reconciliation table."""
from __future__ import annotations

import logging

import pandas as pd

log = logging.getLogger(__name__)
VALUE_COLS = ["che_pc_usd", "che_pc_ppp", "gghe_share_che", "che_gdp_pct", "life_expectancy", "under5_mortality"]
WB_COLS = VALUE_COLS
WHO_COLS = ["che_pc_usd", "gghe_share_che", "che_gdp_pct", "life_expectancy", "under5_mortality"]

DESCRIPTIONS = {
    "che_pc_usd": ("Current health expenditure per person", "current US$", "WB SH.XPD.CHEX.PC.CD / WHO GHED_CHE_pc_US_SHA2011"),
    "che_pc_ppp": ("Current health expenditure per person, purchasing power parity", "current international $ (PPP)", "WB SH.XPD.CHEX.PP.CD (WHO API has no PPP records)"),
    "gghe_share_che": ("Domestic general government health expenditure as share of current health expenditure", "% (0-100)", "WB SH.XPD.GHED.CH.ZS / WHO GHED_GGHE-DCHE_SHA2011"),
    "che_gdp_pct": ("Current health expenditure as share of GDP", "% of GDP (0-100)", "WB SH.XPD.CHEX.GD.ZS / WHO GHED_CHEGDP_SHA2011"),
    "life_expectancy": ("Life expectancy at birth, both sexes", "years", "WB SP.DYN.LE00.IN (UN WPP) / WHO WHOSIS_000001 (WHO life tables)"),
    "under5_mortality": ("Under-five mortality rate, both sexes", "deaths per 1,000 live births", "WB SH.DYN.MORT / WHO MDG_0000000007 (both UN IGME)"),
}


def final_columns(panel: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    base = cfg["years"]["constant_dollar_base_year"]
    const = f"che_pc_const_usd_{base}"
    cols = ["iso3", "country_name", "who_name", "wb_region", "year"]
    for c in VALUE_COLS:
        cols += [c, f"{c}_source", f"{c}_raw_ref"]
        if c == "che_pc_usd":
            cols += [const]
    cols += [f"wb_{c}" for c in WB_COLS] + [f"who_{c}" for c in WHO_COLS]
    cols += ["merge_status", "wb_who_diff_gt10pct", "wiki_che_pc_ppp", "pct_diff_wiki_vs_wb", "wiki_raw_ref"]
    f = panel[cols].copy()
    f["year"] = f["year"].astype("int64")
    for c in VALUE_COLS + [const] + [x for x in cols if x.startswith(("wb_", "who_")) and x not in ("who_name", "wb_region", "wb_who_diff_gt10pct")] + ["wiki_che_pc_ppp", "pct_diff_wiki_vs_wb"]:
        f[c] = pd.to_numeric(f[c]).astype("float64")
    return f.sort_values(["iso3", "year"]).reset_index(drop=True)


def reconciliation(s: dict, cfg: dict) -> pd.DataFrame:
    rows = []
    rej = {src: s["rejects"].frame(src) for src in ("WB", "WHO", "Wikipedia")}
    final = s["final"]
    for col, r in s["wb_raw"].items():
        if col == "deflator":
            continue
        years = [c for c in r["data"].columns if c.isdigit()]
        raw_records = int(r["data"][years].notna().sum().sum())
        rj = int((rej["WB"]["indicator"] == col).sum()) if len(rej["WB"]) else 0
        kept = int((s["wb_clean"]["indicator"] == col).sum())
        rows.append({"source": "WB", "indicator": col, "raw_file_rows": len(r["data"]), "raw_records": raw_records,
                     "rejected_records": rj, "kept_records": kept, "kept_records_in_final": int(final[f"wb_{col}"].notna().sum())})
    for col, d in s["who_raw"].items():
        rj = int((rej["WHO"]["indicator"] == col).sum()) if len(rej["WHO"]) else 0
        kept = int((s["who_clean"]["indicator"] == col).sum())
        rows.append({"source": "WHO", "indicator": col, "raw_file_rows": len(d), "raw_records": len(d),
                     "rejected_records": rj, "kept_records": kept, "kept_records_in_final": int(final[f"who_{col}"].notna().sum())})
    w = s["wiki"]["who"]
    rows.append({"source": "Wikipedia", "indicator": "che_pc_ppp", "raw_file_rows": len(w), "raw_records": len(w),
                 "rejected_records": len(rej["Wikipedia"]), "kept_records": len(s["wiki_clean"]),
                 "kept_records_in_final": int(final["wiki_che_pc_ppp"].notna().sum())})
    return pd.DataFrame(rows)


def data_dictionary(final: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    base = cfg["years"]["constant_dollar_base_year"]
    vr = cfg["valid_ranges"]
    allowed_by_ind = {"che_pc_usd": f">= {vr['spending_min']}", "che_pc_ppp": f">= {vr['spending_min']}",
                      "gghe_share_che": f"{vr['share_min']}-{vr['share_max']}", "che_gdp_pct": f"{vr['share_min']}-{vr['share_max']}",
                      "life_expectancy": f"{vr['life_expectancy_min']}-{vr['life_expectancy_max']}",
                      "under5_mortality": f"{vr['under5_min']}-{vr['under5_max']}"}
    rows = []
    fixed = {
        "iso3": ("ISO 3166-1 alpha-3 country code (World Bank / WHO code)", "code", "key; 3 capital letters", "WB + WHO"),
        "country_name": ("Country name as published by the World Bank", "text", "", "WB"),
        "who_name": ("Country name as published by WHO (DIMENSION/COUNTRY Title)", "text", "", "WHO"),
        "wb_region": ("World Bank region (Metadata_Country)", "category", "Middle East & North Africa | Sub-Saharan Africa", "WB"),
        "year": ("Calendar year of the observation (WHO TimeDim / WB year column)", "year", f"{cfg['years']['start']}-{cfg['years']['end']}; key", "WB + WHO"),
        f"che_pc_const_usd_{base}": (f"Health expenditure per person in constant {base} US$ = che_pc_usd x US GDP deflator[{base}] / deflator[year]",
                                     f"constant {base} US$", ">= 0", "derived (WB NY.GDP.DEFL.ZS, USA)"),
        "merge_status": ("Result of the WB x WHO merge for this country-year", "category", "both | wb_only | who_only", "pipeline"),
        "wb_who_diff_gt10pct": ("Indicators where |WB - WHO| / WHO > 10 % in this country-year (';'-separated)", "text", "", "pipeline"),
        "wiki_che_pc_ppp": ("Health spending per person in PPP $ from the Wikipedia WHO table (rounded, via Our World in Data)", "current international $ (PPP)", ">= 0; only in the year shown on Wikipedia", "Wikipedia Table 2"),
        "pct_diff_wiki_vs_wb": ("(wiki_che_pc_ppp - wb_che_pc_ppp) / wb_che_pc_ppp x 100", "%", "", "pipeline"),
        "wiki_raw_ref": ("Row number in the Wikipedia WHO table", "reference", "", "Wikipedia"),
    }
    for c in final.columns:
        if c in fixed:
            desc, unit, allowed, src = fixed[c]
        elif c in DESCRIPTIONS:
            desc, unit, src = DESCRIPTIONS[c]
            allowed = allowed_by_ind[c]
            desc += " - preferred source value (see _source), gaps <= 3 years interpolated"
        elif c.endswith("_source"):
            desc, unit, allowed, src = (f"Origin of {c[:-7]}", "category", "WHO | WB | interpolated | empty = missing", "pipeline")
        elif c.endswith("_raw_ref"):
            desc, unit, allowed, src = (f"Pointer to the raw record of {c[:-8]} (file, line/Id, year) or the interpolation bounds",
                                        "reference", "", "pipeline")
        elif c.startswith(("wb_", "who_")):
            pre, ind = c.split("_", 1)
            d, unit, _ = DESCRIPTIONS[ind]
            desc, allowed, src = (f"{d} - value reported by {'the World Bank' if pre == 'wb' else 'WHO'} (observed, never filled)",
                                  allowed_by_ind[ind], pre.upper())
        else:
            desc, unit, allowed, src = ("", "", "", "")
        rows.append({"column": c, "dtype": str(final[c].dtype), "unit": unit, "description": desc,
                     "allowed_values": allowed, "source": src,
                     "missing_pct": round(float(final[c].isna().mean() * 100), 2),
                     "missing_means": "not reported by the source (NOT zero)" if final[c].dtype.kind == "f" else ""})
    return pd.DataFrame(rows)


def write_outputs(s: dict, cfg: dict) -> None:
    a = cfg["abs"]
    final = s["final"]
    final.to_csv(a["final_dir"] / "health_indicators_by_country_year.csv", index=False)
    dd = data_dictionary(final, cfg)
    dd.to_csv(a["final_dir"] / "data_dictionary.csv", index=False)
    mapping = s["ref"].merge(s["fuzzy"].rename(columns={"source_name": "wiki_name", "method": "wiki_match_method",
                                                       "score": "wiki_match_score"})[["wiki_name", "iso3", "wiki_match_method", "wiki_match_score"]],
                             on="iso3", how="left")
    mapping = mapping[mapping["in_scope"] | mapping["wiki_name"].notna() | ~mapping["is_aggregate"]]
    mapping.to_csv(a["final_dir"] / "country_code_mapping.csv", index=False)
    s["mapping"] = mapping
    with pd.ExcelWriter(a["final_dir"] / "health_indicators_by_country_year.xlsx", engine="openpyxl") as xw:
        final.to_excel(xw, sheet_name="data", index=False)
        dd.to_excel(xw, sheet_name="data_dictionary", index=False)
        s["ten_year"].to_excel(xw, sheet_name="ten_year_change", index=False)
    s["ten_year"].to_csv(a["final_dir"] / "ten_year_change_constant_usd.csv", index=False)
    s["trends"].to_csv(a["final_dir"] / "regional_trends.csv", index=False)

    for src, name in (("WB", "rejected_worldbank.csv"), ("WHO", "rejected_who.csv"), ("Wikipedia", "rejected_wikipedia.csv")):
        s["rejects"].frame(src).to_csv(a["rejected_dir"] / name, index=False)
    s["invalid_dates"].to_csv(a["rejected_dir"] / "invalid_dates.csv", index=False)

    s["wb_clean"].to_csv(a["interim_dir"] / "worldbank_clean_long.csv", index=False)
    s["who_clean"].to_csv(a["interim_dir"] / "who_clean_long.csv", index=False)
    s["wiki_clean"].to_csv(a["interim_dir"] / "wikipedia_who_table_clean.csv", index=False)
    s["wiki"]["oecd"].to_csv(a["interim_dir"] / "wikipedia_oecd_table_NOT_USED.csv", index=False)
    s["comparison"].to_csv(a["interim_dir"] / "wb_vs_who_comparison.csv", index=False)
    s["wiki_comparison"].to_csv(a["interim_dir"] / "wikipedia_vs_wb_comparison.csv", index=False)
    s["imputation"].to_csv(a["interim_dir"] / "imputation_log.csv", index=False)
    s["reconciliation"].to_csv(a["interim_dir"] / "row_count_reconciliation.csv", index=False)
    s["deflator"].rename("us_gdp_deflator").to_csv(a["interim_dir"] / "us_gdp_deflator.csv")
    s["changelog"].frame().to_csv(a["reports_dir"] / "cleaning_changelog.csv", index=False)
    s["fuzzy"].to_csv(a["reports_dir"] / "fuzzy_match_review.csv", index=False)
    log.info("final dataset: %d rows x %d columns", *final.shape)
