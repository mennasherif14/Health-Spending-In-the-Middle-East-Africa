"""Change log and rejected-records bookkeeping shared by every stage.

cleaning_changelog.csv columns (course skeleton):
    step, column, rule, rows_affected, before/after example
plus 'source' and 'stage' so each entry can be found in the code.
"""
from __future__ import annotations

import logging

import pandas as pd

log = logging.getLogger(__name__)


class ChangeLog:
    COLUMNS = ["step", "stage", "source", "column", "rule", "rows_affected", "before_example", "after_example"]

    def __init__(self):
        self.entries: list[dict] = []

    def add(self, step: str, stage: str, source: str, column: str, rule: str,
            rows_affected: int, before="", after="") -> None:
        self.entries.append({"step": step, "stage": stage, "source": source, "column": column, "rule": rule,
                             "rows_affected": int(rows_affected), "before_example": str(before)[:200],
                             "after_example": str(after)[:200]})
        log.info("[%s] %s | %s | %s -> %d rows", step, source, column, rule, rows_affected)

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.entries, columns=self.COLUMNS)


class Rejects:
    """Collects rejected records per source; every record carries a reason."""

    def __init__(self):
        self.parts: dict[str, list[pd.DataFrame]] = {}

    def add(self, source: str, rows: pd.DataFrame, reason: str, step: str) -> None:
        if rows.empty:
            return
        r = rows.copy()
        r["reject_reason"] = reason
        r["reject_step"] = step
        self.parts.setdefault(source, []).append(r)

    def frame(self, source: str) -> pd.DataFrame:
        parts = self.parts.get(source, [])
        return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["reject_reason", "reject_step"])

    def counts(self, source: str) -> pd.Series:
        f = self.frame(source)
        return f["reject_reason"].value_counts() if len(f) else pd.Series(dtype=int)


def example(df: pd.DataFrame, cols: list[str]) -> str:
    """Short 'col=value; ...' text of the first row, for change-log examples."""
    if df.empty:
        return ""
    row = df.iloc[0]
    return "; ".join(f"{c}={row[c]}" for c in cols if c in df.columns)
