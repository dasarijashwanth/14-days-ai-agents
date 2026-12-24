"""Day 3: wire the StudyBuddy prompt templates to the shared LLM.

``prompts.py`` decides *what to ask* and ``llm.py`` decides *which model
answers*. This module is the thin layer between them, so callers only
need a mode and a topic:

    from studybuddy.tutor import run_tutor

    print(run_tutor("explain", "photosynthesis", level="beginner"))
    print(run_tutor("quiz", "the water cycle", count=5))
    print(run_tutor("flashcards", "HTTP status codes", count=10))

It is also runnable from the command line (needs ``GROQ_API_KEY`` in
``.env``, as on Day 2):

    python -m studybuddy.tutor explain "photosynthesis" --level beginner
    python -m studybuddy.tutor quiz "the water cycle" --count 5
    python -m studybuddy.tutor flashcards "HTTP status codes" --count 10
"""

from __future__ import annotations

import argparse
import sys
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from .llm import get_llm
from .prompts import MODES, build_prompt

SYSTEM_PROMPT = (
    "You are StudyBuddy, a patient tutor. Follow the requested format "
    "exactly, keep the tone encouraging, and say so plainly if a topic "
    "is ambiguous instead of guessing."
)


def run_tutor(
    mode: str,
    topic: str,
    *,
    llm: Any | None = None,
    temperature: float = 0.3,
    **options: Any,
) -> str:
    """Run one StudyBuddy mode and return the model's reply as text.

    ``mode`` is one of ``explain``, ``quiz`` or ``flashcards`` (see
    ``prompts.MODES``). Extra keyword arguments are forwarded to the
    matching prompt builder: ``level`` for explain, ``count`` for quiz
    and flashcards. Invalid modes, topics and options raise
    ``ValueError`` from ``build_prompt`` before any API call is made.

    Pass ``llm`` to inject a model (or a fake in tests); otherwise the
    shared ``get_llm()`` client is created with ``temperature``.
    """
    prompt = build_prompt(mode, topic, **options)
    model = llm if llm is not None else get_llm(temperature=temperature)
    response = model.invoke(
        [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)]
    )
    content = getattr(response, "content", response)
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("The model returned an empty response; try again.")
    return content.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m studybuddy.tutor",
        description="Ask StudyBuddy to explain, quiz or make flashcards.",
    )
    parser.add_argument("mode", choices=MODES, help="what StudyBuddy should do")
    parser.add_argument("topic", help="the topic to study, in quotes if it has spaces")
    parser.add_argument(
        "--level",
        default="beginner",
        help="explain mode only: beginner, intermediate or advanced",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=None,
        help="quiz/flashcards only: how many items (quiz 1-20, flashcards 1-50)",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.3,
        help="model temperature passed to get_llm() (default: 0.3)",
    )
    args = parser.parse_args(argv)

    options: dict[str, Any] = {}
    if args.mode == "explain":
        options["level"] = args.level
    elif args.count is not None:
        options["count"] = args.count

    try:
        print(run_tutor(args.mode, args.topic, temperature=args.temperature, **options))
    except (RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
