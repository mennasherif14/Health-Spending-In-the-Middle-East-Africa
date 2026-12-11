"""Text and pattern features (regex + normalisation), unit-tested in tests/.

* strip_footnotes        - removes Wikipedia reference marks like [1], [a], [note 3]
* parse_number           - '1,465' -> 1465.0 ; '..', '', '—', 'n/a' -> NaN (missing, NOT zero)
* parse_who_value        - '71.9 [70.1-73.6]' -> (71.9, 70.1, 73.6)
* unit_from_indicator    - '... per capita (current US$)' -> 'current US$'
* normalize_country_name - canonical key used for exact and fuzzy matching
Arabic normalisation (another course project's feature) is not needed here:
all three sources publish English country names only.
"""
from __future__ import annotations

import math
import re
import unicodedata

FOOTNOTE_RE = re.compile(r"\[\s*(?:[a-z]|\d{1,3}|note\s*\d+|citation needed|nb\s*\d+)\s*\]", re.IGNORECASE)
MISSING_TOKENS = {"", "..", "...", "-", "—", "–", "n/a", "na", "nan", "none", "null"}
NUMBER_RE = re.compile(r"^[-+]?\d+(?:\.\d+)?$")
WHO_VALUE_RE = re.compile(
    r"^\s*(?P<value>-?\d+(?:\.\d+)?)\s*(?:\[\s*(?P<low>-?\d+(?:\.\d+)?)\s*-\s*(?P<high>-?\d+(?:\.\d+)?)\s*\])?\s*$"
)
UNIT_RE = re.compile(r"\(([^()]*)\)\s*$")


def strip_footnotes(text: str) -> str:
    """Remove bracketed reference marks and collapse whitespace."""
    if text is None:
        return ""
    cleaned = FOOTNOTE_RE.sub("", str(text))
    cleaned = cleaned.replace(" ", " ")
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_number(text) -> float:
    """Parse a published number; missing markers become NaN, never 0."""
    if text is None:
        return math.nan
    if isinstance(text, (int, float)):
        return float(text)
    s = strip_footnotes(text).replace(",", "").replace("$", "").replace(" ", "").strip()
    if s.lower() in MISSING_TOKENS:
        return math.nan
    if not NUMBER_RE.match(s):
        raise ValueError(f"not a number: {text!r}")
    return float(s)


def parse_who_value(text) -> tuple[float, float, float]:
    """WHO 'Value' strings are 'estimate [low-high]' for modelled indicators."""
    if text is None:
        return (math.nan, math.nan, math.nan)
    m = WHO_VALUE_RE.match(str(text))
    if not m:
        raise ValueError(f"unrecognised WHO value string: {text!r}")
    f = lambda g: float(m.group(g)) if m.group(g) is not None else math.nan  # noqa: E731
    return (f("value"), f("low"), f("high"))


def unit_from_indicator(name: str) -> str:
    """Unit = the last parenthesised group of a World Bank indicator name."""
    m = UNIT_RE.search(name or "")
    return m.group(1).strip() if m else ""


_ABBREV = {
    r"\brep\b": "republic",
    r"\bdem\b": "democratic",
    r"\bfed\b": "federal",
    r"\bisl\b": "islamic",
    r"\bst\b": "saint",
}
_DROP_WORDS = {"the", "of", "arab", "islamic", "republic", "federal", "united", "state", "plurinational"}


def normalize_country_name(name: str, drop_generic_words: bool = False) -> str:
    """Canonical key: strip footnotes and accents, lower-case, expand
    abbreviations, move a trailing ', The' and remove punctuation.
    With drop_generic_words=True, words such as 'republic' or 'arab' are
    removed too (used only for fuzzy scoring, never for exact matches)."""
    s = strip_footnotes(name)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().replace("’", "'").replace("`", "'")
    s = re.sub(r"\(.*?\)", lambda m: " " + m.group(0)[1:-1] + " ", s)   # keep bracket content as words
    for pat, rep in _ABBREV.items():
        s = re.sub(pat + r"\.?", rep, s)
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)       # punctuation, apostrophes, commas
    words = [w for w in s.split() if w != "the"]   # 'Gambia, The' == 'Gambia'
    if drop_generic_words:
        words = [w for w in words if w not in _DROP_WORDS]
    return " ".join(words)
