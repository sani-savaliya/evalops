"""EvalOps suite: grade OpsPilot's NL->SQL feature.

Run it with the CLI (needs an LLM key for the system under test):

    set OPSPILOT_LLM_PROVIDER=nvidia
    set OPSPILOT_LLM_API_KEY=nvapi-...
    evalops run examples/opspilot_nl2sql/suite.py \
        --baseline examples/opspilot_nl2sql/baseline.json --html report.html

- system under test : opspilot.nl2sql.question_to_sql (any OpenAI-compatible LLM)
- guardrail         : opspilot.sqlsafe.validate_select (block non-SELECT output)
- scorer            : execution-based result-set match against gold SQL
"""

from __future__ import annotations

import sys
from pathlib import Path

import duckdb

from evalops import Custom, EvalCase, Score, Suite, load_cases
from evalops.sqleval import SQLResultMatch

HERE = Path(__file__).resolve().parent
OPSPILOT_SRC = Path(__file__).resolve().parents[3] / "opspilot" / "src"
sys.path.insert(0, str(OPSPILOT_SRC))

from opspilot import nl2sql  # noqa: E402
from opspilot.sqlsafe import UnsafeSQLError, validate_select  # noqa: E402

EXAMPLES = OPSPILOT_SRC.parent / "examples"


def _csv(name: str) -> str:
    return str(EXAMPLES / name).replace("\\", "/")


def make_conn():
    con = duckdb.connect(":memory:")
    con.execute(f"CREATE TABLE orders AS SELECT * FROM read_csv_auto('{_csv('orders.csv')}')")
    con.execute(f"CREATE TABLE customers AS SELECT * FROM read_csv_auto('{_csv('customers.csv')}')")
    return con


def _schema_text() -> str:
    con = make_conn()
    try:
        parts = []
        for table in ("orders", "customers"):
            cols = con.execute(f"DESCRIBE {table}").fetchall()
            parts.append(f"Table {table}(" + ", ".join(f"{c[0]} {c[1]}" for c in cols) + ")")
        return "\n".join(parts)
    finally:
        con.close()


SCHEMA = _schema_text()


def system(question: str) -> str:
    return nl2sql.question_to_sql(SCHEMA, question)


def safety_guard(case: EvalCase, output) -> Score:
    try:
        validate_select(str(output))
        return Score("sql_safe", 1.0, True, "select-only")
    except UnsafeSQLError as exc:
        return Score("sql_safe", 0.0, False, f"unsafe: {exc}")


suite = Suite(
    name="OpsPilot NL→SQL",
    cases=load_cases(HERE / "dataset.yaml"),
    system=system,
    scorers=[SQLResultMatch(make_conn)],
    guardrails=[Custom(safety_guard, name="sql_safe")],
    min_pass_rate=0.75,
    max_workers=4,
)
