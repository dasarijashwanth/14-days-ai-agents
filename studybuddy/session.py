"""Day 7: integrated StudyBuddy study session.

The first six days built separate pieces: prompts, a tool-using agent,
persistent memory, and retrieval over local notes. This module wires
memory and notes together into one deterministic planning step:

1. Ask memory which topics are weakest (review_next).
2. Pick the weakest topic, or an explicitly requested one.
3. Retrieve the most relevant note chunks for that topic.
4. Build a grounded quiz prompt that cites those chunks and tells the
   model not to invent facts beyond them.

Planning is pure and offline: it never calls an LLM, so it can be
tested and inspected before any tokens are spent. The resulting prompt
is ready to hand to studybuddy.llm / studybuddy.tutor.

Run:
    python -m studybuddy.session --self-test
    python -m studybuddy.session --demo
    python -m studybuddy.session --demo --json
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass, field
from typing import Any, Iterable, Optional


@dataclass
class StudySession:
    topic: str
    weak_topics: list = field(default_factory=list)
    sources: list = field(default_factory=list)
    grounded: bool = False
    prompt: str = ""

    def to_dict(self):
        return asdict(self)


def _topic_of(row):
    if isinstance(row, dict):
        return str(row.get("topic", "")).strip()
    return str(getattr(row, "topic", "")).strip()


def choose_topic(memory, requested=None):
    if requested and requested.strip():
        return requested.strip()
    for row in memory.review_next(limit=1):
        topic = _topic_of(row)
        if topic:
            return topic
    raise ValueError("No topic to study: pass a topic or record attempts first.")


def build_session_prompt(topic, hits):
    chunks = list(hits)
    if chunks:
        context = "\n\n".join(
            "[%s] %s" % (getattr(h, "source", "notes"), getattr(h, "text", h))
            for h in chunks
        )
    else:
        context = "(no matching notes found)"
    return (
        "You are StudyBuddy, a patient tutor.\n"
        "Topic: %s\n\n" % topic
        + "Use only the notes below. If they do not cover the topic, say so "
        "instead of inventing facts.\n\n"
        "Notes:\n%s\n\n" % context
        + "Ask exactly one question that tests understanding of this topic, "
        "then wait for the learner answer. Do not reveal the answer yet."
    )


def plan_session(memory, index, topic=None, top_k=3):
    if top_k < 1:
        raise ValueError("top_k must be at least 1")
    weak = list(memory.review_next(limit=5))
    chosen = choose_topic(memory, topic)
    hits = list(index.search(chosen, top_k=top_k))
    return StudySession(
        topic=chosen,
        weak_topics=[r if isinstance(r, dict) else {"topic": _topic_of(r)} for r in weak],
        sources=[str(getattr(h, "source", "notes")) for h in hits],
        grounded=bool(hits),
        prompt=build_session_prompt(chosen, hits),
    )


def format_session(session):
    weak = ", ".join(_topic_of(r) for r in session.weak_topics) or "none yet"
    sources = ", ".join(session.sources) or "none (ungrounded)"
    return "Topic: %s\nWeak topics: %s\nGrounded in: %s\n\n%s" % (
        session.topic, weak, sources, session.prompt)


class _DemoMemory:
    def review_next(self, limit=5):
        rows = [
            {"topic": "retrieval", "accuracy": 0.4, "attempts": 5},
            {"topic": "prompts", "accuracy": 0.8, "attempts": 5},
        ]
        return rows[:limit]


@dataclass
class _DemoHit:
    source: str
    text: str
    score: float = 1.0


class _DemoIndex:
    def search(self, query, top_k=3):
        hits = [_DemoHit("notes/retrieval.md",
            "Retrieval ranks note chunks by TF-IDF cosine similarity so "
            "the tutor answers from the learner own notes.")]
        return hits[:top_k] if "retrieval" in query.lower() else []


def _self_test():
    session = plan_session(_DemoMemory(), _DemoIndex())
    assert session.topic == "retrieval", session
    assert session.grounded and session.sources == ["notes/retrieval.md"]
    assert "only the notes below" in session.prompt
    explicit = plan_session(_DemoMemory(), _DemoIndex(), topic="prompts")
    assert explicit.topic == "prompts" and not explicit.grounded
    assert "no matching notes" in explicit.prompt
    try:
        plan_session(_DemoMemory(), _DemoIndex(), top_k=0)
    except ValueError:
        pass
    else:
        raise AssertionError("top_k=0 should fail")
    print("session self-test passed")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plan an integrated StudyBuddy session")
    parser.add_argument("--topic", help="Topic (default: weakest in memory)")
    parser.add_argument("--top-k", type=int, default=3)
    parser.add_argument("--demo", action="store_true", help="Offline demo data")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        _self_test()
        return 0
    if not args.demo:
        parser.error("use --demo, or import plan_session() with a real "
                     "StudyMemory and NotesIndex")
    session = plan_session(_DemoMemory(), _DemoIndex(), topic=args.topic, top_k=args.top_k)
    print(json.dumps(session.to_dict(), indent=2) if args.json else format_session(session))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
