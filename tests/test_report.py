from evalops import CaseResult, RunResult, Score, summarize


def _r(cid, passed, latency, scores, error=None, blocked=False):
    return CaseResult(cid, "out", tuple(scores), passed, latency, error=error, blocked=blocked)


def test_summary_metrics():
    run = RunResult([
        _r("1", True, 10.0, [Score("exact", 1.0, True)]),
        _r("2", False, 30.0, [Score("exact", 0.0, False)]),
        _r("3", True, 20.0, [Score("exact", 1.0, True)]),
        _r("4", False, 100.0, [Score("exact", 0.0, False)], error="boom"),
    ])
    s = summarize(run)
    assert s["total"] == 4
    assert s["passed"] == 2
    assert s["pass_rate"] == 0.5
    assert s["errored"] == 1
    assert s["scorer_rates"]["exact"] == 0.5
    assert s["latency_ms"]["p50"] >= 10.0
    assert s["latency_ms"]["mean"] == 40.0


def test_blocked_counted():
    run = RunResult([_r("1", False, 5.0, [Score("g", 0.0, False)], blocked=True)])
    assert summarize(run)["blocked"] == 1
