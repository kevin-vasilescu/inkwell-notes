"""Extraction of wiki links, tags, tasks and headings (pure)."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

FENCE_RE = re.compile(r"^(```|~~~).*?^\1[ \t]*$|^(```|~~~).*\Z", re.S | re.M)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
WIKI_RE = re.compile(r"\[\[([^\[\]\n]+?)\]\]")
TAG_RE = re.compile(r"(?<![\w&/#])#([A-Za-z0-9][A-Za-z0-9_/-]*)")
VALID_TAG = re.compile(r"[a-z0-9][a-z0-9_/-]*")
TASK_RE = re.compile(r"^\s*[-*+] \[( |x|X)\] (.+)$")
DUE_RE = re.compile(r"\bdue:(\d{4}-\d{2}-\d{2})\b")
HEADING_RE = re.compile(r"^(#{1,6}) +(.+?)\s*#*\s*$")


@dataclass(frozen=True)
class WikiLink:
    """A wiki link occurrence."""

    target: str
    display: str


@dataclass(frozen=True)
class Task:
    """A Markdown task line."""

    text: str
    done: bool
    due: str | None


def blank_code(text: str) -> str:
    """Replace fenced blocks and inline code with spaces of equal length."""

    def blank(m: re.Match[str]) -> str:
        return re.sub(r"[^\n]", " ", m.group(0))

    return INLINE_CODE_RE.sub(blank, FENCE_RE.sub(blank, text))


def wiki_links(text: str) -> list[WikiLink]:
    """Return wiki links outside code, in order of appearance."""
    out: list[WikiLink] = []
    for m in WIKI_RE.finditer(blank_code(text)):
        target, _, display = m.group(1).partition("|")
        target, display = target.strip(), display.strip()
        if target:
            out.append(WikiLink(target, display or target))
    return out


def inline_tags(text: str) -> set[str]:
    """Return lowercase inline tags found outside code."""
    found: set[str] = set()
    for m in TAG_RE.finditer(blank_code(text)):
        tag = m.group(1).rstrip("-_/").lower()
        if re.search(r"[a-z]", tag) and VALID_TAG.fullmatch(tag):
            found.add(tag)
    return found


def all_tags(front_tags: list[str], text: str) -> list[str]:
    """Sorted union of front matter tags and inline tags (invalid ones dropped)."""
    fm = {t.lower() for t in front_tags if VALID_TAG.fullmatch(t.lower())}
    return sorted(fm | inline_tags(text))


def _valid_date(s: str) -> bool:
    try:
        date.fromisoformat(s)
    except ValueError:
        return False
    return True


def tasks(text: str) -> list[Task]:
    """Return tasks (nested ones included) outside code."""
    out: list[Task] = []
    for line in blank_code(text).split("\n"):
        m = TASK_RE.match(line)
        if not m:
            continue
        body = m.group(2).strip()
        d = DUE_RE.search(body)
        due = d.group(1) if d and _valid_date(d.group(1)) else None
        out.append(Task(body, m.group(1) != " ", due))
    return out


def headings(text: str) -> list[tuple[int, str]]:
    """Return the outline as ``(level, title)`` pairs."""
    out: list[tuple[int, str]] = []
    for line in blank_code(text).split("\n"):
        m = HEADING_RE.match(line)
        if m:
            out.append((len(m.group(1)), m.group(2)))
    return out
