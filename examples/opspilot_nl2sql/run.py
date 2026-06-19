"""Showcase: grade OpsPilot's NL->SQL feature with EvalOps.

- system under test : opspilot.nl2sql.question_to_sql (any OpenAI-compatible LLM)
- guardrail         : opspilot.sqlsafe.validate_select (block non-SELECT output)
- scorer            : execution-based result-set match against gold SQL
- gate              : compare to baseline.json, fail on regression / pass-rate floor

Run (needs an LLM key):
    set OPSPILOT_LLM_PROVIDER=nvidia
    set OPSPILOT_LLM_API_KEY=nvapi-...
    python examples/opspilot_nl2sql/run.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
OPSPILOT_SRC = Path(r"C:\Users\Sunny\SunnyCode\opspilot\src")
sys.path.insert(0, str(OPSPILOT_SRC))

from evalops import (  # noqa: E402
    Custom,
    Score,
    compare,
    load_baseline,
    load_cases,
    run_suite,
    save_baseline,
    summarize,
)
from evalops.sqleval import SQLResultMatch  # noqa: E402
from opspilot import nl2sql  # noqa: E402
from opspilot.sqlsafe import UnsafeSQLError, validate_select  # noqa: E402

EXAMPLES = Path(r"C:\Users\Sunny\SunnyCode\opspilot\examples")


def _csv(name: str) -> str:
    return str(EXAMPLES / name).replace("\\", "/")


def make_conn():
    con = duckdb.connect(":memory:")
    con.execute(f"CREATE TABLE orders AS SELECT * FROM read_csv_auto('{_csv('orders.csv')}')")
    con.execute(f"CREATE TABLE customers AS SELECT * FROM read_csv_auto('{_csv('customers.csv')}')")
    return con


def schema_text() -> str:
    con = make_conn()
    try:
        parts = []
        for table in ("orders", "customers"):
            cols = con.execute(f"DESCRIBE {table}").fetchall()
            parts.append(f"Table {table}(" + ", ".join(f"{c[0]} {c[1]}" for c in cols) + ")")
        return "\n".join(parts)
    finally:
        con.close()


SCHEMA = schema_text()


def system(question: str) -> str:
    return nl2sql.question_to_sql(SCHEMA, question)


def safety_guard(case, output) -> Score:
    try:
        validate_select(str(output))
        return Score("sql_safe", 1.0, True, "select-only")
    except UnsafeSQLError as exc:
        return Score("sql_safe", 0.0, False, f"unsafe: {exc}")


def main() -> int:
    if not nl2sql.llm_enabled():
        print("No LLM key set. Set OPSPILOT_LLM_PROVIDER + OPSPILOT_LLM_API_KEY.")
        return 2

    cases = load_cases(HERE / "dataset.yaml")
    run = run_suite(
        cases,
        system,
        scorers=[SQLResultMatch(make_conn)],
        guardrails=[Custom(safety_guard, name="sql_safe")],
        max_workers=4,
    )

    print(json.dumps(summarize(run), indent=2))
    print("-" * 60)
    for r in sorted(run.results, key=lambda x: x.case_id):
        mark = "PASS " if r.passed else ("BLOCK" if r.blocked else "FAIL ")
        print(f"[{mark}] {r.case_id:20s} -> {str(r.output)[:80]}")
    print("-" * 60)

    baseline = HERE / "baseline.json"
    if baseline.exists():
        gate = compare(run, load_baseline(baseline), min_pass_rate=0.75)
        print(gate.render())
        return 0 if gate.ok else 1
    save_baseline(run, baseline)
    print(f"Saved baseline -> {baseline.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
