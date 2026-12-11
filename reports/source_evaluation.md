# Source evaluation

Generated 2026-12-11 18:47 UTC by `src/reports.py` from the raw snapshots listed in `data/raw/MANIFEST.csv`
(71 files: who 62, worldbank 7, html_cache 2).
Snapshot date of all raw files: 2026-12-11 (UTC).

Each source is judged on the four criteria of the course skeleton: **reliability, readability,
cleanliness and longevity**. All statements below were checked on the downloaded files.

## 1. World Bank - World Development Indicators (downloadable file)

* Catalogue page: https://datacatalog.worldbank.org/search/dataset/0037712/World-Development-Indicators
* Files used: the WDI bulk CSV download of each indicator
  (`https://api.worldbank.org/v2/en/indicator/{code}?downloadformat=csv`), one zip per indicator, saved unchanged in `data/raw/worldbank/`.
  Each zip holds the data CSV, `Metadata_Country_*.csv` (Region, IncomeGroup) and `Metadata_Indicator_*.csv`.
  We use the per-indicator bulk files instead of the full WDI archive because they carry
  exactly the defects listed in the brief while staying small (about 60-300 kB per zip).

| column | code | indicator name (unit in brackets) | rows | year columns | years with any value | empty cells % | producer (SOURCE_ORGANIZATION) |
|---|---|---|---|---|---|---|---|
| che_pc_usd | SH.XPD.CHEX.PC.CD | Current health expenditure per capita (current US$) | 266 | 1960-2025 | 2000-2024 | 67.5 | Global Health Expenditure Database |
| che_pc_ppp | SH.XPD.CHEX.PP.CD | Current health expenditure per capita, PPP (current international $) | 266 | 1960-2025 | 2000-2024 | 67.4 | Global Health Expenditure Database |
| gghe_share_che | SH.XPD.GHED.CH.ZS | Domestic general government health expenditure (% of current health expenditure) | 266 | 1960-2025 | 2000-2024 | 67.5 | Global Health Expenditure Database |
| che_gdp_pct | SH.XPD.CHEX.GD.ZS | Current health expenditure (% of GDP) | 266 | 1960-2025 | 2000-2024 | 67.4 | Global Health Expenditure Database |
| life_expectancy | SP.DYN.LE00.IN | Life expectancy at birth, total (years) | 266 | 1960-2025 | 1960-2024 | 2.1 | World Population Prospects |
| under5_mortality | SH.DYN.MORT | Mortality rate, under-5 (per 1,000 live births) | 266 | 1960-2025 | 1960-2024 | 22.9 | UN Inter-agency Group for Child Mortality Estimation |
| deflator | NY.GDP.DEFL.ZS | GDP deflator (base year varies by country) | 266 | 1960-2025 | 1960-2025 | 34.0 | Country official statistics |

Findings
* **Metadata lines above the header**: every data CSV starts with `"Data Source","World Development Indicators",`,
  an empty line, `"Last Updated Date","2026-11-11",` and another empty line;
  the real header (`"Country Name","Country Code",...`) is on line 5. `pd.read_csv` without skipping
  fails with `ParserError: Expected 3 fields in line 5, saw 71` (tested).
* **One column per year**: 66 year columns (1960-2025) plus a trailing comma that creates an empty `Unnamed` column.
* **Regional totals mixed with countries**: 49 of the 266 codes are aggregates (empty `Region` in
  Metadata_Country, e.g. AFE, ARB, WLD, income groups, IDA/IBRD groups).
* **Many empty years**: health expenditure has no value before 2000 and almost none for 2024-2025
  (see the empty-cells column). Empty cells are written as `""`, which pandas reads as NaN.
* **Region definitions changed**: in this snapshot the World Bank region "Middle East & North Africa"
  also contains Afghanistan, Pakistan and Malta; they are excluded via `scope.exclude_iso3` (documented decision).
* **Units**: the unit is the bracket at the end of the indicator name (extracted by `unit_from_indicator`):
  current US$, current international $ (PPP), % of current health expenditure, % of GDP, years, per 1,000 live births.
* **Origin**: the four spending indicators are WHO GHED data republished by the World Bank
  ("Global Health Expenditure Database, updated December 12th, 2025, World Health Organization (WHO..."); life expectancy comes from UN World Population
  Prospects and under-5 mortality from UN IGME.
* Reliability high (official statistics, documented sources); readability medium (metadata lines, wide layout);
  cleanliness medium (aggregates, empty years); longevity high (stable bulk-download URL, updated several times a year).

## 2. WHO Global Health Observatory OData API

* Documentation: https://www.who.int/data/gho/info/gho-odata-api; endpoint `https://ghoapi.azureedge.net/api/<IndicatorCode>`.
* Query: `$filter=TimeDim ge 2000 and TimeDim le 2023`,
  `$orderby=Id`, pages of `$top=1000` with `$skip`, `$count=true` to know the total in advance.
  Each page response is saved unchanged (`data/raw/who/who_<code>_<date>_pNNN.json`).

| column | code | records | pages | SpatialDimType | extra dimensions | years | last-modified dates (Date field) |
|---|---|---|---|---|---|---|---|
| che_pc_usd | GHED_CHE_pc_US_SHA2011 | 4849 | 5 | COUNTRY=4585, REGION=144, WORLDBANKINCOMEGROUP=96, GLOBAL=24 | none | 2000-2023 | 2025-12-05, 2026-01-12, 2026-04-10 |
| gghe_share_che | GHED_GGHE-DCHE_SHA2011 | 4852 | 5 | COUNTRY=4588, REGION=144, WORLDBANKINCOMEGROUP=96, GLOBAL=24 | none | 2000-2023 | 2025-12-05, 2026-01-12, 2026-04-10 |
| che_gdp_pct | GHED_CHEGDP_SHA2011 | 4852 | 5 | COUNTRY=4588, REGION=144, WORLDBANKINCOMEGROUP=96, GLOBAL=24 | none | 2000-2023 | 2025-12-05, 2026-01-12, 2026-04-10 |
| life_expectancy | WHOSIS_000001 | 14112 | 15 | COUNTRY=13320, REGION=432, WORLDBANKINCOMEGROUP=288, GLOBAL=72 | SEX | 2000-2023 | 2026-10-01 |
| under5_mortality | MDG_0000000007 | 30648 | 31 | COUNTRY=27120, UNSDGREGION=1440, UNICEFREGION=792, MGHEREG=504, REGION=432, WORLDBANKINCOMEGROUP=288, GLOBAL=72 | AGEGROUP, SEX, WEALTHQUINTILE | 2000-2023 | 2025-04-15, 2026-08-05 |

Findings
* **Codes and years in separate fields**: `SpatialDim` (ISO3 code), `SpatialDimType` (COUNTRY / REGION /
  WORLDBANKINCOMEGROUP / GLOBAL, plus UNSDGREGION / UNICEFREGION / MGHEREG for under-5 mortality), `TimeDim` (integer year) and `TimeDimensionBegin`
  (e.g. `2010-01-01T00:00:00+01:00`). Converting that timestamp to UTC gives 2009-12-31T23:00Z, so the year is
  always taken from `TimeDim`.
* **Special filtering syntax**: OData `$filter` with `eq`, `ge`, `le`, `and` and quoted strings; `$top`, `$skip`,
  `$orderby`, `$count` for paging. The documentation's own example `$filter=Dim1 eq 'MLE'` returns
  `"@odata.count": 0` on WHOSIS_000001; the real code is `SEX_MLE` (4,704 records) - codes must be read from the data
  or from `/api/DIMENSION/SEX/DimensionValues`, not copied from the documentation (tested 2026-12-11).
* **Different indicator structures**: GHED spending indicators have no extra dimension; life expectancy has
  `Dim1 = SEX` (SEX_BTSX / SEX_MLE / SEX_FMLE); under-5 mortality has `Dim1 = SEX`, `Dim2 = AGEGROUP`
  and `Dim3 = WEALTHQUINTILE` (WQ1-WQ5 and TOTL). Without filtering Dim3, every country-year appears 6 times.
* `Value` is text: `"198.29"` for spending, `"71.9 [70.1-73.6]"` (estimate and uncertainty interval) for
  modelled indicators; `NumericValue` holds the number. Both are compared (change-log step W5).
* **Unavailable indicator**: `GHED_CHE_pc_PPP_SHA2011` (CHE per capita in PPP) is listed in
  `/api/Indicator` but returns `"@odata.count": 0` (also the other GHED PPP indicators and WHS7_105), so PPP spending
  is taken from the World Bank and compared with Wikipedia only.
* WHO country names come from `/api/DIMENSION/COUNTRY/DimensionValues` (234 codes); 4 WHO codes
  have no World Bank counterpart (COK, NIU, AIA, MSR) and are rejected.
* Reliability high (WHO is the producer of GHED); readability medium (nested JSON, text values, several date fields);
  cleanliness medium (aggregates and sub-groups in the same table); longevity medium: the documentation page asks
  for feedback on WHO's "new data portal", so this OData endpoint should be checked before each refresh
  (dead-source policy: switch to an equivalent source with the same defects and document it here).
* The 61 page requests (plus one count request per indicator) on
  2026-12-11 needed no retry (no retry warning in `logs/pipeline.log`);
  timeouts and retries with back-off are implemented anyway (`src/http_client.py`), and the record count of every
  indicator was checked against `@odata.count`.

## 3. Wikipedia - List of countries by total health expenditure per capita (scraped)

* URL: https://en.wikipedia.org/wiki/List_of_countries_by_total_health_expenditure_per_capita; cached copy `wikipedia_List_of_countries_by_total_health_expenditure_per_capita_20261211.html`.
* Page footer: "This page was last edited on 1 December 2026, at 06:09 (UTC) .".
* robots.txt (cached next to the page) allows `/wiki/` pages for all user agents; our User-Agent
  identifies the project and a contact address; requests are at least 1.5 s apart.
* The first live request on 2026-12-11 returned **HTTP 429 Too Many Requests**; the retry/back-off logic
  (Retry-After respected) exists for that reason. The page was then downloaded once and is read from the cache.
* 3 `wikitable` tables: Table 1 under the heading "Organization for Economic Co-operation and Development"
  (caption: "OECD countries and others. Total health spending per capita in PPP international dollars . Not inflation-adjusted.", columns ['Area', '2024', '2023', '2022', '2021', '2020'], 52 rows),
  Table 2 under "World Health Organization" (caption: "Total health spending per capita in PPP international dollars $ . Not inflation-adjusted.", columns ['Location', 'PPP $', 'Year'],
  192 rows) and a small 2-row US/Canada table in the "Charts" section.
* **Why only the WHO table (Table 2)**: (1) it covers 192 locations, including all 68 of our
  68 in-scope countries, while the OECD table lists OECD members and a few partners - of our in-scope
  countries only ['Israel', 'South Africa'] appear there;
  (2) it comes from the same organisation and database (WHO GHED, processed by Our World in Data) as our two other
  sources, so the three can be compared like-for-like; (3) although both organisations follow the System of Health
  Accounts, the OECD table is a different compilation (OECD Health Statistics, its own revision cycle, years 2020-2024
  with `..` gaps), so mixing it in would put two databases and two vintages in one column. The OECD table is saved, unused, in
  `data/interim/wikipedia_oecd_table_NOT_USED.csv` for transparency.
* **Footnotes**: the WHO table currently has 0 `[n]` marks and 0 `<sup>` tags in its body; the reference
  mark `[1]` sits in the section text, and the caption of the Charts table has `[5]`. Footnote stripping
  (`strip_footnotes`) is applied anyway and unit-tested, because the page is edited often.
* **Values**: thousands separators ("1,465"), `..` for missing in the OECD table, one year column
  (2023: 191 rows, 2021: 1 rows).
* **Different country names**: e.g. Ivory Coast, DR Congo, Cape Verde, Palestine, Syria, Iran, Turkey, Laos, Brunei, Russia,
  South Korea (see `reports/fuzzy_match_review.csv`).
* Reliability medium (secondary source, rounded to whole dollars); readability good (HTML table); cleanliness medium
  (names, formats); longevity low-medium (page content and layout change; tables are found by section heading, not position).

## Coverage summary for the final scope (68 countries)

* In-scope countries: AGO, ARE, BDI, BEN, BFA, BHR, BWA, CAF, CIV, CMR, COD, COG, COM, CPV, DJI, DZA, EGY, ERI, ETH, GAB, GHA, GIN, GMB, GNB, GNQ, IRN, IRQ, ISR, JOR, KEN, KWT, LBN, LBR, LBY, LSO, MAR, MDG, MLI, MOZ, MRT, MUS, MWI, NAM, NER, NGA, OMN, PSE, QAT, RWA, SAU, SDN, SEN, SLE, SOM, SSD, STP, SWZ, SYC, SYR, TCD, TGO, TUN, TZA, UGA, YEM, ZAF, ZMB, ZWE.
* Countries with no World Bank/WHO spending value in some years: see `data_quality_report.md` (leading gaps);
  countries with no spending value at all: none.
