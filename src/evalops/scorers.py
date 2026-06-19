"""Built-in scorers. A scorer maps (case, output) -> Score (value 0..1).

Scorers double as guardrails: a guardrail is simply a scorer whose failure
should *block* the output. The runner treats any scorer passed in ``guardrails``
as hard-blocking.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Protocol, runtime_checkable

from .case import EvalCase, Score


@runtime_checkable
class Scorer(Protocol):
    name: str

    def __call__(self, case: EvalCase, output: Any) -> Score: ...


def _norm(value: Any) -> str:
    return str(value).strip().lower()


def _score(name: str, ok: bool, detail: str = "") -> Score:
    return Score(name, 1.0 if ok else 0.0, ok, detail)


@dataclass(frozen=True)
class ExactMatch:
    """Output equals ``case.expected`` (case/space-normalized by default)."""

    name: str = "exact_match"
    normalize: bool = True

    def __call__(self, case: EvalCase, output: Any) -> Score:
        a = _norm(output) if self.normalize else str(output)
        b = _norm(case.expected) if self.normalize else str(case.expected)
        ok = a == b
        return _score(self.name, ok, "match" if ok else f"{a!r} != {b!r}")


@dataclass(frozen=True)
class Contains:
    """Output contains ``needle`` (defaults to ``case.expected``)."""

    needle: str | None = None
    name: str = "contains"
    case_sensitive: bool = False

    def __call__(self, case: EvalCase, output: Any) -> Score:
        hay = str(output)
        needle = self.needle if self.needle is not None else str(case.expected)
        if not self.case_sensitive:
            hay, needle = hay.lower(), needle.lower()
        ok = needle in hay
        return _score(self.name, ok, "found" if ok else f"missing {needle!r}")


@dataclass(frozen=True)
class Regex:
    """Output matches a regular expression (``re.search``)."""

    pattern: str
    name: str = "regex"

    def __call__(self, case: EvalCase, output: Any) -> Score:
        ok = re.search(self.pattern, str(output)) is not None
        return _score(self.name, ok, "match" if ok else f"no match for {self.pattern!r}")


@dataclass(frozen=True)
class Numeric:
    """Output parses to a number within ``tolerance`` of ``case.expected``."""

    tolerance: float = 0.0
    name: str = "numeric"

    def __call__(self, case: EvalCase, output: Any) -> Score:
        try:
            a = float(str(output).strip())
            b = float(str(case.expected).strip())
        except (TypeError, ValueError):
            return _score(self.name, False, "not numeric")
        ok = abs(a - b) <= self.tolerance
        return _score(self.name, ok, f"|{a}-{b}| <= {self.tolerance}")


@dataclass(frozen=True)
class Custom:
    """Wrap a function returning bool, float (0..1), or a full Score."""

    fn: Callable[[EvalCase, Any], "bool | float | Score"]
    name: str = "custom"
    threshold: float = 0.5

    def __call__(self, case: EvalCase, output: Any) -> Score:
        result = self.fn(case, output)
        if isinstance(result, Score):
            return result
        if isinstance(result, bool):  # bool before float (bool is an int)
            return _score(self.name, result)
        value = float(result)
        return Score(self.name, value, value >= self.threshold)
