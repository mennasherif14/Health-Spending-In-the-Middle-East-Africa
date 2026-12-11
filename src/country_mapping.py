"""Country identifiers.

* The World Bank and WHO both publish ISO3 codes, so their records are joined on
  ISO3 directly; their NAMES are compared only to document the differences.
* Wikipedia publishes names only. Names are matched to ISO3 in four steps:
    1. exact match of the normalised name against WB names, WHO names and the
       alias table (data/reference/country_aliases.csv)
    2. fuzzy match (difflib.SequenceMatcher ratio on names with generic words
       such as 'republic' removed):
         score >= fuzzy_auto_accept (0.90) and a clear winner -> accepted
         fuzzy_review_min (0.75) <= score < 0.90, or two close candidates ->
         accepted ONLY if a human decision exists in manual_country_review.csv
    3. anything else -> unmatched (rejected with a reason)
  Every candidate, its score and the decision are written to
  reports/fuzzy_match_review.csv.
"""
from __future__ import annotations

import logging
from difflib import SequenceMatcher

import pandas as pd

from .text_features import normalize_country_name

log = logging.getLogger(__name__)


def build_reference(wb_country_meta: pd.DataFrame, wb_names: pd.DataFrame, who_countries: pd.DataFrame,
                    cfg: dict) -> pd.DataFrame:
    """One row per World Bank code with region, aggregate flag, scope flag and names."""
    meta = wb_country_meta.rename(columns={"Country Code": "iso3", "Region": "wb_region",
                                           "IncomeGroup": "wb_income_group", "TableName": "wb_table_name"})
    meta = meta[["iso3", "wb_region", "wb_income_group", "wb_table_name"]]
    names = wb_names.drop_duplicates("iso3")[["iso3", "wb_name"]]
    ref = meta.merge(names, on="iso3", how="outer", validate="one_to_one")
    ref["is_aggregate"] = ref["wb_region"].isna()
    who = who_countries.rename(columns={"Code": "iso3", "Title": "who_name", "ParentTitle": "who_region"})
    ref = ref.merge(who[["iso3", "who_name", "who_region"]], on="iso3", how="left", validate="one_to_one")
    ref = apply_scope(ref, cfg)
    ref["name_differs_wb_who"] = ref["who_name"].notna() & (ref["wb_name"] != ref["who_name"])
    return ref.sort_values("iso3").reset_index(drop=True)


def apply_scope(ref: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """(Re)compute the in_scope flag from config.yaml -> scope. Called again by the
    cleaning stage so that a scope change works with `--from-stage clean`."""
    sc = cfg["scope"]
    ref = ref.copy()
    ref["in_scope"] = (~ref["is_aggregate"]) & ref["wb_region"].isin(sc["regions"])
    if sc.get("income_groups"):                      # optional filter, e.g. ["Low income"]
        ref["in_scope"] &= ref["wb_income_group"].isin(sc["income_groups"])
    ref.loc[ref["iso3"].isin(sc["exclude_iso3"]), "in_scope"] = False
    ref.loc[ref["iso3"].isin(sc["include_iso3"]), "in_scope"] = True
    return ref


def _score(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def match_names(names: pd.Series, ref: pd.DataFrame, aliases: pd.DataFrame, review: pd.DataFrame,
                cfg: dict) -> pd.DataFrame:
    """Return one row per input name with iso3, method, score and decision."""
    auto, low = cfg["cleaning"]["fuzzy_auto_accept"], cfg["cleaning"]["fuzzy_review_min"]
    countries = ref[~ref["is_aggregate"]]

    exact: dict[str, tuple[str, str]] = {}
    for _, r in countries.iterrows():
        for col, tag in (("wb_name", "exact_wb_name"), ("wb_table_name", "exact_wb_name"), ("who_name", "exact_who_name")):
            if pd.notna(r[col]):
                exact.setdefault(normalize_country_name(r[col]), (r["iso3"], tag))
    for _, a in aliases.iterrows():
        exact[normalize_country_name(a["alias"])] = (a["iso3"], "alias_table")

    fuzzy_keys: list[tuple[str, str, str]] = []   # (generic-free key, iso3, original name)
    for _, r in countries.iterrows():
        for col in ("wb_name", "who_name"):
            if pd.notna(r[col]):
                fuzzy_keys.append((normalize_country_name(r[col], drop_generic_words=True), r["iso3"], r[col]))

    decisions = {}
    if len(review):
        for _, r in review.iterrows():
            decisions[r["source_name"]] = (str(r["decision"]).strip().lower(), r.get("iso3"), r.get("reviewer_note", ""))

    out = []
    for name in names:
        key = normalize_country_name(name)
        rec = {"source_name": name, "normalized": key, "iso3": pd.NA, "method": "", "score": pd.NA,
               "best_candidate": "", "second_candidate": "", "second_score": pd.NA, "decision": "", "reviewer_note": ""}
        if key in exact:
            rec.update(iso3=exact[key][0], method=exact[key][1], score=1.0, decision="accepted (exact)")
            out.append(rec)
            continue
        gkey = normalize_country_name(name, drop_generic_words=True)
        scored = sorted(((_score(gkey, k), iso, orig) for k, iso, orig in fuzzy_keys), reverse=True)
        best = scored[0]
        second = next((s for s in scored[1:] if s[1] != best[1]), (0.0, "", ""))
        rec.update(score=round(best[0], 3), best_candidate=f"{best[2]} ({best[1]})",
                   second_candidate=f"{second[2]} ({second[1]})", second_score=round(second[0], 3))
        clear_winner = best[0] - second[0] >= 0.05
        if best[0] >= auto and clear_winner:
            rec.update(iso3=best[1], method="fuzzy_auto", decision="accepted (score >= auto threshold)")
        elif best[0] >= low or (best[0] >= auto and not clear_winner):
            d = decisions.get(name)
            if d and d[0] == "accept":
                rec.update(iso3=d[1] if pd.notna(d[1]) and d[1] else best[1], method="fuzzy_manual_review",
                           decision="accepted after manual review", reviewer_note=d[2])
            elif d and d[0] == "reject":
                rec.update(method="fuzzy_manual_review", decision="rejected after manual review", reviewer_note=d[2])
            else:
                rec.update(method="fuzzy_needs_review", decision="PENDING manual review - not used")
                log.warning("Fuzzy match needs review: %r -> %s (%.3f)", name, best[2], best[0])
        else:
            rec.update(method="unmatched", decision="no candidate above review threshold")
        out.append(rec)
    return pd.DataFrame(out)
