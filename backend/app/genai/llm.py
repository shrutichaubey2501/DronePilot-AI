import logging
from collections.abc import Iterator

from openai import OpenAI

from app.config.settings import Settings
from app.genai.prompts import ANSWER_PROMPT

logger = logging.getLogger("drone_chatbot.genai")


def complete(settings: Settings, instructions: str, message: str) -> str:
    response = _client(settings).chat.completions.create(
        model=settings.ollama_model,
        temperature=0,
        messages=[
            {"role": "system", "content": instructions},
            {"role": "user", "content": message},
        ],
    )
    if not response.choices:
        return ""
    return response.choices[0].message.content or ""


def stream_reply(settings: Settings, evidence: str, question: str) -> Iterator[str]:
    stream = _client(settings).chat.completions.create(
        model=settings.ollama_model,
        temperature=0,
        messages=[
            {"role": "system", "content": ANSWER_PROMPT},
            {
                "role": "user",
                "content": f"Evidence:\n{evidence}\n\nQuestion: {question}",
            },
        ],
        stream=True,
    )
    for event in stream:
        if not event.choices:
            continue
        delta = event.choices[0].delta.content
        if delta:
            yield delta


def _client(settings: Settings) -> OpenAI:
    return OpenAI(
        base_url=settings.ollama_base_url.rstrip("/"),
        api_key="ollama",
        timeout=settings.ollama_timeout_seconds,
    )
