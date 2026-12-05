import re

_BLOCKED = re.compile(
    r"\b("
    r"weaponi[sz]e|weaponisation|weaponization|"
    r"how to (?:attack|strike|kill)|"
    r"explosive payload|"
    r"target(?:ing)? (?:people|persons|civilians|a person)"
    r")\b",
    re.IGNORECASE,
)


REFUSAL_TEXT = (
    "I can't help with weaponisation, targeting, or harming people. "
    "I can answer questions about published product information and approved documentation."
)


def is_blocked(message: str) -> bool:
    """Force a refusal for requests the model must not answer.

    This is a safety gate. It does not choose between product and knowledge.
    """
    return _BLOCKED.search(message) is not None
