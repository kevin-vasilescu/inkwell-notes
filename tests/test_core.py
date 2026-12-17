"""Tests with expectations hand-calculated from the project spec."""

from datetime import date

import pytest

from inkwell_notes import frontmatter
from inkwell_notes.capture import append_capture, daily_note, normalize_capture, parse_at
from inkwell_notes.extract import all_tags, headings, tasks, wiki_links
from inkwell_notes.search import SearchNote, search
from inkwell_notes.slug import make_id, slugify

NOTE = """---
title: Weekly plan
tags: [work, Planning]
created: 2025-03-03T09:00:00Z
---
# Weekly plan
Review [[Budget 2025]] and [[budget-2025|the budget]].
Ping #team about #q1-goals. Not a tag: C#, #123, `#code`, and [[ignored|x]] inside `[[code link]]`.
"""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Hello, World!", "hello-world"),
        ("  Café Notes  ", "cafe-notes"),
        ("A/B Test #2", "a-b-test-2"),
        ("", "untitled"),
        ("日本語", "untitled"),
    ],
)
def test_slugify(text: str, expected: str) -> None:
    assert slugify(text) == expected


def test_slug_truncation() -> None:
    s = slugify("ab " * 24)  # 72 chars
    assert len(s) <= 60
    assert not s.endswith("-")


def test_ids() -> None:
    assert make_id("CON", []) == "con-note"
    assert make_id("LPT1", []) == "lpt1-note"
    ids: list[str] = []
    for _ in range(3):
        ids.append(make_id("Hello", ids))
    assert ids == ["hello", "hello-2", "hello-3"]
    assert make_id("Hello 2", ids) == "hello-2-2"


def test_extraction_example() -> None:
    meta, body, warn = frontmatter.parse(NOTE)
    assert warn is None
    tags = all_tags(frontmatter.parse_list(meta["tags"]), body)
    assert tags == ["planning", "q1-goals", "team", "work"]
    links = wiki_links(body)
    assert [(w.target, w.display) for w in links] == [
        ("Budget 2025", "Budget 2025"),
        ("budget-2025", "the budget"),
        ("ignored", "x"),
    ]
    assert headings(body) == [(1, "Weekly plan")]


def test_fenced_code_yields_nothing() -> None:
    text = "```\n#tag\n[[Link]]\n```\n"
    assert wiki_links(text) == []
    assert all_tags([], text) == []


def test_tasks() -> None:
    body = (
        "- [ ] Write report due:2025-03-14\n- [x] Send invoice\n  - [ ] Nested task\n"
        "* [X] Uppercase done\n- [] not a task\n- [ ]\n"
    )
    ts = tasks(body)
    assert [(t.text, t.done, t.due) for t in ts] == [
        ("Write report due:2025-03-14", False, "2025-03-14"),
        ("Send invoice", True, None),
        ("Nested task", False, None),
        ("Uppercase done", True, None),
    ]
    assert tasks("- [ ] x due:2025-02-30")[0].due is None


def test_frontmatter_preserves_unknown_keys_and_malformed() -> None:
    raw = "---\nzeta: 1\ntitle: T\nalpha: 2\n---\nbody\n"
    meta, body, _ = frontmatter.parse(raw)
    assert list(meta) == ["zeta", "title", "alpha"]
    assert frontmatter.dump(meta, body) == raw
    bad = "---\nnot a pair\n---\nx"
    m2, b2, w2 = frontmatter.parse(bad)
    assert m2 == {} and b2 == bad and w2 is not None
    assert frontmatter.parse("\ufeff---\r\ntitle: A\r\n---\r\nhi")[0] == {"title": "A"}


def _fixture() -> list[SearchNote]:
    return [
        SearchNote("budget-2025", "Budget 2025", ("finance",), "2025-03-02T10:00:00Z", "budget budget budget budget plan"),
        SearchNote("plan", "Plan", ("budget",), "2025-03-05T10:00:00Z", "q1 plan"),
        SearchNote("ideas", "Ideas", (), "2025-03-01T10:00:00Z", "buy a budget laptop"),
    ]


def test_search_budget() -> None:
    hits = search(_fixture(), "budget")
    # budget-2025: title 5 + tag 0 + min(4,3)=3 -> 8; plan: tag 3; ideas: body 1
    assert [(h.id, h.score) for h in hits] == [("budget-2025", 8), ("plan", 3), ("ideas", 1)]
    assert [h.id for h in search(_fixture(), "BUDGET!")] == ["budget-2025", "plan", "ideas"]


def test_search_all_tie_and_any() -> None:
    # budget-2025: 8 + body "plan" 1 = 9; plan: 3 + (5 + 1) = 9; tie -> newer updated first
    hits = search(_fixture(), "budget plan")
    assert [(h.id, h.score) for h in hits] == [("plan", 9), ("budget-2025", 9)]
    anyhits = search(_fixture(), "budget plan", mode="any")
    assert [(h.id, h.score) for h in anyhits] == [("plan", 9), ("budget-2025", 9), ("ideas", 1)]
    assert [h.id for h in search(_fixture(), "2025")] == ["budget-2025"]
    assert search(_fixture(), "zzz") == []
    assert search(_fixture(), "!!!") == []


def test_capture_example() -> None:
    body = "# Inbox\n"
    for text, at in [
        ("buy milk", "2025-03-10T09:15:00Z"),
        ("call Sam", "2025-03-10T11:40:00Z"),
        ("book dentist", "2025-03-11T08:05:00Z"),
    ]:
        body = append_capture(body, text, parse_at(at))
    assert body == (
        "# Inbox\n\n## 2025-03-10\n\n- [ ] 09:15 buy milk\n- [ ] 11:40 call Sam\n"
        "\n## 2025-03-11\n\n- [ ] 08:05 book dentist\n"
    )


def test_capture_rules() -> None:
    assert normalize_capture("  a\nb  ") == "a b"
    for bad in ("", "   ", "x" * 501):
        with pytest.raises(ValueError):
            normalize_capture(bad)
    out = append_capture("# Inbox\n", "x", parse_at("2025-03-10T01:30:00Z"), "America/New_York")
    assert "## 2025-03-09" in out and "- [ ] 21:30 x" in out


def test_daily() -> None:
    note_id, title, body = daily_note(date(2025, 3, 10))
    assert note_id == "daily-2025-03-10"
    assert title == "Monday 10 March 2025"
    assert body == "# Monday 10 March 2025\n\n## Plan\n\n## Notes\n"
    with pytest.raises(ValueError):
        date.fromisoformat("2025-02-30")
