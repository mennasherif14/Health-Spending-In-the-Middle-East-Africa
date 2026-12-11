# Test execution summary (2026-12-11, UTC)

Environment: Linux, Python 3.13, packages from `requirements.txt` (fresh virtual environment).

| # | test | command | result |
|---|---|---|---|
| 1 | Online ingestion of all 3 sources | `python ingest.py` | 71 raw files + manifest; WHO record counts = `@odata.count` for all 5 indicators; Wikipedia answered HTTP 429 on a first manual try, then 200 |
| 2 | Second ingestion run (cache / no re-download) | `python ingest.py` | 0 new files; "using cached page - live site NOT contacted" |
| 3 | 10-record sample download | `python ingest.py --sample 10` | 10 records per WHO indicator in `data/sample_download/` (deleted afterwards); raw untouched |
| 4 | Offline pipeline, fresh copy, no network | `unshare -n python main.py` in a copy without generated files | exit 0 in about 15 s; 1,632 rows x 40 columns; all output CSVs byte-identical to the development run |
| 5 | Unit tests | `python -m pytest -q` | **60 passed** (text 31, validation negative controls 10, raw/mapping 7, cleaning 6, dates 6) |
| 6 | Validation checks | part of `python main.py` | **16 / 16 PASS** (`reports/validation_report.md`) |
| 7 | Raw-file tamper test | append 1 byte to a raw zip, run `main.py` | stopped with exit 1, "RAW FILE CHANGED ... hash mismatch" |
| 8 | Hash spot check (as at the defense) | `sha256sum` of 2 random raw files vs MANIFEST | both MATCH |
| 9 | Trace 3 random final rows | `python main.py --trace-random 3 --seed 2026` | ZAF 2019, GIN 2003, ARE 2001 traced to raw WB CSV lines/columns and WHO record Ids (`docs/trace_examples_seed2026.txt`) |
| 10 | Re-run single stages after setting changes | `python main.py --from-stage clean/integrate/analyze` | 5 settings tested (see traceability matrix section F); one bug found (scope change ignored when re-running from `clean`) and fixed, then re-tested: 71 countries / 1,704 rows |
| 10b | Personal-twist rehearsal | 4 kinds of twist via `config.yaml` (see `docs/personal_twist_guide.md`) | all ran offline with 16/16 checks; two report texts that named fixed countries were made data-driven, and Wikipedia rows outside a narrower year window are now rejected (found by check 13) |
| 11 | Figures | visual inspection of the 6 PNGs | titles, axis units, sorted categories, legends; no overlap after two layout fixes (Fig. 3 median label, Fig. 6 legend) |

Defects found during testing and fixed before delivery
1. Under-5 mortality had 6 WHO records per country-year (wealth quintiles in `Dim3`); "keep first" would have kept an arbitrary
   quintile -> explicit `WEALTHQUINTILE_TOTL` filter (step W2b) and a warning when duplicates carry different values.
2. Life-expectancy lower bound 20 rejected 2 published UN WPP values for the Central African Republic -> bound set to 10,
   values kept and listed as outliers.
3. `iso3` dtype differed between sources (`string` vs `str`) -> merge refused; both standardised to `str`.
4. Footnote regex removed `[2023]` -> limited to 1-3 digit marks (caught by a unit test).
5. Scope change not applied with `--from-stage clean` -> scope recomputed in the cleaning stage.
6. GHED PPP indicator returned 0 records -> PPP taken from the World Bank and documented.
7. A narrower year window left the Wikipedia 2023 rows without a final cell (validation check 13 FAILED) -> rejected as `outside_year_window`.

Not tested / open: the real personal-twist parameter (given at the discussion), commits from the other 5 members, Windows run
(paths use `pathlib`, so it should work, but it was not executed on Windows).
