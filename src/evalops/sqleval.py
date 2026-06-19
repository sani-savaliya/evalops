"""Execution-based SQL grading.

The right way to grade generated SQL is not string comparison — two correct
queries can look completely different. Run the generated query and the gold
query against the same database and compare their **result sets**. This is the
scorer that actually tells you whether an NL->SQL feature is correct.

``duckdb`` is an optional dependency: ``pip install "evalops[sql]"``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from .case import EvalCase, Score


def _rowkey(row: Any) -> tuple[str, ...]:
    return tuple("∅" if c is None else str(c) for c in row)


@dataclass(frozen=True)
class SQLResultMatch:
    """Grade by result-set equality against ``case.expected`` (the gold SQL).

    ``connect`` returns a fresh DB connection with the data loaded (e.g. a
    DuckDB connection). ``ordered=True`` requires row order to match too.
    """

    connect: Callable[[], Any]
    name: str = "sql_result_match"
    ordered: bool = False

    def __call__(self, case: EvalCase, output: Any) -> Score:
        gold = str(case.expected)
        candidate = str(output)
        try:
            conn = self.connect()
            try:
                got = conn.execute(candidate).fetchall()
                want = conn.execute(gold).fetchall()
            finally:
                conn.close()
        except Exception as exc:  # noqa: BLE001 - bad SQL is a failure, not a crash
            return Score(self.name, 0.0, False, f"exec error: {exc}")

        if self.ordered:
            ok = [_rowkey(r) for r in got] == [_rowkey(r) for r in want]
        else:
            ok = sorted(_rowkey(r) for r in got) == sorted(_rowkey(r) for r in want)

        detail = f"{len(got)} rows vs gold {len(want)}"
        return Score(self.name, 1.0 if ok else 0.0, ok, detail if ok else f"mismatch: {detail}")
