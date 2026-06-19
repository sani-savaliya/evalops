"""Run a system under test over a dataset, applying guardrails + scorers."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from time import perf_counter
from typing import Any, Callable, Sequence

from .case import CaseResult, EvalCase
from .report import RunResult
from .scorers import Scorer

# A system under test: receives a case's input, returns an output.
System = Callable[[Any], Any]


def run_case(
    case: EvalCase,
    system: System,
    scorers: Sequence[Scorer],
    guardrails: Sequence[Scorer] = (),
) -> CaseResult:
    """Execute one case: run the system, apply guardrails, then scorers.

    A failing guardrail blocks the case (``blocked=True``, ``passed=False``).
    An exception from the system is captured as ``error`` (never raised).
    """
    started = perf_counter()
    try:
        output = system(case.input)
    except Exception as exc:  # noqa: BLE001 - failures are data, not crashes
        elapsed = (perf_counter() - started) * 1000
        return CaseResult(case.id, None, (), False, elapsed, error=str(exc))
    elapsed = (perf_counter() - started) * 1000

    guard_scores = []
    blocked = False
    for guard in guardrails:
        verdict = guard(case, output)
        guard_scores.append(verdict)
        if not verdict.passed:
            blocked = True

    scores = [scorer(case, output) for scorer in scorers]
    passed = (not blocked) and all(s.passed for s in scores)
    return CaseResult(
        case.id, output, tuple(guard_scores + scores), passed, elapsed, blocked=blocked
    )


def run_suite(
    cases: Sequence[EvalCase],
    system: System,
    scorers: Sequence[Scorer],
    guardrails: Sequence[Scorer] = (),
    max_workers: int = 8,
) -> RunResult:
    """Run every case (concurrently by default) and collect results in order."""
    cases = list(cases)
    results: list[CaseResult | None] = [None] * len(cases)

    if max_workers <= 1:
        for i, case in enumerate(cases):
            results[i] = run_case(case, system, scorers, guardrails)
    else:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            fut_to_index = {
                pool.submit(run_case, case, system, scorers, guardrails): i
                for i, case in enumerate(cases)
            }
            for fut in as_completed(fut_to_index):
                results[fut_to_index[fut]] = fut.result()

    return RunResult([r for r in results if r is not None])
