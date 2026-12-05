from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedDocument:
    source_path: str
    title: str
    source_url: str
    source_type: str
    authority_level: str
    approval_status: str
    body: str


def parse_document(text: str, source_path: str) -> ParsedDocument:
    if not text.startswith("---\n"):
        raise ValueError(f"{source_path} is missing frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError(f"{source_path} frontmatter is not closed")
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"{source_path} has an invalid frontmatter line")
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip().strip('"')
    body = text[end + 5 :].strip()
    required = ("source_title", "source_type", "authority_level", "approval_status")
    missing = [key for key in required if not meta.get(key)]
    if missing or not body:
        raise ValueError(f"{source_path} is missing {', '.join(missing) or 'body'}")
    return ParsedDocument(
        source_path=source_path,
        title=meta["source_title"],
        source_url=meta.get("source_url", ""),
        source_type=meta["source_type"],
        authority_level=meta["authority_level"],
        approval_status=meta["approval_status"],
        body=body,
    )
