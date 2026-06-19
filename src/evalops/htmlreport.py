"""Render a RunResult to a self-contained HTML trace report."""

from __future__ import annotations

from html import escape
from typing import Any, Sequence

from .case import EvalCase
from .report import RunResult

_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{background:#f6f6f7;color:#1c1c1f;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',system-ui,sans-serif;font-size:14px;line-height:1.5;-webkit-font-smoothing:antialiased}
.wrap{max-width:1080px;margin:0 auto;padding:36px 28px 80px}
.head{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-bottom:6px}
h1{font-size:21px;font-weight:600;letter-spacing:-.01em}
.sub{color:#9a9aa2;font-size:12.5px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px;margin:22px 0}
.card{background:#fff;border:1px solid #e6e6e8;border-radius:13px;padding:15px 16px;box-shadow:0 1px 2px rgba(20,20,30,.04)}
.card .k{font-size:11px;font-weight:600;letter-spacing:.05em;color:#9a9aa2;text-transform:uppercase}
.card .v{font-size:24px;font-weight:600;margin-top:6px;letter-spacing:-.02em}
.card.hero .v{color:#4f46e5}
.card.bad .v{color:#c0473a}
.section{font-size:11px;font-weight:600;letter-spacing:.06em;color:#9a9aa2;text-transform:uppercase;margin:26px 0 12px}
.bar{display:flex;align-items:center;gap:12px;margin-bottom:9px}
.bar .lab{width:160px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12.5px;color:#3a3a40;text-align:right;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar .track{flex:1;height:10px;background:#eceefe;border-radius:999px;overflow:hidden}
.bar .fill{height:100%;background:#4f46e5;border-radius:999px}
.bar .pct{width:54px;font-variant-numeric:tabular-nums;font-size:12.5px;color:#55555d}
table{width:100%;border-collapse:collapse;background:#fff;border:1px solid #e6e6e8;border-radius:13px;overflow:hidden}
th{text-align:left;padding:10px 14px;font-size:10.5px;font-weight:600;letter-spacing:.05em;color:#a0a0a6;text-transform:uppercase;border-bottom:1px solid #f0f0f1;background:#fafafa}
td{padding:11px 14px;border-bottom:1px solid #f4f4f5;vertical-align:top}
tr:last-child td{border-bottom:none}
.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;color:#3a3a40;white-space:pre-wrap;word-break:break-word}
.id{font-weight:600;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12.5px}
.verdict{display:inline-block;font-size:11px;font-weight:600;padding:2px 9px;border-radius:6px}
.v-pass{background:#f1faf5;color:#15824b}
.v-fail{background:#fdeceb;color:#c0473a}
.v-block{background:#fff8ed;color:#8a5e12}
.chip{display:inline-block;font-size:10.5px;font-weight:500;padding:2px 7px;border-radius:6px;margin:2px 4px 2px 0;font-family:ui-monospace,Menlo,Consolas,monospace}
.chip.ok{background:#eef0fe;color:#4f46e5}
.chip.no{background:#fdeceb;color:#c0473a}
.lat{color:#9a9aa2;font-variant-numeric:tabular-nums;font-size:12px}
"""


def _esc(value: Any, limit: int = 300) -> str:
    text = "" if value is None else str(value)
    if len(text) > limit:
        text = text[:limit] + "…"
    return escape(text)


def _verdict(result) -> str:
    if result.error:
        return '<span class="verdict v-fail">ERROR</span>'
    if result.blocked:
        return '<span class="verdict v-block">BLOCKED</span>'
    cls, label = ("v-pass", "PASS") if result.passed else ("v-fail", "FAIL")
    return f'<span class="verdict {cls}">{label}</span>'


def render(title: str, run: RunResult, cases: Sequence[EvalCase] = ()) -> str:
    s = run.summary()
    pct = f"{s['pass_rate'] * 100:.0f}%"
    inputs = {c.id: c.input for c in cases}

    cards = [
        ("Pass rate", pct, "hero"),
        ("Cases", str(s["total"]), ""),
        ("Passed", str(s["passed"]), ""),
        ("Failed", str(s["failed"]), "bad" if s["failed"] else ""),
        ("Blocked", str(s["blocked"]), "bad" if s["blocked"] else ""),
        ("Errored", str(s["errored"]), "bad" if s["errored"] else ""),
        ("Latency p50", f"{s['latency_ms']['p50']:.0f}ms", ""),
        ("Latency p95", f"{s['latency_ms']['p95']:.0f}ms", ""),
    ]
    cards_html = "".join(
        f'<div class="card {cls}"><div class="k">{escape(k)}</div><div class="v">{escape(v)}</div></div>'
        for k, v, cls in cards
    )

    bars_html = ""
    for name, rate in s["scorer_rates"].items():
        bars_html += (
            f'<div class="bar"><span class="lab">{escape(name)}</span>'
            f'<span class="track"><span class="fill" style="width:{rate * 100:.0f}%"></span></span>'
            f'<span class="pct">{rate * 100:.0f}%</span></div>'
        )

    rows = ""
    for r in run.results:
        chips = "".join(
            f'<span class="chip {"ok" if sc.passed else "no"}" title="{escape(sc.detail)}">'
            f'{escape(sc.scorer)} {sc.value:.2f}</span>'
            for sc in r.scores
        )
        rows += (
            "<tr>"
            f'<td><div class="id">{escape(r.case_id)}</div>{_verdict(r)}</td>'
            f'<td class="mono">{_esc(inputs.get(r.case_id, ""), 160)}</td>'
            f'<td class="mono">{_esc(r.error if r.error else r.output, 240)}</td>'
            f"<td>{chips}</td>"
            f'<td class="lat">{r.latency_ms:.0f}ms</td>'
            "</tr>"
        )

    return (
        "<!doctype html><html lang=en><head><meta charset=utf-8>"
        "<meta name=viewport content='width=device-width,initial-scale=1'>"
        f"<title>{escape(title)} — EvalOps report</title><style>{_CSS}</style></head><body><div class=wrap>"
        f'<div class="head"><h1>{escape(title)}</h1>'
        f'<div class="sub">EvalOps report · {s["total"]} cases · {pct} pass</div></div>'
        f'<div class="cards">{cards_html}</div>'
        f'<div class="section">Per-scorer pass rate</div>{bars_html}'
        f'<div class="section">Cases</div>'
        "<table><thead><tr><th>Case</th><th>Input</th><th>Output</th><th>Scores</th><th>Latency</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
        "</div></body></html>"
    )
