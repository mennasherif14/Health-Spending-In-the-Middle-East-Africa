# Run summary (numbers for the README)

Generated 2026-12-11 19:27 UTC. Settings: years 2000-2023, scope ['Middle East & North Africa', 'Sub-Saharan Africa'] minus
['AFG', 'PAK', 'MLT'] plus [], max_gap_years 3,
personal_twist = None.

* Final dataset: **1,632 rows x 40 columns**, 68 countries, years 2000-2023
* Main merge: 1,632 rows = 1,632 matched + 0 WB only + 0 WHO only
* Interpolated cells: 0; WB vs WHO pairs above 10 %: 52
* Validation: 16 / 16 checks passed

## Row counts (README section 4)

| source | raw_file_rows | raw_records | rejected_records | kept_records | kept_records_in_final | main rejection reasons |
|---|---|---|---|---|---|---|
| WB | 1596 | 53575 | 43955 | 9620 | 9620 | out_of_scope_region 28,578, regional_or_income_aggregate 9,414, outside_year_window 5,293, excluded_by_config 670 |
| WHO | 59313 | 59313 | 51282 | 8031 | 8031 | sex_specific_record 18,480, out_of_scope_region 14,376, subgroup_record_Dim3 12,720, non_country_aggregate 5,112, excluded_by_config 354, country_code_not_in_world_bank 240 |
| Wikipedia | 192 | 192 | 124 | 68 | 68 | out_of_scope_region 121, excluded_by_config 3 |
