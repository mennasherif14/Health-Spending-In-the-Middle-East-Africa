# Analysis summary

Generated 2026-12-11 18:47 UTC by `src/analysis.py`. Spending in constant 2023 US$ = current US$ x US GDP deflator[2023] / deflator[year]
(World Bank NY.GDP.DEFL.ZS, USA). Unavailable values are reported as missing, never as 0.

## Ten-year change in health spending per person, 2013-2023 (constant 2023 US$)
67 countries have observed values at both ends; 1 unavailable (SSD: end point missing).
Median change -13.6 %; 24 countries increased, 43 decreased.

Largest increases:

| iso3 | country | value_2013 | value_2023 | pct_change | cagr_pct |
|---|---|---|---|---|---|
| CAF | Central African Republic | 22.4 | 53.8 | 139.9 | 9.1 |
| GIN | Guinea | 33.5 | 59.3 | 77.3 | 5.9 |
| LBR | Liberia | 62.9 | 103.9 | 65.2 | 5.1 |
| ETH | Ethiopia | 24.9 | 34.8 | 39.9 | 3.4 |
| IRQ | Iraq | 241.2 | 333.3 | 38.2 | 3.3 |

Largest decreases:

| iso3 | country | value_2013 | value_2023 | pct_change | cagr_pct |
|---|---|---|---|---|---|
| NGA | Nigeria | 125.7 | 61.6 | -51.0 | -6.9 |
| AGO | Angola | 184.4 | 76.1 | -58.7 | -8.5 |
| LBN | Lebanon | 745.0 | 260.8 | -65.0 | -10.0 |
| SLE | Sierra Leone | 109.7 | 35.8 | -67.4 | -10.6 |
| SDN | Sudan | 125.9 | 21.1 | -83.3 | -16.4 |

Full table: `data/final/ten_year_change_constant_usd.csv`.

## Regional medians (2000 vs 2023)

| year | wb_region | countries_with_spending | median_che_pc_const_usd | median_gghe_share_che | median_life_expectancy | median_under5_mortality |
|---|---|---|---|---|---|---|
| 2000 | Middle East & North Africa | 19 | 254.7 | 50.8 | 71.4 | 27.0 |
| 2000 | Sub-Saharan Africa | 45 | 28.9 | 35.3 | 52.1 | 137.6 |
| 2023 | Middle East & North Africa | 20 | 337.7 | 53.6 | 77.1 | 14.8 |
| 2023 | Sub-Saharan Africa | 48 | 71.0 | 30.1 | 64.1 | 51.0 |

Full series: `data/final/regional_trends.csv`.

## Spending and outcomes
Pearson correlation in 2023 between log10 spending and life expectancy: 0.75
(n = 68). This is an association across countries, not a causal effect.
