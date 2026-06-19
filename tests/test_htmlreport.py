from evalops import CaseResult, EvalCase, RunResult, Score, render_html


def test_render_contains_key_bits():
    run = RunResult([
        CaseResult("c1", "SELECT 1", (Score("exact", 1.0, True, "ok"),), True, 12.3),
        CaseResult("c2", "oops", (Score("exact", 0.0, False, "no"),), False, 8.0),
    ])
    html = render_html("My Suite", run, [EvalCase("c1", "how many?", "1"), EvalCase("c2", "x", "y")])
    assert "My Suite" in html
    assert "c1" in html and "c2" in html
    assert "PASS" in html and "FAIL" in html
    assert "how many?" in html  # input is rendered
    assert "50%" in html        # pass rate
