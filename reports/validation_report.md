# Validation report

Generated 2026-12-11 19:27 UTC by `src/validation.py` (`run_checks`). Every check below was executed on the
final dataset or on the pipeline's bookkeeping in this run.

**16 of 16 checks passed, 0 failed.**

| check | rule | result | failing_rows | example |
|---|---|---|---|---|
| raw_hashes_match_manifest | SHA-256 of every raw file == MANIFEST.csv | PASS | 0 |  |
| unique_country_year | no duplicate (iso3, year) in final dataset | PASS | 0 |  |
| valid_iso3_in_scope | iso3 is 3 capital letters and an in-scope country of the mapping table | PASS | 0 |  |
| spending_not_negative | all spending columns >= 0 (missing allowed) | PASS | 0 |  |
| shares_between_0_and_100 | gghe_share_che and che_gdp_pct within [0, 100] | PASS | 0 |  |
| year_in_window | year is an integer in 2000-2023 | PASS | 0 |  |
| outcomes_plausible | life expectancy 10-100 years; under-5 mortality 0-1000 per 1,000 | PASS | 0 |  |
| gap_fill_max_3_years_interior_only | every interpolated cell lies strictly inside a gap of <= 3 years | PASS | 0 |  |
| every_value_has_source_flag | each non-missing value has a source flag; filled cells flagged 'interpolated' | PASS | 0 |  |
| merge_keys_one_to_one | every merge had unique keys on both sides and both+left_only+right_only = rows | PASS | 0 |  |
| no_duplicate_rows | no fully identical rows in the final dataset | PASS | 0 |  |
| row_count_reconciliation | raw records = rejected records + kept records, for every source and indicator | PASS | 0 |  |
| kept_records_reach_final | every kept (non-rejected) record appears as a final cell | PASS | 0 |  |
| rejected_rows_have_reason | every rejected row has a non-empty reject_reason | PASS | 0 |  |
| dtype_consistency | iso3 text, year int64, numeric columns float64 (wrong: []) | PASS | 0 |  |
| every_value_traceable | each non-missing value has a raw_ref pointing to its raw record or interpolation | PASS | 0 |  |
