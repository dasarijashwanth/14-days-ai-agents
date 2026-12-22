# 14 Days of AI Agents

Jashwanth Dasari, AI Engineer, GDG FAU Founder.
Building one AI agent every day, Dec 21 2026 to Jan 3 2027.

StudyBuddy topic: AI agents - an agent that helps me learn how AI agents work.

## Progress

| Day | Date | Agent | Status | Notes |
| --- | --- | --- | --- | --- |
| 1 | Dec 21, 2026 | Daily AI News Summarizer (no-code) | Done | [day01.md](day01.md) |
| 2 | Dec 22, 2026 | StudyBuddy first LLM call (LangChain + Groq) | Done | [day02.md](day02.md) |

## How this repo is organized

- Each day gets its own `dayNN.md` file (for example, `day01.md`) with what was built, how it works, and what to improve next.
- This README is the index: one row per day in the progress table above, updated as each agent ships.
- `studybuddy/llm.py` holds `get_llm()`, the shared LangChain/Groq model helper.

## Day 2: first LLM call

Same question ("Explain what an AI agent is in 3 short lines") with three system messages - patient teacher, strict examiner, cricket friend - plus temperature 0 vs 1. Full replies and notes: [day02.md](day02.md). Script: `day02_first_llm_call.py`.

```bash
python -m venv .venv
pip install -r requirements.txt
cp .env.example .env  # add your own GROQ_API_KEY
python day02_first_llm_call.py
```
