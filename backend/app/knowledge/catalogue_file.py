import re
from dataclasses import dataclass

from app.knowledge.document import ParsedDocument, parse_document

CATALOGUE_FILENAME = "electromech_catalogue.md"
_PRODUCT = re.compile(r"^## Product:\s*(.+?)\s*$", re.MULTILINE)
_FIELD = re.compile(r"^(slug|summary):\s*(.+?)\s*$", re.MULTILINE)
_ATTRIBUTE = re.compile(r"^-\s+([a-z0-9_]+):\s+(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
_NUMBER = re.compile(r"^([0-9]+(?:\.[0-9]+)?)\s+([A-Za-z%/]+)$")


@dataclass(frozen=True)
class CatalogueAttribute:
    name: str
    value_number: float | None
    value_text: str | None
    unit: str | None


@dataclass(frozen=True)
class CatalogueEntry:
    name: str
    slug: str
    summary: str
    body: str
    attributes: tuple[CatalogueAttribute, ...]

    @property
    def source_path(self) -> str:
        return f"{CATALOGUE_FILENAME}#{self.slug}"


def parse_catalogue(text: str, source_path: str = CATALOGUE_FILENAME) -> tuple[ParsedDocument, tuple[CatalogueEntry, ...]]:
    document = parse_document(text, source_path)
    matches = list(_PRODUCT.finditer(document.body))
    if not matches:
        raise ValueError(f"{source_path} has no product headings")
    entries: list[CatalogueEntry] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(document.body)
        section = document.body[match.start() : end].strip()
        name = match.group(1).strip()
        fields = {item.group(1): item.group(2).strip() for item in _FIELD.finditer(section)}
        slug = fields.get("slug") or _slug(name)
        summary = fields.get("summary") or name
        entries.append(
            CatalogueEntry(
                name=name,
                slug=slug,
                summary=summary,
                body=section,
                attributes=tuple(_attributes(section)),
            )
        )
    return document, tuple(entries)


def _attributes(section: str) -> list[CatalogueAttribute]:
    attributes: list[CatalogueAttribute] = []
    for match in _ATTRIBUTE.finditer(section):
        raw = match.group(2).strip()
        number = _NUMBER.match(raw)
        if number:
            attributes.append(
                CatalogueAttribute(
                    name=match.group(1).lower(),
                    value_number=float(number.group(1)),
                    value_text=None,
                    unit=number.group(2),
                )
            )
        else:
            attributes.append(
                CatalogueAttribute(
                    name=match.group(1).lower(),
                    value_number=None,
                    value_text=raw,
                    unit=None,
                )
            )
    return attributes


def _slug(name: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not cleaned:
        raise ValueError(f"Cannot build a slug for {name}")
    return cleaned
