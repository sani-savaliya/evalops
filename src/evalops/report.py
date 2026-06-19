"""Aggregate per-case results into run-level metrics."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import mean
from typing import Any

from .case import CaseResult


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = (len(ordered) - 1) * pct
    lo = int(k)
    hi = min(lo + 1, len(ordered) - 1)
    if lo == hi:
        return ordered[lo]
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


@dataclass
class RunResult:
    """The results of one eval run, with metric helpers."""

    results: list[CaseResult]

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def failed(self) -> int:
        return self.total - self.passed

    @property
    def errored(self) -> int:
        return sum(1 for r in self.results if r.error)

    @property
    def blocked(self) -> int:
        return sum(1 for r in self.results if r.blocked)

    @property
    def pass_rate(self) -> float:
        return self.passed / self.total if self.total else 0.0

    def scorer_rates(self) -> dict[str, float]:
        """Per-scorer pass rate across all cases."""
        agg: dict[str, list[bool]] = {}
        for result in self.results:
            for score in result.scores:
                agg.setdefault(score.scorer, []).append(score.passed)
        return {name: sum(v) / len(v) for name, v in agg.items()}

    def latencies(self) -> list[float]:
        return [r.latency_ms for r in self.results]

    def summary(self) -> dict[str, Any]:
        lat = self.latencies()
        return {
            "total": self.total,
            "passed": self.passed,
            "failed": self.failed,
            "errored": self.errored,
            "blocked": self.blocked,
            "pass_rate": round(self.pass_rate, 4),
            "scorer_rates": {k: round(v, 4) for k, v in self.scorer_rates().items()},
            "latency_ms": {
                "mean": round(mean(lat), 2) if lat else 0.0,
                "p50": round(_percentile(lat, 0.5), 2),
                "p95": round(_percentile(lat, 0.95), 2),
            },
        }


def summarize(run: RunResult) -> dict[str, Any]:
    return run.summary()
