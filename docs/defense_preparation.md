# Oral defense preparation - Project 21

Marks on the DSC 412 cover sheet: 5 submission items x 2 marks + 5 marks individual discussion = 15. The course PDF
says each student gets 2 code questions, at least one about the part they own (README section 8), and one may ask to
change a setting and re-run one stage - see the last table here and `docs/personal_twist_guide.md`.

Each answer: the short answer, **where it is in the code**, the code, the reasoning, a live demo command and likely
follow-up questions. All numbers come from the 2026-12-11 snapshot and the pipeline run on that day.

Before the questions the examiner will (1) re-hash two raw files, (2) run `python main.py` offline and compare the
final row count and columns with the README, (3) pick 3 random final rows to trace. Rehearse:

```bash
sha256sum data/raw/worldbank/wb_SH.XPD.CHEX.PC.CD_20261211.zip      # compare with data/raw/MANIFEST.csv
python main.py                                                      # -> "OK - final dataset 1632 rows x 40 columns"
python main.py --trace-random 3                                     # raw record behind every value of 3 rows
python ingest.py --sample 10                                        # download step on a 10-record sample (online)
```
On Windows use `certutil -hashfile <file> SHA256` instead of `sha256sum`.

---

## Q1. Why skip lines at the top of the World Bank file, and what happens if you don't?

**Answer.** The WDI bulk CSV starts with 4 lines that are not data: `"Data Source","World Development Indicators",`, an
empty line, `"Last Updated Date","2026-11-11",` and an empty line. The real header (`"Country Name","Country Code",
"Indicator Name","Indicator Code","1960",...,"2025",`) is line 5. pandas uses the first line as the header, so it expects
3 fields per row and stops at line 5 with **`ParserError: Expected 3 fields in line 5, saw 71`** (tested in
`tests/test_raw_and_mapping.py::test_reading_without_skip_fails`). If the file had parsed (e.g. with `on_bad_lines="skip"`),
the column names would be "Data Source"/"World Development Indicators" and every data row would be dropped or misaligned.

**Where.** `src/read_raw.py` -> `find_header_line()` and `read_wb_zip()`.

```python
def find_header_line(lines, marker, max_scan):
    for i, line in enumerate(lines[:max_scan]):
        first = line.split(",", 1)[0].strip().strip('"').lstrip("﻿")
        if first == marker:            # marker = "Country Name" (config.yaml)
            return i
    raise ValueError(...)
...
skip = find_header_line(lines, wb["header_marker"], wb["max_header_scan_lines"])
data = pd.read_csv(io.StringIO(text), skiprows=skip, dtype={"Country Code": "str"})
```

**Reasoning.** We *find* the header instead of hard-coding `skiprows=4`, so if the World Bank adds a metadata line the code
still works (or fails loudly with a clear message). The skipped lines are not thrown away: "Last Updated Date" is read into
`metadata_lines` and converted to UTC (`transform.reshape_wb`). We also drop the empty `Unnamed: 70` column caused by the
trailing comma on every line, and read `Metadata_Country` from the same zip to identify aggregates.

**Demo.** `python -c "import pandas as pd, zipfile; z=zipfile.ZipFile('data/raw/worldbank/wb_SH.XPD.CHEX.PC.CD_20261211.zip'); n=[x for x in z.namelist() if x.startswith('API_')][0]; pd.read_csv(z.open(n))"` -> ParserError.

**Follow-ups.** *Why is there a BOM?* The file is UTF-8 with BOM; we decode with `utf-8-sig`. *Why `dtype=str` for the code?*
So the code column is always text (same dtype as the WHO side, which the merge checks). *Where is the "last updated" date used?*
In the source evaluation and as `wb_last_updated_utc`.

---

## Q2. Why did you use only one of the two Wikipedia tables?

**Answer.** The page has Table 1 (OECD, under the heading "Organization for Economic Co-operation and Development",
52 rows, columns 2024-2020) and Table 2 (WHO, under "World Health Organization", 192 rows, columns Location / PPP $ / Year).
We use only Table 2 because:
1. **Coverage** - Table 2 contains all 68 of our in-scope countries; the OECD table contains only Israel and South Africa.
2. **Comparability** - Table 2 is WHO Global Health Expenditure Database data (processed by Our World in Data), the same
   database behind our WHO API values and the World Bank spending series, so the three can be compared like-for-like.
   Both organisations use the System of Health Accounts framework, but the OECD table is a different compilation
   (OECD Health Statistics, its own revision cycle, years 2020-2024 with `..` gaps); mixing the two would put figures
   from two databases and two vintages in one column.
3. **One value per country** - mixing tables would create two values for Israel and South Africa that we would have to
   arbitrate.

**Where.** `src/read_raw.py` -> `parse_wikipedia_tables()`, `_table_after_heading()`; headings in `config.yaml` (`wikipedia.table_section_heading`, `rejected_table_heading`).

```python
def _table_after_heading(soup, heading_text):
    for h in soup.find_all(["h2", "h3"]):
        if h.get_text(" ", strip=True) == heading_text:
            return h.find_next("table", class_="wikitable"), h
    raise ValueError(...)

who_table, _ = _table_after_heading(soup, w["table_section_heading"])      # used
oecd_table, _ = _table_after_heading(soup, w["rejected_table_heading"])    # saved, NOT used
```

**Reasoning.** Tables are selected by their section heading, not by position (`find_all('table')[1]`), so an extra table
added at the top of the page cannot silently switch our data. The OECD table is saved to
`data/interim/wikipedia_oecd_table_NOT_USED.csv` and documented in `reports/source_evaluation.md`.

**Follow-ups.** *Is the scraper ethical?* `src/ingest_wikipedia.py`: robots.txt checked with `urllib.robotparser`, descriptive
User-Agent with contact e-mail, >= 1.5 s between requests, one download into `data/raw/html_cache/`, later runs read the
cache. *What if the page answers 429?* It did on our first try; `Retry` with back-off honours `Retry-After`. *How do you know
the Wikipedia numbers are right?* Compared with WB PPP: max difference 0.93 % (rounding to whole dollars).

---

## Q3. Show the reshaping from one column per year to one row per year. What is the shape after?

**Answer.** Each World Bank file is **266 rows x 70 columns** (4 id columns + 66 year columns 1960-2025, after dropping the
empty trailing column). `melt` gives **266 x 66 = 17,556 rows x 6 columns** (Country Name, Country Code, Indicator Name,
Indicator Code, year, value); in the pipeline we keep 4 extra bookkeeping columns (`wb_csv_line`, `indicator`, `unit`,
`source_file`, plus the last-updated date) -> 17,556 x 10. Only 5,713 of those cells have a value for current-US$ spending.
After cleaning we pivot "indicators into columns": one row per (iso3, year) - **1,632 rows** (68 countries x 24 years).

**Where.** `src/transform.py` -> `reshape_wb()`; pivot in `src/integration.py` -> `to_country_year()`; shapes in
`reports/integration_report.md` section 1.

```python
year_cols = [c for c in wide.columns if str(c).isdigit()]
long = wide.melt(id_vars=["wb_csv_line"] + ID_COLS, value_vars=year_cols,
                 var_name="year", value_name="value")
long["year"] = long["year"].astype(int)            # "2015" -> 2015
long["value"] = pd.to_numeric(long["value"], errors="coerce").astype("float64")

# later, indicators into columns (integration.to_country_year)
wide = long.pivot(index=["iso3", "year"], columns="indicator", values="value")
```

**Reasoning.** Tidy data: one variable per column, one observation per row. With years as rows we can filter a year window,
join with WHO (which is already one row per country-year) on `(iso3, year)`, interpolate along years and count records.

**Demo.** Last cell of `notebooks/exploration.ipynb` prints `((266, 70), (17556, 6))`.

**Follow-ups.** *Why `melt` and not `stack`?* `melt` keeps the id columns explicit and names the new columns. *Why is
`wb_csv_line` added?* For traceability: it is the line number of the row in the raw CSV, used by `--trace`. *What is the
WHO equivalent?* WHO is already long; `reshape_who()` only renames (`SpatialDim -> iso3`, `TimeDim -> year`) and parses
values/dates. *Reverse operation?* `pivot` (we use it for indicators).

---

## Q4. Which country names differed between WHO and the World Bank, and how did you match them?

**Answer.** WB and WHO both publish **ISO3 codes**, so their records are joined on the code - names are never used for
that join, which avoids every naming problem. The names do differ for 11 of our 68 countries (`name_differs_wb_who` in
`data/final/country_code_mapping.csv`):

| ISO3 | World Bank | WHO |
|---|---|---|
| COD | Congo, Dem. Rep. | Democratic Republic of the Congo |
| COG | Congo, Rep. | Congo |
| EGY | Egypt, Arab Rep. | Egypt |
| GMB | Gambia, The | Gambia |
| IRN | Iran, Islamic Rep. | Iran (Islamic Republic of) |
| PSE | West Bank and Gaza | occupied Palestinian territory, including east Jerusalem |
| SOM | Somalia, Fed. Rep. | Somalia |
| TZA | Tanzania | United Republic of Tanzania |
| YEM | Yemen, Rep. | Yemen |
| CIV | Côte d'Ivoire (Metadata table name) / Cote d'Ivoire (data file) | Cote d'Ivoire |
| STP | São Tomé and Principe / Sao Tome and Principe | Sao Tome and Principe |

Names matter for **Wikipedia**, which has names only. `country_mapping.match_names()` tries, in order:
1. exact match of the normalised name with WB or WHO names (170 + 6 names), e.g. "Egypt" = WHO "Egypt";
2. the alias table `data/reference/country_aliases.csv` (7 names: Ivory Coast, Laos, Federated States of Micronesia, Nauru,
   Palestine, Russia, South Korea - each with a reason);
3. fuzzy similarity (`difflib.SequenceMatcher`) on names with generic words (republic, arab, islamic...) removed:
   score >= **0.90** and a clear winner -> accepted (Iran 1.00, Vietnam 0.933, Syria 0.909); **0.75-0.90** -> only with a
   decision in `data/reference/manual_country_review.csv` (6 names); below 0.75 -> unmatched/rejected.

Manual review caught two **wrong** best candidates: "Brunei" -> Burundi (0.769) and "DR Congo" -> Congo, Rep. (0.769);
the reviewer set BRN and COD. Every decision is in `reports/fuzzy_match_review.csv`.

**Where.** `src/country_mapping.py` (`build_reference`, `match_names`), `src/text_features.py` (`normalize_country_name`).

```python
def normalize_country_name(name, drop_generic_words=False):
    s = strip_footnotes(name)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))    # São -> Sao
    ...                                                             # Rep. -> republic, Dem. -> democratic
    words = [w for w in s.split() if w != "the"]                   # 'Gambia, The' == 'Gambia'
```
```python
clear_winner = best[0] - second[0] >= 0.05
if best[0] >= auto and clear_winner:
    rec.update(iso3=best[1], method="fuzzy_auto", ...)
elif best[0] >= low or (best[0] >= auto and not clear_winner):
    d = decisions.get(name)        # manual_country_review.csv
    ...
```

**Reasoning.** Exact keys first (safe), aliases for known exonyms (documented), fuzzy only as a last resort with a
threshold and a human check, because short names are dangerous (Niger/Nigeria, Sudan/South Sudan, Guinea/Equatorial
Guinea). Tests: `tests/test_raw_and_mapping.py` (Brunei must not be auto-accepted).

**Follow-ups.** *Why 0.90?* Below it we saw wrong matches (0.769 Brunei->Burundi); above it all matches were correct; the
threshold is in `config.yaml`. *What if you raise the review threshold?* More names go to review; unreviewed ones are
rejected with `fuzzy_match_pending_review`, never silently matched. *Why also the WHO name list?* "Egypt", "Yemen", "Congo"
match WHO names exactly but not WB names.

---

## Q5. Where do World Bank and WHO disagree by more than 10 %, and which do you trust?

**Answer.** 52 country-years (`reports/source_comparison_report.md`, `data/interim/wb_vs_who_comparison.csv`, column
`wb_who_diff_gt10pct` in the final file):

* **Health spending per person (current US$)** - 1,563 of 1,589 pairs are identical, because the WB series is a copy of WHO GHED
  ("updated December 12th, 2025"). Only **Togo 2020-2023** differs by more than 10 % (-10.2 % to -11.6 %; WB lower in every
  year by 6.0-11.6 %). WHO's Togo records carry `Date = 2026-04-10T15:50:02+02:00` = 13:50 UTC, i.e. WHO revised them after the WB
  copy. **We trust WHO**: it produces GHED and holds the newer revision.
* **Life expectancy** - 48 country-years: Nigeria all 24 years (WB 12.2-16.4 % lower), Chad 13, Central African Republic 5
  (largest: 2009, WB 14.7 vs WHO 25.5 years), South Sudan 4, Malawi 1, Sierra Leone 1. The WB series is UN World Population
  Prospects; WHO uses its own life tables - two different models. **We use WB / UN WPP** for the analysis (official UN demographic
  series, one model for all countries) and keep WHO's value in `who_life_expectancy`. This is a methodological difference,
  not a wrangling error.
* Government share, % of GDP and under-5 mortality: no difference above 10 % (under-5: rounding only, max 1.31 %).

**Where.** `src/integration.py` -> `compare_sources()` and `choose_preferred()`; threshold and preferred source per indicator in
`config.yaml` (`integration.disagreement_threshold_pct`, `integration.preferred_source`).

```python
diff = (both[a] - both[b]) / both[b].replace(0, np.nan) * 100      # a = wb_<col>, b = who_<col>
... "flag_gt_threshold": diff.abs() > threshold                     # threshold = 10
```
```python
out[col] = va.where(va.notna(), vb)            # preferred source, else the other one
src[va.notna()] = first.upper()                # che_pc_usd_source = "WHO" / "WB"
```

**Follow-ups.** *Why divide by WHO?* WHO is the reference (producer) for spending; for symmetry one could divide by the mean.
*What happens to the WB value you do not use?* It stays in `wb_<col>`. *Can you switch to WHO life expectancy?* Change
`preferred_source.life_expectancy: "WHO"` and run `python main.py --from-stage integrate`. *And Wikipedia?* Compared with WB PPP:
68 countries, max 0.93 % - no flag.

---

## Q6. Why a log scale for spending in the scatter plot?

**Answer.** In 2023 spending per person runs from **17 constant-2023 US$ (Madagascar) to 3,928 (Israel)** - a factor of about 225 -
and is strongly right-skewed (skewness 3.66; 43 of 68 countries below 200 US$, median 81). On a linear axis most African countries
would be squeezed into the left edge and a few Gulf states and Israel would set the scale. On a log axis equal distances mean
equal *ratios* (100 -> 1,000 looks like 10 -> 100), the skew drops (skewness of log10 spending 0.73), and the relation with life
expectancy becomes close to linear: Pearson r = 0.75 with log10 spending vs 0.67 with spending itself. Health economists expect
diminishing returns - an extra 100 US$ matters much more at 50 US$ than at 3,000 US$ - which the log axis shows directly.

**Where.** `src/visualization.py` -> `fig2_scatter_log()` (`logx=True` in pandas `DataFrame.plot.scatter`); correlation in
`src/analysis.py` -> `spending_outcome_correlation()`.

```python
cross[cross["wb_region"] == reg].plot.scatter(x=col, y="life_expectancy", ax=ax, logx=True, ...)
ax.set_xlabel(f"Current health expenditure per person, constant {base} US$ (log scale)")
```
```python
"pearson_log_spending_vs_le": float(np.corrcoef(np.log10(d[col]), d["life_expectancy"])[0, 1])
```

**Follow-ups.** *Could zero or missing spending break the log?* log(0) is undefined; we have no zeros (validation: spending >= 0,
and missing stays NaN and is excluded from the plot, never plotted as 0). *Why constant dollars?* So that years are comparable
(US GDP deflator, base 2023). *Is this causal?* No - an association across countries.

---

## Possible "change a setting and re-run" tasks

| request | change | command |
|---|---|---|
| gap rule 3 -> 1 years | `cleaning.max_gap_years: 1` | `python main.py --from-stage clean` |
| fuzzy auto threshold 0.90 -> 0.95 | `cleaning.fuzzy_auto_accept: 0.95` | `python main.py --from-stage clean` (Vietnam 0.933 and Syria 0.909 then need review -> rejected `fuzzy_match_pending_review` until a decision is added) |
| disagreement threshold 10 -> 5 % | `integration.disagreement_threshold_pct: 5` | `python main.py --from-stage integrate` |
| keep Malta/AFG/PAK | `scope.exclude_iso3: []` | `python main.py --from-stage clean` (71 countries) |
| other base year | `years.constant_dollar_base_year: 2015` | `python main.py --from-stage analyze` (column becomes `che_pc_const_usd_2015`) |
| other neighbours for Fig. 1 | `scope.neighbours` | `python main.py --from-stage visualize` |
