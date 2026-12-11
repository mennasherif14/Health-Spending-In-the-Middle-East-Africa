"""One place for HTTP behaviour: timeouts, retries with exponential back-off,
Retry-After on HTTP 429, and a descriptive User-Agent.
Only the ingestion modules import this; the offline pipeline never does."""
from __future__ import annotations

import logging
import time

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

log = logging.getLogger(__name__)


def make_session(user_agent: str, max_retries: int, backoff_factor: float) -> requests.Session:
    retry = Retry(
        total=max_retries,
        connect=max_retries,
        read=max_retries,
        status=max_retries,
        backoff_factor=backoff_factor,              # sleeps 0, 2*b, 4*b, ... seconds
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset(["GET"]),
        respect_retry_after_header=True,            # honour Retry-After on 429/503
        raise_on_status=False,
    )
    s = requests.Session()
    s.headers.update({"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"})
    adapter = HTTPAdapter(max_retries=retry)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def get(session: requests.Session, url: str, timeout: float, params: dict | None = None) -> requests.Response:
    """GET with a (connect, read) timeout; raises for any final non-2xx status."""
    t0 = time.monotonic()
    resp = session.get(url, params=params, timeout=(10, timeout))
    log.info("GET %s -> %s (%.1fs, %d bytes)", resp.url, resp.status_code, time.monotonic() - t0, len(resp.content))
    resp.raise_for_status()
    return resp
