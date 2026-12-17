"""Hypothesis properties for the pure core."""

import re

from hypothesis import given
from hypothesis import strategies as st

from inkwell_notes.extract import VALID_TAG, all_tags, wiki_links
from inkwell_notes.slug import make_id, slugify


@given(st.text())
def test_slug_properties(text: str) -> None:
    s = slugify(text)
    assert re.fullmatch(r"[a-z0-9-]+", s)
    assert not s.startswith("-") and not s.endswith("-")
    assert len(s) <= 60
    assert slugify(s) == s


@given(st.lists(st.text(), max_size=20))
def test_ids_never_collide(titles: list[str]) -> None:
    ids: list[str] = []
    for t in titles:
        ids.append(make_id(t, ids))
    assert len(ids) == len(set(ids))


@given(st.text())
def test_tags_valid_sorted_unique(text: str) -> None:
    tags = all_tags([], text)
    assert tags == sorted(set(tags))
    assert all(VALID_TAG.fullmatch(t) for t in tags)


@given(st.text(alphabet="ab \n"))
def test_nothing_extracted_from_fence(inner: str) -> None:
    fenced = "```\n" + inner.replace("`", "") + "\n```\n"
    assert all_tags([], fenced) == []
    assert wiki_links(fenced) == []
