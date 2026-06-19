"""Core immutable data model: cases, scores, and per-case results."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class EvalCase:
    """One labeled test case fed to the system under evaluation.

    ``input`` is whatever the system receives; ``expected`` is the gold answer
    (optional — some scorers grade by rubric or execution instead).
    """

    id: str
    input: Any
    expected: Any = None
    tags: tuple[str, ...] = ()
    metadata: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Score:
    """A single grader's verdict on one case. ``value`` is normalized 0..1."""

    scorer: str
    value: float
    passed: bool
    detail: str = ""


@dataclass(frozen=True)
class CaseResult:
    """The system's output for a case plus every grader's verdict."""

    case_id: str
    output: Any
    scores: tuple[Score, ...]
    passed: bool
    latency_ms: float
    error: str | None = None
    blocked: bool = False
