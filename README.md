# 14 Days of AI Agents

Jashwanth Dasari, AI Engineer, GDG FAU Founder.
Building one AI agent every day, Dec 21 2026 to Jan 3 2027.

StudyBuddy topic: AI agents - an agent that helps me learn how AI agents work.

## Progress

| Day | Date | Agent | Status | Notes |
| --- | --- | --- | --- | --- |
| 1 | Dec 21, 2026 | Daily AI News Summarizer (no-code) | Done | [day01.md](day01.md) |
| 2 | Dec 22, 2026 | StudyBuddy first LLM call (LangChain + Groq) | Done | [day02.md](day02.md) |
| 3 | Dec 23-24, 2026 | StudyBuddy prompt templates wired to `get_llm()` (explain / quiz / flashcards) | Done | [day03.md](day03.md) |

## How this repo is organized

- Each day gets its own `dayNN.md` file (for example, `day01.md`) with what was built, how it works, and what to improve next.
- This README is the index: one row per day in the progress table above, updated as each agent ships.
- `studybuddy/llm.py` holds `get_llm()`, the shared LangChain/Groq model helper.
- `studybuddy/prompts.py` holds the Day 3 prompt templates (`explain`, `quiz`, `flashcards`) and `build_prompt()`.
- `studybuddy/tutor.py` wires those prompts to `get_llm()`: `run_tutor(mode, topic)` in code, or the CLI below.

## Day 3: prompt templates, wired to the model

Day 3 split StudyBuddy into *what to ask* (`prompts.py`) and *which model answers* (`llm.py`), then connected them in `tutor.py`. `run_tutor()` validates the mode, topic, level and count while building the prompt - before any API call - sends it with a StudyBuddy system message through `get_llm()`, and returns the reply text. Notes: [day03.md](day03.md).

```bash
python -m studybuddy.tutor explain "photosynthesis" --level beginner
python -m studybuddy.tutor quiz "the water cycle" --count 5
python -m studybuddy.tutor flashcards "HTTP status codes" --count 10
```

## Day 2: first LLM call

Same question ("Explain what an AI agent is in 3 short lines") with three system messages - patient teacher, strict examiner, cricket friend - plus temperature 0 vs 1. Full replies and notes: [day02.md](day02.md). Script: `day02_first_llm_call.py`.

```bash
python -m venv .venv
pip install -r requirements.txt
cp .env.example .env  # add your own GROQ_API_KEY
python day02_first_llm_call.py
```
