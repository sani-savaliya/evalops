"""EvalOps — a reliability harness for LLM features."""

from __future__ import annotations

from .baseline import GateResult, compare, load_baseline, run_to_record, save_baseline
from .case import CaseResult, EvalCase, Score
from .dataset import load_cases
from .guardrails import JSONValid, MaxLength, NoPII
from .htmlreport import render as render_html
from .judge import LLMJudge
from .report import RunResult, summarize
from .runner import System, run_case, run_suite
from .scorers import Contains, Custom, ExactMatch, Numeric, Regex, Scorer
from .suite import Suite, execute

# SQLResultMatch lives in a submodule to keep duckdb optional:
#   from evalops.sqleval import SQLResultMatch

__version__ = "0.1.0"

__all__ = [
    "EvalCase",
    "Score",
    "CaseResult",
    "Scorer",
    "ExactMatch",
    "Contains",
    "Regex",
    "Numeric",
    "Custom",
    "MaxLength",
    "NoPII",
    "JSONValid",
    "run_case",
    "run_suite",
    "System",
    "RunResult",
    "summarize",
    "load_cases",
    "save_baseline",
    "load_baseline",
    "run_to_record",
    "compare",
    "GateResult",
    "LLMJudge",
    "Suite",
    "execute",
    "render_html",
]
