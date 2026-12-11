"""Date handling. Every timestamp is parsed with an EXPLICIT format and
converted to UTC; values that do not match the format are logged, never guessed.

Formats met in the raw data
---------------------------
WHO  'Date'               2025-12-05T13:23:08.677+01:00   -> %Y-%m-%dT%H:%M:%S.%f%z
WHO  'TimeDimensionBegin' 2010-01-01T00:00:00+01:00       -> %Y-%m-%dT%H:%M:%S%z
World Bank 'Last Updated Date'  2026-11-11                -> %Y-%m-%d (a calendar date, taken as 00:00 UTC)
Wikipedia footer  'This page was last edited on 3 December 2026, at 12:34' (UTC) -> %d %B %Y, at %H:%M

Trap documented for the defense: TimeDimensionBegin '2010-01-01T00:00:00+01:00'
is 2009-12-31T23:00Z in UTC, so the reporting YEAR must come from the integer
TimeDim field, never from the UTC-converted timestamp.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import pandas as pd

log = logging.getLogger(__name__)

WHO_DATE_FORMATS = ["%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"]
WHO_PERIOD_FORMAT = "%Y-%m-%dT%H:%M:%S%z"
WB_DATE_FORMAT = "%Y-%m-%d"
WIKI_EDIT_FORMAT = "%d %B %Y, at %H:%M"


def parse_to_utc(value, formats: list[str], assume_utc: bool = False) -> datetime | None:
    """Try each explicit format in order; return an aware UTC datetime or None."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    for fmt in formats:
        try:
            dt = datetime.strptime(text, fmt)
        except ValueError:
            continue
        if dt.tzinfo is None:
            if not assume_utc:
                continue
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    return None


def convert_column(df: pd.DataFrame, column: str, formats: list[str], source: str,
                   id_column: str | None = None, assume_utc: bool = False) -> tuple[pd.Series, pd.DataFrame]:
    """Convert df[column] to UTC ISO strings. Returns (converted, invalid_log)."""
    converted, bad = [], []
    for idx, raw in df[column].items():
        dt = parse_to_utc(raw, formats, assume_utc)
        if dt is None:
            converted.append(pd.NA)
            if raw is not None and not (isinstance(raw, float) and pd.isna(raw)):
                bad.append({"source": source, "column": column,
                            "record_id": df.at[idx, id_column] if id_column else idx,
                            "raw_value": raw, "expected_formats": " | ".join(formats)})
        else:
            converted.append(dt.strftime("%Y-%m-%dT%H:%M:%S.%fZ"))
    invalid = pd.DataFrame(bad, columns=["source", "column", "record_id", "raw_value", "expected_formats"])
    if len(invalid):
        log.warning("%s.%s: %d values did not match %s", source, column, len(invalid), formats)
    else:
        log.info("%s.%s: all %d non-empty values parsed and converted to UTC", source, column, df[column].notna().sum())
    return pd.Series(converted, index=df.index, dtype="string"), invalid
