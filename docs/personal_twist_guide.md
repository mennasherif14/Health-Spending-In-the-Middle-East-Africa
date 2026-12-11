# Applying the personal twist at the discussion

The instructor gives each team a unique parameter (the course PDF's examples: a city, a date window, a category, a
governorate). Our data are **country-year** data, so for this project the twist will most likely be one of the cases
below. Every case is a change in `config.yaml` only, runs **offline** from the saved raw data, and was tested on
2026-12-11 (results in the last column).

Steps, whatever the twist:
1. Write the parameter in `config.yaml -> project.personal_twist` (for the record), e.g. `personal_twist: "years 2010-2020"`.
2. Change the setting(s) from the table.
3. Run `python main.py --from-stage clean` (or `python main.py` for a full run - 15 s).
4. Check the console says `OK` and `reports/validation_report.md` shows all checks PASS.
5. Read the new numbers in **`reports/run_summary.md`** (final rows, merge counts, row-count table) and copy them into
   README sections 4 and 6. All other reports and the 6 figures are regenerated automatically.

| twist | what to change in `config.yaml` | tested result |
|---|---|---|
| **Date window**, e.g. 2010-2020 | `years.start: 2010`, `years.end: 2020`; keep `constant_dollar_base_year` and `ten_year_change_end` **inside** the window (e.g. both 2020) - the pipeline stops with a clear message if the base year is outside | 748 rows (68 countries x 11 years), 16/16 checks PASS; Wikipedia's 2023 values are rejected as `outside_year_window` |
| **Sub-region**, e.g. MENA only | `scope.regions: ["Middle East & North Africa"]` | 480 rows, 20 countries, 16/16 PASS |
| **Category = income group**, e.g. low-income countries | `scope.income_groups: ["Low income"]` (World Bank `IncomeGroup` values: "Low income", "Lower middle income", "Upper middle income", "High income") | 552 rows, 23 countries, 16/16 PASS (Egypt is lower-middle income, so Figure 1 then shows only Sudan - a warning is logged) |
| **A country / "city"** to focus on, e.g. Morocco | `scope.focus_country: "MAR"`, `scope.neighbours: ["DZA", "TUN", "MRT"]`, then `python main.py --from-stage visualize` | Figure 1 and its note switch to Morocco; numbers unchanged |
| **Specific countries** to add or drop | `scope.include_iso3: [...]` / `scope.exclude_iso3: [...]` (e.g. `[]` to keep AFG, PAK, MLT) | `exclude_iso3: []` -> 1,704 rows, 71 countries |
| **Other threshold** | `cleaning.max_gap_years`, `cleaning.fuzzy_auto_accept`, `integration.disagreement_threshold_pct` | see `docs/defense_preparation.md` (last table) |

A twist that needs **another indicator** (e.g. out-of-pocket spending) is not in the raw snapshot: add its codes to
`worldbank.indicators` and `who.indicators`, run `python ingest.py` once with internet (only the new files are
downloaded and added to the manifest), add its valid range in `cleaning.invalid_mask` and its description in
`publish.DESCRIPTIONS`, then run `python main.py`. Do this before the discussion if the twist is known in advance.

After applying the twist, commit `config.yaml` and the regenerated outputs with a message such as
`Apply personal twist: years 2010-2020`.
