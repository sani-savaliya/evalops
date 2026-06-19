from evalops import Contains, Custom, EvalCase, ExactMatch, Score, run_case, run_suite


def upper(x):
    return str(x).upper()


def test_run_case_pass_and_fail():
    ok = run_case(EvalCase("a", "hi", "HI"), upper, [ExactMatch()])
    assert ok.passed and ok.output == "HI" and ok.latency_ms >= 0

    bad = run_case(EvalCase("b", "hi", "BYE"), upper, [ExactMatch()])
    assert not bad.passed


def test_run_case_captures_errors():
    def boom(_):
        raise ValueError("kaboom")

    res = run_case(EvalCase("c", "x"), boom, [ExactMatch()])
    assert not res.passed
    assert res.error and "kaboom" in res.error
    assert res.output is None


def test_guardrail_blocks():
    def no_secret(case, output):
        ok = "secret" not in str(output)
        return Score("no_secret", 1.0 if ok else 0.0, ok)

    guard = Custom(no_secret)
    res = run_case(
        EvalCase("d", "x", "X"),
        lambda _: "secret",
        [Contains(needle="secret")],  # would pass...
        guardrails=[guard],            # ...but the guardrail blocks
    )
    assert res.blocked and not res.passed


def test_run_suite_pass_rate():
    cases = [EvalCase(str(i), "hi", "HI" if i % 2 == 0 else "NO") for i in range(4)]
    run = run_suite(cases, upper, [ExactMatch()], max_workers=4)
    assert run.total == 4
    assert run.passed == 2
    assert run.pass_rate == 0.5
