from evalops import Contains, Custom, EvalCase, ExactMatch, Numeric, Regex, Score


def case(expected=None, **kw):
    return EvalCase(id="c", input=kw.get("input", "x"), expected=expected)


def test_exact_match_normalizes():
    s = ExactMatch()
    assert s(case(expected="North"), "  north ").passed
    assert not s(case(expected="North"), "south").passed


def test_exact_match_strict():
    s = ExactMatch(normalize=False)
    assert not s(case(expected="North"), "north").passed


def test_contains_uses_expected_by_default():
    s = Contains()
    assert s(case(expected="error"), "fatal ERROR here").passed
    assert not s(case(expected="error"), "all good").passed


def test_contains_explicit_needle():
    s = Contains(needle="SELECT", case_sensitive=True)
    assert s(case(), "SELECT 1").passed
    assert not s(case(), "select 1").passed


def test_regex():
    s = Regex(r"\d{3}-\d{4}")
    assert s(case(), "call 555-1234").passed
    assert not s(case(), "no number").passed


def test_numeric_tolerance():
    s = Numeric(tolerance=0.5)
    assert s(case(expected="10"), "10.4").passed
    assert not s(case(expected="10"), "12").passed
    assert not s(case(expected="10"), "not a number").passed


def test_custom_bool_float_and_score():
    assert Custom(lambda c, o: True)(case(), "x").passed
    assert Custom(lambda c, o: 0.9)(case(), "x").passed
    assert not Custom(lambda c, o: 0.2)(case(), "x").passed
    forced = Custom(lambda c, o: Score("z", 1.0, True, "ok"))(case(), "x")
    assert forced.scorer == "z" and forced.passed
