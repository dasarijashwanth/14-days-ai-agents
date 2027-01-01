"""Day 13: calendar reminders for StudyBuddy reviews.

Day 9 computes when each topic is due, but a schedule nobody sees does
not bring anyone back. This module turns the Day 9 schedule into a
standard iCalendar (.ics) file that Google Calendar, Outlook and Apple
Calendar can import, so every due review becomes a real all-day event:

- one event per topic, on its due date (overdue topics land today,
  since a reminder in the past helps no one);
- stable UIDs derived from topic + due date, so re-importing an
  updated file updates events instead of duplicating them;
- a --days window so only the next N days of reviews are exported.

Pure offline view over Day 5 memory and the Day 9 schedule: no LLM
call, no new state, standard library only.

Run:
    python -m studybuddy.reminders --self-test
    python -m studybuddy.reminders --demo
    python -m studybuddy.reminders --demo --out reviews.ics
    python -m studybuddy.reminders --memory study_memory.json --days 14 --out reviews.ics
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from studybuddy.memory import DEFAULT_PATH, StudyMemory, TopicRecord
from studybuddy.schedule import ReviewItem, build_schedule, demo_memory


def _escape(text: str) -> str:
    """Escape a value for an iCalendar text property (RFC 5545)."""
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def _uid(item: ReviewItem) -> str:
    digest = hashlib.sha1(f"{item.topic}|{item.due_date}".encode()).hexdigest()[:16]
    return f"studybuddy-{digest}@14-days-ai-agents"


def reminder_date(item: ReviewItem, today: date) -> date:
    """Overdue reviews are reminded today, never in the past."""
    return max(date.fromisoformat(item.due_date), today)


def upcoming(
    items: list[ReviewItem], today: date, days: int = 14
) -> list[ReviewItem]:
    """Reviews due within the next `days` days, overdue included."""
    if days <= 0:
        raise ValueError("days must be positive")
    horizon = today + timedelta(days=days)
    return [i for i in items if reminder_date(i, today) <= horizon]


def to_ics(items: list[ReviewItem], today: date | None = None,
           now: datetime | None = None) -> str:
    today = today or datetime.now(timezone.utc).date()
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//StudyBuddy//14 Days of AI Agents//EN",
        "CALSCALE:GREGORIAN",
    ]
    for item in items:
        start = reminder_date(item, today)
        accuracy = "untested" if item.accuracy is None else f"{item.accuracy:.0%}"
        overdue = f", {item.overdue_days} day(s) overdue" if item.overdue_days else ""
        lines += [
            "BEGIN:VEVENT",
            f"UID:{_uid(item)}",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{(start + timedelta(days=1)).strftime('%Y%m%d')}",
            f"SUMMARY:{_escape('StudyBuddy review: ' + item.topic)}",
            "DESCRIPTION:" + _escape(
                f"Spaced-repetition review for {item.topic}. "
                f"Quiz accuracy {accuracy}, interval {item.interval_days} day(s)"
                f"{overdue}. Run: python -m studybuddy.session"
            ),
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def build_reminders(memory: StudyMemory, today: date | None = None,
                    days: int = 14) -> list[ReviewItem]:
    today = today or datetime.now(timezone.utc).date()
    return upcoming(build_schedule(memory.topics.values(), today), today, days)


def self_test() -> None:
    today = date(2027, 1, 1)
    records = [
        TopicRecord("weak, shaky; topic", quiz_attempts=10, quiz_correct=4,
                    last_studied="2026-12-28"),   # due Dec 29, overdue
        TopicRecord("soon", quiz_attempts=10, quiz_correct=9,
                    last_studied="2026-12-30"),   # due Jan 6
        TopicRecord("far", quiz_attempts=20, quiz_correct=19,
                    last_studied="2026-12-31"),   # due Jan 14
    ]
    memory = StudyMemory(topics={r.topic: r for r in records})
    items = build_reminders(memory, today, days=7)
    assert [i.topic for i in items] == ["weak, shaky; topic", "soon"], items
    assert reminder_date(items[0], today) == today  # overdue -> today
    ics = to_ics(items, today, now=datetime(2027, 1, 1, tzinfo=timezone.utc))
    assert ics.count("BEGIN:VEVENT") == 2
    assert "DTSTART;VALUE=DATE:20270101" in ics
    assert "DTSTART;VALUE=DATE:20270106" in ics
    assert "weak\\, shaky\\; topic" in ics  # RFC 5545 escaping
    assert _uid(items[0]) == _uid(items[0])  # stable UID for re-import
    try:
        upcoming([], today, days=0)
        raise AssertionError("days=0 should raise")
    except ValueError:
        pass
    print("reminders self-test passed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--memory", default=str(DEFAULT_PATH),
                        help="memory JSON path")
    parser.add_argument("--days", type=int, default=14,
                        help="export reviews due within this many days")
    parser.add_argument("--demo", action="store_true", help="use sample history")
    parser.add_argument("--out", help="write the .ics file here")
    parser.add_argument("--json", action="store_true",
                        help="print the reminder list as JSON")
    parser.add_argument("--self-test", action="store_true", help="run offline checks")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0
    memory = demo_memory() if args.demo else StudyMemory.load(Path(args.memory))
    items = build_reminders(memory, days=args.days)
    if args.json:
        print(json.dumps(
            [{"topic": i.topic, "due_date": i.due_date, "status": i.status}
             for i in items], indent=2))
        return 0
    ics = to_ics(items)
    if args.out:
        Path(args.out).write_text(ics, encoding="utf-8", newline="")
        print(f"Wrote {len(items)} review reminder(s) to {args.out}")
    else:
        print(ics, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
