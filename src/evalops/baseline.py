"""Baselines and the regression gate — the CI backbone.

Save a run as the baseline, then on every change re-run and ``compare``. The
gate fails (so CI fails) if the pass rate drops below a floor or if any case
that used to pass now fails. This is what stops a prompt tweak or model swap
from silently degrading a deployed feature.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .report import RunResult


def run_to_record(run: RunResult) -> dict[str, Any]:
    """Serialize a run to a compact, diff-friendly baseline record."""
    return {
        "summary": run.summary(),
        "cases": {
            r.case_id: {
                "passed": r.passed,
                "blocked": r.blocked,
                "scores": {s.scorer: s.passed for s in r.scores},
            }
            for r in run.results
        },
    }


def save_baseline(run: RunResult, path: str | Path) -> None:
    Path(path).write_text(json.dumps(run_to_record(run), indent=2), encoding="utf-8")


def load_baseline(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


@dataclass(frozen=True)
class GateResult:
    """Verdict of comparing a run to its baseline."""

    ok: bool
    pass_rate: float
    baseline_pass_rate: float
    regressions: tuple[str, ...] = ()   # passed before, fail now
    fixes: tuple[str, ...] = ()         # failed before, pass now
    new_cases: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()

    def render(self) -> str:
        verdict = "PASS" if self.ok else "FAIL"
        lines = [
            f"GATE {verdict}",
            f"  pass rate: {self.pass_rate:.1%} (baseline {self.baseline_pass_rate:.1%})",
            f"  regressions: {len(self.regressions)}  fixes: {len(self.fixes)}  new: {len(self.new_cases)}",
        ]
        if self.regressions:
            lines.append("  regressed: " + ", ".join(self.regressions))
        for reason in self.reasons:
            lines.append(f"  ! {reason}")
        return "\n".join(lines)


def compare(
    run: RunResult,
    baseline: dict[str, Any],
    min_pass_rate: float | None = None,
    max_regressions: int = 0,
) -> GateResult:
    """Compare ``run`` to a baseline record and decide if the gate passes."""
    base_cases: dict[str, Any] = baseline.get("cases", {})
    current = {r.case_id: r.passed for r in run.results}

    regressions = tuple(
        cid for cid, info in base_cases.items()
        if info.get("passed") and cid in current and not current[cid]
    )
    fixes = tuple(
        cid for cid, info in base_cases.items()
        if not info.get("passed") and cid in current and current[cid]
    )
    new_cases = tuple(cid for cid in current if cid not in base_cases)

    base_rate = float(baseline.get("summary", {}).get("pass_rate", 0.0))

    reasons: list[str] = []
    if len(regressions) > max_regressions:
        reasons.append(
            f"{len(regressions)} regression(s) > allowed {max_regressions}"
        )
    if min_pass_rate is not None and run.pass_rate < min_pass_rate:
        reasons.append(
            f"pass rate {run.pass_rate:.1%} < floor {min_pass_rate:.1%}"
        )

    return GateResult(
        ok=not reasons,
        pass_rate=run.pass_rate,
        baseline_pass_rate=base_rate,
        regressions=regressions,
        fixes=fixes,
        new_cases=new_cases,
        reasons=tuple(reasons),
    )
