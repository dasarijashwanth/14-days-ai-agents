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
| 6 | Dec 26, 2026 | StudyBuddy notes retrieval / RAG-lite (TF-IDF search + citations) | Done | [studybuddy/notes.py](studybuddy/notes.py) |
| 7 | Dec 27, 2026 | StudyBuddy integrated study session (memory + notes) | Done | [studybuddy/session.py](studybuddy/session.py) |
| 8 | Dec 28, 2026 | StudyBuddy quiz grading + feedback loop (score -> memory) | Done | [studybuddy/quiz.py](studybuddy/quiz.py) |
| 9 | Dec 29, 2026 | StudyBuddy spaced-repetition review schedule (accuracy -> due date) | Done | [studybuddy/schedule.py](studybuddy/schedule.py) |
| 10 | Dec 30, 2026 | StudyBuddy timed study plan (due reviews -> focus blocks) | Done | [studybuddy/plan.py](studybuddy/plan.py) |
| 11 | Dec 31, 2026 | StudyBuddy progress dashboard (memory + schedule + plan) | Done | [studybuddy/progress.py](studybuddy/progress.py) |
| 12 | Dec 31, 2026 | StudyBuddy shareable report export (Markdown/JSON + next actions) | Done | [studybuddy/export.py](studybuddy/export.py) 
| 13 | Jan 1, 2027 | StudyBuddy calendar reminders (iCalendar export of due reviews) | Done | [studybuddy/reminders.py](studybuddy/reminders.py) |
| 14 | Jan 2, 2027 | StudyBuddy finale capstone report (export + upcoming reviews + next actions) | Done | [studybuddy/finale.py](studybuddy/finale.py) |

## Getting started

The `--self-test` and `--demo` commands below run offline and need no API key. For commands that make real LLM calls, install the dependencies with `pip install -r requirements.txt`, copy `.env.example` to `.env`, and set `GROQ_API_KEY` in `.env` (never commit your real key). Run each day's command from the repo root.

## How this repo is organized

- `day01.md` / `day02.md` / `day03.md` are per-day notes: idea, build, run instructions, next steps.
- `day02_first_llm_call.py` is the runnable Day 2 script (Groq `llama-3.3-70b-versatile`).
- `studybuddy/prompts.py` holds the prompt templates for explain / quiz / flashcards / flashcards-with-examples.
- `studybuddy/tutor.py` is the small CLI entry point that wires those templates to the LLM. One template in, one completion out.
- `studybuddy/llm.py` holds the shared `get_llm()` client (Day 2/3).
- `studybuddy/agent.py` is the Day 4 tool-using agent: JSON tool-call loop over a safe `calculator` and `study_plan`, with `--demo` / `--self-test` for offline verification.
- `studybuddy/memory.py` is the Day 5 persistent memory: JSON-backed topic records with session/quiz logging, accuracy, and weakest-first review suggestions, with `--self-test` / `--demo` for offline verification.
- `studybuddy/notes.py` is the Day 6 notes retrieval (RAG-lite): chunking plus TF-IDF search over `.md` / `.txt` notes with numbered citations and a grounded-answer prompt, with `--demo` / `--self-test` for offline verification.
- `studybuddy/session.py` is the Day 7 integrated study session: weakest-topic selection from memory plus grounded note retrieval, with `--demo` / `--self-test` for offline verification.
- `studybuddy/quiz.py` is the Day 8 quiz grading + feedback loop: deterministic offline grading with explanations and sources for misses, a score-based next step, and logging the result back into memory so weakest-first review updates.
- `studybuddy/schedule.py` is the Day 9 spaced-repetition review schedule: accuracy-based 1/3/7/14-day intervals over Day 5 memory, ordered by due date with overdue topics first.
- `studybuddy/plan.py` is the Day 10 timed study plan: it packs Day 9 due reviews (most overdue and weakest first) plus optional new topics into focus blocks with breaks, within a minute budget, deferring whatever does not fit.
- `studybuddy/progress.py` is the Day 11 progress dashboard: one report over Day 5 memory, the Day 9 schedule and the Day 10 plan - totals, mastery bands, due/overdue reviews, weakest and strongest topics, and today's plan - with `--demo` / `--json` / `--self-test` for offline verification.
- `studybuddy/export.py` is the Day 12 shareable report export: it renders the Day 11 progress report as a Markdown weekly report (or JSON) with a one-line headline and derived next actions, and Day 12 also fixed plan.py/progress.py to the real Day 5/9 APIs so schedule, plan, progress and export run end to end, verified by every module self-test passing offline.
- `studybuddy/reminders.py` is the Day 13 calendar reminders: it turns the Day 9 schedule into an importable iCalendar (.ics) file of all-day review events, overdue reviews landing today, stable UIDs so re-import updates instead of duplicating, with a `--days` window and `--demo` / `--self-test` for offline verification.
- `studybuddy/finale.py` is the Day 14 finale capstone report: one command that combines the Day 12 Markdown export, the reviews coming due in the next 14 days (Day 13 data in plain text) and the next actions into a single document, with `--days`, `--out` and `--self-test` for offline verification.

## Day 14: finale capstone report

Day 14 closes the series by tying the reporting pieces together behind one command. `studybuddy/finale.py` renders the Day 12 shareable export, lists the reviews coming due in the next 14 days from the Day 13 reminder data (overdue first, never dated in the past), and ends with the concrete next actions, so one run gives the full picture: where I stand, what is coming due, and what to do next. Like every reporting module since Day 9 it is a pure offline view over the Day 5 memory file, no API key and no new state, and its self-test passes alongside every earlier module. Code: [studybuddy/finale.py](studybuddy/finale.py).

```bash
python -m studybuddy.finale --self-test
python -m studybuddy.finale --demo
python -m studybuddy.finale --demo --out finale.md
python -m studybuddy.finale --memory study_memory.json --days 7
```

## Day 13: calendar reminders

Day 13 makes due reviews impossible to miss. `studybuddy/reminders.py` turns the Day 9 spaced-repetition schedule into a standard iCalendar (.ics) file that Google Calendar, Outlook and Apple Calendar can import: one all-day event per topic on its due date, overdue reviews landing today instead of in the past, and stable UIDs derived from topic and due date so re-importing an updated file updates events instead of duplicating them. A `--days` window limits the export to reviews due soon. It is a pure offline view over Day 5 memory and the Day 9 schedule, no API key and no new state, and its self-test passes alongside every earlier module. Code: [studybuddy/reminders.py](studybuddy/reminders.py).

```bash
python -m studybuddy.reminders --self-test
python -m studybuddy.reminders --demo --out reviews.ics
python -m studybuddy.reminders --memory study_memory.json --days 14 --out reviews.ics
```

## Day 12: shareable report export

Day 12 makes the Day 11 dashboard shareable. `studybuddy/export.py` renders the progress report as a Markdown weekly report that reads well on GitHub and in notes apps, or as JSON for other tools, adding a one-line headline and derived next actions (overdue reviews first, then weak topics, untested topics and today's plan) so the export ends with what to do, not just numbers. It is a pure offline view over Day 11, no API key and no new state. Day 12 also fixed a real integration break found by actually running the code: plan.py and progress.py had been written against imagined Day 5/9 APIs and crashed on import-time fields, so both now use the real accuracy fraction, quiz_attempts/quiz_correct fields and schedule ReviewItem, and every module self-test (memory, schedule, plan, quiz, session, notes, agent, progress, export) passes offline. Code: [studybuddy/export.py](studybuddy/export.py).

```bash
python -m studybuddy.export --self-test
python -m studybuddy.export --demo
python -m studybuddy.export --demo --out weekly-report.md
python -m studybuddy.export --memory study_memory.json --json
```

## Day 11: progress dashboard

Day 11 pulls the pieces together into one view. `studybuddy/progress.py` reads the Day 5 memory file and reports totals (topics, sessions, quiz attempts, overall accuracy), mastery bands (untested, weak below 60%, developing below 85%, strong from 85%), review pressure from the Day 9 schedule (due now, overdue, next due), the weakest and strongest topics, and today's Day 10 plan summary. It is a pure, offline view - no LLM call and no new state - and `--json` emits the same report for other tools. Code: [studybuddy/progress.py](studybuddy/progress.py).

```bash
python -m studybuddy.progress --self-test
python -m studybuddy.progress --demo
python -m studybuddy.progress --demo --json
python -m studybuddy.progress --memory study_memory.json --minutes 45
```

## Day 10: timed study plan

Day 10 turns the Day 9 schedule into an actual session. `studybuddy/plan.py` takes the due reviews - most overdue and weakest first, with weak or long-overdue topics earning 10-20 minutes - adds any new topics at 25 minutes each, and packs them into focus blocks separated by 5-minute breaks without ever exceeding the time budget. Topics that do not fit are listed as deferred instead of silently dropped, and nothing due means an empty plan, not an error. Deterministic and standard-library only, so it runs and tests offline. Code: [studybuddy/plan.py](studybuddy/plan.py).

```bash
python -m studybuddy.plan --self-test
python -m studybuddy.plan --demo
python -m studybuddy.plan --demo --minutes 45 --new "embeddings"
```

## Day 9: spaced-repetition review schedule

Day 9 answers when each topic should come back. `studybuddy/schedule.py` is a pure, offline view over Day 5 memory: accuracy sets the interval (untested or below 60% in 1 day, below 85% in 3 days, below 95% in 7 days, otherwise 14 days), the due date is `last_studied` plus that interval, and the schedule sorts by due date with weakest accuracy first so overdue topics surface before comfortable ones. No LLM call and no new state, so it can be rebuilt at any time. Code: [studybuddy/schedule.py](studybuddy/schedule.py).

```bash
python -m studybuddy.schedule --self-test
python -m studybuddy.schedule --demo
python -m studybuddy.schedule --demo --due-only --json
```

## Day 8: quiz grading + feedback loop

Day 8 closes the loop Day 7 opens. `studybuddy/quiz.py` grades structured multiple-choice answers deterministically and offline - a letter, a 1-based number, a 0-based index, or the exact choice text - then explains every miss with its note source, recommends a next step from the score (review below 60%, practice below 85%, move on above that), and logs the result back into Day 5 memory via `record_result()`, so weakest-first `review_next()` reflects the latest attempt. Code: [studybuddy/quiz.py](studybuddy/quiz.py).

```bash
python -m studybuddy.quiz --self-test
python -m studybuddy.quiz --demo
python -m studybuddy.quiz --demo --json
```

## Day 7: integrated study session

Day 7 wires the pieces together. `studybuddy/session.py` asks memory which topic is weakest (`review_next()`), retrieves the most relevant chunks from my notes for that topic, and builds a grounded quiz prompt that cites those chunks and tells the model not to invent facts beyond them. Planning is offline and deterministic, so the session can be inspected before any LLM call.

```bash
python -m studybuddy.session --self-test
python -m studybuddy.session --demo
python -m studybuddy.session --demo --json
```

## Day 6: notes retrieval (RAG-lite)

Day 6 lets StudyBuddy answer from my own notes instead of the model's memory alone. `studybuddy/notes.py` loads `.md` / `.txt` files (folders recursively), splits them into overlapping chunks, and ranks chunks against a question with TF-IDF + cosine similarity - standard library only, no embeddings service and no API key needed to search. Results come back as numbered excerpts like `[1] (biology.md#0) ...`, and `--ask` sends those excerpts to the Day 2 `get_llm()` client with instructions to answer only from them, cite each claim, and say so plainly when the notes do not cover the question. Code: [studybuddy/notes.py](studybuddy/notes.py).

```bash
python -m studybuddy.notes --self-test
python -m studybuddy.notes --demo
python -m studybuddy.notes notes/ --query "what is photosynthesis?"
python -m studybuddy.notes notes/ --query "what is photosynthesis?" --ask
```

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
```
