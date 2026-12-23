# Day 3 — Prompts + Structured Output (Prep)

**Date:** Dec 23, 2026  
**Status:** Prep only — the build and verification steps below are still to do.

## Goal
Turn the Day 2 `get_llm()` helper into something StudyBuddy can actually use:
one prompt template per study mode, with output in a shape the app can parse
instead of free-form text it has to guess at.

## The dark-factory idea, applied here
A "dark factory" runs lights-out: no human touches each unit as it moves down
the line. That only works when every station has a spec, a check, and a reject
path. For an LLM feature the same three things apply:

1. **Spec** — the prompt states the role, the input, and the exact output shape.
2. **Check** — code validates the response (required fields, types, counts)
   before anything downstream trusts it.
3. **Reject path** — invalid output is retried once with the error fed back,
   then surfaced as a clear failure. Never silently patched or faked.

The human moves from doing each step to designing the line and reviewing
what it produces. That is the shift this sprint is really about.

## Plan
- [ ] Prompt templates for three modes: explain, quiz, flashcards
      (`studybuddy/prompts.py`, drafted in prep)
- [ ] Define the expected shape per mode (e.g. quiz = question, 4 options,
      correct index, explanation)
- [ ] Call the model through `get_llm()` and parse the response
- [ ] Validate the parsed result; log the raw response when validation fails
- [ ] Run one real topic end to end and paste the output here
- [ ] Note what broke and what the fix was

## Acceptance criteria
- One topic in, valid structured output out, for at least one mode
- A deliberately bad/empty topic fails loudly instead of returning junk
- No API key in code or commits (`.env` only, per Day 2)

## Open questions
- JSON mode vs. plain text + parsing: which is more reliable with the
  current model, and what does each cost in retries?
- Where should validation live — in `prompts.py` or a separate module?
