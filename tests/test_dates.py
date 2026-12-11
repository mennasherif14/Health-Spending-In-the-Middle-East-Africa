import pandas as pd

from src.dates import WB_DATE_FORMAT, WHO_DATE_FORMATS, WHO_PERIOD_FORMAT, convert_column, parse_to_utc


def test_who_last_modified_to_utc():
    dt = parse_to_utc("2025-12-05T13:23:08.677+01:00", WHO_DATE_FORMATS)
    assert dt.isoformat() == "2025-12-05T12:23:08.677000+00:00"


def test_who_summer_offset():
    assert parse_to_utc("2026-04-10T15:50:02.11+02:00", WHO_DATE_FORMATS).hour == 13


def test_period_begin_shifts_year_in_utc():
    # the reason the year is taken from TimeDim, not from the timestamp
    dt = parse_to_utc("2010-01-01T00:00:00+01:00", [WHO_PERIOD_FORMAT])
    assert (dt.year, dt.month, dt.day, dt.hour) == (2009, 12, 31, 23)


def test_wb_date_assumed_utc():
    assert parse_to_utc("2026-11-11", [WB_DATE_FORMAT], assume_utc=True).isoformat() == "2026-11-11T00:00:00+00:00"


def test_naive_timestamp_not_guessed():
    assert parse_to_utc("2025-12-05T13:23:08", WHO_DATE_FORMATS) is None


def test_invalid_dates_are_logged():
    df = pd.DataFrame({"Id": [1, 2, 3], "Date": ["2025-12-05T13:23:08.677+01:00", "05/12/2025", None]})
    out, invalid = convert_column(df, "Date", WHO_DATE_FORMATS, "test", id_column="Id")
    assert out.iloc[0] == "2025-12-05T12:23:08.677000Z"
    assert pd.isna(out.iloc[1]) and pd.isna(out.iloc[2])
    assert invalid["record_id"].tolist() == [2]          # None is missing, not invalid
