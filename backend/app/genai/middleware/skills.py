from pathlib import Path

SKILLS_ROOT = Path(__file__).resolve().parents[1] / "skills"


def load_skill(name: str) -> str:
    path = SKILLS_ROOT / name / "SKILL.md"
    if not path.is_file():
        raise FileNotFoundError(path)
    return path.read_text(encoding="utf-8").strip()


def select_skill(tool_names: list[str], tool_text: str) -> str | None:
    if tool_names and _empty(tool_text):
        return "insufficient"
    if "search_catalogue" in tool_names:
        if "Product comparison calculated" in tool_text:
            return "catalogue-compare"
        return "catalogue-spec"
    if "search_company_sites" in tool_names:
        return "company-site"
    if "search_web" in tool_names:
        return "open-web"
    return None


def _empty(tool_text: str) -> bool:
    useful = [
        line
        for line in tool_text.splitlines()
        if line.strip() and not line.startswith("CITE ") and "NO_EVIDENCE" not in line
    ]
    return not useful
