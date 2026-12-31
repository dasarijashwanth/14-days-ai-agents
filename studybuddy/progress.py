"""Day 11 - Progress dashboard: one report over memory, schedule and plan.

Days 4-10 each added one piece of StudyBuddy: memory of what was studied,
quizzes, a review schedule and a daily plan. On their own they answer narrow
questions ("what is due?", "what fits in an hour?"). This module combines
them into a single progress report a learner can read at a glance:

* totals - topics, study sessions, quiz attempts and overall accuracy
* mastery bands - how many topics are untested, weak, developing or strong
* review pressure - what is due now, what is overdue, what comes next
* weakest / strongest topics, so effort goes where it is needed
* today's plan summary, reusing the Day 10 planner unchanged

Everything is computed locally from the memory file - no API key needed.

Usage:
    python -m studybuddy.progress --demo
    python -m studybuddy.progress --memory study_memory.json --minutes 45
    python -m studybuddy.progress --demo --json
    python -m studybuddy.progress --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from .memory import StudyMemory, TopicRecord
from .plan import build_plan
from .schedule import build_schedule

# Accuracy thresholds for the mastery bands, in percent.
WEAK_BELOW = 0.60
STRONG_FROM = 0.85


def mastery_band(record: TopicRecord) -> str:
    """Classify one topic by quiz accuracy; untested topics stand apart."""
    if record.accuracy is None:
        return "untested"
    if record.accuracy < WEAK_BELOW:
        return "weak"
    if record.accuracy < STRONG_FROM:
        return "developing"
    return "strong"


def _topic_summary(record: TopicRecord) -> dict:
    return {
        "topic": record.topic,
        "accuracy": round(100.0 * record.accuracy, 1),
        "band": mastery_band(record),
        "sessions": record.sessions,
        "questions": record.quiz_attempts,
        "correct": record.quiz_correct,
        "last_studied": record.last_studied,
    }


def build_report(
    memory: StudyMemory,
    now: datetime | None = None,
    minutes: int = 60,
    limit: int = 3,
) -> dict:
    """Combine memory, schedule and plan into one progress report dict."""
    now = now or datetime.now()
    records = list(memory.topics.values())
    tested = [r for r in records if r.accuracy is not None]

    questions = sum(r.quiz_attempts for r in records)
    correct = sum(r.quiz_correct for r in records)
    bands = {"untested": 0, "weak": 0, "developing": 0, "strong": 0}
    for record in records:
        bands[mastery_band(record)] += 1

    schedule = build_schedule(records, today=now.date())
    due = [item for item in schedule if item.status in ("due", "overdue")]
    overdue = [item for item in due if item.status == "overdue"]
    upcoming = [item for item in schedule if item.status == "upcoming"]

    weakest = sorted(tested, key=lambda r: (r.accuracy, r.topic))[:limit]
    strongest = sorted(tested, key=lambda r: (-r.accuracy, r.topic))[:limit]

    plan = build_plan(schedule, minutes=minutes, on=now.date())
    blocks, clock = [], 0
    for block in plan.blocks:
        blocks.append({"start": f"{clock} min", "end": f"{clock + block.minutes} min",
                       "topic": block.topic, "kind": block.kind,
                       "minutes": block.minutes})
        clock += block.minutes
    return {
        "generated_on": now.date().isoformat(),
        "totals": {
            "topics": len(records),
            "sessions": sum(r.sessions for r in records),
            "quiz_attempts": questions,
            "questions": questions,
            "correct": correct,
            "accuracy": round(100.0 * correct / questions, 1) if questions else 0.0,
        },
        "bands": bands,
        "reviews": {
            "due_now": len(due),
            "overdue": len(overdue),
            "due_topics": [item.topic for item in due],
            "next_due": ({"topic": upcoming[0].topic,
                          "due_date": upcoming[0].due_date,
                          "days_until_due": (date.fromisoformat(upcoming[0].due_date)
                                             - now.date()).days}
                         if upcoming else None),
        },
        "weakest": [_topic_summary(r) for r in weakest],
        "strongest": [_topic_summary(r) for r in strongest],
        "plan": {
            "minutes": minutes,
            "scheduled_minutes": plan.total_minutes,
            "unused_minutes": minutes - plan.total_minutes,
            "blocks": blocks,
            "deferred": plan.deferred,
        },
    }


def _bar(percent: float, width: int = 20) -> str:
    filled = round(width * max(0.0, min(100.0, percent)) / 100.0)
    return "#" * filled + "-" * (width - filled)


def format_report(report: dict) -> str:
    """Render a report dict as plain text for the terminal."""
    totals, bands, reviews = report["totals"], report["bands"], report["reviews"]
    lines = [
        f"StudyBuddy progress - {report['generated_on']}",
        "=" * 44,
        f"Topics: {totals['topics']}   Sessions: {totals['sessions']}   "
        f"Quiz attempts: {totals['quiz_attempts']}",
        f"Questions: {totals['correct']}/{totals['questions']} correct "
        f"({totals['accuracy']:.1f}%)",
        f"Overall  [{_bar(totals['accuracy'])}] {totals['accuracy']:.1f}%",
        "",
        "Mastery bands:",
    ]
    for band in ("strong", "developing", "weak", "untested"):
        lines.append(f"  {band:<11} {bands[band]}")
    lines += ["", f"Reviews due now: {reviews['due_now']} "
              f"({reviews['overdue']} overdue)"]
    if reviews["due_topics"]:
        lines.append("  Due: " + ", ".join(reviews["due_topics"]))
    if reviews["next_due"]:
        nxt = reviews["next_due"]
        lines.append(f"  Next: {nxt['topic']} on {nxt['due_date']} "
                     f"(in {nxt['days_until_due']} day(s))")
    for title, key in (("Weakest topics", "weakest"), ("Strongest topics", "strongest")):
        lines += ["", f"{title}:"]
        if report[key]:
            for item in report[key]:
                lines.append(f"  {item['topic']:<24} [{_bar(item['accuracy'])}] "
                             f"{item['accuracy']:.1f}% ({item['band']})")
        else:
            lines.append("  (no quiz results yet)")
    plan = report["plan"]
    lines += ["", f"Today's plan ({plan['scheduled_minutes']}/{plan['minutes']} min):"]
    if plan["blocks"]:
        for block in plan["blocks"]:
            lines.append(f"  {block['start']}-{block['end']}  {block['topic']} "
                         f"({block['kind']}, {block['minutes']} min)")
    else:
        lines.append("  Nothing scheduled - add a topic or take a quiz.")
    if plan["deferred"]:
        lines.append("  Deferred: " + ", ".join(plan["deferred"]))
    return "\n".join(lines)


def demo_memory(today: date | None = None) -> StudyMemory:
    """Sample history: one overdue weak topic, one strong, one untested."""
    today = today or date.today()

    def days_ago(n: int) -> str:
        return (today - timedelta(days=n)).isoformat()

    memory = StudyMemory()
    memory.topics = {
        "python basics": TopicRecord(
            topic="python basics", sessions=3, last_studied=days_ago(9),
            quiz_attempts=10, quiz_correct=5),
        "agent tools": TopicRecord(
            topic="agent tools", sessions=2, last_studied=days_ago(1),
            quiz_attempts=10, quiz_correct=9),
        "rag": TopicRecord(
            topic="rag", sessions=1, last_studied=days_ago(2),
            quiz_attempts=10, quiz_correct=7),
        "embeddings": TopicRecord(
            topic="embeddings", sessions=1, last_studied=days_ago(0)),
    }
    return memory


def self_test() -> None:
    now = datetime(2026, 12, 31, 9, 0)
    report = build_report(demo_memory(now.date()), now=now, minutes=60)

    totals = report["totals"]
    assert totals["topics"] == 4 and totals["sessions"] == 7
    assert totals["questions"] == 30 and totals["correct"] == 21
    assert totals["accuracy"] == 70.0
    assert report["bands"] == {"untested": 1, "weak": 1, "developing": 1, "strong": 1}
    assert report["reviews"]["due_now"] >= 1
    assert "python basics" in report["reviews"]["due_topics"]
    assert report["weakest"][0]["topic"] == "python basics"
    assert report["strongest"][0]["topic"] == "agent tools"
    assert report["plan"]["scheduled_minutes"] <= 60
    assert report["plan"]["blocks"], "expected at least one planned block"

    text = format_report(report)
    assert "StudyBuddy progress - 2026-12-31" in text
    assert "python basics" in text and "Mastery bands:" in text
    json.dumps(report)  # report must stay JSON-serializable for --json

    empty = build_report(StudyMemory(), now=now)
    assert empty["totals"]["topics"] == 0 and empty["totals"]["accuracy"] == 0.0
    assert empty["weakest"] == [] and empty["reviews"]["next_due"] is None
    assert "no quiz results yet" in format_report(empty)
    print("progress self-test: OK")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="StudyBuddy progress dashboard (Day 11).")
    parser.add_argument("--memory", default="study_memory.json",
                        help="path to the StudyMemory JSON file")
    parser.add_argument("--minutes", type=int, default=60,
                        help="minutes available for today's plan (default 60)")
    parser.add_argument("--demo", action="store_true", help="use sample history")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    parser.add_argument("--self-test", action="store_true", help="run offline checks")
    args = parser.parse_args(argv)

    if args.self_test:
        self_test()
        return 0
    if args.minutes <= 0:
        parser.error("--minutes must be positive")
    if args.demo:
        memory = demo_memory()
    elif Path(args.memory).exists():
        memory = StudyMemory.load(args.memory)
    else:
        print(f"No memory file at {args.memory}; showing an empty report. "
              "Try --demo.", file=sys.stderr)
        memory = StudyMemory()
    report = build_report(memory, minutes=args.minutes)
    print(json.dumps(report, indent=2) if args.json else format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
