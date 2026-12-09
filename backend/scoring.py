"""Transparent rubric scoring: keyword coverage over interview transcripts.

A criterion is {"text": str, "weight": number, "keywords": [str]}. Keywords default to
the words in the criterion text. Coverage is the share of a criterion's keywords that
appear in the candidate's answers. This is a screening aid that shows exactly which
terms matched; it does not judge answer quality.
"""

from __future__ import annotations

import re
from typing import Any

_WORD = re.compile(r"[a-z0-9+#.]+")
_STOP = {"a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "with", "is", "are", "as", "at", "by"}

DEFAULT_RUBRIC: list[dict[str, Any]] = [
    {"text": "Relevant experience", "weight": 2, "keywords": ["experience", "years", "built", "shipped", "project"]},
    {"text": "Technical depth", "weight": 2, "keywords": ["design", "architecture", "performance", "tested", "trade-off"]},
    {"text": "Problem solving", "weight": 2, "keywords": ["problem", "debug", "root", "fixed", "solution"]},
    {"text": "Collaboration", "weight": 1, "keywords": ["team", "review", "stakeholder", "mentored"]},
]


def _stem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            return w[: -len(suf)]
    return w


def tokens(text: str) -> set[str]:
    return {_stem(w.strip(".")) for w in _WORD.findall((text or "").lower()) if w not in _STOP}


def criterion_keywords(c: dict[str, Any]) -> list[str]:
    kws = c.get("keywords")
    if isinstance(kws, str):
        kws = [k.strip() for k in kws.split(",")]
    kws = [k for k in (kws or []) if k and k.strip()]
    return kws or sorted(tokens(c.get("text", "")))


def score_text(text: str, criteria: list[dict[str, Any]]) -> dict[str, Any]:
    """Score one body of text. Returns total (0-100 or None) and per-criterion detail."""
    present = tokens(text)
    detail, weighted, total_w = [], 0.0, 0.0
    for c in criteria:
        kws = criterion_keywords(c)
        if not kws:
            continue
        matched = [k for k in kws if tokens(k) and tokens(k) <= present]
        cov = len(matched) / len(kws)
        w = float(c.get("weight") or 1)
        detail.append({"criterion": c.get("text", ""), "weight": w, "coverage": round(cov, 2), "matched": matched, "missing": [k for k in kws if k not in matched]})
        weighted += cov * w
        total_w += w
    total = round(100 * weighted / total_w) if total_w and (text or "").strip() else None
    return {"total": total, "criteria": detail}
