import json

from evalops import load_cases


def test_load_jsonl(tmp_path):
    p = tmp_path / "cases.jsonl"
    p.write_text(
        json.dumps({"id": "q1", "input": "hi", "expected": "HI", "tags": ["smoke"]}) + "\n"
        + json.dumps({"input": "yo", "expected": "YO"}) + "\n",
        encoding="utf-8",
    )
    cases = load_cases(p)
    assert len(cases) == 2
    assert cases[0].id == "q1" and cases[0].tags == ("smoke",)
    assert cases[1].id == "case-1"  # auto id


def test_load_yaml(tmp_path):
    p = tmp_path / "cases.yaml"
    p.write_text(
        "cases:\n  - id: a\n    input: hi\n    expected: HI\n  - input: yo\n    expected: YO\n",
        encoding="utf-8",
    )
    cases = load_cases(p)
    assert len(cases) == 2 and cases[0].id == "a"


def test_unsupported_format(tmp_path):
    p = tmp_path / "cases.txt"
    p.write_text("nope", encoding="utf-8")
    try:
        load_cases(p)
        assert False, "expected ValueError"
    except ValueError:
        pass
