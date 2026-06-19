"""A Suite bundles everything needed to evaluate one feature."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from .case import EvalCase
from .report import RunResult
from .runner import System, run_suite
from .scorers import Scorer


@dataclass
class Suite:
    """Declarative eval target: cases + system + scorers + guardrails + gate."""

    name: str
    cases: Sequence[EvalCase]
    system: System
    scorers: Sequence[Scorer]
    guardrails: Sequence[Scorer] = field(default_factory=tuple)
    min_pass_rate: float | None = None
    max_regressions: int = 0
    max_workers: int = 8


def execute(suite: Suite) -> RunResult:
    """Run a Suite and return its results."""
    return run_suite(
        suite.cases,
        suite.system,
        suite.scorers,
        suite.guardrails,
        max_workers=suite.max_workers,
    )
