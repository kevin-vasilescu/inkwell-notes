"""Hand-parsed YAML-subset front matter that preserves unknown keys."""

from __future__ import annotations

import re

KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*):[ \t]*(.*)$")


def parse(text: str) -> tuple[dict[str, str], str, str | None]:
    """Split a note into raw front matter values and the body.

    Args:
        text: File content (BOM and CRLF are tolerated).

    Returns:
        ``(meta, body, warning)``. ``meta`` maps keys to raw string values in
        file order. A malformed block yields empty meta, the full text as the
        body, and a warning; content is never dropped.
    """
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    if not text.startswith("---\n"):
        return {}, text, None
    lines = text.split("\n")
    end = next((i for i in range(1, len(lines)) if lines[i] == "---"), None)
    if end is None:
        return {}, text, "front matter block is not closed"
    meta: dict[str, str] = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        m = KEY_RE.match(line)
        if not m:
            return {}, text, f"malformed front matter line: {line!r}"
        meta[m.group(1)] = m.group(2).strip()
    return meta, "\n".join(lines[end + 1 :]), None


def dump(meta: dict[str, str], body: str) -> str:
    """Serialize meta (in dict order) and body with LF line endings."""
    if not meta:
        return body
    head = "\n".join(f"{k}: {v}" for k, v in meta.items())
    return f"---\n{head}\n---\n{body}"


def parse_list(raw: str) -> list[str]:
    """Parse an inline list ``[a, b]`` or a comma-separated string."""
    raw = raw.strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    return [p.strip().strip("'\"") for p in raw.split(",") if p.strip().strip("'\"")]
