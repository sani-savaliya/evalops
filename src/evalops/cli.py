"""``evalops`` command line: run a suite, write a report, gate on a baseline.

A suite file is a Python module that defines a module-level ``suite = Suite(...)``.

    evalops run path/to/suite.py --html report.html --baseline baseline.json
    evalops run path/to/suite.py --baseline baseline.json --update-baseline
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

from .baseline import compare, load_baseline, save_baseline
from .htmlreport import render
from .suite import Suite, execute


def _load_suite(path: str) -> Suite:
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"suite file not found: {path}")
    spec = importlib.util.spec_from_file_location("evalops_suite", p)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot import suite: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    suite = getattr(module, "suite", None)
    if not isinstance(suite, Suite):
        raise SystemExit(f"{path} must define a module-level `suite = Suite(...)`")
    return suite


def _format_summary(name: str, summary: dict) -> str:
    lat = summary["latency_ms"]
    lines = [
        f"{name}: {summary['passed']}/{summary['total']} passed "
        f"({summary['pass_rate'] * 100:.0f}%)  "
        f"blocked={summary['blocked']} errored={summary['errored']}",
        f"  latency: p50 {lat['p50']:.0f}ms · p95 {lat['p95']:.0f}ms",
    ]
    for scorer, rate in summary["scorer_rates"].items():
        lines.append(f"  {scorer}: {rate * 100:.0f}%")
    return "\n".join(lines)


def _cmd_run(args: argparse.Namespace) -> int:
    suite = _load_suite(args.suite)
    run = execute(suite)
    summary = run.summary()

    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(_format_summary(suite.name, summary))

    if args.html:
        Path(args.html).write_text(render(suite.name, run, suite.cases), encoding="utf-8")
        print(f"HTML report -> {args.html}")

    if args.baseline and args.update_baseline:
        save_baseline(run, args.baseline)
        print(f"baseline updated -> {args.baseline}")
        return 0

    if args.baseline and Path(args.baseline).exists():
        gate = compare(
            run,
            load_baseline(args.baseline),
            min_pass_rate=suite.min_pass_rate,
            max_regressions=suite.max_regressions,
        )
        print(gate.render())
        return 0 if gate.ok else 1

    return 0


def main(argv: list[str] | None = None) -> int:
    # Force UTF-8 stdout so unicode in names/SQL never crashes a Windows console.
    try:
        import sys

        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    except Exception:  # noqa: BLE001
        pass

    parser = argparse.ArgumentParser(prog="evalops")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run_p = sub.add_parser("run", help="Run an eval suite.")
    run_p.add_argument("suite", help="Path to a Python file defining `suite = Suite(...)`.")
    run_p.add_argument("--baseline", help="Baseline JSON to gate against (or update).")
    run_p.add_argument("--update-baseline", action="store_true", help="Save this run as the baseline.")
    run_p.add_argument("--html", help="Write an HTML trace report to this path.")
    run_p.add_argument("--json", action="store_true", help="Print the summary as JSON.")
    run_p.set_defaults(func=_cmd_run)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
