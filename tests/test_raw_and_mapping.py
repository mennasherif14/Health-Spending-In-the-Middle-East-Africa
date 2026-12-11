import pandas as pd
import pytest

from src.config import PROJECT_ROOT, load_config
from src.country_mapping import match_names
from src.read_raw import find_header_line, read_wb_zip, select_raw_files

CFG = load_config()


def test_header_found_not_assumed():
    lines = ['"Data Source","World Development Indicators",', "", '"Last Updated Date","2026-11-11",', "",
             '"Country Name","Country Code","Indicator Name","Indicator Code","2000",']
    assert find_header_line(lines, "Country Name", 25) == 4
    with pytest.raises(ValueError):
        find_header_line(lines[:3], "Country Name", 25)


@pytest.fixture(scope="module")
def raw():
    return select_raw_files(CFG)


def test_real_wb_file_header_and_reshape_shape(raw):
    r = read_wb_zip(raw["worldbank"]["che_pc_usd"], CFG)
    assert r["skiprows"] == 4
    assert list(r["data"].columns[:2]) == ["Country Name", "Country Code"]
    years = [c for c in r["data"].columns if c.isdigit()]
    assert len(r["data"].melt(id_vars=list(r["data"].columns[:4]), value_vars=years)) == len(r["data"]) * len(years)


def test_reading_without_skip_fails(raw):
    import io, zipfile
    with zipfile.ZipFile(raw["worldbank"]["che_pc_usd"]) as zf:
        text = zf.read(next(n for n in zf.namelist() if n.startswith("API_"))).decode("utf-8-sig")
    with pytest.raises(pd.errors.ParserError):
        pd.read_csv(io.StringIO(text))


@pytest.fixture(scope="module")
def ref():
    return pd.DataFrame({
        "iso3": ["BDI", "BRN", "COD", "COG", "CIV", "EGY"],
        "wb_name": ["Burundi", "Brunei Darussalam", "Congo, Dem. Rep.", "Congo, Rep.", "Cote d'Ivoire", "Egypt, Arab Rep."],
        "wb_table_name": ["Burundi", "Brunei Darussalam", "Congo, Dem. Rep.", "Congo, Rep.", "Côte d'Ivoire", "Egypt, Arab Rep."],
        "who_name": ["Burundi", "Brunei Darussalam", "Democratic Republic of the Congo", "Congo", "Cote d'Ivoire", "Egypt"],
        "is_aggregate": False})


def test_exact_and_alias(ref):
    aliases = pd.DataFrame({"alias": ["Ivory Coast"], "iso3": ["CIV"]})
    m = match_names(pd.Series(["Egypt", "Ivory Coast", "Congo"]), ref, aliases, pd.DataFrame(), CFG)
    assert m["iso3"].tolist() == ["EGY", "CIV", "COG"]
    assert m["method"].tolist() == ["exact_who_name", "alias_table", "exact_who_name"]


def test_questionable_fuzzy_match_needs_review(ref):
    # 'Brunei' is closer to 'Burundi' than to 'Brunei Darussalam' - must NOT be auto-accepted
    m = match_names(pd.Series(["Brunei"]), ref, pd.DataFrame(columns=["alias", "iso3"]), pd.DataFrame(), CFG)
    assert pd.isna(m["iso3"].iloc[0]) and m["method"].iloc[0] in {"fuzzy_needs_review", "unmatched"}


def test_manual_review_decision_applied(ref):
    review = pd.DataFrame({"source_name": ["DR Congo"], "decision": ["accept"], "iso3": ["COD"], "reviewer_note": ["x"]})
    m = match_names(pd.Series(["DR Congo"]), ref, pd.DataFrame(columns=["alias", "iso3"]), review, CFG)
    assert m["iso3"].iloc[0] == "COD" and m["method"].iloc[0] == "fuzzy_manual_review"


def test_review_file_has_decision_for_every_review_case():
    review = pd.read_csv(PROJECT_ROOT / CFG["cleaning"]["manual_review_file"])
    fuzzy = pd.read_csv(PROJECT_ROOT / "reports" / "fuzzy_match_review.csv")
    pending = fuzzy[fuzzy["method"] == "fuzzy_needs_review"]
    assert pending.empty
    assert set(review["decision"]) <= {"accept", "reject"}
