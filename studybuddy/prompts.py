"""Prompt templates for StudyBuddy (Day 3 prep).

Each builder returns a prompt that states the role, the input, and the
exact output shape expected back -- the "spec" station of the dark-factory
line described in day03.md. Parsing and validation of the model's reply
(the "check" and "reject path") are the next Day 3 step and are not
implemented here yet.
"""

from __future__ import annotations

MODES = ("explain", "quiz", "flashcards")


def _clean_topic(topic: str) -> str:
    if not topic or not topic.strip():
        raise ValueError("topic must be a non-empty string")
    return topic.strip()


def explain_prompt(topic: str, level: str = "beginner") -> str:
    topic = _clean_topic(topic)
    return (
        "You are a patient tutor. "
        f"Explain '{topic}' to a {level} learner. "
        "Use one everyday analogy, then a short worked example, "
        "and finish with two questions that check understanding. "
        "Keep it under 300 words and do not invent facts you are unsure of; "
        "say so instead."
    )


def quiz_prompt(topic: str, count: int = 5) -> str:
    topic = _clean_topic(topic)
    if not 1 <= count <= 20:
        raise ValueError("count must be between 1 and 20")
    return (
        "You are a quiz writer. "
        f"Write {count} multiple-choice questions about '{topic}'. "
        "Reply with JSON only, no markdown fences and no commentary. "
        "The JSON is a list of objects, each with these keys: "
        "question (string), options (list of exactly 4 strings), "
        "correct_index (integer 0-3), explanation (string). "
        "Make the wrong options plausible but clearly wrong to someone "
        "who understands the topic."
    )


def flashcards_prompt(topic: str, count: int = 10) -> str:
    topic = _clean_topic(topic)
    if not 1 <= count <= 50:
        raise ValueError("count must be between 1 and 50")
    return (
        "You are a flashcard writer. "
        f"Create {count} flashcards about '{topic}'. "
        "Reply with JSON only, no markdown fences and no commentary. "
        "The JSON is a list of objects, each with these keys: "
        "front (a short question or term) and back (a concise answer). "
        "One idea per card; do not repeat the same idea in different words."
    )


def build_prompt(mode: str, topic: str, **kwargs) -> str:
    """Dispatch to a mode's prompt builder, failing loudly on typos."""
    builders = {
        "explain": explain_prompt,
        "quiz": quiz_prompt,
        "flashcards": flashcards_prompt,
    }
    if mode not in builders:
        raise ValueError(f"unknown mode {mode!r}; expected one of {MODES}")
    return builders[mode](topic, **kwargs)
