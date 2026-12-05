from openai import OpenAI

from smoke.settings import Settings


def complete(settings: Settings, messages: list[dict[str, str]]) -> str:
    client = OpenAI(
        base_url=settings.ollama_base_url.rstrip("/"),
        api_key="ollama",
        timeout=settings.ollama_timeout_seconds,
    )
    response = client.chat.completions.create(
        model=settings.ollama_model,
        messages=messages,
        temperature=0,
        max_tokens=400,
    )
    if not response.choices:
        return ""
    return (response.choices[0].message.content or "").strip()
