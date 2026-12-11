# Requirements traceability matrix

Audit date 2026-12-11. "Verification" says how the requirement was tested; "Result" is what the test showed.
Status: PASS = implemented and tested; FAIL = not met; NOT VERIFIED = cannot be tested by us / needs the team or instructor.
Fresh-copy test = the submission folder copied without any generated output, a new virtual environment created from
`requirements.txt`, and `python main.py` run inside a network namespace with no network (`unshare -n`).

## A. Common submission skeleton (PDF p.1)

| # | Requirement | Implementation | Verification | Result | Status |
|---|---|---|---|---|---|
| A1 | `README.md` with the 8 template sections in order | `README.md` | read against template | sections 1-8 present, in order, numbers from the run | PASS |
| A2 | `requirements.txt`, pinned versions | `requirements.txt` | `pip install -r requirements.txt` in a new venv | installed pandas 3.0.5, matplotlib 3.11.2 ...; pipeline ran in that venv | PASS |
| A3 | `config.yaml`: paths, API addresses, date ranges, retry/timeout, thresholds | `config.yaml`, `src/config.py` | changed 6 settings and re-ran (section F) | each change took effect | PASS |
| A4 | `data/raw/` untouched dated snapshots | `data/raw/{worldbank,who,html_cache}/*_20261211.*` | hash check every run; tamper test | 71/71 hashes match; appending 1 byte stops the run with exit 1 | PASS |
| A5 | `MANIFEST.csv`: file, source_url, retrieved_at_utc, sha256, rows, notes | `src/manifest.py` | header inspected; 2 random files re-hashed with `sha256sum` | exact columns; both MATCH | PASS |
| A6 | `data/interim/` per-source cleaned files | `src/publish.py::write_outputs` | listed after fresh run | WB, WHO, Wikipedia clean files + comparisons, imputation log, reconciliation | PASS |
| A7 | `data/rejected/` with `reject_reason` | `src/tracking.py::Rejects`, `src/cleaning.py` | validation check 14 | 95,361 rejected records, all with a reason (+ `reject_step`) | PASS |
| A8 | `data/final/` dataset + `data_dictionary.csv` | `src/publish.py` | opened; dictionary has 40/40 columns | 1,632 x 40 CSV + XLSX (openpyxl) + dictionary with unit, allowed values, missing meaning | PASS |
| A9 | `reports/source_evaluation.md` (reliability, readability, cleanliness, longevity) | `src/reports.py::source_evaluation` | read | all 4 criteria per source, measured findings | PASS |
| A10 | `reports/data_quality_report.md` (missingness, duplicates, ranges, plots) | `src/profiling.py`, `src/reports.py::data_quality` | read | real counts for 12 raw tables + final; links to fig 4/5 | PASS |
| A11 | `reports/cleaning_changelog.csv` (step, column, rule, rows_affected, before/after example) | `src/tracking.py::ChangeLog` | header + rows inspected | 58 entries; columns step, stage, source, column, rule, rows_affected, before_example, after_example | PASS |
| A12 | `reports/integration_report.md` (keys, cardinality, match counts, rows before/after) | `src/reports.py::integration_report` | read | both merges: key checks, one_to_one, counts before/after | PASS |
| A13 | `reports/validation_report.md` (name, passed, failing_rows) | `src/validation.py`, `src/reports.py` | read | 16 checks with PASS/FAIL, failing_rows, example | PASS |
| A14 | `reports/visualization_notes.md` (1-2 sentence finding per figure) | `src/reports.py::visualization_notes` | read | 6 findings, numbers computed from data | PASS |
| A15 | `reports/figures/` saved by the pipeline | `src/visualization.py` | fresh run | 6 PNGs regenerated | PASS |
| A16 | `src/` one module per stage + `pipeline.py` | `src/*.py` (23 modules) | listing | pipeline.py orchestrates 10 stages | PASS |
| A17 | `notebooks/` exploration only | `notebooks/exploration.ipynb` | cells executed; `grep notebook src/` | runs; pipeline does not import it | PASS |
| A18 | `logs/pipeline.log`, UTC timestamps | `src/logging_setup.py` (`converter = time.gmtime`) | log inspected | e.g. `2026-12-11T18:43:40Z | ERROR | pipeline | RAW FILE CHANGED ...` | PASS |
| A19 | `schedule.md` cron/Task Scheduler + retry plan | `schedule.md` | read | quarterly cron in UTC, Task Scheduler, 4-level retry plan | PASS |

## B. Verification rules (PDF p.2)

| # | Requirement | Implementation | Verification | Result | Status |
|---|---|---|---|---|---|
| B1 | Raw is sacred - hashes checked | `pipeline.stage_verify` | tamper test | changed file detected, run stopped | PASS |
| B2 | Live re-run offline with one command; row count/columns match README | `main.py`, `OfflineGuard` | fresh-copy test without network | exit 0, 1,632 x 40 (= README); final CSV byte-identical to the original run (SHA-256 9c4402dc...) | PASS |
| B3 | Download step on a 10-record sample | `python ingest.py --sample 10` | run online | 10 records per WHO indicator in `data/sample_download/`; raw and manifest untouched | PASS |
| B4 | 3 random final rows traceable to raw records + change-log steps | `src/trace.py`, `*_raw_ref` columns | `--trace-random 3 --seed 2026` | ZAF 2019, GIN 2003, ARE 2001 traced to WB CSV line/column and WHO record Id (`docs/trace_examples_seed2026.txt`) | PASS |
| B5 | Rejected is not deleted; raw = final + rejected | `publish.reconciliation`, checks 12-13 | validation | WB 53,575 = 43,955 + 9,620; WHO 59,313 = 51,282 + 8,031; Wiki 192 = 124 + 68 | PASS |
| B6 | Personal twist parameter from instructor | `config.yaml -> project.personal_twist`, `scope.*`, `years.*`, `docs/personal_twist_guide.md` | 4 kinds of twist run offline (years 2010-2020, MENA only, low income, other focus country) | all ran, 16/16 checks each; real parameter is given only at the discussion | NOT VERIFIED |
| B7 | Git history from all 6 members | GitHub repository mennasherif14/Health-Spending-In-the-Middle-East-Africa | `git log` | 10 stage-by-stage commits from one account (2026-12-11); commits by the other 5 members must be made by them - none were faked | NOT VERIFIED |
| B8 | Dead-source policy documented | `reports/source_evaluation.md`, `schedule.md` | read | all 3 sources live on 2026-12-11; WHO PPP indicator empty -> documented and replaced by WB PPP | PASS |
| B9 | Ethics: robots.txt, User-Agent with contact, >= 1 s, download once, cache | `src/ingest_wikipedia.py` | code review + second `ingest.py` run | robots checked; UA with contact e-mail in config; 1.5 s delay; 2nd run: "using cached page - live site NOT contacted" | PASS |

## C. Grading items (PDF p.2)

| # | Requirement | Implementation | Verification | Result | Status |
|---|---|---|---|---|---|
| C1 | All 3 sources fetched by code from public links | `ingest.py` | ran on 2026-12-11 | 71 files downloaded by code | PASS |
| C2 | API retries and timeouts | `src/http_client.py` | code review; 429 met on Wikipedia | urllib3 `Retry` (5, back-off, 429/5xx, Retry-After) + (10 s, 30 s) timeout | PASS |
| C3 | API pagination | `ingest_who.fetch_indicator` | record count vs `@odata.count` | 61 pages; every indicator count matched | PASS |
| C4 | Quality report with real numbers | `data_quality_report.md` | read | measured values only | PASS |
| C5 | Written missing-value policy | `src/cleaning.py` docstring, README decision 5 | unit tests `test_cleaning.py` | 5 gap-rule tests: 3-year gap filled, 4-year not, no extrapolation, setting honoured, run detection | PASS |
| C6 | Reviewed fuzzy matches | `country_mapping.match_names`, `manual_country_review.csv`, `fuzzy_match_review.csv` | test + file | 6 reviewed decisions (2 wrong candidates corrected); 0 pending | PASS |
| C7 | Change log and rejected rows that reconcile | see A7, A11, B5 | checks 12-14 | PASS | PASS |
| C8 | Explicit date formats -> UTC, invalid dates logged | `src/dates.py` | `tests/test_dates.py` (6 tests) | real data: 0 invalid of 59,313 records; synthetic invalid date logged | PASS |
| C9 | Tidy reshaping | `transform.reshape_wb`, `integration.to_country_year` | integration report | 266x70 -> 17,556 long -> 1,632 country-years | PASS |
| C10 | Tested text and pattern features | `src/text_features.py` | `tests/test_text_features.py` (31 tests) | footnotes, numbers, WHO value intervals, units, name normalisation | PASS |
| C11 | Every merge checks cardinality and match counts, rows before/after | `integration.merge_checked` | report + check 10 | 2 merges, both `one_to_one`, counts logged | PASS |
| C12 | >= 8 validation checks with pass/fail report | `src/validation.py` | `tests/test_validation.py` negative controls | 16 checks, 16 PASS; each tested to FAIL on bad data (10 tests) | PASS |
| C13 | >= 6 pandas figures made by the pipeline, with notes | `src/visualization.py` | fresh run + visual inspection | 6 figures, pandas `.plot`, titles, units, sorted bars, no pie | PASS |
| C14 | One-command run from a fresh copy | `main.py` | fresh-copy test | PASS | PASS |
| C15 | Logging, config, README, data dictionary | A2, A3, A8, A18 | - | PASS | PASS |

## D. Project 21 specific (PDF p.4)

| # | Requirement | Implementation | Verification | Result | Status |
|---|---|---|---|---|---|
| D1 | Read WB file skipping metadata lines; keep health indicators | `read_raw.find_header_line`, config indicators | `test_real_wb_file_header_and_reshape_shape`, `test_reading_without_skip_fails` | header line 5 found; reading without skip raises ParserError | PASS |
| D2 | Query WHO API per indicator, save each response | `ingest_who.fetch_indicator` | manifest | 5 indicators, each page saved | PASS |
| D3 | WHO table only, record why OECD not used | `read_raw.parse_wikipedia_tables` | source evaluation | reasons documented; OECD table saved as NOT_USED | PASS |
| D4 | Reshape years to rows, then indicators to columns | `transform.reshape_wb`, `integration.to_country_year` | integration report | shapes reported | PASS |
| D5 | Remove regional totals | `cleaning.clean_wb` C1, `clean_who` W1 | rejected files | 9,414 WB aggregate records, 5,112 WHO aggregate records rejected | PASS |
| D6 | Map names to standard codes | `country_mapping.py` | mapping table | `data/final/country_code_mapping.csv` (217 countries, WB/WHO/Wikipedia names) | PASS |
| D7 | Gap rule: no filling across more than 3 years | `cleaning.apply_gap_rule` | check 8 + unit tests | 0 interior gaps in this vintage, 0 cells filled; rule proven by tests | PASS |
| D8 | Join WB and WHO by country and year | `integration.merge_checked` | report | 1,632 matched | PASS |
| D9 | Compare both with Wikipedia | `integration.add_wikipedia` | source comparison report | 68 countries; max 0.93 % vs WB PPP (WHO API has no PPP - documented) | PASS |
| D10 | Flag differences above 10 % | `integration.compare_sources` | report; `wb_who_diff_gt10pct` | 52 country-years flagged | PASS |
| D11 | Spending per person in constant dollars | `integration.add_constant_dollars` | trace EGY 2013 change log A1 | `che_pc_const_usd_2023` via US GDP deflator | PASS |
| D12 | 10-year change | `analysis.ten_year_change` | `ten_year_change_constant_usd.csv` | 67 countries, SSD unavailable (reason given) | PASS |
| D13 | Validation: shares 0-100, spending not negative, unique country-year | checks 2, 4, 5 | report | PASS | PASS |
| D14 | Fig. Egypt + 5 neighbours line | `fig1_egypt_neighbours` | image inspected | LBY, SDN, ISR, PSE, SAU | PASS |
| D15 | Fig. life expectancy vs spending, log scale scatter | `fig2_scatter_log` | image inspected | log x, 68 countries 2023 | PASS |
| D16 | Fig. government share latest year horizontal bars | `fig3_gov_share` | image inspected | 2023, sorted, 68 bars | PASS |
| D17 | Fig. missing share before/after horizontal bars | `fig4_missing` | image inspected | 6 indicators | PASS |
| D18 | Fig. main numeric column before/after (hist/box) | `fig5_main_column` | image inspected | box plot, log y | PASS |
| D19 | Fig. matched vs one-source rows bar chart | `fig6_merge` | image inspected | stacked bars per indicator + row totals | PASS |
| D20 | Deliverables: mapping table, dataset by country-year, source comparison report | `data/final/`, `reports/source_comparison_report.md` | listing | present | PASS |
| D21 | Defense questions 1-6 prepared | `docs/defense_preparation.md` | read | each with file/function, code, reasoning, follow-ups | PASS |

## E. Team / instructor items still open

| Item | Owner | Action |
|---|---|---|
| Personal twist parameter | instructor (at the discussion) -> team | follow `docs/personal_twist_guide.md`; copy numbers from `reports/run_summary.md` into the README |
| Git history | all 6 members | each member commits the files they own (README section 8) |
| Attendance signatures | all 6 members | sign the printed cover sheet `docs/DSC412_Cover_Sheet_Project21.pdf` by hand |

## F. Setting changes tested (re-run one stage from saved data)

| change | command | observed |
|---|---|---|
| `max_gap_years: 1` | `--from-stage clean` | run OK; change log C7 shows "<= 1 years" |
| `fuzzy_auto_accept: 0.95` | `--from-stage clean` | Syria (0.909) and Vietnam (0.933) go to review; 2 rows rejected `fuzzy_match_pending_review` |
| `disagreement_threshold_pct: 5` | `--from-stage integrate` | 256 flagged pairs (52 at 10 %) |
| `exclude_iso3: []` | `--from-stage clean` | 71 countries, 1,704 rows (bug found and fixed: scope is now recomputed in the cleaning stage) |
| years 2010-2020 (twist) | `--from-stage clean` | 748 rows, 16/16 (bug found and fixed: Wikipedia rows outside the window are now rejected) |
| `regions: [MENA]` (twist) | `--from-stage clean` | 480 rows, 20 countries, 16/16 |
| `income_groups: ["Low income"]` (twist) | `--from-stage clean` | 552 rows, 23 countries, 16/16 |
| focus Morocco (twist) | `--from-stage visualize` | Figure 1 and note regenerated for Morocco |
| `constant_dollar_base_year: 2015` | `--from-stage analyze` | column `che_pc_const_usd_2015` |
| raw byte appended | `python main.py` | stopped, exit 1, "RAW FILE CHANGED" |
