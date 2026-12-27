"""Day 8: quiz grading and the StudyBuddy feedback loop.

Day 7 plans a session from the weakest topic in memory plus retrieved
notes. This module closes the loop after that session's quiz:

1. Grade structured multiple-choice answers deterministically.
2. Explain every miss, keeping the note source attached when present.
3. Recommend the next step from the score.
4. Log the result back into Day 5 memory, so weakest-first review
   (review_next) reflects the latest attempt.

Grading is pure and offline: no LLM call, so the same answers always
produce the same score and feedback.

Run:
    python -m studybuddy.quiz --self-test
    python -m studybuddy.quiz --demo
    python -m studybuddy.quiz --demo --json
"""

from __future__ import annotations

import argparse
import json
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Sequence, Union

from studybuddy.memory import StudyMemory

Answer = Union[int, str]


@dataclass(frozen=True)
class QuizQuestion:
    prompt: str
    choices: tuple[str, ...]
    answer_index: int
    explanation: str = ""
    source: str = ""

    def __post_init__(self) -> None:
        if not self.prompt.strip():
            raise ValueError("question prompt must not be empty")
        if len(self.choices) < 2:
            raise ValueError("a quiz question needs at least two choices")
        if not 0 <= self.answer_index < len(self.choices):
            raise ValueError("answer_index is outside the choices")

    @property
    def answer(self) -> str:
        return self.choices[self.answer_index]


@dataclass
class GradedAnswer:
    prompt: str
    given: str
    correct_answer: str
    is_correct: bool
    explanation: str = ""
    source: str = ""


@dataclass
class QuizResult:
    topic: str
    correct: int
    total: int
    graded: list[GradedAnswer] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0

    @property
    def missed(self) -> list[GradedAnswer]:
        return [item for item in self.graded if not item.is_correct]

    @property
    def next_step(self) -> str:
        if self.accuracy < 0.6:
            return f"Review the notes on {self.topic}, then retake a short quiz."
        if self.accuracy < 0.85:
            return f"Practice {self.topic} once more, focusing on the missed questions."
        return f"{self.topic} looks solid; move on to the next weakest topic."

    def summary(self) -> str:
        lines = [
            f"{self.topic}: {self.correct}/{self.total} "
            f"({self.accuracy:.0%})",
        ]
        for item in self.graded:
            mark = "correct" if item.is_correct else "missed"
            lines.append(f"- [{mark}] {item.prompt}")
            if not item.is_correct:
                lines.append(f"  You answered: {item.given}")
                lines.append(f"  Correct answer: {item.correct_answer}")
                if item.explanation:
                    lines.append(f"  Why: {item.explanation}")
                if item.source:
                    lines.append(f"  Source: {item.source}")
        lines.append(f"Next step: {self.next_step}")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["accuracy"] = round(self.accuracy, 4)
        data["next_step"] = self.next_step
        return data


def parse_answer(question: QuizQuestion, answer: Answer) -> int:
    """Accept a 0-based int, a letter (A/B/C), a 1-based number as
    text, or the exact choice text (case-insensitive)."""
    if isinstance(answer, bool):
        raise ValueError(f"unrecognized answer: {answer!r}")
    if isinstance(answer, int):
        if 0 <= answer < len(question.choices):
            return answer
        raise ValueError(f"answer index out of range: {answer}")
    text = str(answer).strip()
    if len(text) == 1 and text.isalpha():
        index = ord(text.upper()) - ord("A")
        if 0 <= index < len(question.choices):
            return index
    if text.isdigit():
        index = int(text) - 1
        if 0 <= index < len(question.choices):
            return index
    for index, choice in enumerate(question.choices):
        if text.lower() == choice.strip().lower():
            return index
    raise ValueError(
        f"unrecognized answer {answer!r}; expected a letter, "
        f"a number 1-{len(question.choices)}, or one of the choices"
    )


def grade_quiz(
    topic: str,
    questions: Sequence[QuizQuestion],
    answers: Sequence[Answer],
) -> QuizResult:
    if not topic.strip():
        raise ValueError("topic must not be empty")
    if not questions:
        raise ValueError("a quiz needs at least one question")
    if len(questions) != len(answers):
        raise ValueError(
            f"got {len(answers)} answers for {len(questions)} questions"
        )
    graded = []
    for question, answer in zip(questions, answers):
        index = parse_answer(question, answer)
        graded.append(
            GradedAnswer(
                prompt=question.prompt,
                given=question.choices[index],
                correct_answer=question.answer,
                is_correct=index == question.answer_index,
                explanation=question.explanation,
                source=question.source,
            )
        )
    return QuizResult(
        topic=topic.strip(),
        correct=sum(item.is_correct for item in graded),
        total=len(graded),
        graded=graded,
    )


def record_result(memory: StudyMemory, result: QuizResult, *, save: bool = True):
    """Log a graded quiz into Day 5 memory and persist it."""
    record = memory.log_quiz(result.topic, result.correct, result.total)
    if save:
        memory.save()
    return record


def sample_questions() -> list[QuizQuestion]:
    return [
        QuizQuestion(
            prompt="In ReAct, what does the agent do after an Action?",
            choices=(
                "It stops and writes the final answer",
                "It reads the Observation, then reasons again",
                "It retrains the model on the result",
            ),
            answer_index=1,
            explanation="ReAct loops Thought -> Action -> Observation.",
            source="notes/react.md",
        ),
        QuizQuestion(
            prompt="Why give an agent tools instead of only prompting it?",
            choices=(
                "Tools let it act on the world and check real results",
                "Tools make the prompt shorter",
                "Tools remove the need for a model",
            ),
            answer_index=0,
            explanation="A calculator or search tool returns facts the model can use.",
            source="notes/tools.md",
        ),
        QuizQuestion(
            prompt="What should memory store after a quiz?",
            choices=(
                "Only the questions asked",
                "Nothing; each session starts fresh",
                "The score per topic, so weak topics resurface first",
            ),
            answer_index=2,
            explanation="Per-topic accuracy drives weakest-first review.",
            source="notes/memory.md",
        ),
    ]


def _demo(as_json: bool = False) -> None:
    result = grade_quiz("ReAct", sample_questions(), ["B", "A", "A"])
    with tempfile.TemporaryDirectory() as tmp:
        memory = StudyMemory.load(Path(tmp) / "memory.json")
        memory.log_quiz("tool use", correct=5, total=5)
        record_result(memory, result)
        review = [record.topic for record in memory.review_next()]
        if as_json:
            print(json.dumps({"result": result.to_dict(), "review_next": review}, indent=2))
        else:
            print(result.summary())
            print()
            print(memory.summary())


def _self_test() -> None:
    questions = sample_questions()
    assert parse_answer(questions[0], "b") == 1
    assert parse_answer(questions[0], "2") == 1
    assert parse_answer(questions[0], 1) == 1
    assert parse_answer(questions[1], questions[1].answer.upper()) == 0
    try:
        parse_answer(questions[0], "Z")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid answer was accepted")

    result = grade_quiz("ReAct", questions, ["B", "A", "A"])
    assert (result.correct, result.total) == (2, 3)
    assert len(result.missed) == 1
    assert result.missed[0].source == "notes/memory.md"
    assert "Practice" in result.next_step
    assert "Review" in grade_quiz("ReAct", questions, ["A", "B", "A"]).next_step
    assert "move on" in grade_quiz("ReAct", questions, ["B", "A", "C"]).next_step
    try:
        grade_quiz("ReAct", questions, ["B"])
    except ValueError:
        pass
    else:
        raise AssertionError("answer count mismatch was accepted")

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "memory.json"
        memory = StudyMemory.load(path)
        memory.log_quiz("tool use", correct=5, total=5)
        record_result(memory, result)
        loaded = StudyMemory.load(path)
        assert loaded.topics["react"].accuracy == 2 / 3
        assert loaded.review_next()[0].topic == "react"
    print("quiz self-test passed")


def main() -> None:
    parser = argparse.ArgumentParser(description="Day 8 quiz grading")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        _self_test()
    else:
        _demo(as_json=args.json)


if __name__ == "__main__":
    main()
