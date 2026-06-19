from evalops import CaseResult, RunResult, Score
from evalops.baseline import compare, load_baseline, run_to_record, save_baseline


def _run(passed_map):
    return RunResult([
        CaseResult(cid, "o", (Score("exact", 1.0 if p else 0.0, p),), p, 1.0)
        for cid, p in passed_map.items()
    ])


def test_save_and_load_roundtrip(tmp_path):
    run = _run({"a": True, "b": False})
    p = tmp_path / "baseline.json"
    save_baseline(run, p)
    rec = load_baseline(p)
    assert rec["cases"]["a"]["passed"] is True
    assert rec["summary"]["pass_rate"] == 0.5


def test_gate_passes_when_no_regression():
    baseline = run_to_record(_run({"a": True, "b": False}))
    current = _run({"a": True, "b": True})  # b got fixed
    g = compare(current, baseline)
    assert g.ok
    assert g.fixes == ("b",)
    assert g.regressions == ()


def test_gate_fails_on_regression():
    baseline = run_to_record(_run({"a": True, "b": True}))
    current = _run({"a": True, "b": False})  # b regressed
    g = compare(current, baseline)
    assert not g.ok
    assert g.regressions == ("b",)
    assert "regression" in g.reasons[0]


def test_gate_fails_below_pass_floor():
    baseline = run_to_record(_run({"a": True}))
    current = _run({"a": True, "b": False, "c": False})  # new failures, low rate
    g = compare(current, baseline, min_pass_rate=0.8)
    assert not g.ok
    assert any("floor" in r for r in g.reasons)
    assert set(g.new_cases) == {"b", "c"}
