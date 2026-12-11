# Source comparison report (World Bank vs WHO vs Wikipedia)

Generated 2026-12-11 19:27 UTC by `src/integration.py` (`compare_sources`, `add_wikipedia`).
Difference = (WB - WHO) / WHO x 100 for every in-scope country-year where both report a value;
flag when |difference| > 10 %. Full table: `data/interim/wb_vs_who_comparison.csv`.

## 1. Summary

| indicator | pairs | identical_pairs | flagged_gt_10pct | countries_flagged | median_abs_pct_diff | max_abs_pct_diff |
|---|---|---|---|---|---|---|
| che_gdp_pct | 1589 | 1587 | 0 | 0 | 0.0 | 8.53 |
| che_pc_usd | 1589 | 1563 | 4 | 1 | 0.0 | 11.61 |
| gghe_share_che | 1589 | 1587 | 0 | 0 | 0.0 | 5.69 |
| life_expectancy | 1632 | 0 | 48 | 6 | 2.276 | 42.49 |
| under5_mortality | 1632 | 0 | 0 | 0 | 0.038 | 1.31 |

## 2. Where WB and WHO disagree by more than 10 %

| indicator | iso3 | years | mean_pct_diff |
|---|---|---|---|
| che_pc_usd | TGO | 2020-2023 (4) | -10.9 |
| life_expectancy | CAF | 2009-2022 (5) | -24.8 |
| life_expectancy | MWI | 2001-2001 (1) | 11.9 |
| life_expectancy | NGA | 2000-2023 (24) | -14.5 |
| life_expectancy | SLE | 2001-2001 (1) | -10.5 |
| life_expectancy | SSD | 2014-2017 (4) | -17.5 |
| life_expectancy | TCD | 2009-2023 (13) | -10.8 |

### Health spending (current US$)
The World Bank spending series are a copy of WHO GHED ("updated December 12th, 2025" in the WB metadata), so
1563 of 1589 pairs are identical.
Pairs that differ: **NGA**: 2 differing years, |difference| 4.1-8.5 %, above 10 % in no year; WHO records last modified 2025-12-05T12:23:08.677000Z, 2026-01-12T12:50:53.043000Z (UTC); **TGO**: 24 differing years, |difference| 6.0-11.6 %, above 10 % in [2020, 2021, 2022, 2023]; WHO records last modified 2026-04-10T13:50:02.110000Z (UTC). A WHO modification date later than the WB copy means WHO revised the series after the World Bank republished it.
**Trusted: WHO** - it is the producer of GHED and holds the newer revision. The same reasoning applies to the
government share and % of GDP (preferred: WHO, WHO).

### Life expectancy
The two values come from different producers and models: the World Bank republishes the UN Population Division's
World Population Prospects; WHO publishes its own life tables (with uncertainty intervals in the `Value` text).
They differ in 1625 of 1632 pairs; above 10 % in
CAF, MWI, NGA, SLE, SSD, TCD. Above-threshold cases: CAF in 5 of 24 years (WB lower by 10.5-42.5 %); MWI in 1 of 24 years (WB higher by 11.9-11.9 %); NGA in 24 of 24 years (WB lower by 12.2-16.4 %); SLE in 1 of 24 years (WB lower by 10.5-10.5 %); SSD in 4 of 24 years (WB lower by 13.8-19.3 %); TCD in 13 of 24 years (WB lower by 10.0-11.6 %). The largest gap is CAF 2009: WB 14.7 vs WHO 25.5 years - a crisis year in which the UN WPP estimate drops much further than WHO's.
**Trusted for the analysis: World Bank / UN WPP** (configurable in `integration.preferred_source`): it is the UN
system's official demographic series and gives one consistent model for all 68 countries. The WHO value is kept in `who_life_expectancy` so that a
reader can repeat the analysis with WHO's estimates. This disagreement is methodological, not a wrangling error.

### Under-5 mortality
Both sources publish UN IGME estimates; differences are rounding only (WB publishes one decimal):
maximum 1.31 %. Preferred: WB.

## 3. Wikipedia (WHO table) vs World Bank PPP

Wikipedia gives PPP $ per person, so it is compared with the World Bank PPP series (WHO's API has no PPP data).
68 in-scope countries, year 2023.

* mean difference 0.002 %, maximum |difference| 0.93 %,
  flagged above 10 %: 0.
* Wikipedia rounds to whole dollars (e.g. AGO 248.0 vs WB 248.39), which explains the
  small differences - all three sources ultimately come from WHO GHED.
* Wikipedia is therefore used only as a check, never as a value source.

Full table: `data/interim/wikipedia_vs_wb_comparison.csv`.
