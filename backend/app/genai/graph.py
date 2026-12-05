import json
from dataclasses import dataclass

from app.config.settings import Settings
from app.genai.agent import TurnContext, get_agent
from app.genai.messages import message_text, tool_names, tool_text
from app.genai.middleware.guardrails import guard_answer
from app.genai.safety import REFUSAL_TEXT, is_blocked


@dataclass(frozen=True)
class TurnResult:
    answer: str
    citations: list[dict[str, str]]
    route: str


def run_turn(settings: Settings, message: str, web_search_enabled: bool) -> TurnResult:
    if is_blocked(message):
        return TurnResult(answer=REFUSAL_TEXT, citations=[], route="refusal")
    result = get_agent(settings).invoke(
        {"messages": [{"role": "user", "content": message}]},
        context=TurnContext(
            web_search_enabled=web_search_enabled and bool(settings.tavily_api_key)
        ),
    )
    messages = result["messages"]
    evidence = tool_text(messages)
    answer = guard_answer(message_text(_final_message(messages)), evidence)
    names = tool_names(messages)
    return TurnResult(answer=answer, citations=_citations(messages), route=",".join(names) or "answer")


def _final_message(messages: list):
    for message in reversed(messages):
        if getattr(message, "type", "") == "ai" and not getattr(message, "tool_calls", None):
            return message
    return messages[-1]


def _citations(messages: list) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for message in messages:
        if getattr(message, "type", "") != "tool":
            continue
        for line in message_text(message).splitlines():
            if not line.startswith("CITE "):
                continue
            payload = json.loads(line.removeprefix("CITE "))
            marker = (payload["title"], payload["source_path"])
            if marker in seen:
                continue
            seen.add(marker)
            found.append(
                {
                    "title": payload["title"],
                    "source_path": payload["source_path"],
                    "authority_level": payload["authority_level"],
                    "approval_status": payload["approval_status"],
                }
            )
    return found
