"""Day 10: turn due reviews into a timed study plan.

Day 9 (`schedule.py`) answers *what* is due. This module answers *how to
spend the next N minutes*: it takes the due reviews (most overdue and
weakest first), optionally adds new topics, and packs them into focused
blocks separated by short breaks, never exceeding the time budget.

Everything is deterministic and standard-library only, so the plan can be
built and tested offline with no API key.

Run it:
    python -m studybuddy.plan --demo
    python -m studybuddy.plan --demo --minutes 45 --new "embeddings"
    python -m studybuddy.plan --self-test
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import date

from .schedule import ReviewItem, due_reviews

MIN_BLOCK = 5  # never schedule a focus block shorter than this


@dataclass(frozen=True)
class PlanBlock:
    kind: str  # "review", "new" or "break"
    topic: str
    minutes: int
    reason: str = ""


@dataclass
class StudyPlan:
    on: date
    budget_minutes: int
    blocks: list[PlanBlock] = field(default_factory=list)
    deferred: list[str] = field(default_factory=list)

    @property
    def total_minutes(self) -> int:
        return sum(b.minutes for b in self.blocks)

    @property
    def focus_minutes(self) -> int:
        return sum(b.minutes for b in self.blocks if b.kind != "break")


def _weakness(item: ReviewItem) -> int:
    """Weakness score from Day 9 accuracy: untested counts as weak."""
    if item.accuracy is None:
        return 2
    if item.accuracy < 0.60:
        return 3
    if item.accuracy < 0.85:
        return 1
    return 0


def _review_minutes(item: ReviewItem, on: date) -> int:
    """Weak, long-overdue topics earn more time (10-20 minutes)."""
    overdue = max(0, (on - date.fromisoformat(item.due_date)).days)
    return min(20, 10 + 2 * _weakness(item) + overdue)


def build_plan(items, minutes=60, on=None, new_topics=None, break_minutes=5):
    """Pack due reviews, then new topics, into a plan within `minutes`."""
    if minutes < MIN_BLOCK:
        raise ValueError(f"budget must be at least {MIN_BLOCK} minutes")
    on = on or date.today()
    plan = StudyPlan(on=on, budget_minutes=minutes)
    queue = []
    for item in due_reviews(items, today=on):
        overdue = (on - date.fromisoformat(item.due_date)).days
        when = "due today" if overdue == 0 else f"{overdue}d overdue"
        queue.append(("review", item.topic, _review_minutes(item, on),
                      f"{when}, weakness {_weakness(item)}"))
    for topic in new_topics or []:
        if topic.strip():
            queue.append(("new", topic.strip(), 25, "new topic"))
    for kind, topic, wanted, reason in queue:
        gap = break_minutes if plan.blocks else 0
        remaining = minutes - plan.total_minutes - gap
        if remaining < MIN_BLOCK:
            plan.deferred.append(topic)
            continue
        if gap:
            plan.blocks.append(PlanBlock("break", "Break", gap, "rest"))
        plan.blocks.append(PlanBlock(kind, topic, min(wanted, remaining), reason))
    return plan


def format_plan(plan: StudyPlan) -> str:
    lines = [f"Study plan for {plan.on.isoformat()} "
             f"({plan.focus_minutes} focus min, {plan.total_minutes}/"
             f"{plan.budget_minutes} min total)"]
    clock = 0
    for block in plan.blocks:
        lines.append(f"  {clock:>3}-{clock + block.minutes:<3} min  "
                     f"[{block.kind}] {block.topic} ({block.reason})")
        clock += block.minutes
    if not plan.blocks:
        lines.append("  Nothing due. Add a new topic or take the day off.")
    if plan.deferred:
        lines.append("  Deferred (no time left): " + ", ".join(plan.deferred))
    return "\n".join(lines)


def demo(minutes: int, new_topics: list[str]) -> None:
    today = date.today()
    def item(topic, due, accuracy):
        return ReviewItem(topic=topic, accuracy=accuracy, interval_days=3,
                          last_studied="", due_date=due.isoformat(),
                          overdue_days=max(0, (today - due).days),
                          status="overdue" if due < today else "due" if due == today else "upcoming")
    items = [
        item("photosynthesis", today, 0.7),
        item("the Krebs cycle", date.fromordinal(today.toordinal() - 3), 0.4),
        item("mitosis", date.fromordinal(today.toordinal() + 2), 0.9),
    ]
    print(format_plan(build_plan(items, minutes, on=today,
                                 new_topics=new_topics)))


def self_test() -> None:
    on = date(2026, 12, 30)
    def item(topic, due, accuracy):
        return ReviewItem(topic=topic, accuracy=accuracy, interval_days=3,
                          last_studied="", due_date=due.isoformat(),
                          overdue_days=max(0, (on - due).days),
                          status="overdue" if due < on else "due" if due == on else "upcoming")
    items = [
        item("weak+overdue", date(2026, 12, 27), 0.4),
        item("due today", on, 0.9),
        item("not due", date(2027, 1, 2), 0.3),
    ]
    plan = build_plan(items, minutes=60, on=on, new_topics=["embeddings"])
    assert plan.total_minutes <= 60
    topics = [b.topic for b in plan.blocks if b.kind != "break"]
    assert topics[0] == "weak+overdue", topics
    assert "not due" not in topics and "embeddings" in topics
    assert all(b.minutes >= MIN_BLOCK for b in plan.blocks)
    tiny = build_plan(items, minutes=10, on=on)
    assert tiny.total_minutes <= 10 and tiny.deferred
    empty = build_plan([], minutes=30, on=on)
    assert empty.blocks == [] and "Nothing due" in format_plan(empty)
    try:
        build_plan(items, minutes=3, on=on)
    except ValueError:
        pass
    else:
        raise AssertionError("tiny budget should raise")
    print("plan self-test: ok")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a timed study plan.")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--minutes", type=int, default=60)
    parser.add_argument("--new", action="append", default=[],
                        help="new topic to include (repeatable)")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.demo:
        demo(args.minutes, args.new)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
