import numpy as np
import pandas as pd

from src.cleaning import apply_gap_rule, interior_gap_runs, invalid_mask
from src.config import load_config
from src.tracking import ChangeLog

CFG = load_config()


def _panel(values):
    years = list(range(2000, 2000 + len(values)))
    return pd.DataFrame({"iso3": "AAA", "year": years, "x": values, "x_source": ["WB" if pd.notna(v) else pd.NA for v in values],
                         "x_raw_ref": ["r" if pd.notna(v) else pd.NA for v in values]})


def test_interior_runs():
    assert interior_gap_runs([2000, 2004, 2005, 2009]) == [(2001, 2003, 2000, 2004), (2006, 2008, 2005, 2009)]


def test_gap_of_three_is_filled_linearly():
    out, log = apply_gap_rule(_panel([10, np.nan, np.nan, np.nan, 50]), ["x"], CFG, ChangeLog())
    assert out["x"].tolist() == [10, 20, 30, 40, 50]
    assert out["x_source"].tolist()[1:4] == ["interpolated"] * 3
    assert len(log) == 3 and set(log["gap_years"]) == {3}


def test_gap_of_four_is_not_filled():
    out, log = apply_gap_rule(_panel([10, np.nan, np.nan, np.nan, np.nan, 60]), ["x"], CFG, ChangeLog())
    assert out["x"].isna().sum() == 4 and len(log) == 0


def test_leading_and_trailing_gaps_not_filled():
    out, log = apply_gap_rule(_panel([np.nan, 10, 20, np.nan]), ["x"], CFG, ChangeLog())
    assert out["x"].isna().tolist() == [True, False, False, True] and len(log) == 0


def test_max_gap_setting_is_used():
    cfg = {**CFG, "cleaning": {**CFG["cleaning"], "max_gap_years": 1}}
    out, log = apply_gap_rule(_panel([10, np.nan, np.nan, 40]), ["x"], cfg, ChangeLog())
    assert len(log) == 0


def test_invalid_mask():
    df = pd.DataFrame({"indicator": ["che_pc_usd", "gghe_share_che", "gghe_share_che", "life_expectancy", "life_expectancy"],
                       "value": [-1.0, 101.0, 55.0, 5.0, 70.0]})
    assert invalid_mask(df, CFG).tolist() == [True, True, False, True, False]
