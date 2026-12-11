"""OPTIONAL online step: refresh the raw snapshots from the three public sources.

    python ingest.py               # download only sources that have no raw snapshot yet
    python ingest.py --refresh     # download new dated snapshots of everything
    python ingest.py --sample 10   # defense demo: fetch 10 WHO records per indicator into data/sample_download/

The default pipeline (python main.py) never calls this and works offline.
"""
from __future__ import annotations

import argparse
import logging
import time

from src.config import ensure_dirs, load_config
from src.logging_setup import setup_logging
from src.manifest import upsert_manifest


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refresh", action="store_true", help="download new dated snapshots even if raw files exist")
    ap.add_argument("--sample", type=int, metavar="N", help="download N WHO records per indicator to data/sample_download")
    args = ap.parse_args()

    cfg = load_config()
    ensure_dirs(cfg)
    setup_logging(cfg["abs"]["log_file"], cfg["logging"]["level"])
    log = logging.getLogger("ingest")

    from src import ingest_who
    if args.sample:
        out = ingest_who.sample(cfg, args.sample)
        log.info("Sample download finished: %s (raw data and manifest untouched)", out)
        return

    from src import ingest_wikipedia, ingest_worldbank
    stamp = time.strftime("%Y%m%d", time.gmtime())
    log.info("=== INGESTION (online) started, stamp=%s refresh=%s ===", stamp, args.refresh)
    entries = []
    entries += ingest_worldbank.download_indicators(cfg, stamp, args.refresh)
    entries += ingest_who.download_all(cfg, stamp, args.refresh)
    entries += ingest_wikipedia.scrape(cfg, stamp, args.refresh)
    if entries:
        upsert_manifest(cfg["abs"]["manifest"], entries)
    log.info("=== INGESTION finished: %d new raw files ===", len(entries))


if __name__ == "__main__":
    main()
