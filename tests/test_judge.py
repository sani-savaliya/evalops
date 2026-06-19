from evalops import EvalCase
from evalops.judge import LLMJudge


def case():
    return EvalCase("c", "question", "reference")


def test_judge_pass():
    j = LLMJudge("good?", call=lambda s, u: '{"score": 1.0, "pass": true, "reason": "great"}')
    sc = j(case(), "out")
    assert sc.passed and sc.value == 1.0 and sc.detail == "great"


def test_judge_strips_fences_and_fails():
    j = LLMJudge("r", call=lambda s, u: '```json\n{"score": 0.2, "pass": false}\n```')
    sc = j(case(), "out")
    assert not sc.passed and sc.value == 0.2


def test_judge_extracts_object_from_prose():
    j = LLMJudge("r", call=lambda s, u: 'Verdict: {"score": 0.9, "pass": true} ok')
    assert j(case(), "out").passed


def test_judge_call_error_is_fail():
    def boom(s, u):
        raise RuntimeError("network down")

    sc = LLMJudge("r", call=boom)(case(), "out")
    assert not sc.passed and "judge error" in sc.detail


def test_judge_unparseable_is_fail():
    sc = LLMJudge("r", call=lambda s, u: "totally not json")(case(), "out")
    assert not sc.passed and "unparseable" in sc.detail
