import re
from collections.abc import Callable

from langchain.agents.middleware import AgentMiddleware, ModelRequest, ModelResponse, hook_config
from langchain.messages import AIMessage
from langgraph.runtime import Runtime

from app.genai.messages import message_text, tool_text
from app.genai.safety import REFUSAL_TEXT, is_blocked

_RESULT = re.compile(r"^Result: (.+)$", re.MULTILINE)
MAX_TOOL_ROUNDS = 3


def guard_answer(answer: str, evidence: str) -> str:
    cleaned = "\n".join(line for line in answer.splitlines() if not line.startswith("CITE ")).strip()
    if is_blocked(cleaned):
        return REFUSAL_TEXT
    missing: list[str] = []
    for result in _RESULT.findall(evidence):
        if "=" not in result or "unknown" in result.lower():
            continue
        delta = result.split("=", 1)[1].strip()
        if delta and delta not in cleaned:
            missing.append(f"Result: {result}")
    if missing:
        cleaned = cleaned.rstrip() + "\n\n" + "\n".join(missing)
    return cleaned


class TurnLimitMiddleware(AgentMiddleware):
    """Stop tool use after three rounds so the model writes an answer."""

    def wrap_model_call(
        self,
        request: ModelRequest,
        handler: Callable[[ModelRequest], ModelResponse],
    ) -> ModelResponse:
        rounds = sum(1 for message in request.messages if getattr(message, "type", "") == "tool")
        if rounds >= MAX_TOOL_ROUNDS:
            return handler(request.override(tools=[]))
        return handler(request)


class InputGuardrailMiddleware(AgentMiddleware):
    """Refuse weaponisation before any tool runs."""

    @hook_config(can_jump_to=["end"])
    def before_agent(self, state, runtime: Runtime) -> dict | None:
        for message in state.get("messages", []):
            if getattr(message, "type", "") == "human" and is_blocked(message_text(message)):
                return {"messages": [AIMessage(content=REFUSAL_TEXT)], "jump_to": "end"}
        return None


class OutputGuardrailMiddleware(AgentMiddleware):
    """Replace an unsafe draft and keep calculated comparison results."""

    @hook_config(can_jump_to=["end"])
    def after_model(self, state, runtime: Runtime) -> dict | None:
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return None
        evidence = tool_text(state["messages"])
        answer = message_text(last)
        fixed = guard_answer(answer, evidence)
        if fixed == answer:
            return None
        return {"messages": [AIMessage(content=fixed)], "jump_to": "end"}
