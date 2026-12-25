"""Day 5: persistent StudyBuddy memory.

Days 2-4 gave StudyBuddy prompts, an LLM call and tools, but every run
started from zero. This module adds a small JSON-backed memory so the
agent can remember what was studied, quiz scores, and weak topics
across sessions, and use that to suggest what to review next.

No external dependencies. Run offline checks with:
    python -m studybuddy.memory --self-test
    python -m studybuddy.memory --demo
"""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_PATH = Path(os.environ.get("STUDYBUDDY_MEMORY", ".studybuddy_memory.json"))


@dataclass
class TopicRecord:
    topic: str
    sessions: int = 0
    quiz_attempts: int = 0
    quiz_correct: int = 0
    last_studied: str = ""

    @property
    def accuracy(self) -> float | None:
        if self.quiz_attempts == 0:
            return None
        return self.quiz_correct / self.quiz_attempts


@dataclass
class StudyMemory:
    topics: dict[str, TopicRecord] = field(default_factory=dict)
    path: Path = DEFAULT_PATH

    @classmethod
    def load(cls, path: Path = DEFAULT_PATH) -> "StudyMemory":
        if not Path(path).exists():
            return cls(path=Path(path))
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        topics = {k: TopicRecord(**v) for k, v in data.get("topics", {}).items()}
        return cls(topics=topics, path=Path(path))

    def save(self) -> None:
        payload = {"topics": {k: asdict(v) for k, v in sorted(self.topics.items())}}
        self.path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    def _record(self, topic: str) -> TopicRecord:
        key = topic.strip().lower()
        if not key:
            raise ValueError("topic must not be empty")
        if key not in self.topics:
            self.topics[key] = TopicRecord(topic=key)
        return self.topics[key]

    def log_session(self, topic: str) -> TopicRecord:
        rec = self._record(topic)
        rec.sessions += 1
        rec.last_studied = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return rec

    def log_quiz(self, topic: str, correct: int, total: int) -> TopicRecord:
        if total <= 0 or not 0 <= correct <= total:
            raise ValueError("need 0 <= correct <= total and total > 0")
        rec = self.log_session(topic)
        rec.quiz_attempts += total
        rec.quiz_correct += correct
        return rec

    def review_next(self, limit: int = 3) -> list[TopicRecord]:
        """Weakest quizzed topics first, then never-quizzed topics."""
        quizzed = [r for r in self.topics.values() if r.accuracy is not None]
        unquizzed = [r for r in self.topics.values() if r.accuracy is None]
        quizzed.sort(key=lambda r: (r.accuracy, -r.sessions))
        unquizzed.sort(key=lambda r: -r.sessions)
        return (quizzed + unquizzed)[:limit]

    def summary(self) -> str:
        if not self.topics:
            return "No study history yet."
        lines = []
        for rec in sorted(self.topics.values(), key=lambda r: r.topic):
            acc = "no quiz yet" if rec.accuracy is None else f"{rec.accuracy:.0%} quiz accuracy"
            lines.append(f"- {rec.topic}: {rec.sessions} session(s), {acc}")
        nxt = ", ".join(r.topic for r in self.review_next()) or "none"
        lines.append(f"Review next: {nxt}")
        return "\n".join(lines)


def _self_test() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "memory.json"
        mem = StudyMemory.load(path)
        mem.log_quiz("ReAct", correct=2, total=5)
        mem.log_quiz("tool use", correct=5, total=5)
        mem.log_session("chain of thought")
        mem.save()

        loaded = StudyMemory.load(path)
        assert loaded.topics["react"].accuracy == 0.4
        assert loaded.topics["tool use"].accuracy == 1.0
        assert loaded.topics["chain of thought"].sessions == 1
        assert [r.topic for r in loaded.review_next()] == [
            "react", "tool use", "chain of thought",
        ]
        try:
            loaded.log_quiz("react", correct=6, total=5)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid quiz score was accepted")
    print("self-test passed: save/load, accuracy, review order, validation")


def _demo() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        mem = StudyMemory.load(Path(tmp) / "memory.json")
        mem.log_quiz("ReAct", correct=2, total=5)
        mem.log_quiz("tool use", correct=4, total=5)
        mem.log_session("chain of thought")
        print(mem.summary())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="StudyBuddy persistent memory (Day 5)")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--show", action="store_true", help="print saved memory summary")
    args = parser.parse_args()
    if args.self_test:
        _self_test()
    elif args.demo:
        _demo()
    elif args.show:
        print(StudyMemory.load().summary())
    else:
        parser.print_help()
