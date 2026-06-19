from evalops.cli import main

SUITE = """
from evalops import EvalCase, ExactMatch
from evalops.suite import Suite

suite = Suite(
    name="demo",
    cases=[EvalCase("a", "hi", "HI"), EvalCase("b", "yo", "YO")],
    system=lambda x: str(x).upper(),
    scorers=[ExactMatch()],
)
"""


def _write_suite(tmp_path):
    sf = tmp_path / "suite.py"
    sf.write_text(SUITE, encoding="utf-8")
    return sf


def test_cli_run_writes_html(tmp_path):
    sf = _write_suite(tmp_path)
    html = tmp_path / "r.html"
    code = main(["run", str(sf), "--html", str(html)])
    assert code == 0
    assert html.exists() and "demo" in html.read_text(encoding="utf-8")


def test_cli_baseline_update_then_gate_passes(tmp_path):
    sf = _write_suite(tmp_path)
    bl = tmp_path / "baseline.json"
    assert main(["run", str(sf), "--baseline", str(bl), "--update-baseline"]) == 0
    assert bl.exists()
    assert main(["run", str(sf), "--baseline", str(bl)]) == 0  # no regression -> exit 0
