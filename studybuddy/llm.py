"""Day 2: one place to create the chat model for StudyBuddy.

Topic: AI agents. The API key is read from a local .env file and is
never committed to this repo.
"""

import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

# The Notion starter named llama-3.3-70b-versatile; it was not in
# Groq's current model list on Dec 22, 2026, so this uses a current
# model shown in Groq Playground. Override with GROQ_MODEL in .env.
DEFAULT_MODEL = "openai/gpt-oss-120b"


def get_llm(temperature: float = 0.3, model: str | None = None) -> ChatGroq:
    """Return a LangChain chat model backed by Groq."""
    load_dotenv()
    if not os.getenv("GROQ_API_KEY"):
        raise RuntimeError("GROQ_API_KEY is missing. Copy .env.example to .env and add your key.")
    return ChatGroq(
        model=model or os.getenv("GROQ_MODEL", DEFAULT_MODEL),
        temperature=temperature,
    )
