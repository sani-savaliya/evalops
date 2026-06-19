"""LLM-as-judge scorer — grade open-ended output against a rubric.

Provider-agnostic (any OpenAI-compatible endpoint). For key-free tests, inject a
fake ``call`` function; in production it reads EVALOPS_LLM_* (falling back to
OPSPILOT_LLM_*) so an existing key just works.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Callable, Optional

from .case import EvalCase, Score

# provider -> (base_url, default_model, fallback_key_envs)
_PRESETS: dict[str, tuple[str | None, str, tuple[str, ...]]] = {
    "nvidia": ("https://integrate.api.nvidia.com/v1", "meta/llama-3.3-70b-instruct", ("NVIDIA_API_KEY", "NGC_API_KEY")),
    "groq": ("https://api.groq.com/openai/v1", "llama-3.3-70b-versatile", ("GROQ_API_KEY",)),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "gemini-2.0-flash", ("GEMINI_API_KEY", "GOOGLE_API_KEY")),
    "openrouter": ("https://openrouter.ai/api/v1", "meta-llama/llama-3.3-70b-instruct:free", ("OPENROUTER_API_KEY",)),
    "openai": (None, "gpt-4o-mini", ("OPENAI_API_KEY",)),
}

# (system, user) -> raw model text
CallFn = Callable[[str, str], str]

_JUDGE_SYSTEM = (
    "You are a strict evaluation judge. Grade the output against the rubric. "
    'Respond with ONLY JSON: {"score": <0..1>, "pass": <true|false>, "reason": "<short>"}.'
)


def _env(*names: str) -> str:
    for name in names:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return ""


def _config() -> tuple[str, str | None, str, str]:
    provider = (_env("EVALOPS_LLM_PROVIDER", "OPSPILOT_LLM_PROVIDER") or "nvidia").lower()
    base_default, model_default, key_envs = _PRESETS.get(provider, _PRESETS["nvidia"])
    base_url = _env("EVALOPS_LLM_BASE_URL", "OPSPILOT_LLM_BASE_URL") or base_default
    model = _env("EVALOPS_LLM_MODEL", "OPSPILOT_LLM_MODEL") or model_default
    api_key = _env("EVALOPS_LLM_API_KEY", "OPSPILOT_LLM_API_KEY", *key_envs)
    return provider, base_url, model, api_key


def judge_enabled() -> bool:
    return bool(_config()[3])


def _default_call(system: str, user: str) -> str:
    _, base_url, model, api_key = _config()
    if not api_key:
        raise RuntimeError("No judge LLM key (set EVALOPS_LLM_API_KEY).")
    from openai import OpenAI

    client = OpenAI(base_url=base_url, api_key=api_key)
    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        max_tokens=400,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
    )
    return resp.choices[0].message.content or ""


def _parse(raw: str) -> dict[str, Any]:
    text = raw.strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    if not text.startswith("{"):
        i, j = text.find("{"), text.rfind("}")
        if i != -1 and j != -1 and j > i:
            text = text[i : j + 1]
    return json.loads(text)


@dataclass(frozen=True)
class LLMJudge:
    """Grade ``output`` against ``rubric`` using an LLM (0..1 + pass/fail)."""

    rubric: str
    name: str = "llm_judge"
    call: Optional[CallFn] = None
    threshold: float = 0.5

    def __call__(self, case: EvalCase, output: Any) -> Score:
        fn = self.call or _default_call
        user = (
            f"Rubric:\n{self.rubric}\n\n"
            f"Input:\n{case.input}\n\n"
            f"Reference answer:\n{case.expected}\n\n"
            f"Output to grade:\n{output}"
        )
        try:
            raw = fn(_JUDGE_SYSTEM, user)
        except Exception as exc:  # noqa: BLE001 - judge failure is a fail, not a crash
            return Score(self.name, 0.0, False, f"judge error: {exc}")
        try:
            data = _parse(raw)
        except (ValueError, TypeError):
            return Score(self.name, 0.0, False, "unparseable judge response")
        score = float(data.get("score", 0.0))
        passed = bool(data.get("pass", score >= self.threshold))
        reason = str(data.get("reason", ""))[:200]
        return Score(self.name, score, passed, reason)
