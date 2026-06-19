import pytest

duckdb = pytest.importorskip("duckdb")

from evalops import EvalCase  # noqa: E402
from evalops.sqleval import SQLResultMatch  # noqa: E402


def _connect():
    con = duckdb.connect(":memory:")
    con.execute("CREATE TABLE t AS SELECT * FROM (VALUES (1,'a'),(2,'a'),(3,'b')) v(id, grp)")
    return con


def test_result_match_equivalent_queries_pass():
    # Two different-looking queries that return the same rows.
    case = EvalCase("q", input="count by grp", expected="SELECT grp, COUNT(*) c FROM t GROUP BY grp")
    cand = "SELECT grp, COUNT(id) c FROM t GROUP BY grp ORDER BY grp DESC"
    score = SQLResultMatch(_connect)(case, cand)
    assert score.passed  # order-independent by default


def test_result_match_wrong_answer_fails():
    case = EvalCase("q", input="count by grp", expected="SELECT grp, COUNT(*) c FROM t GROUP BY grp")
    wrong = "SELECT grp FROM t"
    assert not SQLResultMatch(_connect)(case, wrong).passed


def test_bad_sql_is_failure_not_crash():
    case = EvalCase("q", input="x", expected="SELECT 1")
    score = SQLResultMatch(_connect)(case, "SELEKT nonsense")
    assert not score.passed and "exec error" in score.detail
