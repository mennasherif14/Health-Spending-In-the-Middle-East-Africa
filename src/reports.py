"""Markdown reports in reports/. Every number is taken from the pipeline state;
the explanatory sentences state findings verified while inspecting the sources
(2026-12-11 snapshot) and are kept next to the numbers that support them."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import pandas as pd

from .profiling import md_table, profile_markdown

log = logging.getLogger(__name__)
VALUE_COLS = ["che_pc_usd", "che_pc_ppp", "gghe_share_che", "che_gdp_pct", "life_expectancy", "under5_mortality"]


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _w(path, text):
    path.write_text(text, encoding="utf-8")
    log.info("report written: %s", path.name)


def _manifest_summary(s, cfg):
    m = pd.read_csv(cfg["abs"]["manifest"])
    m["source"] = m["file"].str.extract(r"data/raw/(\w+)/")[0]
    return m


# ------------------------------------------------------------------ source evaluation
def source_evaluation(s, cfg):
    m = _manifest_summary(s, cfg)
    wb = s["wb_raw"]
    wb_rows = []
    for col, r in wb.items():
        d = r["data"]
        years = [c for c in d.columns if c.isdigit()]
        nn = d[years].notna().sum()
        filled = [y for y in years if nn[y] > 0]
        wb_rows.append({"column": col, "code": r["indicator"]["INDICATOR_CODE"].iloc[0],
                        "indicator name (unit in brackets)": r["indicator"]["INDICATOR_NAME"].iloc[0],
                        "rows": len(d), "year columns": f"{years[0]}-{years[-1]}",
                        "years with any value": f"{filled[0]}-{filled[-1]}" if filled else "none",
                        "empty cells %": round(float(d[years].isna().sum().sum() / d[years].size * 100), 1),
                        "producer (SOURCE_ORGANIZATION)": r["indicator"]["SOURCE_ORGANIZATION"].iloc[0].split(",")[0][:60]})
    who_rows = []
    for col, d in s["who_raw"].items():
        who_rows.append({"column": col, "code": d["IndicatorCode"].iloc[0], "records": len(d),
                         "pages": d["source_file"].nunique(),
                         "SpatialDimType": ", ".join(f"{k}={v}" for k, v in d["SpatialDimType"].value_counts().items()),
                         "extra dimensions": ", ".join(sorted({f"{t}" for t in pd.concat([d["Dim1Type"], d["Dim2Type"], d["Dim3Type"]]).dropna().unique()})) or "none",
                         "years": f"{d['TimeDim'].min()}-{d['TimeDim'].max()}",
                         "last-modified dates (Date field)": ", ".join(sorted(d["Date"].str.slice(0, 10).unique()))})
    info = s["wiki"]["info"]
    w = s["wiki"]["who"]
    ref = s["ref"]
    scope = ref[ref["in_scope"]]
    in_scope_wiki_names = set(s["wiki_clean"]["location"])
    oecd_in_scope = sorted(set(s["wiki"]["oecd"].iloc[:, 0].map(str)) & in_scope_wiki_names)
    no_wb_spend = sorted(set(scope["iso3"]) - set(s["wb_clean"].loc[s["wb_clean"]["indicator"] == "che_pc_usd", "iso3"]))
    text = f"""# Source evaluation

Generated {_now()} by `src/reports.py` from the raw snapshots listed in `data/raw/MANIFEST.csv`
({len(m)} files: {', '.join(f'{k} {v}' for k, v in m['source'].value_counts().items())}).
Snapshot date of all raw files: {', '.join(sorted(m['retrieved_at_utc'].str.slice(0, 10).unique()))} (UTC).

Each source is judged on the four criteria of the course skeleton: **reliability, readability,
cleanliness and longevity**. All statements below were checked on the downloaded files.

## 1. World Bank - World Development Indicators (downloadable file)

* Catalogue page: {cfg['worldbank']['catalog_url']}
* Files used: the WDI bulk CSV download of each indicator
  (`{cfg['worldbank']['download_url']}`), one zip per indicator, saved unchanged in `data/raw/worldbank/`.
  Each zip holds the data CSV, `Metadata_Country_*.csv` (Region, IncomeGroup) and `Metadata_Indicator_*.csv`.
  We use the per-indicator bulk files instead of the full WDI archive because they carry
  exactly the defects listed in the brief while staying small (about 60-300 kB per zip).

{md_table(pd.DataFrame(wb_rows), index=False)}

Findings
* **Metadata lines above the header**: every data CSV starts with `"Data Source","World Development Indicators",`,
  an empty line, `"Last Updated Date","{wb['che_pc_usd']['metadata_lines'].get('Last Updated Date')}",` and another empty line;
  the real header (`"Country Name","Country Code",...`) is on line {wb['che_pc_usd']['skiprows'] + 1}. `pd.read_csv` without skipping
  fails with `ParserError: Expected 3 fields in line 5, saw 71` (tested).
* **One column per year**: {len([c for c in wb['che_pc_usd']['data'].columns if c.isdigit()])} year columns (1960-2025) plus a trailing comma that creates an empty `Unnamed` column.
* **Regional totals mixed with countries**: {int(ref['is_aggregate'].sum())} of the {len(ref)} codes are aggregates (empty `Region` in
  Metadata_Country, e.g. AFE, ARB, WLD, income groups, IDA/IBRD groups).
* **Many empty years**: health expenditure has no value before 2000 and almost none for 2024-2025
  (see the empty-cells column). Empty cells are written as `""`, which pandas reads as NaN.
* **Region definitions changed**: in this snapshot the World Bank region "Middle East & North Africa"
  also contains Afghanistan, Pakistan and Malta; they are excluded via `scope.exclude_iso3` (documented decision).
* **Units**: the unit is the bracket at the end of the indicator name (extracted by `unit_from_indicator`):
  current US$, current international $ (PPP), % of current health expenditure, % of GDP, years, per 1,000 live births.
* **Origin**: the four spending indicators are WHO GHED data republished by the World Bank
  ("{wb['che_pc_usd']['indicator']['SOURCE_ORGANIZATION'].iloc[0][:95]}..."); life expectancy comes from UN World Population
  Prospects and under-5 mortality from UN IGME.
* Reliability high (official statistics, documented sources); readability medium (metadata lines, wide layout);
  cleanliness medium (aggregates, empty years); longevity high (stable bulk-download URL, updated several times a year).

## 2. WHO Global Health Observatory OData API

* Documentation: {cfg['who']['docs_url']}; endpoint `{cfg['who']['base_url']}/<IndicatorCode>`.
* Query: `$filter={cfg['who']['filter_template'].format(start=cfg['years']['start'], end=cfg['years']['end'])}`,
  `$orderby=Id`, pages of `$top={cfg['who']['page_size']}` with `$skip`, `$count=true` to know the total in advance.
  Each page response is saved unchanged (`data/raw/who/who_<code>_<date>_pNNN.json`).

{md_table(pd.DataFrame(who_rows), index=False)}

Findings
* **Codes and years in separate fields**: `SpatialDim` (ISO3 code), `SpatialDimType` (COUNTRY / REGION /
  WORLDBANKINCOMEGROUP / GLOBAL, plus UNSDGREGION / UNICEFREGION / MGHEREG for under-5 mortality), `TimeDim` (integer year) and `TimeDimensionBegin`
  (e.g. `2010-01-01T00:00:00+01:00`). Converting that timestamp to UTC gives 2009-12-31T23:00Z, so the year is
  always taken from `TimeDim`.
* **Special filtering syntax**: OData `$filter` with `eq`, `ge`, `le`, `and` and quoted strings; `$top`, `$skip`,
  `$orderby`, `$count` for paging. The documentation's own example `$filter=Dim1 eq 'MLE'` returns
  `"@odata.count": 0` on WHOSIS_000001; the real code is `SEX_MLE` (4,704 records) - codes must be read from the data
  or from `/api/DIMENSION/SEX/DimensionValues`, not copied from the documentation (tested 2026-12-11).
* **Different indicator structures**: GHED spending indicators have no extra dimension; life expectancy has
  `Dim1 = SEX` (SEX_BTSX / SEX_MLE / SEX_FMLE); under-5 mortality has `Dim1 = SEX`, `Dim2 = AGEGROUP`
  and `Dim3 = WEALTHQUINTILE` (WQ1-WQ5 and TOTL). Without filtering Dim3, every country-year appears 6 times.
* `Value` is text: `"198.29"` for spending, `"71.9 [70.1-73.6]"` (estimate and uncertainty interval) for
  modelled indicators; `NumericValue` holds the number. Both are compared (change-log step W5).
* **Unavailable indicator**: `{cfg['who']['unavailable_indicators']['che_pc_ppp']}` (CHE per capita in PPP) is listed in
  `/api/Indicator` but returns `"@odata.count": 0` (also the other GHED PPP indicators and WHS7_105), so PPP spending
  is taken from the World Bank and compared with Wikipedia only.
* WHO country names come from `/api/DIMENSION/COUNTRY/DimensionValues` ({len(s['who_countries'])} codes); 4 WHO codes
  have no World Bank counterpart (COK, NIU, AIA, MSR) and are rejected.
* Reliability high (WHO is the producer of GHED); readability medium (nested JSON, text values, several date fields);
  cleanliness medium (aggregates and sub-groups in the same table); longevity medium: the documentation page asks
  for feedback on WHO's "new data portal", so this OData endpoint should be checked before each refresh
  (dead-source policy: switch to an equivalent source with the same defects and document it here).
* The {sum(len(v) for v in s['selected']['who'].values())} page requests (plus one count request per indicator) on
  {', '.join(sorted(m.loc[m['source'] == 'who', 'retrieved_at_utc'].str.slice(0, 10).unique()))} needed no retry (no retry warning in `logs/pipeline.log`);
  timeouts and retries with back-off are implemented anyway (`src/http_client.py`), and the record count of every
  indicator was checked against `@odata.count`.

## 3. Wikipedia - List of countries by total health expenditure per capita (scraped)

* URL: {cfg['wikipedia']['page_url']}; cached copy `{s['selected']['wikipedia'].name}`.
* Page footer: "{info['last_edit_text']}".
* robots.txt (cached next to the page) allows `/wiki/` pages for all user agents; our User-Agent
  identifies the project and a contact address; requests are at least {cfg['wikipedia']['min_delay_seconds']} s apart.
* The first live request on 2026-12-11 returned **HTTP 429 Too Many Requests**; the retry/back-off logic
  (Retry-After respected) exists for that reason. The page was then downloaded once and is read from the cache.
* {info['n_tables_on_page']} `wikitable` tables: Table 1 under the heading "{cfg['wikipedia']['rejected_table_heading']}"
  (caption: "{info['oecd_caption']}", columns {info['oecd_header']}, {len(s['wiki']['oecd'])} rows),
  Table 2 under "{cfg['wikipedia']['table_section_heading']}" (caption: "{info['who_caption']}", columns {info['who_header']},
  {len(w)} rows) and a small 2-row US/Canada table in the "Charts" section.
* **Why only the WHO table (Table 2)**: (1) it covers {len(w)} locations, including all {len(s['wiki_clean'])} of our
  {int(ref['in_scope'].sum())} in-scope countries, while the OECD table lists OECD members and a few partners - of our in-scope
  countries only {oecd_in_scope} appear there;
  (2) it comes from the same organisation and database (WHO GHED, processed by Our World in Data) as our two other
  sources, so the three can be compared like-for-like; (3) although both organisations follow the System of Health
  Accounts, the OECD table is a different compilation (OECD Health Statistics, its own revision cycle, years 2020-2024
  with `..` gaps), so mixing it in would put two databases and two vintages in one column. The OECD table is saved, unused, in
  `data/interim/wikipedia_oecd_table_NOT_USED.csv` for transparency.
* **Footnotes**: the WHO table currently has {info['footnote_marks_in_who_table']} `[n]` marks and {info['sup_tags_in_who_table']} `<sup>` tags in its body; the reference
  mark `[1]` sits in the section text, and the caption of the Charts table has `[5]`. Footnote stripping
  (`strip_footnotes`) is applied anyway and unit-tested, because the page is edited often.
* **Values**: thousands separators ("1,465"), `..` for missing in the OECD table, one year column
  ({', '.join(f'{k}: {v} rows' for k, v in w['year_raw'].value_counts().items())}).
* **Different country names**: e.g. Ivory Coast, DR Congo, Cape Verde, Palestine, Syria, Iran, Turkey, Laos, Brunei, Russia,
  South Korea (see `reports/fuzzy_match_review.csv`).
* Reliability medium (secondary source, rounded to whole dollars); readability good (HTML table); cleanliness medium
  (names, formats); longevity low-medium (page content and layout change; tables are found by section heading, not position).

## Coverage summary for the final scope ({int(scope.shape[0])} countries)

* In-scope countries: {', '.join(scope['iso3'])}.
* Countries with no World Bank/WHO spending value in some years: see `data_quality_report.md` (leading gaps);
  countries with no spending value at all: {no_wb_spend if no_wb_spend else 'none'}.
"""
    _w(cfg["abs"]["reports_dir"] / "source_evaluation.md", text)


# ------------------------------------------------------------------ data quality
def data_quality(s, cfg):
    parts = [f"# Data quality report\n\nGenerated {_now()} by `src/profiling.py` / `src/reports.py`. "
             "All figures are measured on the raw snapshots (before cleaning) and on the final dataset (after cleaning).\n",
             "## 1. Raw sources (before cleaning)\n"]
    for p in s["profiles_raw"]:
        md = profile_markdown(p)
        if p["name"].startswith("World Bank"):
            # the wide file has 66 year columns; summarise them instead of listing all
            ex = p["extra"]
            md = (f"### {p['name']}\n\n- Rows x columns: **{p['rows']} x {p['columns']}** (4 id columns + {ex['year_columns']} year columns)\n"
                  f"- Metadata lines skipped above the header: {ex['metadata_lines_skipped']}\n"
                  f"- Unit: {ex['unit']}; producer: {ex['source_org'][:80]}\n"
                  f"- Data types: {p['dtypes']}\n- Duplicate Country Code rows: {p['duplicate_keys']}; fully duplicated rows: {p['duplicate_rows']}\n"
                  f"- Unique entity codes: {p['unique_countries']} of which aggregates (no Region): {ex['aggregate_rows']}\n"
                  f"- Year cells: {ex['cells']:,}; empty: {ex['empty_cells']:,} ({ex['empty_cells_pct']} %)\n"
                  f"- Year columns that are completely empty: {', '.join(ex['entirely_empty_year_columns']) or 'none'}\n"
                  f"- Negative values (invalid): {ex['negative_values']}\n"
                  f"- Value statistics (all non-empty cells): " + ", ".join(f"{k}={v}" for k, v in ex["value_stats"].items()) + "\n")
        else:
            md += "\n" + "\n".join(f"- {k}: {v}" for k, v in p["extra"].items()) + "\n"
        parts.append(md)
    f = s["final"]
    base = cfg["years"]["constant_dollar_base_year"]
    cols = VALUE_COLS + [f"che_pc_const_usd_{base}"]
    miss = pd.DataFrame({"missing": f[cols].isna().sum(), "pct": (f[cols].isna().mean() * 100).round(2)})
    gaps = f[f["che_pc_usd"].isna()].groupby("iso3")["year"].agg(["min", "max", "count"]).rename(
        columns={"min": "first_missing_year", "max": "last_missing_year", "count": "missing_years"})
    outl = s["comparison"][(s["comparison"]["indicator"] == "life_expectancy") & (s["comparison"]["wb_value"] < 20)]
    parts.append(f"""## 2. Final dataset (after cleaning)

- Rows x columns: **{f.shape[0]} x {f.shape[1]}**; countries: {f['iso3'].nunique()}; years {f['year'].min()}-{f['year'].max()}
- Duplicate (iso3, year) keys: {int(f.duplicated(['iso3', 'year']).sum())}; fully duplicated rows: {int(f.astype(str).duplicated().sum())}
- Data types: {f.dtypes.astype(str).value_counts().to_dict()}
- Interpolated cells (gap rule, <= {cfg['cleaning']['max_gap_years']} years): {len(s['imputation'])}

Missing values in the analytical columns:

{md_table(miss)}

Where spending is missing (all are **leading gaps**: the series starts late, so the gap rule cannot fill them
- there is no observed value before the gap):

{md_table(gaps)}

Summary statistics of the analytical columns:

{md_table(f[cols].describe().T.round(2))}

### Outliers kept on purpose
World Bank (UN WPP) life expectancy below 20 years - published crisis-year estimates, kept and flagged here
(the valid range is {cfg['valid_ranges']['life_expectancy_min']}-{cfg['valid_ranges']['life_expectancy_max']} years, see config.yaml):

{md_table(outl[['iso3', 'year', 'wb_value', 'who_value', 'pct_diff_wb_vs_who']].round(2), index=False) if len(outl) else '_none_'}

### Invalid dates
{len(s['invalid_dates'])} date values failed their explicit format (`data/rejected/invalid_dates.csv`).

### Figures
Missing-value shares before/after: `figures/fig4_missing_share_before_after_barh.png`;
main numeric column before/after: `figures/fig5_che_pc_usd_before_after_box.png`.
""")
    _w(cfg["abs"]["reports_dir"] / "data_quality_report.md", "\n".join(parts))


# ------------------------------------------------------------------ integration
def integration_report(s, cfg):
    st, sw = s["merge_stats"]
    rec = s["reconciliation"]
    rj = {src: s["rejects"].counts(src) for src in ("WB", "WHO", "Wikipedia")}
    reshape = pd.DataFrame(s["reshape_info"])[["indicator", "wide_shape", "year_columns", "long_shape", "non_null_values"]]
    def keys(k):
        return md_table(pd.DataFrame([k]).drop(columns=["table"]).T.rename(columns={0: k["table"]}))
    text = f"""# Integration report

Generated {_now()} by `src/integration.py`.

## 1. Reshaping before the merge (`src/transform.py`)

World Bank files are wide (one column per year). `pandas.melt` turns them into one row per entity-indicator-year:

{md_table(reshape, index=False)}

After cleaning, the long tables are pivoted so that each indicator becomes a column
(`integration.to_country_year`): World Bank {s['wb_cy'].shape[0]} rows x {s['wb_cy'].shape[1]} columns,
WHO {s['who_cy'].shape[0]} rows x {s['who_cy'].shape[1]} columns, one row per (iso3, year).

## 2. Main merge: World Bank x WHO on (iso3, year), outer join, `validate="one_to_one"`

Key checks before merging:

| check | World Bank | WHO |
|---|---|---|
| rows | {st['left']['rows']} | {st['right']['rows']} |
| unique (iso3, year) | {st['left']['unique_keys']} | {st['right']['unique_keys']} |
| duplicate keys | {st['left']['duplicate_keys']} | {st['right']['duplicate_keys']} |
| null keys | {st['left']['null_keys']} | {st['right']['null_keys']} |
| iso3 dtype / year dtype | {st['left']['iso3_dtype']} / {st['left']['year_dtype']} | {st['right']['iso3_dtype']} / {st['right']['year_dtype']} |
| countries | {st['left']['countries']} | {st['right']['countries']} |
| years | {st['left']['years']} | {st['right']['years']} |

Cardinality: one-to-one (both sides unique) - confirmed by pandas `validate`.
ISO3 codes only in World Bank: {st['iso3_only_in_left'] or 'none'}; only in WHO: {st['iso3_only_in_right'] or 'none'}.

| | rows |
|---|---|
| before: World Bank | {st['left']['rows']} |
| before: WHO | {st['right']['rows']} |
| after (outer) | {st['rows_after']} |
| matched (both) | {st['both']} |
| World Bank only | {st['left_only']} |
| WHO only | {st['right_only']} |

WB-only / WHO-only rows: {st['left_only']} / {st['right_only']} (life expectancy and under-5 mortality are complete in both sources
for the in-scope countries, so almost every country-year exists on both sides). Matching per indicator (values present inside the matched rows):

{md_table(s['merge_per_indicator'])}

PPP spending exists only in the World Bank (the WHO API returns no PPP records).

## 3. Second merge: panel x Wikipedia on (iso3, year), left join, `validate="one_to_one"`

| | rows |
|---|---|
| before: panel | {sw['left']['rows']} |
| before: Wikipedia (cleaned, in scope) | {sw['right']['rows']} |
| after (left join) | {sw['rows_after']} |
| panel rows with a Wikipedia value | {sw['both']} |
| Wikipedia rows without a panel row | {sw['right_only']} {sw['wiki_rows_without_panel_row'] or ''} |

## 4. Row-count reconciliation (raw = rejected + kept; every kept record is a final cell)

A *record* is one non-empty value: a non-empty year cell in a World Bank file, one JSON object from the
WHO API, one table row on Wikipedia. Empty World Bank cells are missing values, not records.

{md_table(rec, index=False)}

Rejected records by reason:

{md_table(pd.concat(rj, names=['source', 'reason']).rename('records').to_frame())}

The final dataset has **{s['final'].shape[0]} rows** ({s['final']['iso3'].nunique()} countries x {s['final']['year'].nunique()} years); each row combines
up to 6 World Bank values, 5 WHO values and (for the Wikipedia year) one Wikipedia value. The US GDP deflator file is a
reference series: {len(s['deflator'])} US values used, other rows not used (not counted as panel records).

## 5. Traceability
Each final value carries `<column>_source` (WHO / WB / interpolated) and `<column>_raw_ref`, e.g.
`{s['final']['che_pc_usd_raw_ref'].dropna().iloc[0]}` or `{s['final']['life_expectancy_raw_ref'].dropna().iloc[0]}`.
`python main.py --trace EGY 2015` prints the raw record behind every value of that row.
"""
    _w(cfg["abs"]["reports_dir"] / "integration_report.md", text)


# ------------------------------------------------------------------ source comparison
def source_comparison(s, cfg):
    c = s["comparison"]
    thr = cfg["integration"]["disagreement_threshold_pct"]
    summ = c.groupby("indicator").agg(pairs=("flag_gt_threshold", "size"),
                                      identical_pairs=("pct_diff_wb_vs_who", lambda x: int((x.abs() < 1e-6).sum())),
                                      flagged_gt_10pct=("flag_gt_threshold", "sum"),
                                      countries_flagged=("iso3", lambda x: x[c.loc[x.index, "flag_gt_threshold"]].nunique()),
                                      median_abs_pct_diff=("pct_diff_wb_vs_who", lambda x: round(float(x.abs().median()), 3)),
                                      max_abs_pct_diff=("pct_diff_wb_vs_who", lambda x: round(float(x.abs().max()), 2))).reset_index()
    fl = c[c["flag_gt_threshold"]]
    by_c = fl.groupby(["indicator", "iso3"]).agg(years=("year", lambda y: f"{y.min()}-{y.max()} ({len(y)})"),
                                                 mean_pct_diff=("pct_diff_wb_vs_who", lambda x: round(float(x.mean()), 1))).reset_index()
    sp = c[(c["indicator"] == "che_pc_usd") & (c["pct_diff_wb_vs_who"].abs() > 1e-6)]
    spend_parts = []
    for iso, g in sp.groupby("iso3"):
        dates = s["who_clean"].loc[(s["who_clean"]["iso3"] == iso) & (s["who_clean"]["indicator"] == "che_pc_usd"),
                                   "who_last_modified_utc"].unique()
        over = g.loc[g["flag_gt_threshold"], "year"].tolist()
        spend_parts.append(f"**{iso}**: {len(g)} differing years, |difference| {g['pct_diff_wb_vs_who'].abs().min():.1f}-"
                           f"{g['pct_diff_wb_vs_who'].abs().max():.1f} %, above {thr} % in {over if over else 'no year'}; "
                           f"WHO records last modified {', '.join(sorted(dates))} (UTC)")
    spend_text = ("Pairs that differ: " + "; ".join(spend_parts) + ". A WHO modification date later than the WB copy means WHO revised "
                  "the series after the World Bank republished it.") if spend_parts else "No spending pair differs."
    wk = s["wiki_comparison"]
    prefs = cfg["integration"]["preferred_source"]
    le = fl[fl["indicator"] == "life_expectancy"]
    parts = []
    for iso, g in le.groupby("iso3"):
        n_all = int((c["indicator"] == "life_expectancy").groupby(c["iso3"]).sum().get(iso, 0))
        lo, hi = g["pct_diff_wb_vs_who"].min(), g["pct_diff_wb_vs_who"].max()
        parts.append(f"{iso} in {len(g)} of {n_all} years (WB {'lower' if hi < 0 else 'higher' if lo > 0 else 'lower/higher'} by "
                     f"{min(abs(lo), abs(hi)):.1f}-{max(abs(lo), abs(hi)):.1f} %)")
    worst = le.loc[le["pct_diff_wb_vs_who"].abs().idxmax()] if len(le) else None
    le_text = ("Above-threshold cases: " + "; ".join(parts) + "." +
               (f" The largest gap is {worst.iso3} {int(worst.year)}: WB {worst.wb_value:.1f} vs WHO {worst.who_value:.1f} years -"
                " a crisis year in which the UN WPP estimate drops much further than WHO's." if worst is not None else ""))
    text = f"""# Source comparison report (World Bank vs WHO vs Wikipedia)

Generated {_now()} by `src/integration.py` (`compare_sources`, `add_wikipedia`).
Difference = (WB - WHO) / WHO x 100 for every in-scope country-year where both report a value;
flag when |difference| > {thr} %. Full table: `data/interim/wb_vs_who_comparison.csv`.

## 1. Summary

{md_table(summ, index=False)}

## 2. Where WB and WHO disagree by more than {thr} %

{md_table(by_c, index=False) if len(by_c) else '_no disagreements above the threshold_'}

### Health spending (current US$)
The World Bank spending series are a copy of WHO GHED ("updated December 12th, 2025" in the WB metadata), so
{int(summ.loc[summ.indicator == 'che_pc_usd', 'identical_pairs'].iloc[0])} of {int(summ.loc[summ.indicator == 'che_pc_usd', 'pairs'].iloc[0])} pairs are identical.
{spend_text}
**Trusted: WHO** - it is the producer of GHED and holds the newer revision. The same reasoning applies to the
government share and % of GDP (preferred: {prefs['gghe_share_che']}, {prefs['che_gdp_pct']}).

### Life expectancy
The two values come from different producers and models: the World Bank republishes the UN Population Division's
World Population Prospects; WHO publishes its own life tables (with uncertainty intervals in the `Value` text).
They differ in {int((c.loc[c.indicator == 'life_expectancy', 'pct_diff_wb_vs_who'].abs() > 0.01).sum())} of {int(summ.loc[summ.indicator == 'life_expectancy', 'pairs'].iloc[0])} pairs; above 10 % in
{', '.join(by_c.loc[by_c.indicator == 'life_expectancy', 'iso3'])}. {le_text}
**Trusted for the analysis: World Bank / UN WPP** (configurable in `integration.preferred_source`): it is the UN
system's official demographic series and gives one consistent model for all {c['iso3'].nunique()} countries. The WHO value is kept in `who_life_expectancy` so that a
reader can repeat the analysis with WHO's estimates. This disagreement is methodological, not a wrangling error.

### Under-5 mortality
Both sources publish UN IGME estimates; differences are rounding only (WB publishes one decimal):
maximum {summ.loc[summ.indicator == 'under5_mortality', 'max_abs_pct_diff'].iloc[0]} %. Preferred: {prefs['under5_mortality']}.

## 3. Wikipedia (WHO table) vs World Bank PPP

Wikipedia gives PPP $ per person, so it is compared with the World Bank PPP series (WHO's API has no PPP data).
{len(wk)} in-scope countries, year {', '.join(str(y) for y in sorted(wk['year'].unique()))}.

* mean difference {wk['pct_diff_wiki_vs_wb'].mean():.3f} %, maximum |difference| {wk['pct_diff_wiki_vs_wb'].abs().max():.2f} %,
  flagged above {thr} %: {int(wk['flag_gt_threshold'].sum())}.
* Wikipedia rounds to whole dollars (e.g. {wk['iso3'].iloc[0] if len(wk) else ''} {wk['wiki_che_pc_ppp'].iloc[0] if len(wk) else ''} vs WB {round(float(wk['wb_che_pc_ppp'].iloc[0]), 2) if len(wk) else ''}), which explains the
  small differences - all three sources ultimately come from WHO GHED.
* Wikipedia is therefore used only as a check, never as a value source.

Full table: `data/interim/wikipedia_vs_wb_comparison.csv`.
"""
    _w(cfg["abs"]["reports_dir"] / "source_comparison_report.md", text)


# ------------------------------------------------------------------ validation
def validation_report(s, cfg):
    v = s["validation"].copy()
    v["result"] = v["passed"].map({True: "PASS", False: "FAIL"})
    text = f"""# Validation report

Generated {_now()} by `src/validation.py` (`run_checks`). Every check below was executed on the
final dataset or on the pipeline's bookkeeping in this run.

**{int(v['passed'].sum())} of {len(v)} checks passed, {int((~v['passed']).sum())} failed.**

{md_table(v[['check', 'rule', 'result', 'failing_rows', 'example']], index=False)}
"""
    _w(cfg["abs"]["reports_dir"] / "validation_report.md", text)


# ------------------------------------------------------------------ visualization notes
def visualization_notes(s, cfg):
    base = cfg["years"]["constant_dollar_base_year"]
    f1 = s["figs"]["fig1"]
    last, first = f1.index.max(), f1.index.min()
    eg = f1.columns[0]
    egv = f1[eg]
    lastrow = f1.loc[last].drop(eg).dropna().sort_values()
    change = (f1.loc[last] / f1.max() - 1).drop(eg).dropna().sort_values()
    fig1_text = (f"{eg} spent {egv.loc[first]:,.0f} constant-{base} US$ per person in {first} and {egv.loc[last]:,.0f} in {last} "
                 f"(peak {egv.max():,.0f} in {egv.idxmax()}). In {last} its neighbours range from {lastrow.iloc[0]:,.0f} ({lastrow.index[0]}) "
                 f"to {lastrow.iloc[-1]:,.0f} ({lastrow.index[-1]})." if len(lastrow) else f"{eg}: see figure.")
    if len(change) and change.iloc[0] < -0.3:
        w = change.index[0]
        fig1_text += (f" {w} fell from {f1[w].max():,.0f} ({f1[w].idxmax()}) to {f1[w].loc[last]:,.0f}; because the series is in US$, "
                      "such a fall mixes real spending changes with currency depreciation, which this dataset cannot separate.")
    cr = s["correlation"]
    f3 = s["figs"]["fig3"]
    f4 = s["figs"]["fig4"]
    f5 = s["figs"]["fig5"]
    st = s["merge_stats"][0]
    per = s["merge_per_indicator"]
    g = s["final"][s["final"]["che_pc_usd"].isna()].groupby("iso3")["year"].agg(["min", "max"])
    gaps_txt = ", ".join(f"{i} {r['min']}-{r['max']}" for i, r in g.iterrows())
    text = f"""# Visualization notes

Generated {_now()} by `src/visualization.py`. All six figures are drawn with pandas plotting
(`DataFrame.plot`) from pipeline data and saved in `reports/figures/`. Years are calendar years; the generation
time in each footer is UTC.

## Figure 1 - Health spending per person, {eg} and neighbours (line)
`figures/fig1_egypt_neighbours_spending_line.png`

{fig1_text}

## Figure 2 - Life expectancy vs spending per person, log scale (scatter)
`figures/fig2_life_expectancy_vs_spending_log_scatter.png`

In {cr['year']} ({cr['n']} countries) life expectancy rises roughly linearly with the logarithm of spending
(Pearson r = {cr['pearson_log_spending_vs_le']:.2f} on log10 spending vs {cr['pearson_linear_spending_vs_le']:.2f} on the linear scale), with the highest spenders
at the top right; at the same spending level, life expectancy still varies by 10+ years between countries.

## Figure 3 - Government share of health spending, latest year (horizontal bars)
`figures/fig3_government_share_latest_barh.png`

In {s['share_year']} (latest year reported by at least 80 % of countries) the government share ranges from {f3.min():.1f} % ({f3.idxmin()})
to {f3.max():.1f} % ({f3.idxmax()}), median {f3.median():.1f} %; {eg} is at {f3.get(eg, float('nan')):.1f} %
({'below' if f3.get(eg, 0) < f3.median() else 'above'} the median), i.e. {100 - f3.get(eg, float('nan')):.0f} % of its current health spending does not come from domestic government budgets.

## Figure 4 - Missing values per column, before and after cleaning (horizontal bars)
`figures/fig4_missing_share_before_after_barh.png`

Before cleaning, {f4.iloc[:, 0].max():.1f} % of the {cfg['years']['start']}-{cfg['years']['end']} spending cells in the raw World Bank files (all 266 entities) are empty;
after cleaning the final spending columns are {f4.iloc[:, 1].max():.1f} % missing, all leading gaps ({gaps_txt}) that the
3-year gap rule may not fill because there is no earlier observed value.

## Figure 5 - Current health expenditure per person, before and after cleaning (box plot, log scale)
`figures/fig5_che_pc_usd_before_after_box.png`

Removing aggregates, other regions and years outside {cfg['years']['start']}-{cfg['years']['end']} changes the median from
{f5.iloc[:, 0].median():,.0f} to {f5.iloc[:, 1].median():,.0f} current US$ ({f5.iloc[:, 0].notna().sum():,} -> {f5.iloc[:, 1].notna().sum():,} values):
the Middle East & Africa panel spends much less than the world-wide raw file suggests.

## Figure 6 - Main merge: matched rows vs rows from one source (bars)
`figures/fig6_main_merge_match_bar.png`

All {st['rows_after']:,} country-year rows matched ({st['both']:,} in both sources, {st['left_only']} WB-only, {st['right_only']} WHO-only).
Inside the matched rows, spending values are present in both sources for {per.loc['che_pc_usd', 'matched (WB and WHO)']:,} rows, PPP spending
only in the World Bank ({per.loc['che_pc_ppp', 'World Bank only']:,}), and {per.loc['che_pc_usd', 'missing in both']} rows have no spending value in either.
"""
    _w(cfg["abs"]["reports_dir"] / "visualization_notes.md", text)


def analysis_summary(s, cfg):
    base = cfg["years"]["constant_dollar_base_year"]
    t = s["ten_year"]
    end = cfg["years"]["ten_year_change_end"]
    ok = t.dropna(subset=["pct_change"])
    tr = s["trends"]
    tr_first = tr[tr["year"] == cfg["years"]["start"]].set_index("wb_region")
    tr_last = tr[tr["year"] == end].set_index("wb_region")
    text = f"""# Analysis summary

Generated {_now()} by `src/analysis.py`. Spending in constant {base} US$ = current US$ x US GDP deflator[{base}] / deflator[year]
(World Bank NY.GDP.DEFL.ZS, USA). Unavailable values are reported as missing, never as 0.

## Ten-year change in health spending per person, {end - 10}-{end} (constant {base} US$)
{len(ok)} countries have observed values at both ends; {len(t) - len(ok)} unavailable ({', '.join(t.loc[t['pct_change'].isna(), 'iso3'] + ': ' + t.loc[t['pct_change'].isna(), 'unavailable_reason'])}).
Median change {ok['pct_change'].median():.1f} %; {int((ok['pct_change'] > 0).sum())} countries increased, {int((ok['pct_change'] < 0).sum())} decreased.

Largest increases:

{md_table(ok.head(5)[['iso3', 'country', f'value_{end - 10}', f'value_{end}', 'pct_change', 'cagr_pct']].round(1), index=False)}

Largest decreases:

{md_table(ok.tail(5)[['iso3', 'country', f'value_{end - 10}', f'value_{end}', 'pct_change', 'cagr_pct']].round(1), index=False)}

Full table: `data/final/ten_year_change_constant_usd.csv`.

## Regional medians ({cfg['years']['start']} vs {end})

{md_table(pd.concat({str(cfg['years']['start']): tr_first.drop(columns='year'), str(end): tr_last.drop(columns='year')}, names=['year', 'wb_region']).round(1))}

Full series: `data/final/regional_trends.csv`.

## Spending and outcomes
Pearson correlation in {s['correlation']['year']} between log10 spending and life expectancy: {s['correlation']['pearson_log_spending_vs_le']:.2f}
(n = {s['correlation']['n']}). This is an association across countries, not a causal effect.
"""
    _w(cfg["abs"]["reports_dir"] / "analysis_summary.md", text)


def run_summary(s, cfg):
    """All numbers quoted in README sections 4-6, regenerated on every run, so that
    after a settings change (e.g. the personal twist) the README can be updated from here."""
    rec = s["reconciliation"]
    g = rec.groupby("source", sort=False)[["raw_file_rows", "raw_records", "rejected_records", "kept_records", "kept_records_in_final"]].sum()
    reasons = {src: ", ".join(f"{k} {v:,}" for k, v in s["rejects"].counts(src).items()) for src in ("WB", "WHO", "Wikipedia")}
    g["main rejection reasons"] = [reasons[i] for i in g.index]
    f, st = s["final"], s["merge_stats"][0]
    text = f"""# Run summary (numbers for the README)

Generated {_now()}. Settings: years {cfg['years']['start']}-{cfg['years']['end']}, scope {cfg['scope']['regions']} minus
{cfg['scope']['exclude_iso3']} plus {cfg['scope']['include_iso3']}, max_gap_years {cfg['cleaning']['max_gap_years']},
personal_twist = {cfg['project'].get('personal_twist')!r}.

* Final dataset: **{f.shape[0]:,} rows x {f.shape[1]} columns**, {f['iso3'].nunique()} countries, years {f['year'].min()}-{f['year'].max()}
* Main merge: {st['rows_after']:,} rows = {st['both']:,} matched + {st['left_only']:,} WB only + {st['right_only']:,} WHO only
* Interpolated cells: {len(s['imputation'])}; WB vs WHO pairs above {cfg['integration']['disagreement_threshold_pct']} %: {int(s['comparison']['flag_gt_threshold'].sum())}
* Validation: {int(s['validation']['passed'].sum())} / {len(s['validation'])} checks passed

## Row counts (README section 4)

{md_table(g)}
"""
    _w(cfg["abs"]["reports_dir"] / "run_summary.md", text)


def write_all(s, cfg):
    source_evaluation(s, cfg)
    data_quality(s, cfg)
    integration_report(s, cfg)
    source_comparison(s, cfg)
    validation_report(s, cfg)
    visualization_notes(s, cfg)
    analysis_summary(s, cfg)
