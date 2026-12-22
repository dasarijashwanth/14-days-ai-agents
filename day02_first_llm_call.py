"""Day 2: first LLM call - same question, three system messages.

Run locally after copying .env.example to .env:
    python day02_first_llm_call.py
"""

from langchain_core.messages import HumanMessage, SystemMessage

from studybuddy.llm import get_llm

QUESTION = "Explain what an AI agent is in 3 short lines."
PERSONAS = {
    "Patient teacher": "You are a patient teacher for absolute beginners.",
    "Strict examiner": "You are a strict examiner. Be precise and demanding.",
    "Cricket friend": "You are a friend who explains everything with cricket examples.",
}


def ask(system: str, temperature: float) -> str:
    llm = get_llm(temperature=temperature)
    reply = llm.invoke([SystemMessage(content=system), HumanMessage(content=QUESTION)])
    return str(reply.content)


if __name__ == "__main__":
    for name, system in PERSONAS.items():
        print(f"\n--- {name} (temperature=1) ---\n{ask(system, 1.0)}")
    print(f"\n--- Patient teacher (temperature=0) ---\n{ask(PERSONAS['Patient teacher'], 0.0)}")
