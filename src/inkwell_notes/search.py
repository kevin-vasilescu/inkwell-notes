"""Explainable search: a fixed, additive scoring rule (pure)."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field


def tokens(text: str) -> list[str]:
    """NFKD, drop combining marks, lowercase, split on non ``[a-z0-9]``."""
    d = unicodedata.normalize("NFKD", text)
    s = "".join(c for c in d if not unicodedata.combining(c)).lower()
    return [t for t in re.split(r"[^a-z0-9]+", s) if t]


def query_terms(query: str) -> list[str]:
    """De-duplicated query tokens, order kept."""
    return list(dict.fromkeys(tokens(query)))


@dataclass(frozen=True)
class SearchNote:
    """The note fields search needs."""

    id: str
    title: str
    tags: tuple[str, ...]
    updated: str
    body: str


@dataclass
class Hit:
    """A search result with its per-term breakdown."""

    id: str
    score: int
    breakdown: dict[str, dict[str, int]] = field(default_factory=dict)
    snippet: str = ""


def _snippet(body: str, terms: list[str]) -> str:
    for line in body.split("\n"):
        if set(tokens(line)) & set(terms):
            return line.strip()[:120]
    return ""


def search(notes: list[SearchNote], query: str, mode: str = "all") -> list[Hit]:
    """Score notes: per term 5 (title) + 3 (tag) + min(body count, 3).

    Mode ``all`` needs every term to match; ``any`` needs at least one.
    Sorted by score desc, ``updated`` desc, id asc.
    """
    terms = query_terms(query)
    if not terms:
        return []
    ranked: list[tuple[int, str, str, Hit]] = []
    for n in notes:
        title_t, body_t = set(tokens(n.title)), tokens(n.body)
        tag_t = set(n.tags)
        breakdown: dict[str, dict[str, int]] = {}
        matched = 0
        for t in terms:
            parts = {
                "title": 5 if t in title_t else 0,
                "tag": 3 if t in tag_t else 0,
                "body": min(body_t.count(t), 3),
            }
            breakdown[t] = parts
            matched += sum(parts.values()) > 0
        if (mode == "all" and matched != len(terms)) or matched == 0:
            continue
        score = sum(sum(p.values()) for p in breakdown.values())
        hit = Hit(n.id, score, breakdown, _snippet(n.body, terms))
        ranked.append((score, n.updated, n.id, hit))
    ranked.sort(key=lambda r: r[2])
    ranked.sort(key=lambda r: r[1], reverse=True)
    ranked.sort(key=lambda r: r[0], reverse=True)
    return [r[3] for r in ranked]
