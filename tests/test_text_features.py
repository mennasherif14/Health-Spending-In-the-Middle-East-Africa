import math

import pytest

from src.text_features import normalize_country_name, parse_number, parse_who_value, strip_footnotes, unit_from_indicator


@pytest.mark.parametrize("raw, expected", [
    ("Egypt[1]", "Egypt"),
    ("Sudan [a]", "Sudan"),
    ("Kenya[note 3]", "Kenya"),
    ("Côte d'Ivoire[citation needed]", "Côte d'Ivoire"),
    ("South Africa", "South Africa"),
    ("Year [2023]", "Year [2023]"),          # a 4-digit number in brackets is data (a year), not a footnote mark
])
def test_strip_footnotes(raw, expected):
    assert strip_footnotes(raw) == expected


@pytest.mark.parametrize("raw, expected", [("1,465", 1465.0), ("330", 330.0), ("14,885", 14885.0), ("7.5", 7.5),
                                           ("$1,000", 1000.0), ("905[2]", 905.0)])
def test_parse_number(raw, expected):
    assert parse_number(raw) == expected


@pytest.mark.parametrize("raw", ["..", "", "—", "n/a", None])
def test_missing_is_nan_not_zero(raw):
    v = parse_number(raw)
    assert math.isnan(v) and v != 0


def test_parse_number_rejects_text():
    with pytest.raises(ValueError):
        parse_number("about 300")


def test_parse_who_value_with_interval():
    assert parse_who_value("71.9 [70.1-73.6]") == (71.9, 70.1, 73.6)


def test_parse_who_value_plain():
    v, lo, hi = parse_who_value("198.29")
    assert v == 198.29 and math.isnan(lo) and math.isnan(hi)


def test_parse_who_value_bad():
    with pytest.raises(ValueError):
        parse_who_value("No data")


@pytest.mark.parametrize("name, unit", [
    ("Current health expenditure per capita (current US$)", "current US$"),
    ("Domestic general government health expenditure (% of current health expenditure)", "% of current health expenditure"),
    ("Mortality rate, under-5 (per 1,000 live births)", "per 1,000 live births"),
    ("No unit here", ""),
])
def test_unit_from_indicator(name, unit):
    assert unit_from_indicator(name) == unit


@pytest.mark.parametrize("a, b", [
    ("Gambia, The", "Gambia"),
    ("Côte d'Ivoire", "Cote d’Ivoire"),
    ("São Tomé and Principe", "Sao Tome and Principe"),
    ("Bahamas, The", "The Bahamas"),
])
def test_normalize_equal(a, b):
    assert normalize_country_name(a) == normalize_country_name(b)


def test_normalize_abbreviations():
    assert normalize_country_name("Congo, Dem. Rep.") == "congo democratic republic"
    assert normalize_country_name("Iran, Islamic Rep.", drop_generic_words=True) == "iran"
    assert normalize_country_name("Iran (Islamic Republic of)", drop_generic_words=True) == "iran"


def test_normalize_keeps_distinct_countries_distinct():
    assert normalize_country_name("Niger") != normalize_country_name("Nigeria")
    assert normalize_country_name("Sudan") != normalize_country_name("South Sudan")
