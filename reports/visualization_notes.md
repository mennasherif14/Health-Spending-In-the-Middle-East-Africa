# Visualization notes

Generated 2026-12-11 18:47 UTC by `src/visualization.py`. All six figures are drawn with pandas plotting
(`DataFrame.plot`) from pipeline data and saved in `reports/figures/`. Years are calendar years; the generation
time in each footer is UTC.

## Figure 1 - Health spending per person, Egypt and 5 neighbours (line)
`figures/fig1_egypt_neighbours_spending_line.png`

Egypt spent 117 constant-2023 US$ per person in 2000 and 141 in 2023 (peak 214 in 2015),
far below Israel (3,928) and Saudi Arabia (1,825) in 2023. Sudan's spending in US$ fell from
126 (2013) to 21 (2023); because the series is in US$, this fall mixes real spending changes
with the depreciation of the Sudanese pound, which this dataset cannot separate.

## Figure 2 - Life expectancy vs spending per person, log scale (scatter)
`figures/fig2_life_expectancy_vs_spending_log_scatter.png`

In 2023 (68 countries) life expectancy rises roughly linearly with the logarithm of spending
(Pearson r = 0.75 on log10 spending vs 0.67 on the linear scale), with Gulf states
and Israel at the top right; at the same spending level, life expectancy still varies by 10+ years between countries.

## Figure 3 - Government share of health spending, latest year (horizontal bars)
`figures/fig3_government_share_latest_barh.png`

In 2023 (latest year reported by at least 80 % of countries) the government share ranges from 4.3 % (South Sudan)
to 88.5 % (Kuwait), median 36.2 %; Gulf states are at the top, while Egypt
(32.2 %) is below the median: about two thirds of its current health spending does not come from domestic government budgets.

## Figure 4 - Missing values per column, before and after cleaning (horizontal bars)
`figures/fig4_missing_share_before_after_barh.png`

Before cleaning, 10.9 % of the 2000-2023 spending cells in the raw World Bank files (all 266 entities) are empty;
after cleaning the final spending columns are 2.6 % missing, all leading gaps (IRQ 2000-2002, SOM 2000-2012, SSD 2000-2016, ZWE 2000-2009) that the
3-year gap rule may not fill because there is no earlier observed value.

## Figure 5 - Current health expenditure per person, before and after cleaning (box plot, log scale)
`figures/fig5_che_pc_usd_before_after_box.png`

Removing aggregates, other regions and years outside 2000-2023 lowers the median from
254 to 67 current US$ (5,713 -> 1,589 values):
the Middle East & Africa panel spends much less than the world-wide raw file suggests.

## Figure 6 - Main merge: matched rows vs rows from one source (bars)
`figures/fig6_main_merge_match_bar.png`

All 1,632 country-year rows matched (1,632 in both sources, 0 WB-only, 0 WHO-only).
Inside the matched rows, spending values are present in both sources for 1,589 rows, PPP spending
only in the World Bank (1,589), and 43 rows have no spending value in either.
