"""Stage A (online) - ethical scraper for the Wikipedia health-expenditure page.

Ethics rules from the course brief, all implemented here:
* robots.txt is downloaded and checked with urllib.robotparser before the page
* a descriptive User-Agent with a contact e-mail is sent (config.yaml)
* at least 1 second between requests (min_delay_seconds)
* each page is downloaded ONCE into data/raw/html_cache/; every later run
  reads the cache and never contacts the live site (unless --refresh)
* no login, no personal data
"""
from __future__ import annotations

import logging
import time
import urllib.robotparser
from pathlib import Path

from .http_client import get, make_session
from .manifest import make_entry, utc_now_iso

log = logging.getLogger(__name__)


class PoliteFetcher:
    """Enforces the minimum delay between two consecutive requests."""

    def __init__(self, cfg: dict):
        w = cfg["wikipedia"]
        self.session = make_session(w["user_agent"], w["max_retries"], backoff_factor=2.0)
        self.user_agent = w["user_agent"]
        self.delay = max(1.0, float(w["min_delay_seconds"]))
        self.timeout = w["timeout_seconds"]
        self._last = 0.0

    def fetch(self, url: str):
        wait = self.delay - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)
        try:
            return get(self.session, url, self.timeout)
        finally:
            self._last = time.monotonic()


def cached_page(cache_dir: Path, prefix: str) -> Path | None:
    files = sorted(cache_dir.glob(f"{prefix}_*.html"))
    return files[-1] if files else None


def scrape(cfg: dict, stamp: str, refresh: bool = False) -> list[dict]:
    w = cfg["wikipedia"]
    cache_dir: Path = cfg["abs"]["html_cache_dir"]
    cache_dir.mkdir(parents=True, exist_ok=True)
    prefix = "wikipedia_" + w["page_url"].rstrip("/").split("/")[-1]

    hit = cached_page(cache_dir, prefix)
    if hit and not refresh:
        log.info("Wikipedia: using cached page %s - live site NOT contacted", hit.name)
        return []

    fetcher = PoliteFetcher(cfg)
    entries = []

    # 1) robots.txt
    retrieved = utc_now_iso()
    robots_resp = fetcher.fetch(w["robots_url"])
    robots_path = cache_dir / f"wikipedia_robots_{stamp}.txt"
    robots_path.write_bytes(robots_resp.content)
    entries.append(make_entry(robots_path, w["robots_url"], retrieved,
                              len(robots_resp.text.splitlines()), "robots.txt checked before scraping"))
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(robots_resp.text.splitlines())
    if not rp.can_fetch(w["user_agent"], w["page_url"]):
        raise PermissionError(f"robots.txt disallows {w['page_url']} for our User-Agent")
    log.info("robots.txt allows %s", w["page_url"])

    # 2) the article (one request, then cached)
    retrieved = utc_now_iso()
    resp = fetcher.fetch(w["page_url"])
    if "<table" not in resp.text:
        raise RuntimeError("Wikipedia response contains no table - possibly an error page; not cached")
    path = cache_dir / f"{prefix}_{stamp}.html"
    path.write_bytes(resp.content)

    from .read_raw import parse_wikipedia_tables   # local import: no network code there
    tables = parse_wikipedia_tables(path, cfg)
    entries.append(make_entry(path, w["page_url"], retrieved, len(tables["who"]),
                              f"cached HTML; WHO table rows={len(tables['who'])}; OECD table rows={len(tables['oecd'])} (OECD not used)"))
    return entries
