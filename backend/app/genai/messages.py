def message_text(message: object) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, str):
                parts.append(block)
            elif isinstance(block, dict):
                parts.append(str(block.get("text") or ""))
        return "".join(parts)
    return "" if content is None else str(content)


def tool_names(messages: list) -> list[str]:
    names: list[str] = []
    for message in messages:
        if getattr(message, "type", "") != "tool":
            continue
        name = getattr(message, "name", None)
        if name and name not in names:
            names.append(name)
    return names


def tool_text(messages: list) -> str:
    return "\n".join(message_text(message) for message in messages if getattr(message, "type", "") == "tool")
