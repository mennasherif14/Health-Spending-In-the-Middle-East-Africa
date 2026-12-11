# Integration report

Generated 2026-12-11 19:27 UTC by `src/integration.py`.

## 1. Reshaping before the merge (`src/transform.py`)

World Bank files are wide (one column per year). `pandas.melt` turns them into one row per entity-indicator-year:

| indicator | wide_shape | year_columns | long_shape | non_null_values |
|---|---|---|---|---|
| che_pc_usd | (266, 70) | 66 | (17556, 10) | 5713 |
| che_pc_ppp | (266, 70) | 66 | (17556, 10) | 5715 |
| gghe_share_che | (266, 70) | 66 | (17556, 10) | 5699 |
| che_gdp_pct | (266, 70) | 66 | (17556, 10) | 5716 |
| life_expectancy | (266, 70) | 66 | (17556, 10) | 17191 |
| under5_mortality | (266, 70) | 66 | (17556, 10) | 13541 |
| deflator | (266, 70) | 66 | (17556, 10) | 11582 |

After cleaning, the long tables are pivoted so that each indicator becomes a column
(`integration.to_country_year`): World Bank 1632 rows x 14 columns,
WHO 1632 rows x 12 columns, one row per (iso3, year).

## 2. Main merge: World Bank x WHO on (iso3, year), outer join, `validate="one_to_one"`

Key checks before merging:

| check | World Bank | WHO |
|---|---|---|
| rows | 1632 | 1632 |
| unique (iso3, year) | 1632 | 1632 |
| duplicate keys | 0 | 0 |
| null keys | 0 | 0 |
| iso3 dtype / year dtype | str / int64 | str / int64 |
| countries | 68 | 68 |
| years | 2000-2023 | 2000-2023 |

Cardinality: one-to-one (both sides unique) - confirmed by pandas `validate`.
ISO3 codes only in World Bank: none; only in WHO: none.

| | rows |
|---|---|
| before: World Bank | 1632 |
| before: WHO | 1632 |
| after (outer) | 1632 |
| matched (both) | 1632 |
| World Bank only | 0 |
| WHO only | 0 |

WB-only / WHO-only rows: 0 / 0 (life expectancy and under-5 mortality are complete in both sources
for the in-scope countries, so almost every country-year exists on both sides). Matching per indicator (values present inside the matched rows):

| index | matched (WB and WHO) | World Bank only | WHO only | missing in both |
|---|---|---|---|---|
| che_pc_usd | 1589 | 0 | 0 | 43 |
| che_pc_ppp | 0 | 1589 | 0 | 43 |
| gghe_share_che | 1589 | 0 | 0 | 43 |
| che_gdp_pct | 1589 | 0 | 0 | 43 |
| life_expectancy | 1632 | 0 | 0 | 0 |
| under5_mortality | 1632 | 0 | 0 | 0 |

PPP spending exists only in the World Bank (the WHO API returns no PPP records).

## 3. Second merge: panel x Wikipedia on (iso3, year), left join, `validate="one_to_one"`

| | rows |
|---|---|
| before: panel | 1632 |
| before: Wikipedia (cleaned, in scope) | 68 |
| after (left join) | 1632 |
| panel rows with a Wikipedia value | 68 |
| Wikipedia rows without a panel row | 0  |

## 4. Row-count reconciliation (raw = rejected + kept; every kept record is a final cell)

A *record* is one non-empty value: a non-empty year cell in a World Bank file, one JSON object from the
WHO API, one table row on Wikipedia. Empty World Bank cells are missing values, not records.

| source | indicator | raw_file_rows | raw_records | rejected_records | kept_records | kept_records_in_final |
|---|---|---|---|---|---|---|
| WB | che_pc_usd | 266 | 5713 | 4124 | 1589 | 1589 |
| WB | che_pc_ppp | 266 | 5715 | 4126 | 1589 | 1589 |
| WB | gghe_share_che | 266 | 5699 | 4110 | 1589 | 1589 |
| WB | che_gdp_pct | 266 | 5716 | 4127 | 1589 | 1589 |
| WB | life_expectancy | 266 | 17191 | 15559 | 1632 | 1632 |
| WB | under5_mortality | 266 | 13541 | 11909 | 1632 | 1632 |
| WHO | che_pc_usd | 4849 | 4849 | 3260 | 1589 | 1589 |
| WHO | gghe_share_che | 4852 | 4852 | 3263 | 1589 | 1589 |
| WHO | che_gdp_pct | 4852 | 4852 | 3263 | 1589 | 1589 |
| WHO | life_expectancy | 14112 | 14112 | 12480 | 1632 | 1632 |
| WHO | under5_mortality | 30648 | 30648 | 29016 | 1632 | 1632 |
| Wikipedia | che_pc_ppp | 192 | 192 | 124 | 68 | 68 |

Rejected records by reason:

| source | reason | records |
|---|---|---|
| WB | out_of_scope_region | 28578 |
| WB | regional_or_income_aggregate | 9414 |
| WB | outside_year_window | 5293 |
| WB | excluded_by_config | 670 |
| WHO | sex_specific_record | 18480 |
| WHO | out_of_scope_region | 14376 |
| WHO | subgroup_record_Dim3 | 12720 |
| WHO | non_country_aggregate | 5112 |
| WHO | excluded_by_config | 354 |
| WHO | country_code_not_in_world_bank | 240 |
| Wikipedia | out_of_scope_region | 121 |
| Wikipedia | excluded_by_config | 3 |

The final dataset has **1632 rows** (68 countries x 24 years); each row combines
up to 6 World Bank values, 5 WHO values and (for the Wikipedia year) one Wikipedia value. The US GDP deflator file is a
reference series: 66 US values used, other rows not used (not counted as panel records).

## 5. Traceability
Each final value carries `<column>_source` (WHO / WB / interpolated) and `<column>_raw_ref`, e.g.
`who:GHED_CHE_pc_US_SHA2011:Id=4436592:who_GHED_CHE_pc_US_SHA2011_20261211_p002.json` or `wb:SP.DYN.LE00.IN:wb_SP.DYN.LE00.IN_20261211.zip:line=10:col=2000`.
`python main.py --trace EGY 2015` prints the raw record behind every value of that row.
