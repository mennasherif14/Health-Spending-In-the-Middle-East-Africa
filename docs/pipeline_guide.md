# Pipeline guide - read this even if your part is elsewhere

Every member is questioned on their own part **and** must understand the whole pipeline. This page follows one value from
the internet to the final CSV, then lists each stage with its file, input, output and the one thing to remember.

Want to see every stage run with its output? Open `notebooks/pipeline_walkthrough.ipynb`.

## Two commands, two worlds

```
ONLINE  (optional, once)           OFFLINE  (default, every time, at the defense)
python ingest.py                   python main.py
  World Bank zips  ─┐                verify hashes ─ load ─ profile ─ transform ─ clean
  WHO API pages    ─┼─► data/raw/ ─►   ─ integrate ─ analyze ─ validate ─ visualize ─ publish
  Wikipedia HTML   ─┘   + MANIFEST                                         │
                                                         data/final/, reports/, figures
```
`main.py` never downloads: a socket guard (`OfflineGuard` in `src/pipeline.py`) makes any network call fail.

## Follow one value: Egypt, health spending per person, 2023

1. **Ingestion** - `ingest_who.fetch_indicator` asks
   `GHED_CHE_pc_US_SHA2011?$filter=TimeDim ge 2000 and TimeDim le 2023&$orderby=Id&$top=1000&$skip=3000` and saves page 4
   unchanged as `data/raw/who/who_GHED_CHE_pc_US_SHA2011_20261211_p004.json`. The record is
   `{"Id": 8007037, "SpatialDim": "EGY", "TimeDim": 2023, "Value": "141.41", "NumericValue": 141.41111755, "Date": "2025-12-05T13:23:08.677+01:00", ...}`.
   The file's SHA-256 goes into `MANIFEST.csv`. The same value also arrives from the World Bank zip
   `wb_SH.XPD.CHEX.PC.CD_20261211.zip`, CSV line 73, column "2023".
2. **Verify** - `manifest.verify_manifest` re-hashes the file; a changed byte stops the pipeline.
3. **Transform** - `transform.reshape_who` renames `SpatialDim -> iso3`, `TimeDim -> year`, converts `Date` to UTC
   (`2025-12-05T12:23:08.677Z`), checks that `"141.41"` matches `141.41111755`. The WB file is melted from 70 columns to
   one row per year (`reshape_wb`).
4. **Clean** - `cleaning.clean_who` keeps it: it is a COUNTRY record, no sex/wealth sub-group, EGY is in scope, value valid,
   no duplicate. (A REGION record or a WEALTHQUINTILE_WQ1 record would go to `data/rejected/rejected_who.csv` with a reason.)
5. **Integrate** - `integration.to_country_year` makes one row per (iso3, year); `merge_checked` joins WB and WHO on
   (EGY, 2023) after checking the keys are unique; `compare_sources` finds WB = WHO (0 % difference);
   `choose_preferred` sets `che_pc_usd = 141.41`, `che_pc_usd_source = WHO`,
   `che_pc_usd_raw_ref = who:GHED_CHE_pc_US_SHA2011:Id=8007037:who_..._p004.json`; the gap rule has nothing to fill.
6. **Analyze** - `add_constant_dollars`: 2023 is the base year, so `che_pc_const_usd_2023 = 141.41`; for 2013 the value is
   multiplied by deflator(2023)/deflator(2013).
7. **Validate** - 16 checks (non-negative, unique key, traceable...).
8. **Visualize / publish** - the value is the last point of Egypt's line in Figure 1 and a row of
   `data/final/health_indicators_by_country_year.csv`. `python main.py --trace EGY 2023` prints all of the above.

## Stage by stage

| stage | file(s) | input -> output | remember |
|---|---|---|---|
| ingest (online) | `ingest.py`, `src/ingest_worldbank.py`, `src/ingest_who.py`, `src/ingest_wikipedia.py`, `src/http_client.py`, `src/manifest.py` | internet -> `data/raw/` + `MANIFEST.csv` | timeouts, 5 retries with back-off, `Retry-After`; WHO paging checked against `@odata.count`; robots.txt, User-Agent, >= 1 s delay, cache; raw never overwritten (dated names) |
| verify | `src/manifest.py` | raw files -> PASS/stop | SHA-256 streamed in 1 MB blocks |
| load | `src/read_raw.py` | raw -> DataFrames | header line found by "Country Name"; tables found by section heading; newest snapshot in the manifest is used |
| profile | `src/profiling.py` | raw DataFrames -> `reports/data_quality_report.md` | real counts: rows, dtypes, missing %, duplicates, categories, statistics |
| transform | `src/transform.py`, `src/dates.py`, `src/text_features.py` | wide -> long | `melt` 266x70 -> 17,556 rows; explicit date formats -> UTC; year from `TimeDim` |
| clean | `src/cleaning.py`, `src/country_mapping.py`, `src/tracking.py` | long -> clean long + `data/rejected/` + change log | every drop has a reason (C1-C5, W1-W8, K1-K9); aggregates via empty Region; BTSX + wealth TOTL; fuzzy 0.90 / 0.75 + manual review |
| integrate | `src/integration.py` (+ `cleaning.apply_gap_rule`) | WB + WHO + Wikipedia -> panel | key checks, `validate="one_to_one"`, `indicator=True` counts; >10 % flags; preferred source; gaps <= 3 years only |
| analyze | `src/analysis.py`, `integration.add_constant_dollars` | panel -> constant $, 10-year change, trends | US GDP deflator; missing never 0; interpolated end points not used for the 10-year change |
| validate | `src/validation.py` | final -> `reports/validation_report.md` | 16 executed checks; `tests/test_validation.py` proves they fail on bad data |
| visualize | `src/visualization.py` | panel -> 6 PNGs | pandas `.plot`, titles, units, sorted bars, no pies, numbers from data |
| publish | `src/publish.py`, `src/reports.py` | -> `data/final/`, `reports/*.md` | data dictionary, mapping table, reconciliation, xlsx via openpyxl |

## Key numbers to know (2026-12-11 snapshot)

* 71 raw files; World Bank 7 zips, WHO 61 pages + country list, Wikipedia page + robots.txt.
* Scope: 68 countries (WB MENA + Sub-Saharan Africa minus AFG, PAK, MLT), years 2000-2023.
* Records: WB 53,575 = 43,955 rejected + 9,620 kept; WHO 59,313 = 51,282 + 8,031; Wikipedia 192 = 124 + 68.
* Final: 1,632 rows x 40 columns; main merge 1,632 matched, 0 one-sided; 0 cells interpolated; 43 leading gaps.
* WB vs WHO > 10 %: 52 country-years (Togo spending 4; life expectancy 48 in 6 countries).
* 16/16 validation checks pass; 60/60 unit tests pass.

## Files you should be able to open in 10 seconds

`config.yaml` · `data/raw/MANIFEST.csv` · `reports/cleaning_changelog.csv` · `data/rejected/*.csv` ·
`reports/fuzzy_match_review.csv` · `data/reference/manual_country_review.csv` · `data/final/data_dictionary.csv` ·
`reports/integration_report.md` · `reports/source_comparison_report.md` · `reports/validation_report.md` · `logs/pipeline.log`
