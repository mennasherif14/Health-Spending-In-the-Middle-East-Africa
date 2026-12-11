# Data quality report

Generated 2026-12-11 19:27 UTC by `src/profiling.py` / `src/reports.py`. All figures are measured on the raw snapshots (before cleaning) and on the final dataset (after cleaning).

## 1. Raw sources (before cleaning)

### World Bank SH.XPD.CHEX.PC.CD (che_pc_usd) - raw wide file

- Rows x columns: **266 x 70** (4 id columns + 1960-2025 (66) year columns)
- Metadata lines skipped above the header: 4
- Unit: Current health expenditure per capita (current US$); producer: Global Health Expenditure Database, updated December 12th, 2025, World Health Or
- Data types: {'float64': 66, 'str': 4}
- Duplicate Country Code rows: 0; fully duplicated rows: 0
- Unique entity codes: 266 of which aggregates (no Region): 49
- Year cells: 17,556; empty: 11,843 (67.46 %)
- Year columns that are completely empty: 1960, 1961, 1962, 1963, 1964, 1965, 1966, 1967, 1968, 1969, 1970, 1971, 1972, 1973, 1974, 1975, 1976, 1977, 1978, 1979, 1980, 1981, 1982, 1983, 1984, 1985, 1986, 1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999, 2025
- Negative values (invalid): 0
- Value statistics (all non-empty cells): count=5713.0, mean=972.776, std=1758.218, min=4.176, 25%=64.678, 50%=253.633, 75%=841.249, max=13473.193

### World Bank SH.XPD.CHEX.PP.CD (che_pc_ppp) - raw wide file

- Rows x columns: **266 x 70** (4 id columns + 1960-2025 (66) year columns)
- Metadata lines skipped above the header: 4
- Unit: Current health expenditure per capita, PPP (current international $); producer: Global Health Expenditure Database, updated December 12th, 2025, World Health Or
- Data types: {'float64': 66, 'str': 4}
- Duplicate Country Code rows: 0; fully duplicated rows: 0
- Unique entity codes: 266 of which aggregates (no Region): 49
- Year cells: 17,556; empty: 11,841 (67.45 %)
- Year columns that are completely empty: 1960, 1961, 1962, 1963, 1964, 1965, 1966, 1967, 1968, 1969, 1970, 1971, 1972, 1973, 1974, 1975, 1976, 1977, 1978, 1979, 1980, 1981, 1982, 1983, 1984, 1985, 1986, 1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999, 2025
- Negative values (invalid): 0
- Value statistics (all non-empty cells): count=5715.0, mean=1250.314, std=1732.802, min=6.106, 25%=174.553, 50%=553.071, 75%=1507.484, max=13473.193

### World Bank SH.XPD.GHED.CH.ZS (gghe_share_che) - raw wide file

- Rows x columns: **266 x 70** (4 id columns + 1960-2025 (66) year columns)
- Metadata lines skipped above the header: 4
- Unit: Domestic general government health expenditure (% of current health expenditure); producer: Global Health Expenditure Database, updated December 12th, 2025, World Health Or
- Data types: {'float64': 66, 'str': 4}
- Duplicate Country Code rows: 0; fully duplicated rows: 0
- Unique entity codes: 266 of which aggregates (no Region): 49
- Year cells: 17,556; empty: 11,857 (67.54 %)
- Year columns that are completely empty: 1960, 1961, 1962, 1963, 1964, 1965, 1966, 1967, 1968, 1969, 1970, 1971, 1972, 1973, 1974, 1975, 1976, 1977, 1978, 1979, 1980, 1981, 1982, 1983, 1984, 1985, 1986, 1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999, 2025
- Negative values (invalid): 0
- Value statistics (all non-empty cells): count=5699.0, mean=50.069, std=21.052, min=0.786, 25%=33.686, 50%=51.235, 75%=67.405, max=99.877

### World Bank SH.XPD.CHEX.GD.ZS (che_gdp_pct) - raw wide file

- Rows x columns: **266 x 70** (4 id columns + 1960-2025 (66) year columns)
- Metadata lines skipped above the header: 4
- Unit: Current health expenditure (% of GDP); producer: Global Health Expenditure Database, updated December 12th, 2025, World Health Or
- Data types: {'float64': 66, 'str': 4}
- Duplicate Country Code rows: 0; fully duplicated rows: 0
- Unique entity codes: 266 of which aggregates (no Region): 49
- Year cells: 17,556; empty: 11,840 (67.44 %)
- Year columns that are completely empty: 1960, 1961, 1962, 1963, 1964, 1965, 1966, 1967, 1968, 1969, 1970, 1971, 1972, 1973, 1974, 1975, 1976, 1977, 1978, 1979, 1980, 1981, 1982, 1983, 1984, 1985, 1986, 1987, 1988, 1989, 1990, 1991, 1992, 1993, 1994, 1995, 1996, 1997, 1998, 1999, 2025
- Negative values (invalid): 0
- Value statistics (all non-empty cells): count=5716.0, mean=6.201, std=2.816, min=1.223, 25%=4.21, 50%=5.459, 75%=7.825, max=27.09

### World Bank SP.DYN.LE00.IN (life_expectancy) - raw wide file

- Rows x columns: **266 x 70** (4 id columns + 1960-2025 (66) year columns)
- Metadata lines skipped above the header: 4
- Unit: Life expectancy at birth, total (years); producer: World Population Prospects, United Nations (UN), uri: UN Population Division;
St
- Data types: {'float64': 66, 'str': 4}
- Duplicate Country Code rows: 0; fully duplicated rows: 0
- Unique entity codes: 266 of which aggregates (no Region): 49
- Year cells: 17,556; empty: 365 (2.08 %)
- Year columns that are completely empty: 2025
- Negative values (invalid): 0
- Value statistics (all non-empty cells): count=17191.0, mean=64.869, std=11.087, min=10.989, 25%=57.843, 50%=67.251, 75%=73.034, max=86.497

### World Bank SH.DYN.MORT (under5_mortality) - raw wide file

- Rows x columns: **266 x 70** (4 id columns + 1960-2025 (66) year columns)
- Metadata lines skipped above the header: 4
- Unit: Mortality rate, under-5 (per 1,000 live births); producer: UN Inter-agency Group for Child Mortality Estimation, UN Children's Fund (UNICEF
- Data types: {'float64': 66, 'str': 4}
- Duplicate Country Code rows: 0; fully duplicated rows: 0
- Unique entity codes: 266 of which aggregates (no Region): 49
- Year cells: 17,556; empty: 4,015 (22.87 %)
- Year columns that are completely empty: 2025
- Negative values (invalid): 0
- Value statistics (all non-empty cells): count=13541.0, mean=70.412, std=74.878, min=1.3, 25%=16.5, 50%=41.794, 75%=98.8, max=780.9

### World Bank NY.GDP.DEFL.ZS (deflator) - raw wide file

- Rows x columns: **266 x 70** (4 id columns + 1960-2025 (66) year columns)
- Metadata lines skipped above the header: 4
- Unit: GDP deflator (base year varies by country); producer: Country official statistics, National Statistical Organizations and/or Central B
- Data types: {'float64': 66, 'str': 4}
- Duplicate Country Code rows: 0; fully duplicated rows: 0
- Unique entity codes: 266 of which aggregates (no Region): 49
- Year cells: 17,556; empty: 5,974 (34.03 %)
- Year columns that are completely empty: none
- Negative values (invalid): 0
- Value statistics (all non-empty cells): count=11582.0, mean=294.484, std=12176.248, min=0.0, 25%=10.771, 50%=48.572, 75%=93.491, max=1090914.304

### WHO GHED_CHE_pc_US_SHA2011 (che_pc_usd) - API records

- Rows x columns: **4849 x 25**
- Data types: {'str': 11, 'object': 11, 'int64': 2, 'float64': 1}
- Fully duplicated rows: 0
- Duplicate keys: 0
- Unique country/entity codes: 206
- Year coverage: 2000-2023
- Categories in `SpatialDimType`: {'COUNTRY': 4585, 'REGION': 144, 'WORLDBANKINCOMEGROUP': 96, 'GLOBAL': 24}
- Categories in `Dim1`: {'<NA>': 4849}
- Categories in `ParentLocation`: {'Europe': 1270, 'Africa': 1101, 'Americas': 819, 'Western Pacific': 672, 'Eastern Mediterranean': 510, '<NA>': 264, 'South-East Asia': 213}

Missing values per column (columns with at least one missing value):

| index | missing | pct |
|---|---|---|
| ParentLocationCode | 264 | 5.44 |
| ParentLocation | 264 | 5.44 |
| Dim1Type | 4849 | 100.0 |
| Dim1 | 4849 | 100.0 |
| Dim2Type | 4849 | 100.0 |
| Dim2 | 4849 | 100.0 |
| Dim3Type | 4849 | 100.0 |
| Dim3 | 4849 | 100.0 |
| DataSourceDimType | 4849 | 100.0 |
| DataSourceDim | 4849 | 100.0 |
| Low | 4849 | 100.0 |
| High | 4849 | 100.0 |
| Comments | 4849 | 100.0 |

Summary statistics:

| index | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| NumericValue | 4849.0 | 977.877 | 1718.329 | 4.176 | 67.436 | 278.59 | 954.75 | 13473.193 |

- invalid_numeric: 0
- negative_values: 0
- value_text_with_interval: 0
- last_modified_dates: ['2025-12-05T13:23:08.677+01:00', '2026-01-12T13:50:53.043+01:00', '2026-04-10T15:50:02.11+02:00']

### WHO GHED_GGHE-DCHE_SHA2011 (gghe_share_che) - API records

- Rows x columns: **4852 x 25**
- Data types: {'str': 11, 'object': 11, 'int64': 2, 'float64': 1}
- Fully duplicated rows: 0
- Duplicate keys: 0
- Unique country/entity codes: 206
- Year coverage: 2000-2023
- Categories in `SpatialDimType`: {'COUNTRY': 4588, 'REGION': 144, 'WORLDBANKINCOMEGROUP': 96, 'GLOBAL': 24}
- Categories in `Dim1`: {'<NA>': 4852}
- Categories in `ParentLocation`: {'Europe': 1270, 'Africa': 1101, 'Americas': 822, 'Western Pacific': 672, 'Eastern Mediterranean': 510, '<NA>': 264, 'South-East Asia': 213}

Missing values per column (columns with at least one missing value):

| index | missing | pct |
|---|---|---|
| ParentLocationCode | 264 | 5.44 |
| ParentLocation | 264 | 5.44 |
| Dim1Type | 4852 | 100.0 |
| Dim1 | 4852 | 100.0 |
| Dim2Type | 4852 | 100.0 |
| Dim2 | 4852 | 100.0 |
| Dim3Type | 4852 | 100.0 |
| Dim3 | 4852 | 100.0 |
| DataSourceDimType | 4852 | 100.0 |
| DataSourceDim | 4852 | 100.0 |
| Low | 4852 | 100.0 |
| High | 4852 | 100.0 |
| Comments | 4852 | 100.0 |

Summary statistics:

| index | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| NumericValue | 4852.0 | 50.774 | 21.93 | 0.786 | 33.98 | 51.721 | 69.237 | 99.877 |

- invalid_numeric: 0
- negative_values: 0
- value_text_with_interval: 0
- last_modified_dates: ['2025-12-05T13:23:08.677+01:00', '2026-01-12T13:50:53.043+01:00', '2026-04-10T15:50:02.11+02:00']

### WHO GHED_CHEGDP_SHA2011 (che_gdp_pct) - API records

- Rows x columns: **4852 x 25**
- Data types: {'str': 11, 'object': 11, 'int64': 2, 'float64': 1}
- Fully duplicated rows: 0
- Duplicate keys: 0
- Unique country/entity codes: 206
- Year coverage: 2000-2023
- Categories in `SpatialDimType`: {'COUNTRY': 4588, 'REGION': 144, 'WORLDBANKINCOMEGROUP': 96, 'GLOBAL': 24}
- Categories in `Dim1`: {'<NA>': 4852}
- Categories in `ParentLocation`: {'Europe': 1270, 'Africa': 1101, 'Americas': 822, 'Western Pacific': 672, 'Eastern Mediterranean': 510, '<NA>': 264, 'South-East Asia': 213}

Missing values per column (columns with at least one missing value):

| index | missing | pct |
|---|---|---|
| ParentLocationCode | 264 | 5.44 |
| ParentLocation | 264 | 5.44 |
| Dim1Type | 4852 | 100.0 |
| Dim1 | 4852 | 100.0 |
| Dim2Type | 4852 | 100.0 |
| Dim2 | 4852 | 100.0 |
| Dim3Type | 4852 | 100.0 |
| Dim3 | 4852 | 100.0 |
| DataSourceDimType | 4852 | 100.0 |
| DataSourceDim | 4852 | 100.0 |
| Low | 4852 | 100.0 |
| High | 4852 | 100.0 |
| Comments | 4852 | 100.0 |

Summary statistics:

| index | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| NumericValue | 4852.0 | 6.262 | 3.081 | 1.223 | 4.2 | 5.697 | 7.873 | 79.733 |

- invalid_numeric: 0
- negative_values: 0
- value_text_with_interval: 0
- last_modified_dates: ['2025-12-05T13:23:08.677+01:00', '2026-01-12T13:50:53.043+01:00', '2026-04-10T15:50:02.11+02:00']

### WHO WHOSIS_000001 (life_expectancy) - API records

- Rows x columns: **14112 x 25**
- Data types: {'str': 13, 'object': 7, 'float64': 3, 'int64': 2}
- Fully duplicated rows: 0
- Duplicate keys: 0
- Unique country/entity codes: 196
- Year coverage: 2000-2023
- Categories in `SpatialDimType`: {'COUNTRY': 13320, 'REGION': 432, 'WORLDBANKINCOMEGROUP': 288, 'GLOBAL': 72}
- Categories in `Dim1`: {'SEX_MLE': 4704, 'SEX_BTSX': 4704, 'SEX_FMLE': 4704}
- Categories in `ParentLocation`: {'Europe': 3600, 'Africa': 3384, 'Americas': 2448, 'Eastern Mediterranean': 1584, 'Western Pacific': 1584, '<NA>': 792, 'South-East Asia': 720}

Missing values per column (columns with at least one missing value):

| index | missing | pct |
|---|---|---|
| ParentLocationCode | 792 | 5.61 |
| ParentLocation | 792 | 5.61 |
| Dim2Type | 14112 | 100.0 |
| Dim2 | 14112 | 100.0 |
| Dim3Type | 14112 | 100.0 |
| Dim3 | 14112 | 100.0 |
| DataSourceDimType | 14112 | 100.0 |
| DataSourceDim | 14112 | 100.0 |
| Comments | 14112 | 100.0 |

Summary statistics:

| index | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| NumericValue | 14112.0 | 70.526 | 8.599 | 24.4 | 64.8 | 71.9 | 77.2 | 87.1 |

- invalid_numeric: 0
- negative_values: 0
- value_text_with_interval: 14112
- last_modified_dates: ['2026-10-01T16:11:13.08+02:00']

### WHO MDG_0000000007 (under5_mortality) - API records

- Rows x columns: **30648 x 25**
- Data types: {'str': 18, 'float64': 3, 'int64': 2, 'object': 2}
- Fully duplicated rows: 0
- Duplicate keys: 12720
- Unique country/entity codes: 249
- Year coverage: 2000-2023
- Categories in `SpatialDimType`: {'COUNTRY': 27120, 'UNSDGREGION': 1440, 'UNICEFREGION': 792, 'MGHEREG': 504, 'REGION': 432, 'WORLDBANKINCOMEGROUP': 288, 'GLOBAL': 72}
- Categories in `Dim1`: {'SEX_BTSX': 18696, 'SEX_MLE': 5976, 'SEX_FMLE': 5976}
- Categories in `ParentLocation`: {'Africa': 8544, 'Europe': 5616, 'Americas': 4488, '<NA>': 3600, 'Western Pacific': 3576, 'Eastern Mediterranean': 3024, 'South-East Asia': 1800}

Missing values per column (columns with at least one missing value):

| index | missing | pct |
|---|---|---|
| ParentLocationCode | 3600 | 11.75 |
| ParentLocation | 3600 | 11.75 |
| DataSourceDimType | 30648 | 100.0 |
| DataSourceDim | 30648 | 100.0 |
| Comments | 29592 | 96.55 |

Summary statistics:

| index | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| NumericValue | 30648.0 | 45.875 | 44.074 | 1.194 | 14.006 | 29.887 | 65.932 | 517.58 |

- invalid_numeric: 0
- negative_values: 0
- value_text_with_interval: 30648
- last_modified_dates: ['2025-04-15T12:59:44.083+02:00', '2026-08-05T14:54:28.66+02:00']

### Wikipedia WHO table (Table 2) - scraped rows

- Rows x columns: **192 x 8**
- Data types: {'str': 5, 'int64': 1, 'float64': 1, 'Int64': 1}
- Fully duplicated rows: 0
- Duplicate keys: 0
- Unique country/entity codes: 192
- Year coverage: 2021-2023
- Categories in `year_raw`: {'2023': 191, '2021': 1}

Missing values per column (columns with at least one missing value):

_no missing values_

Summary statistics:

| index | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| ppp_value | 192.0 | 2051.115 | 2474.65 | 28.0 | 297.25 | 1088.5 | 2902.75 | 13473.0 |

- rows_with_non_numeric_value: 0
- who_caption: Total health spending per capita in PPP international dollars $ . Not inflation-adjusted.
- who_header: ['Location', 'PPP $', 'Year']
- oecd_caption: OECD countries and others. Total health spending per capita in PPP international dollars . Not inflation-adjusted.
- oecd_header: ['Area', '2024', '2023', '2022', '2021', '2020']
- last_edit_text: This page was last edited on 1 December 2026, at 06:09 (UTC) .
- n_tables_on_page: 3
- footnote_marks_in_who_table: 0
- sup_tags_in_who_table: 0
- sup_tags_in_oecd_table: 0

## 2. Final dataset (after cleaning)

- Rows x columns: **1632 x 40**; countries: 68; years 2000-2023
- Duplicate (iso3, year) keys: 0; fully duplicated rows: 0
- Data types: {'float64': 20, 'string': 12, 'str': 7, 'int64': 1}
- Interpolated cells (gap rule, <= 3 years): 0

Missing values in the analytical columns:

| index | missing | pct |
|---|---|---|
| che_pc_usd | 43 | 2.63 |
| che_pc_ppp | 43 | 2.63 |
| gghe_share_che | 43 | 2.63 |
| che_gdp_pct | 43 | 2.63 |
| life_expectancy | 0 | 0.0 |
| under5_mortality | 0 | 0.0 |
| che_pc_const_usd_2023 | 43 | 2.63 |

Where spending is missing (all are **leading gaps**: the series starts late, so the gap rule cannot fill them
- there is no observed value before the gap):

| iso3 | first_missing_year | last_missing_year | missing_years |
|---|---|---|---|
| IRQ | 2000 | 2002 | 3 |
| SOM | 2000 | 2012 | 13 |
| SSD | 2000 | 2016 | 17 |
| ZWE | 2000 | 2009 | 10 |

Summary statistics of the analytical columns:

| index | count | mean | std | min | 25% | 50% | 75% | max |
|---|---|---|---|---|---|---|---|---|
| che_pc_usd | 1589.0 | 247.76 | 463.82 | 4.18 | 32.51 | 67.13 | 250.23 | 4294.19 |
| che_pc_ppp | 1589.0 | 499.54 | 718.22 | 6.11 | 87.21 | 166.5 | 615.69 | 4033.24 |
| gghe_share_che | 1589.0 | 38.56 | 20.82 | 3.37 | 22.27 | 35.59 | 53.53 | 90.22 |
| che_gdp_pct | 1589.0 | 5.1 | 2.23 | 1.22 | 3.57 | 4.6 | 6.12 | 22.11 |
| life_expectancy | 1632.0 | 63.34 | 9.44 | 14.66 | 56.9 | 62.41 | 71.37 | 83.2 |
| under5_mortality | 1632.0 | 68.95 | 50.48 | 3.4 | 25.5 | 60.75 | 99.1 | 489.3 |
| che_pc_const_usd_2023 | 1589.0 | 318.87 | 573.24 | 6.77 | 42.74 | 85.75 | 324.79 | 4769.81 |

### Outliers kept on purpose
World Bank (UN WPP) life expectancy below 20 years - published crisis-year estimates, kept and flagged here
(the valid range is 10-100 years, see config.yaml):

| iso3 | year | wb_value | who_value | pct_diff_wb_vs_who |
|---|---|---|---|---|
| CAF | 2009 | 14.66 | 25.5 | -42.49 |
| CAF | 2022 | 18.82 | 28.9 | -34.89 |

### Invalid dates
0 date values failed their explicit format (`data/rejected/invalid_dates.csv`).

### Figures
Missing-value shares before/after: `figures/fig4_missing_share_before_after_barh.png`;
main numeric column before/after: `figures/fig5_che_pc_usd_before_after_box.png`.
