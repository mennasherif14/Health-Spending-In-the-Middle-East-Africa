# Schedule and retry plan

## What runs when

| job | command | when | network |
|---|---|---|---|
| Refresh raw snapshots | `python ingest.py --refresh` | quarterly, 1st Monday of Jan/Apr/Jul/Oct at 03:15 UTC (WHO GHED and WDI publish a few updates a year; more often only creates near-identical snapshots) | yes |
| Offline pipeline | `python main.py` | right after every refresh, and before every hand-in/defense | no |
| Tests | `python -m pytest -q` | after every code change and after the pipeline | no |

### cron (Linux / macOS), times in UTC
```
CRON_TZ=UTC
15 3 1-7 1,4,7,10 1  cd /path/to/team_XX_health_spending_mea && python ingest.py --refresh >> logs/cron.log 2>&1 && python main.py >> logs/cron.log 2>&1
```
(`1-7` + weekday `1` = first Monday; cron treats day-of-month OR weekday, so wrap in a check
`[ "$(date -u +\%d)" -le 7 ]` if your cron does not support that combination.)

### Windows Task Scheduler
Trigger: monthly, months Jan/Apr/Jul/Oct, first Monday, 05:15 Cairo time (= 03:15 UTC in winter);
Action: `python.exe ingest.py --refresh` then `python.exe main.py`, start in the project folder.

## Retry plan

1. **HTTP level (automatic)** - `src/http_client.py`: every GET has a (10 s connect, 30 s read) timeout and up to
   5 retries (4 for Wikipedia) with exponential back-off (1 s, 2 s, 4 s, ...) on connection errors and on
   HTTP 429/500/502/503/504; `Retry-After` is respected (Wikipedia answered 429 once on 2026-12-11).
2. **Data level (automatic)** - WHO: the number of records received must equal `@odata.count`, every page must be
   non-empty and valid JSON; World Bank: the download must be a zip; Wikipedia: the response must contain a `<table>`.
   If a check fails, ingestion stops with an error and **nothing is added to the manifest**, so the previous
   snapshot stays in use.
3. **Job level (manual)** - if `ingest.py` fails, re-run it once after 1 hour; if it fails again the next day,
   follow the dead-source policy: investigate (URL moved? indicator code changed? API retired?), switch to an
   equivalent source with the same kinds of defects and document the change in `reports/source_evaluation.md`.
4. **Raw files are never overwritten**: a refresh writes new dated files (`*_YYYYMMDD.*`) and new manifest rows; the
   pipeline uses the newest dated snapshot that is listed in the manifest.
