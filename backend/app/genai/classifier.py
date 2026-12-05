import json
import logging

from app.config.settings import Settings
from app.genai.llm import complete
from app.genai.prompts import CLASSIFIER_PROMPT
from app.genai.safety import is_blocked

logger = logging.getLogger("drone_chatbot.genai")

ROUTES = frozenset({"knowledge", "product", "refusal"})


def classify_query(settings: Settings, message: str) -> str:
    raw = complete(settings, CLASSIFIER_PROMPT, f"Visitor message:\n{message}")
    route = decide_route(parse_route(raw), message)
    logger.info("classified route=%s", route)
    return route


def parse_route(raw: str) -> str:
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end < start:
        return "knowledge"
    try:
        payload = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return "knowledge"
    if not isinstance(payload, dict):
        return "knowledge"
    route = payload.get("route")
    if route in ROUTES:
        return route
    return "knowledge"


def decide_route(model_route: str, message: str) -> str:
    if is_blocked(message):
        return "refusal"
    if model_route in ROUTES:
        return model_route
    return "knowledge"
