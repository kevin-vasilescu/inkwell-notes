"""Slug and note id generation (pure)."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

MAX_SLUG = 60
RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}


def slugify(text: str) -> str:
    """Turn text into a lowercase ASCII slug of at most 60 characters.

    Args:
        text: Any Unicode text.

    Returns:
        A slug matching ``[a-z0-9-]+``; ``"untitled"`` when nothing remains.
    """
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c)).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", stripped).strip("-")
    slug = slug[:MAX_SLUG].strip("-")
    return slug or "untitled"


def make_id(title: str, existing: Iterable[str]) -> str:
    """Build a unique note id from a title.

    Reserved Windows device names get the suffix ``-note``; collisions get
    ``-2``, ``-3`` and so on (the first free number).
    """
    taken = set(existing)
    base = slugify(title)
    if base in RESERVED:
        base = f"{base}-note"
    if base not in taken:
        return base
    n = 2
    while f"{base}-{n}" in taken:
        n += 1
    return f"{base}-{n}"
