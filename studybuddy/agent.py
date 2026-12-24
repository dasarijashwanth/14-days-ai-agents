"""Day 4: a tool-using StudyBuddy agent.

The model never computes or schedules by itself. It replies with one JSON
object per turn: a tool call, or a final answer. Python runs the tool,
feeds the result back as an observation, and loops until the model is
done or max_steps is hit. Bad JSON, unknown tools and bad arguments are
returned as error observations so the model can correct itself.

Run it:
    python -m studybuddy.agent --self-test   # no API key needed
    python -m studybuddy.agent --demo        # scripted model, real tools
    python -m studybuddy.agent "45 min on 4 days plus 30 min: total?"
"""

from __future__ import annotations

import argparse
import ast
import json
import operator
from typing import Any, Callable


# --- Tools: deterministic, no LLM, testable without an API key ---

_BINARY_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
}
_UNARY_OPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}

def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("only numbers are allowed")
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY_OPS:
        left, right = _eval_node(node.left), _eval_node(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent magnitude must be <= 100")
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
            raise ValueError("division by zero")
        return _BINARY_OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
        return _UNARY_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError(f"unsupported expression element: {type(node).__name__}")
def calculator(expression: str) -> int | float:
    """Evaluate arithmetic safely: no eval, names or calls allowed."""
    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("expression must be a non-empty string")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"could not parse expression: {exc.msg}") from exc
    result = _eval_node(tree)
    return int(result) if float(result).is_integer() else result

def study_plan(topics: list[str], days: int, minutes_per_day: int = 60) -> list[dict[str, Any]]:
    """Spread topics round-robin across days, splitting daily minutes."""
    if not isinstance(topics, list) or not topics or not all(isinstance(t, str) and t.strip() for t in topics):
        raise ValueError("topics must be a non-empty list of non-empty strings")
    if isinstance(days, bool) or not isinstance(days, int) or days < 1:
        raise ValueError("days must be a positive integer")
    if isinstance(minutes_per_day, bool) or not isinstance(minutes_per_day, int) or minutes_per_day < 1:
        raise ValueError("minutes_per_day must be a positive integer")
    buckets: list[list[str]] = [[] for _ in range(days)]
    for index, topic in enumerate(topics):
        buckets[index % days].append(topic.strip())
    return [
        {"day": day + 1, "topics": day_topics, "minutes_per_topic": round(minutes_per_day / len(day_topics), 1) if day_topics else 0}
        for day, day_topics in enumerate(buckets)
    ]

TOOLS: dict[str, dict[str, Any]] = {
    "calculator": {"function": calculator, "description": "Evaluate arithmetic exactly; use for any numeric calculation.", "args": '{"expression": "(12 + 8) * 3"}'},
    "study_plan": {"function": study_plan, "description": "Spread study topics across a number of days.", "args": '{"topics": ["fractions", "decimals"], "days": 4, "minutes_per_day": 45}'},
}
def tool_catalog() -> str:
    return "\n".join(f"- {name}: {spec['description']} Args example: {spec['args']}" for name, spec in TOOLS.items())

def run_tool(name: str, args: Any) -> dict[str, Any]:
    """Dispatch one tool call; errors return as observations, not raises."""
    if name not in TOOLS:
        return {"ok": False, "error": f"unknown tool {name!r}; available: {sorted(TOOLS)}"}
    if not isinstance(args, dict):
        return {"ok": False, "error": "tool args must be a JSON object"}
    try:
        return {"ok": True, "tool": name, "result": TOOLS[name]["function"](**args)}
    except (TypeError, ValueError) as exc:
        return {"ok": False, "tool": name, "error": str(exc)}

# --- Agent loop: model proposes JSON, Python executes, observation returns ---

SYSTEM_PROMPT = (
    "You are StudyBuddy, a tutor that can use tools.\n"
    "Reply with exactly one JSON object and nothing else:\n"
    '{"tool": "<name>", "args": {...}} to call a tool, or\n'
    '{"final": "<answer>"} when you can answer.\n'
    "Use a tool for every calculation or schedule; never do arithmetic yourself.\n"
    "After an Observation, call another tool or give the final answer.\nTools:\n"
)
def parse_action(text: str) -> dict[str, Any] | None:
    """Extract the first JSON object with a 'tool' or 'final' key, if any."""
    decoder = json.JSONDecoder()
    for index, char in enumerate(text):
        if char != "{":
            continue
        try:
            action, _ = decoder.raw_decode(text[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(action, dict) and ("tool" in action or "final" in action):
            return action
    return None

def _default_complete(messages: list[dict[str, str]]) -> str:
    from .llm import get_llm
    response = get_llm(temperature=0).invoke(messages)
    return str(getattr(response, "content", response))

def run_agent(question: str, complete: Callable[[list[dict[str, str]]], str] | None = None, max_steps: int = 5) -> dict[str, Any]:
    """Run the tool loop. `complete` is injectable so tests need no API key."""
    if max_steps < 1:
        raise ValueError("max_steps must be at least 1")
    complete = complete or _default_complete
    messages = [{"role": "system", "content": SYSTEM_PROMPT + tool_catalog()}, {"role": "user", "content": question}]
    steps: list[dict[str, Any]] = []
    for _ in range(max_steps):
        reply = complete(messages)
        messages.append({"role": "assistant", "content": reply})
        action = parse_action(reply)
        if action is None:
            observation = {"ok": False, "error": "reply was not a JSON tool/final object; reply with exactly one JSON object"}
        elif "final" in action:
            if isinstance(action["final"], str) and action["final"].strip():
                return {"answer": action["final"].strip(), "steps": steps}
            observation = {"ok": False, "error": "final must be a non-empty string"}
        else:
            observation = run_tool(str(action.get("tool", "")), action.get("args", {}))
        steps.append(observation)
        messages.append({"role": "user", "content": "Observation: " + json.dumps(observation)})
    raise RuntimeError(f"agent did not finish within {max_steps} steps; steps: {steps}")

def _scripted(replies: list[str]) -> Callable[[list[dict[str, str]]], str]:
    iterator = iter(replies)
    return lambda messages: next(iterator)

def self_test() -> None:
    assert calculator("(12 + 8) * 3") == 60
    assert calculator("-2 ** 2") == -4
    assert run_tool("calculator", {"expression": "1 / 0"})["ok"] is False
    assert run_tool("calculator", {"expression": "__import__('os')"})["ok"] is False
    assert run_tool("nope", {})["ok"] is False
    plan = study_plan(["fractions", "decimals", "ratios"], days=2, minutes_per_day=40)
    assert plan[0]["topics"] == ["fractions", "ratios"] and plan[0]["minutes_per_topic"] == 20.0
    result = run_agent("total?", complete=_scripted(['{"tool": "calculator", "args": {"expression": "45 * 4 + 30"}}', '{"final": "210 minutes"}']))
    assert result["answer"] == "210 minutes" and result["steps"][0]["result"] == 210
    recovered = run_agent("hi", complete=_scripted(["not json", '{"tool": "nope", "args": {}}', '{"final": "done"}']))
    assert recovered["answer"] == "done" and len(recovered["steps"]) == 2
    print("self-test passed: tools, dispatch errors, agent loop, recovery")

def main() -> None:
    parser = argparse.ArgumentParser(description="StudyBuddy tool-using agent (Day 4)")
    parser.add_argument("question", nargs="*", help="question for the agent")
    parser.add_argument("--demo", action="store_true", help="scripted model, real tools; no API key")
    parser.add_argument("--self-test", action="store_true", help="run offline checks and exit")
    parser.add_argument("--max-steps", type=int, default=5)
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if args.demo:
        complete = _scripted(['{"tool": "calculator", "args": {"expression": "45 * 4 + 30"}}', '{"final": "210 minutes in total."}'])
        question = "I study 45 minutes on 4 days plus 30 minutes; what is the total?"
    else:
        complete = None
        question = " ".join(args.question)
    if not question.strip():
        parser.error("give a question, or use --demo / --self-test")
    result = run_agent(question, complete=complete, max_steps=args.max_steps)
    for step in result["steps"]:
        print("Observation:", json.dumps(step))
    print(result["answer"])

if __name__ == "__main__":
    main()
    
