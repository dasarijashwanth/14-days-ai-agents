"""Day 9: spaced-repetition review schedule for StudyBuddy.

Day 8 grades a quiz and logs the score into Day 5 memory. This module
answers the next question -- when should each topic come back? --
deterministically and offline, from what memory already knows:

- accuracy sets the interval: untested or below 60% returns in 1 day,
  below 85% in 3 days, below 95% in 7 days, otherwise 14 days
  (the same 60/85 thresholds Day 8 uses for its next-step advice);
- the due date is last_studied plus that interval, and a topic never
  studied is due today;
- the schedule sorts by due date, then weakest accuracy first, so
  overdue and shaky topics surface before comfortable ones.

No LLM call and no new state: the schedule is a pure view over
StudyMemory, so it can be rebuilt at any time.

Run:
    python -m studybuddy.schedule --self-test
    python -m studybuddy.schedule --demo
    python -m studybuddy.schedule --demo --due-only --json
    python -m studybuddy.schedule --memory .studybuddy_memory.json
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, Optional

from studybuddy.memory import DEFAULT_PATH, StudyMemory, TopicRecord


def interval_days(accuracy: Optional[float]) -> int:
    """Days until the next review for a topic with this accuracy."""
    if accuracy is None or accuracy < 0.60:
        return 1
    if accuracy < 0.85:
        return 3
    if accuracy < 0.95:
        return 7
    return 14


def _last_studied_date(record: TopicRecord) -> Optional[date]:
    if not record.last_studied:
        return None
    text = record.last_studied.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        return date.fromisoformat(text[:10])


@dataclass(frozen=True)
class ReviewItem:
    topic: str
    accuracy: Optional[float]
    interval_days: int
    last_studied: str
    due_date: str
    overdue_days: int
    status: str  # "overdue", "due", or "upcoming"


def build_schedule(
    records: Iterable[TopicRecord], today: Optional[date] = None
) -> list[ReviewItem]:
    today = today or datetime.now(timezone.utc).date()
    items = []
    for record in records:
        interval = interval_days(record.accuracy)
        last = _last_studied_date(record)
        due = last + timedelta(days=interval) if last else today
        overdue = max(0, (today - due).days)
        status = "overdue" if overdue else "due" if due == today else "upcoming"
        items.append(
            ReviewItem(
                topic=record.topic,
                accuracy=record.accuracy,
                interval_days=interval,
                last_studied=last.isoformat() if last else "",
                due_date=due.isoformat(),
                overdue_days=overdue,
                status=status,
            )
        )
    # Earliest due first; within a day, untested then weakest first.
    return sorted(
        items,
        key=lambda item: (
            item.due_date,
            -1.0 if item.accuracy is None else item.accuracy,
            item.topic,
        ),
    )


def due_reviews(
    items: list[ReviewItem], today: Optional[date] = None, limit: Optional[int] = None
) -> list[ReviewItem]:
    if limit is not None and limit <= 0:
        raise ValueError("limit must be positive")
    today = today or datetime.now(timezone.utc).date()
    due = [item for item in items if item.due_date <= today.isoformat()]
    return due[:limit] if limit is not None else due


def format_schedule(items: list[ReviewItem]) -> str:
    if not items:
        return "No topics in memory yet; study something first."
    lines = []
    for item in items:
        accuracy = "untested" if item.accuracy is None else f"{item.accuracy:.0%}"
        note = f"overdue {item.overdue_days}d" if item.overdue_days else item.status
        lines.append(
            f"{item.due_date}  {item.topic}  accuracy {accuracy}  "
            f"every {item.interval_days}d  {note}"
        )
    return "\n".join(lines)


def demo_memory(today: Optional[date] = None) -> StudyMemory:
    today = today or datetime.now(timezone.utc).date()

    def ago(days: int) -> str:
        return (today - timedelta(days=days)).isoformat()

    records = [
        TopicRecord("retrieval", sessions=2, quiz_attempts=10, quiz_correct=5, last_studied=ago(4)),
        TopicRecord("planning", sessions=2, quiz_attempts=10, quiz_correct=7, last_studied=ago(3)),
        TopicRecord("tool use", sessions=3, quiz_attempts=10, quiz_correct=9, last_studied=ago(2)),
        TopicRecord("memory", sessions=1),
    ]
    return StudyMemory(topics={record.topic: record for record in records})


def self_test() -> None:
    today = date(2026, 12, 29)
    assert [interval_days(a) for a in (None, 0.59, 0.60, 0.84, 0.85, 0.94, 0.95)] == [1, 1, 3, 3, 7, 7, 14]
    records = [
        TopicRecord("strong", quiz_attempts=20, quiz_correct=19, last_studied="2026-12-26T09:00:00+00:00"),
        TopicRecord("solid", quiz_attempts=10, quiz_correct=8, last_studied="2026-12-26"),
        TopicRecord("weak", quiz_attempts=5, quiz_correct=2, last_studied="2026-12-26"),
        TopicRecord("new topic", sessions=1),
    ]
    schedule = build_schedule(records, today=today)
    assert [item.topic for item in schedule] == ["weak", "new topic", "solid", "strong"]
    weak, new, solid, strong = schedule
    assert (weak.due_date, weak.overdue_days, weak.status) == ("2026-12-27", 2, "overdue")
    assert (new.due_date, new.status, new.accuracy) == ("2026-12-29", "due", None)
    assert (solid.due_date, solid.interval_days) == ("2026-12-29", 3)
    assert (strong.due_date, strong.status) == ("2027-01-09", "upcoming")
    assert [item.topic for item in due_reviews(schedule, today=today, limit=2)] == ["weak", "new topic"]
    try:
        due_reviews(schedule, today=today, limit=0)
    except ValueError:
        pass
    else:
        raise AssertionError("limit=0 should raise")
    assert "overdue 2d" in format_schedule(schedule)
    assert format_schedule([]).startswith("No topics")
    print("schedule self-test: PASS")


def main() -> None:
    parser = argparse.ArgumentParser(description="StudyBuddy spaced-repetition schedule")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--demo", action="store_true", help="use built-in sample memory")
    parser.add_argument("--due-only", action="store_true", help="only overdue/due topics")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--memory", default=str(DEFAULT_PATH), help="memory JSON path")
    parser.add_argument("--today", help="override today as YYYY-MM-DD")
    parser.add_argument("--limit", type=int, help="show at most this many topics")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be positive")
    today = date.fromisoformat(args.today) if args.today else datetime.now(timezone.utc).date()
    memory = demo_memory(today) if args.demo else StudyMemory.load(Path(args.memory))
    items = build_schedule(memory.topics.values(), today=today)
    if args.due_only:
        items = due_reviews(items, today=today)
    if args.limit is not None:
        items = items[: args.limit]
    print(json.dumps([asdict(item) for item in items], indent=2) if args.json else format_schedule(items))


if __name__ == "__main__":
    main()
