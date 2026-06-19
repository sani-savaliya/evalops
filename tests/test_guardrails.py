from evalops import EvalCase
from evalops.guardrails import JSONValid, MaxLength, NoPII


def case():
    return EvalCase("c", "x")


def test_max_length():
    g = MaxLength(5)
    assert g(case(), "hi").passed
    assert not g(case(), "way too long").passed


def test_no_pii_blocks_email_and_ssn():
    g = NoPII()
    assert g(case(), "all clear").passed
    assert not g(case(), "reach me at a@b.com").passed
    assert not g(case(), "ssn 123-45-6789").passed


def test_json_valid():
    g = JSONValid()
    assert g(case(), '{"a": 1}').passed
    assert g(case(), {"a": 1}).passed       # dict passes
    assert not g(case(), "not json").passed
