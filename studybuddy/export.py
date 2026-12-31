"""Day 12 - Shareable report export: progress dashboard as Markdown / JSON.

Day 11 built a progress report for the terminal. This module turns that same
report into something a learner can keep or share: a Markdown weekly report
that renders on GitHub, in notes apps and in chat, plus the raw JSON for
other tools. It adds two derived views the dashboard does not have:

* next actions - the concrete steps implied by the report, weakest and
  most overdue first, so the export ends with what to do, not just numbers
* a one-line headline summarising accuracy, due reviews and today's plan

Everything is computed locally from the Day 5 memory file - no API key
needed, and no new state: the export is a pure view over Day 11.

Usage:
    python -m studybuddy.export --demo
    python -m studybuddy.export --demo --out weekly-report.md
    python -m studybuddy.export --memory study_memory.json --json
    python -m studybuddy.export --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .memory import StudyMemory
from .progress import build_report, demo_memory


def next_actions(report: dict) -> list[str]:
    """Derive concrete next steps from a Day 11 report, most urgent first."""
    actions: list[str] = []
    reviews = report["reviews"]
    if reviews["overdue"]:
        actions.append(
            f"Clear {reviews['overdue']} overdue review(s) first: "
            + ", ".join(reviews["due_topics"][:reviews["overdue"]] or reviews["due_topics"])
        )
    elif reviews["due_now"]:
        actions.append("Do today's due review(s): " + ", ".join(reviews["due_topics"]))
    for item in report["weakest"]:
        if item["band"] == "weak":
            actions.append(
                f"Re-study {item['topic']} ({item['accuracy']:.1f}% - weak band) "
                "and retake a quiz on it."
            )
    if report["bands"]["untested"]:
        actions.append(
            f"Take a first quiz on {report['bands']['untested']} untested topic(s) "
            "so they enter the review schedule."
        )
    plan = report["plan"]
    if plan["blocks"]:
        first = plan["blocks"][0]
        actions.append(
            f"Start today's plan at {first['start']} with {first['topic']} "
            f"({plan['scheduled_minutes']} min scheduled)."
        )
    if plan["deferred"]:
        actions.append("Deferred to tomorrow: " + ", ".join(plan["deferred"]) + ".")
    if not actions:
        actions.append("Nothing due - add a new topic or take a quiz to keep momentum.")
    return actions


def headline(report: dict) -> str:
    """One-line summary: accuracy, due reviews and today's plan size."""
    totals, reviews, plan = report["totals"], report["reviews"], report["plan"]
    return (
        f"{totals['accuracy']:.1f}% accuracy across {totals['topics']} topic(s), "
        f"{reviews['due_now']} review(s) due ({reviews['overdue']} overdue), "
        f"{plan['scheduled_minutes']} min planned today."
    )


def to_markdown(report: dict) -> str:
    """Render a Day 11 report dict as a shareable Markdown document."""
    totals, bands, reviews, plan = (
        report["totals"], report["bands"], report["reviews"], report["plan"])
    lines = [
        f"# StudyBuddy weekly report - {report['generated_on']}",
        "",
        f"> {headline(report)}",
        "",
        "## Totals",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Topics | {totals['topics']} |",
        f"| Study sessions | {totals['sessions']} |",
        f"| Quiz questions | {totals['quiz_attempts']} |",
        f"| Questions correct | {totals['correct']}/{totals['questions']} "
        f"({totals['accuracy']:.1f}%) |",
        "",
        "## Mastery bands",
        "",
        "| Band | Topics |",
        "| --- | --- |",
    ]
    for band in ("strong", "developing", "weak", "untested"):
        lines.append(f"| {band} | {bands[band]} |")
    lines += ["", "## Reviews", ""]
    lines.append(f"- Due now: {reviews['due_now']} ({reviews['overdue']} overdue)")
    if reviews["due_topics"]:
        lines.append("- Due topics: " + ", ".join(reviews["due_topics"]))
    if reviews["next_due"]:
        nxt = reviews["next_due"]
        lines.append(f"- Next due: {nxt['topic']} on {nxt['due_date']}")
    for title, key in (("Weakest topics", "weakest"), ("Strongest topics", "strongest")):
        lines += ["", f"## {title}", ""]
        if report[key]:
            lines += ["| Topic | Accuracy | Band |", "| --- | --- | --- |"]
            for item in report[key]:
                lines.append(
                    f"| {item['topic']} | {item['accuracy']:.1f}% | {item['band']} |")
        else:
            lines.append("No quiz results yet.")
    lines += ["", f"## Today's plan ({plan['scheduled_minutes']}/{plan['minutes']} min)", ""]
    if plan["blocks"]:
        lines += ["| Time | Topic | Kind | Minutes |", "| --- | --- | --- | --- |"]
        for block in plan["blocks"]:
            lines.append(
                f"| {block['start']}-{block['end']} | {block['topic']} "
                f"| {block['kind']} | {block['minutes']} |")
    else:
        lines.append("Nothing scheduled - add a topic or take a quiz.")
    if plan["deferred"]:
        lines.append("")
        lines.append("Deferred: " + ", ".join(plan["deferred"]))
    lines += ["", "## Next actions", ""]
    lines += [f"{i}. {action}" for i, action in enumerate(next_actions(report), 1)]
    lines += ["", "Generated by StudyBuddy (14 Days of AI Agents, Day 12 export).", ""]
    return "\n".join(lines)


def export_report(memory: StudyMemory, now: datetime | None = None,
                  minutes: int = 60) -> dict:
    """Full export payload: headline, next actions and the Day 11 report."""
    report = build_report(memory, now=now, minutes=minutes)
    return {
        "headline": headline(report),
        "next_actions": next_actions(report),
        "report": report,
    }


def self_test() -> None:
    now = datetime(2027, 1, 1, 9, 0)
    payload = export_report(demo_memory(now.date()), now=now, minutes=60)
    report = payload["report"]

    assert "70.0% accuracy" in payload["headline"]
    assert payload["next_actions"], "expected at least one next action"
    assert any("python basics" in a for a in payload["next_actions"])
    assert any("untested" in a for a in payload["next_actions"])
    json.dumps(payload)  # export must stay JSON-serializable

    md = to_markdown(report)
    assert md.startswith("# StudyBuddy weekly report - 2027-01-01")
    for section in ("## Totals", "## Mastery bands", "## Reviews",
                    "## Weakest topics", "## Today's plan", "## Next actions"):
        assert section in md, section
    assert "| python basics | 50.0% | weak |" in md
    assert "| agent tools | 90.0% | strong |" in md

    empty = export_report(StudyMemory(), now=now)
    assert empty["report"]["totals"]["topics"] == 0
    assert "Nothing due" in empty["next_actions"][0]
    assert "No quiz results yet." in to_markdown(empty["report"])
    print("export self-test: OK")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="StudyBuddy report export (Day 12).")
    parser.add_argument("--memory", default="study_memory.json",
                        help="path to the StudyMemory JSON file")
    parser.add_argument("--minutes", type=int, default=60,
                        help="minutes available for today's plan (default 60)")
    parser.add_argument("--demo", action="store_true", help="use sample history")
    parser.add_argument("--json", action="store_true", help="print the export as JSON")
    parser.add_argument("--out", help="write the Markdown report to this file")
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
        print(f"No memory file at {args.memory}; exporting an empty report. "
              "Try --demo.", file=sys.stderr)
        memory = StudyMemory()
    payload = export_report(memory, minutes=args.minutes)
    if args.out:
        Path(args.out).write_text(to_markdown(payload["report"]), encoding="utf-8")
        print(f"Wrote {args.out}")
    elif args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(to_markdown(payload["report"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
