"""One command, offline:   python main.py

Runs the whole pipeline from the saved raw data in data/raw/ (hash check ->
reshape -> clean -> integrate -> analyse -> validate -> figures -> publish).
It never downloads anything; to refresh the sources run `python ingest.py`.

Options
  --from-stage STAGE   re-run from one stage using the state saved by the previous stage
  --only               with --from-stage: run just that one stage
  --trace ISO3 YEAR    print the raw records and change-log steps behind one final row
  --trace-random N     trace N random final rows (defense check)
"""
from __future__ import annotations

import argparse
import sys

from src.config import load_config
from src.logging_setup import setup_logging
from src.pipeline import STAGES, run


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from-stage", choices=STAGES, default="verify")
    ap.add_argument("--only", action="store_true")
    ap.add_argument("--trace", nargs=2, metavar=("ISO3", "YEAR"))
    ap.add_argument("--trace-random", type=int, metavar="N")
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()
    cfg = load_config()
    setup_logging(cfg["abs"]["log_file"], cfg["logging"]["level"])
    if args.trace or args.trace_random:
        from src.trace import trace_main
        return trace_main(cfg, args.trace, args.trace_random, args.seed)
    s = run(args.from_stage, args.only)
    if "validation" in s:
        failed = s["validation"][~s["validation"]["passed"]]
        if len(failed):
            print(f"\n{len(failed)} validation check(s) FAILED - see reports/validation_report.md")
            return 1
    print(f"\nOK - final dataset {s['final'].shape[0]} rows x {s['final'].shape[1]} columns "
          f"-> data/final/health_indicators_by_country_year.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
