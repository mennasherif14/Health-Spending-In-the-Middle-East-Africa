# Project 21 - Health Spending in the Middle East & Africa

DSC 412 Data Wrangling, Winter 2026 - group project 21 (6 members), repository `Health-Spending-In-the-Middle-East-Africa`. Raw snapshot: 2026-12-11 (UTC).

## 1. Question

How much do the 68 countries of the Middle East and Africa spend on health per person (in constant 2023 US$), how much of it
is paid by government, how has it changed over 2000-2023, and how does it relate to life expectancy and child mortality?

## 2. Sources

Full evaluation (reliability, readability, cleanliness, longevity): `reports/source_evaluation.md`.

| # | source | how | contents used | main defects found |
|---|---|---|---|---|
| 1 | World Bank **World Development Indicators** - bulk CSV download per indicator (catalogue: datacatalog.worldbank.org/.../0037712) | downloaded file (zip) | CHE per capita current US$ and PPP, government share of CHE, CHE % of GDP, life expectancy, under-5 mortality, US GDP deflator; 266 rows x 66 year columns each | 4 metadata lines above the header; one column per year (1960-2025) + trailing empty column; 49 regional/income aggregates mixed with countries; 67 % empty cells in the spending files (no data before 2000) |
| 2 | **WHO Global Health Observatory OData API** (ghoapi.azureedge.net/api) | API, 61 pages of 1,000 records | same spending indicators, life expectancy, under-5 mortality; WHO country names | ISO3 code (`SpatialDim`) and year (`TimeDim`) in separate fields; OData `$filter` syntax; aggregates (REGION, WORLDBANKINCOMEGROUP, GLOBAL, UNSDGREGION...) in the same table; different structures (sex in `Dim1`; under-5 mortality also has `Dim3` wealth quintiles - 6 records per country-year); text values like `71.9 [70.1-73.6]`; the PPP indicator returns 0 records |
| 3 | **Wikipedia** "List of countries by total health expenditure per capita" | ethical scraper, cached HTML | Table 2 (WHO data via Our World in Data): PPP $ per person, 192 locations, year 2023 | two tables from different organisations (OECD, WHO); footnote marks; thousands separators; names that differ (Ivory Coast, DR Congo, Brunei, Palestine...) |

Only the **WHO-based Table 2** is used: it covers all 68 in-scope countries (the OECD table contains only Israel and South
Africa from our region) and it comes from the same WHO database as sources 1-2, so values are comparable; the OECD table is a different
compilation (OECD Health Statistics, own revision cycle, years 2020-2024 with gaps) and mixing it in would put two databases in one column. The OECD table is kept unused in `data/interim/wikipedia_oecd_table_NOT_USED.csv`.

## 3. How to run

```bash
git clone https://github.com/mennasherif14/Health-Spending-In-the-Middle-East-Africa.git
cd Health-Spending-In-the-Middle-East-Africa
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt                          # tested with Python 3.11 and 3.13
python main.py                                           # THE one command - offline, from data/raw/
python -m pytest -q                                      # 60 unit tests
```

* **No API key** is needed (all three sources are public).
* `python main.py` never downloads: it checks the SHA-256 of every raw file against `data/raw/MANIFEST.csv` (and stops
  if one changed), then reshapes, cleans, integrates, analyses, validates, draws the figures and publishes. A socket guard
  makes any network call fail during this run. Runtime about 15 s.
* Re-run one stage from saved data after changing a setting, e.g. `max_gap_years` in `config.yaml`:
  `python main.py --from-stage clean` (add `--only` to run just that stage).
* Step-by-step version with all outputs: `notebooks/pipeline_walkthrough.ipynb` runs the same `src/` code one stage at a
  time (offline) and shows each result, including the defense questions Q1-Q6. Open it with Jupyter or VS Code
  (`pip install notebook`). The graded one-command run is still `python main.py`; the pipeline does not depend on notebooks.
* Interactive dashboard (Plotly Dash): `python dashboard.py`, then open http://127.0.0.1:8050. Six tabs (trends, country
  comparison, spending vs outcomes, 10-year change, data quality, data table) read the outputs of the last `python main.py`
  run, offline. It is an extra; the graded figures are the six pandas figures in `reports/figures/`.
* Trace a final row to its raw records: `python main.py --trace EGY 2015`, or `python main.py --trace-random 3`.
* Optional online step (refresh sources): `python ingest.py` (only missing sources), `python ingest.py --refresh`
  (new dated snapshots), `python ingest.py --sample 10` (download 10 WHO records per indicator into `data/sample_download/`,
  raw data untouched). Set your contact e-mail in `config.yaml -> wikipedia.user_agent` first.
* Output: `data/final/health_indicators_by_country_year.csv` (**1,632 rows x 40 columns**, also `.xlsx`) and
  `data/final/data_dictionary.csv`; logs with UTC timestamps in `logs/pipeline.log`.

## 4. Row counts

A *record* is one non-empty value: a non-empty year cell of a World Bank file, one JSON object from the WHO API, one row of
the Wikipedia table (empty World Bank cells are missing values, not records). Every rejected record is in `data/rejected/`
with a `reject_reason`; the check `raw = rejected + kept` is validation check 12, `kept = cells in the final dataset` is check 13.

| source | raw file rows | raw records | rejected | kept = in final | main rejection reasons |
|---|---:|---:|---:|---:|---|
| World Bank (6 indicators) | 6 x 266 = 1,596 | 53,575 | 43,955 | 9,620 | other regions 28,578; aggregates 9,414; years outside 2000-2023 5,293; AFG/PAK/MLT 670 |
| WHO (5 indicators) | 59,313 | 59,313 | 51,282 | 8,031 | single-sex records 18,480; other regions 14,376; wealth-quintile sub-groups 12,720; aggregates 5,112; AFG/PAK/MLT 354; codes without WB counterpart 240 |
| Wikipedia (WHO table) | 192 | 192 | 124 | 68 | other regions 121; AFG/PAK/MLT 3 |

Reconciliation: 53,575 = 43,955 + 9,620; 59,313 = 51,282 + 8,031; 192 = 124 + 68. The **final dataset has 1,632 rows**
(68 countries x 24 years). The main merge WB x WHO on (iso3, year) matched all 1,632 rows (0 WB-only, 0 WHO-only); each
row holds up to 6 WB values, 5 WHO values and, for 2023, a Wikipedia value (9,620 + 8,031 + 68 cells). Per indicator and
source: `data/interim/row_count_reconciliation.csv` and `reports/integration_report.md`.

## 5. Key cleaning decisions

1. **Header found, not assumed** - the WB header line is located by its first cell `Country Name` (line 5 today); reading
   without skipping fails with `ParserError: Expected 3 fields in line 5, saw 71`.
2. **Aggregates removed by metadata, not by name** - a WB code is an aggregate when its `Region` is empty in
   `Metadata_Country` (49 codes); WHO records are kept only when `SpatialDimType == COUNTRY`.
3. **Scope** - World Bank regions "Middle East & North Africa" + "Sub-Saharan Africa", minus Afghanistan, Pakistan and Malta,
   which the 2026 WB metadata places in MENA (configurable `scope.exclude_iso3`): 68 countries.
4. **WHO structures** - keep both-sexes records (`SEX_BTSX`) and the national total of the wealth-quintile dimension
   (`WEALTHQUINTILE_TOTL`); without this, under-5 mortality had 6 records per country-year and "keep first" would have kept an
   arbitrary quintile. Year comes from `TimeDim`, because `TimeDimensionBegin` `2010-01-01T00:00+01:00` is 2009 in UTC.
5. **Missing-value policy** - missing stays NaN, never 0; only interior gaps of **at most 3 consecutive years** are linearly
   interpolated and flagged `interpolated`; leading/trailing gaps and longer gaps stay missing. In this vintage no interior gap
   exists, so 0 cells were filled; the 43 missing spending cells are leading gaps (IRQ 2000-02, SOM 2000-12, SSD 2000-16, ZWE 2000-09).
6. **Country matching** - WB and WHO join on ISO3. Wikipedia names: exact match on WB/WHO names or a documented alias table
   (7 names, e.g. Ivory Coast, Palestine, South Korea), else `difflib` similarity on normalised names: >= 0.90 with a clear
   winner accepted (Syria, Vietnam, Iran), 0.75-0.90 only after manual review (6 names). Review mattered: "Brunei" scored 0.769
   to **Burundi** and "DR Congo" 0.769 to **Congo, Rep.** - both wrong, both corrected in `data/reference/manual_country_review.csv`.
7. **Preferred source** - spending: WHO (producer of GHED; WB republishes it); PPP: WB (WHO API has none); life expectancy and
   under-5 mortality: WB (UN WPP / UN IGME). The other source's value stays in the `wb_*` / `who_*` columns.
8. **Plausibility range** - life expectancy 10-100 years, not 20: UN WPP publishes crisis-year values of 14.7 (2009) and 18.8 (2022)
   for the Central African Republic; they are published estimates, kept and listed as outliers.

## 6. Figures

All drawn with pandas plotting by `src/visualization.py` into `reports/figures/`; findings in `reports/visualization_notes.md`.

1. `fig1_egypt_neighbours_spending_line.png` - Egypt spent 117 constant-2023 US$ per person in 2000 and 141 in 2023 (peak 214 in
   2015), far below Israel (3,928) and Saudi Arabia (1,825); Sudan fell from 126 (2013) to 21.
2. `fig2_life_expectancy_vs_spending_log_scatter.png` - in 2023 life expectancy is more closely related to log spending
   (r = 0.75) than to spending itself (r = 0.67) across 68 countries.
3. `fig3_government_share_latest_barh.png` - in 2023 the government share ranges from 4.3 % (South Sudan) to 88.5 % (Kuwait),
   median 36.2 %; Egypt is at 32.2 %.
4. `fig4_missing_share_before_after_barh.png` - 10.9 % of 2000-2023 spending cells are empty in the raw WB files, 2.6 % in the final dataset.
5. `fig5_che_pc_usd_before_after_box.png` - cleaning lowers median spending from 254 (all raw WB entities) to 67 current US$ (our panel).
6. `fig6_main_merge_match_bar.png` - all 1,632 country-years matched; PPP spending is World-Bank-only for 1,589 rows.

## 7. Limitations

* **Constant dollars** are current US$ deflated by the **US** GDP deflator (base 2023). This removes US$ inflation but not
  exchange-rate swings: falls such as Sudan's or Lebanon's mix real cuts with currency collapse. Median 10-year change 2013-2023
  is -13.6 % (24 countries up, 43 down, South Sudan unavailable).
* The three sources are **not independent**: WB spending is a copy of WHO GHED and Wikipedia's table is GHED via Our World in Data
  (Wikipedia vs WB PPP: max difference 0.93 %, rounding). Agreement therefore confirms the wrangling, not the underlying estimates.
* WB and WHO disagree by more than 10 % in 52 country-years: Togo spending 2020-2023 (WHO revised its data on 2026-04-10, after the WB
  copy) and life expectancy for Nigeria (all 24 years), Chad (13), CAF (5), South Sudan (4), Malawi and Sierra Leone (1 each), where UN WPP and
  WHO use different models (`reports/source_comparison_report.md`).
* Correlations are associations across countries, not causal effects; GHED values for recent years are partly estimated by WHO.
* The gap-filling rule is implemented and tested but filled 0 cells in this vintage; WHO's API currently has no PPP data.
* **Personal twist**: the instructor gives the parameter at the discussion, so it is not applied yet
  (`config.yaml -> project.personal_twist`). `docs/personal_twist_guide.md` shows how to apply each likely kind of twist
  offline and where the new numbers appear (`reports/run_summary.md`); four kinds were tested.
* The first commits in this repository were pushed from one account; each member still has to commit the files they own (section 8).

## 8. Team roles

| # | role | member (ID) | files owned |
|---|---|---|---|
| 1 | Files & profiling lead | علي حسن محمد حسن (931230185) | `src/ingest_worldbank.py`, `src/read_raw.py`, `src/manifest.py`, `src/profiling.py`, `data/raw/` + `MANIFEST.csv`, `reports/source_evaluation.md`, `reports/data_quality_report.md` |
| 2 | API & integration lead | كريم حامد فهمى (931230215) | `src/ingest_who.py`, `src/http_client.py`, `src/integration.py`, `reports/integration_report.md`, `reports/source_comparison_report.md` |
| 3 | Scraping & text lead | مروان اشرف حسن محمد (931230295) | `src/ingest_wikipedia.py`, `src/text_features.py`, `data/raw/html_cache/`, `data/reference/country_aliases.csv`, `tests/test_text_features.py` |
| 4 | Cleaning lead | مصطفى سيد عبدالمالك (931230306) | `src/cleaning.py`, `src/country_mapping.py`, `src/tracking.py`, `data/reference/manual_country_review.csv`, `reports/cleaning_changelog.csv`, `reports/fuzzy_match_review.csv`, `data/rejected/`, `tests/test_cleaning.py`, `tests/test_raw_and_mapping.py` |
| 5 | Dates & transformation lead | مصطفي وحيد عمر (931230311) | `src/dates.py`, `src/transform.py`, `src/analysis.py`, `src/visualization.py`, `reports/figures/`, `reports/visualization_notes.md`, `reports/analysis_summary.md`, `tests/test_dates.py` |
| 6 | Validation & publishing lead | منة الله شريف عبدالفتاح عبدالرحمن (931230326) | `src/validation.py`, `src/pipeline.py`, `src/publish.py`, `src/reports.py`, `src/trace.py`, `src/config.py`, `src/logging_setup.py`, `main.py`, `ingest.py`, `config.yaml`, `schedule.md`, `README.md`, `data/final/`, `reports/validation_report.md`, `tests/test_validation.py` |

Roles follow the ID order of the cover sheet (`docs/DSC412_Cover_Sheet_Project21.pdf`). Defense preparation for all members:
`docs/defense_preparation.md`, `docs/pipeline_guide.md`; audit: `docs/requirements_traceability_matrix.md`, `docs/test_execution_summary.md`.
