# Day 2: First LLM Call

Date: Dec 22, 2026 | Topic: AI agents

## What I built

- `studybuddy/llm.py` with `get_llm()` - loads `.env` and returns a LangChain `ChatGroq` model.
- `day02_first_llm_call.py` - same question, three system messages, then temperature 0.
- `.env.example`, `.gitignore` (`.env`, `.venv/`), `requirements.txt`.

## Setup (local)

```bash
python -m venv .venv
pip install -r requirements.txt
cp .env.example .env
python day02_first_llm_call.py
```

Model note: Notion starter named `llama-3.3-70b-versatile`; it was not in Groq's current model list on Dec 22, 2026, so I used `openai/gpt-oss-120b` (override with `GROQ_MODEL`).

## Same question, three system messages

Question: "Explain what an AI agent is in 3 short lines." Replies captured in Groq Playground with the same model, system messages, question, and temperatures as the script.

### Patient teacher (temperature 1)

> An AI agent is a computer program that senses its surroundings, like seeing text or data. It decides what to do next, using rules or learned patterns. Then it acts on its own to reach a goal, without someone telling it every step.

### Strict examiner (temperature 1)

> An AI agent perceives its environment through sensors or data inputs and maintains an internal state. It selects actions via a decision policy to maximize a defined objective or utility. It executes those actions autonomously and updates its state based on feedback.

### Cricket friend (temperature 1)

> An AI agent is like a smart all-rounder: it watches the pitch (data), decides the shot, and plays it on its own. It keeps learning from each ball - feedback - to improve its next move. Goal: win the match (complete the task) without the captain calling every play.

## Temperature 0 vs 1

Patient teacher at temperature 0:

> An AI agent is a computer program that can sense what is happening around it, like seeing text or data. It can decide what to do next, like a simple brain choosing an action. Then it takes that action by itself, such as answering a question or moving a robot.

What changed: meaning stayed sense-decide-act; wording/examples changed. Temperature 1 ended goal-oriented; temperature 0 gave concrete examples. Lower temperature = more repeatable StudyBuddy answers; higher = varied analogies.

## Key learnings

- System message changes tone/framing, not the question.
- Temperature controls randomness, not correctness.
- Keys go in `.env`, never GitHub.
- One `get_llm()` helper keeps model choices in one place.
