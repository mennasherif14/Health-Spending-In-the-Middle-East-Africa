"""Stage D - Transformation (tidy reshaping).

World Bank: one row per (entity, indicator) with one column per year (wide)
  -> one row per (entity, indicator, year) (long, tidy) via pandas.melt.
WHO: one JSON object per (country, year, sex) with codes and years in separate
  fields -> renamed, typed long table (same layout as the World Bank long table).
After cleaning, both long tables are pivoted so that each indicator becomes a
column: one row per country-year (src/integration.py).
"""
from __future__ import annotations

import logging

import pandas as pd

from .dates import WB_DATE_FORMAT, WHO_DATE_FORMATS, WHO_PERIOD_FORMAT, convert_column
from .text_features import parse_who_value, unit_from_indicator

log = logging.getLogger(__name__)
ID_COLS = ["Country Name", "Country Code", "Indicator Name", "Indicator Code"]


def reshape_wb(read: dict, column: str, changelog) -> tuple[pd.DataFrame, dict]:
    """Melt the year columns of one World Bank indicator file into rows."""
    wide = read["data"].copy()
    wide.insert(0, "wb_csv_line", range(read["skiprows"] + 2, read["skiprows"] + 2 + len(wide)))  # 1-based line in raw CSV
    year_cols = [c for c in wide.columns if str(c).isdigit()]
    long = wide.melt(id_vars=["wb_csv_line"] + ID_COLS, value_vars=year_cols, var_name="year", value_name="value")
    long["year"] = long["year"].astype(int)
    long["value"] = pd.to_numeric(long["value"], errors="coerce").astype("float64")
    long = long.rename(columns={"Country Name": "wb_name", "Country Code": "iso3",
                                "Indicator Name": "indicator_name", "Indicator Code": "indicator_code"})
    long["iso3"] = long["iso3"].astype("str")
    long["indicator"] = column
    long["unit"] = long["indicator_name"].map(unit_from_indicator)
    long["source_file"] = read["file"]
    shape = {"indicator": column, "file": read["file"], "wide_shape": wide.drop(columns="wb_csv_line").shape,
             "year_columns": len(year_cols), "first_year": year_cols[0], "last_year": year_cols[-1],
             "long_shape": long.shape, "non_null_values": int(long["value"].notna().sum())}
    changelog.add("T1", "transform", "WB", f"year columns ({column})", f"melt {len(year_cols)} year columns ({year_cols[0]}-{year_cols[-1]}) into rows",
                  len(long), before=f"wide {shape['wide_shape']}", after=f"long {shape['long_shape']}")
    # last-updated date of the file, explicit format -> UTC
    lu = pd.DataFrame({"d": [read["metadata_lines"].get("Last Updated Date")]})
    utc, invalid = convert_column(lu, "d", [WB_DATE_FORMAT], f"WB {column}", assume_utc=True)
    long["wb_last_updated_utc"] = utc.iloc[0]
    shape["invalid_dates"] = invalid
    return long, shape


def reshape_who(raw: pd.DataFrame, column: str, changelog) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rename/convert the WHO record table to the common long layout."""
    df = raw.copy()
    parsed = df["Value"].map(parse_who_value)
    df["value_parsed"] = parsed.map(lambda t: t[0])
    df["low_parsed"] = parsed.map(lambda t: t[1])
    df["high_parsed"] = parsed.map(lambda t: t[2])
    # dates: explicit formats, converted to UTC, invalid values logged
    df["who_last_modified_utc"], bad1 = convert_column(df, "Date", WHO_DATE_FORMATS, f"WHO {column}", id_column="Id")
    df["period_begin_utc"], bad2 = convert_column(df, "TimeDimensionBegin", [WHO_PERIOD_FORMAT], f"WHO {column}", id_column="Id")
    # TimeDim is the reporting year. Check it equals the LOCAL year of TimeDimensionBegin
    local_year = df["TimeDimensionBegin"].astype("string").str.slice(0, 4).astype("Int64")
    mismatch = df[local_year != df["TimeDim"]]
    utc_shift = int((df["period_begin_utc"].astype("string").str.slice(0, 4).astype("Int64") != df["TimeDim"]).sum())
    changelog.add("T2", "transform", "WHO", f"Date, TimeDimensionBegin ({column})",
                  "parse explicit ISO formats with offsets and convert to UTC; year taken from TimeDim",
                  len(df), before=df["Date"].iloc[0], after=df["who_last_modified_utc"].iloc[0])
    if utc_shift:
        changelog.add("T3", "transform", "WHO", f"TimeDimensionBegin ({column})",
                      "UTC conversion moves 1 Jan 00:00+01:00 into the previous year; NOT used as the year",
                      utc_shift, before=df["TimeDimensionBegin"].iloc[0], after=df["period_begin_utc"].iloc[0])
    long = df.rename(columns={"SpatialDim": "iso3", "TimeDim": "year", "NumericValue": "value",
                              "IndicatorCode": "indicator_code", "Id": "who_id", "Dim1": "sex",
                              "SpatialDimType": "spatial_type"})
    long["year"] = long["year"].astype(int)
    long["value"] = long["value"].astype("float64")
    long["indicator"] = column
    long["iso3"] = long["iso3"].astype("str")
    keep = ["who_id", "indicator", "indicator_code", "spatial_type", "iso3", "ParentLocation", "year", "sex",
            "Dim2Type", "Dim2", "Dim3Type", "Dim3",
            "value", "Value", "value_parsed", "low_parsed", "high_parsed",
            "Date", "who_last_modified_utc", "TimeDimensionBegin", "period_begin_utc", "source_file"]
    invalid = pd.concat([bad1, bad2], ignore_index=True)
    if len(mismatch):
        invalid = pd.concat([invalid, pd.DataFrame({"source": f"WHO {column}", "column": "TimeDim vs TimeDimensionBegin",
                                                    "record_id": mismatch["Id"], "raw_value": mismatch["TimeDimensionBegin"],
                                                    "expected_formats": "local year must equal TimeDim"})], ignore_index=True)
    return long[keep], invalid
