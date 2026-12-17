"""Quick capture into the inbox and daily notes (pure; clock is injected)."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]  # fmt: skip
MAX_CAPTURE = 500
INBOX_BODY = "# Inbox\n"


def normalize_capture(text: str) -> str:
    """Trim, collapse whitespace to single spaces; enforce 1..500 characters."""
    out = " ".join(text.split())
    if not out:
        raise ValueError("capture text is empty")
    if len(out) > MAX_CAPTURE:
        raise ValueError(f"capture text is longer than {MAX_CAPTURE} characters")
    return out


def append_capture(body: str, text: str, at: datetime, tz: str = "UTC") -> str:
    """Append ``- [ ] HH:MM text`` under a ``## YYYY-MM-DD`` heading."""
    clean = normalize_capture(text)
    local = at.astimezone(ZoneInfo(tz))
    day, clock = local.strftime("%Y-%m-%d"), local.strftime("%H:%M")
    body = body.rstrip("\n") or "# Inbox"
    dates = [ln[3:].strip() for ln in body.split("\n") if ln.startswith("## ")]
    if not dates or dates[-1] != day:
        body += f"\n\n## {day}\n"
    return f"{body}\n- [ ] {clock} {clean}\n"


def parse_at(value: str) -> datetime:
    """Parse an ISO 8601 timestamp (``Z`` allowed); naive values are UTC."""
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=ZoneInfo("UTC"))


def daily_title(day: date) -> str:
    """English, locale-independent title such as ``Monday 10 March 2025``."""
    return f"{WEEKDAYS[day.weekday()]} {day.day} {MONTHS[day.month - 1]} {day.year}"


def daily_note(day: date) -> tuple[str, str, str]:
    """Return ``(id, title, body)`` for a daily note."""
    title = daily_title(day)
    return f"daily-{day.isoformat()}", title, f"# {title}\n\n## Plan\n\n## Notes\n"
