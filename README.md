# EvalOps

**A reliability harness for LLM features — the thing you build to *prove* an AI
deployment works, and to keep it working.**

Anyone can demo an LLM feature. The job of deploying one into a customer's
environment is proving it's correct often enough to trust, catching the cases
where it isn't, and blocking a regression before it ships. EvalOps is that layer:
datasets → run the system → grade with real scorers (including
**execution-based** and **LLM-as-judge**) → enforce guardrails → compare against
a baseline → **fail CI if quality drops.**

```
 dataset ─▶ system under test ─▶ guardrails ─▶ scorers ─▶ report ─▶ baseline gate
 (cases)    (any LLM feature)    (hard-block)  (graded)   (metrics)  (CI exit code)
```

---

## Why this exists (the engagement view)

A forward-deployed engineer ships an AI feature against a customer's real data.
The first question that actually matters is *"how do we know it works?"* — and
the second is *"how do we keep it working after the next prompt or model
change?"* EvalOps answers both:

- **Datasets** of labeled cases (`JSONL` / `JSON` / `YAML`) — the ground truth.
- **Scorers** that grade outputs the way the task is actually judged: exact /
  contains / regex / numeric, and **execution-based** (run generated SQL,
  compare result sets). **LLM-as-judge** (rubric grading) lands next.
- **Guardrails** that hard-block unsafe output (PII, oversize, invalid JSON)
  regardless of score.
- **Regression gate**: store a baseline, re-run on every change, and exit
  non-zero if the pass rate drops or any case flips pass→fail.
- **Trace report**: HTML view of every case, output, score, and verdict — lands
  next (the metrics report is already there).

---

## Quick start

```python
from evalops import EvalCase, ExactMatch, run_suite, summarize

cases = [
    EvalCase("greet", input="hi",  expected="HI"),
    EvalCase("yell",  input="yo",  expected="YO"),
]

def system(text: str) -> str:          # your LLM feature goes here
    return text.upper()

run = run_suite(cases, system, scorers=[ExactMatch()])
print(summarize(run))
# {'total': 2, 'passed': 2, 'pass_rate': 1.0, 'scorer_rates': {'exact_match': 1.0}, ...}
```

Guardrails block bad output even when a scorer would pass:

```python
from evalops import Custom, Contains, run_case, Score

def no_secret(case, output):
    ok = "secret" not in str(output)
    return Score("no_secret", 1.0 if ok else 0.0, ok)

res = run_case(case, system, scorers=[Contains(needle="secret")],
               guardrails=[Custom(no_secret)])
assert res.blocked  # output is blocked regardless of the scorer
```

---

## Install

```bash
python -m venv .venv && . .venv/Scripts/activate   # Windows
pip install -e ".[dev]"
pytest
```

`pip install -e ".[judge]"` adds the OpenAI SDK for the LLM-as-judge scorer
(works with any OpenAI-compatible provider — NVIDIA, Groq, Gemini, OpenAI).

---

## Status

| Milestone | State |
|---|---|
| Core: cases, scorers, concurrent runner, metrics report, dataset loaders | ✅ done, tested |
| Guardrail/policy layer (PII, max-length, JSON-valid) | ✅ done, tested |
| Execution-based SQL scorer (result-set grading) | ✅ done, tested |
| Baseline compare + regression gate (CI exit code) | ✅ done, tested |
| Showcase: grade OpsPilot's NL→SQL — **live on NVIDIA Llama-3.3-70B, 8/8, gate PASS** | ✅ done |
| CI workflow (pytest, py 3.11–3.13) | ✅ done |
| LLM-as-judge scorer (provider-agnostic, fixture mode for key-free CI) | 🔜 next |
| CLI (`evalops run/report/gate`) + HTML trace report | 🔜 next |

---

## License

Apache-2.0. Copyright 2026 Sunny.
