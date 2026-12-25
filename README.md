# 14 Days of AI Agents

Jashwanth Dasari, AI Engineer, GDG FAU Founder.
Building one AI agent every day, Dec 21 2026 to Jan 3 2027.

StudyBuddy topic: AI agents - an agent that helps me learn how AI agents work.

## Progress

| Day | Date | Build | Status | Notes |
| --- | --- | --- | --- | --- |
| 1 | Dec 21, 2026 | Personal news agent (no-code) | Done | [day01.md](day01.md) |
| 2 | Dec 22, 2026 | First LLM call + StudyBuddy skeleton | Done | [day02.md](day02.md) |
| 3 | Dec 23-24, 2026 | StudyBuddy prompt templates wired to LLM | Done | [day03.md](day03.md) |
| 4 | Dec 24, 2026 | StudyBuddy tool-using agent (calculator + study plan) | Done | [studybuddy/agent.py](studybuddy/agent.py) |
| 5 | Dec 25, 2026 | StudyBuddy persistent memory (topics, quiz scores, review-next) | Done | [studybuddy/memory.py](studybuddy/memory.py) |

## How this repo is organized

- `day01.md` / `day02.md` / `day03.md` are per-day notes: idea, build, run instructions, next steps.
- `day02_first_llm_call.py` is the runnable Day 2 script (Groq `llama-3.3-70b-versatile`).
- `studybuddy/prompts.py` holds the prompt templates for explain / quiz / flashcards / flashcards-with-examples.
- `studybuddy/tutor.py` is the small CLI entry point that wires those templates to the LLM. One template in, one completion out.
- `studybuddy/llm.py` holds the shared `get_llm()` client (Day 2/3).
- `studybuddy/agent.py` is the Day 4 tool-using agent: JSON tool-call loop over a safe `calculator` and `study_plan`, with `--demo` / `--self-test` for offline verification.
- `studybuddy/memory.py` is the Day 5 persistent memory: JSON-backed topic records with session/quiz logging, accuracy, and weakest-first review suggestions, with `--self-test` / `--demo` for offline verification.

## Day 5: persistent memory

Day 5 stops StudyBuddy starting from zero every run. `studybuddy/memory.py` keeps a small JSON memory of topics studied, quiz attempts and scores, and last-studied time, then suggests what to review next, weakest quiz accuracy first. It has no external dependencies, and `--self-test` / `--demo` verify save/load, accuracy and review ordering offline. Code: [studybuddy/memory.py](studybuddy/memory.py).

```bash
python -m studybuddy.memory --self-test
python -m studybuddy.memory --demo
python -m studybuddy.memory --show
```

## Day 4: first tool-using agent

Day 4 gives StudyBuddy tools it can actually run. `studybuddy/agent.py` prompts the model to reply with exactly one JSON object - a tool call or a final answer - then Python executes the tool and feeds the result back as an observation, looping up to `--max-steps`. The tools are deterministic: a safe AST-based `calculator` (no `eval`, names or calls) and `study_plan`, which spreads topics round-robin across days. Bad JSON, unknown tools and bad arguments come back as error observations so the model can correct itself instead of crashing the run. The model call is injectable, so `--demo` and `--self-test` verify the whole loop offline with a scripted model and the real tools; a real question uses `get_llm(temperature=0)` from Day 2/3. Code: [studybuddy/agent.py](studybuddy/agent.py).

```bash
python -m studybuddy.agent --self-test
python -m studybuddy.agent --demo
python -m studybuddy.agent "45 min on 4 days plus 30 min: total?"
```

## Day 3: prompt templates, wired

Day 3 wires the StudyBuddy prompt templates in `studybuddy/prompts.py` to the Day 2 LLM client: pick a template, send it, print the completion. Parsing/validating the completion is a later step - today the tutor just returns the text. Notes: [day03.md](day03.md).

```bash
python -m studybuddy.tutor explain --topic "chain of thought"
python -m studybuddy.tutor quiz --topic "ReAct" --count 5
python -m studybuddy.tutor flashcards --topic "tool use" --count 5
```

## Day 2: first LLM call

Day 2 wired up the first LLM call: `day02_first_llm_call.py` calls Groq `llama-3.3-70b-versatile` through LangChain and runs the StudyBuddy first-draft prompt - explain a topic, then emit quiz questions. Notes: [day02.md](day02.md).
