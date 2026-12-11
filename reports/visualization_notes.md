# Visualization notes

Generated 2026-12-11 19:27 UTC by `src/visualization.py`. All six figures are drawn with pandas plotting
(`DataFrame.plot`) from pipeline data and saved in `reports/figures/`. Years are calendar years; the generation
time in each footer is UTC.

## Figure 1 - Health spending per person, Egypt, Arab Rep. and neighbours (line)
`figures/fig1_egypt_neighbours_spending_line.png`

Egypt, Arab Rep. spent 117 constant-2023 US$ per person in 2000 and 141 in 2023 (peak 214 in 2015). In 2023 its neighbours range from 21 (Sudan) to 3,928 (Israel). Sudan fell from 126 (2013) to 21; because the series is in US$, such a fall mixes real spending changes with currency depreciation, which this dataset cannot separate.

## Figure 2 - Life expectancy vs spending per person, log scale (scatter)
`figures/fig2_life_expectancy_vs_spending_log_scatter.png`

In 2023 (68 countries) life expectancy rises roughly linearly with the logarithm of spending
(Pearson r = 0.75 on log10 spending vs 0.67 on the linear scale), with the highest spenders
at the top right; at the same spending level, life expectancy still varies by 10+ years between countries.

## Figure 3 - Government share of health spending, latest year (horizontal bars)
`figures/fig3_government_share_latest_barh.png`

In 2023 (latest year reported by at least 80 % of countries) the government share ranges from 4.3 % (South Sudan)
to 88.5 % (Kuwait), median 36.2 %; Egypt, Arab Rep. is at 32.2 %
(below the median), i.e. 68 % of its current health spending does not come from domestic government budgets.

## Figure 4 - Missing values per column, before and after cleaning (horizontal bars)
`figures/fig4_missing_share_before_after_barh.png`

Before cleaning, 10.9 % of the 2000-2023 spending cells in the raw World Bank files (all 266 entities) are empty;
after cleaning the final spending columns are 2.6 % missing, all leading gaps (IRQ 2000-2002, SOM 2000-2012, SSD 2000-2016, ZWE 2000-2009) that the
3-year gap rule may not fill because there is no earlier observed value.

## Figure 5 - Current health expenditure per person, before and after cleaning (box plot, log scale)
`figures/fig5_che_pc_usd_before_after_box.png`

Removing aggregates, other regions and years outside 2000-2023 changes the median from
254 to 67 current US$ (5,713 -> 1,589 values):
the Middle East & Africa panel spends much less than the world-wide raw file suggests.

## Figure 6 - Main merge: matched rows vs rows from one source (bars)
`figures/fig6_main_merge_match_bar.png`

All 1,632 country-year rows matched (1,632 in both sources, 0 WB-only, 0 WHO-only).
Inside the matched rows, spending values are present in both sources for 1,589 rows, PPP spending
only in the World Bank (1,589), and 43 rows have no spending value in either.
