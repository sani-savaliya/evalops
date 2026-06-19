"""Load eval datasets from JSONL, JSON, or YAML into EvalCase objects."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .case import EvalCase


def _to_case(obj: dict[str, Any], idx: int) -> EvalCase:
    return EvalCase(
        id=str(obj.get("id", f"case-{idx}")),
        input=obj.get("input"),
        expected=obj.get("expected"),
        tags=tuple(obj.get("tags", []) or ()),
        metadata=obj.get("metadata", {}) or {},
    )


def load_cases(path: str | Path) -> list[EvalCase]:
    """Read a dataset file. ``.jsonl`` (one object/line), ``.json``, or ``.yaml``.

    A top-level ``{"cases": [...]}`` wrapper is accepted for any format.
    """
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    suffix = p.suffix.lower()

    if suffix in (".yaml", ".yml"):
        import yaml

        data = yaml.safe_load(text) or []
    elif suffix == ".jsonl":
        data = [json.loads(line) for line in text.splitlines() if line.strip()]
    elif suffix == ".json":
        data = json.loads(text)
    else:
        raise ValueError(f"Unsupported dataset format: {suffix!r}")

    if isinstance(data, dict):
        data = data.get("cases", [])
    return [_to_case(obj, i) for i, obj in enumerate(data)]
