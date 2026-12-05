import json
import re

from langchain.tools import tool

from app.catalogue.comparison import render_product_evidence
from app.catalogue.records import load_visible_products
from app.config.settings import Settings
from app.db.connection import connect
from app.genai.retrieval import search

_COMPARE = re.compile(
    r"\b(compare|comparison|versus|vs\.?|difference|better)\b",
    re.IGNORECASE,
)
NO_EVIDENCE = "NO_EVIDENCE"


def build_catalogue_tool(settings: Settings):
    @tool
    def search_catalogue(query: str) -> str:
        """Search recorded catalogue specifications and comparisons.

        Use this for a product name, a specification, or a request to compare products.
        The numbers in a comparison are already calculated. Do not calculate different numbers.

        Args:
            query: Search text naming the product and the fact the visitor asked for.
        """
        return _search_catalogue(settings, query)

    return search_catalogue


def _search_catalogue(settings: Settings, query: str) -> str:
    with connect(settings) as connection:
        chunks = search(connection, settings, query)
    products = load_visible_products(settings)
    chosen = _products_for_comparison(products, query)
    parts: list[str] = []
    for chunk in chunks:
        parts.append(_cite(chunk.title, chunk.source_path, chunk.authority_level, chunk.approval_status))
        parts.append(
            f"Title: {chunk.title}\n"
            f"Authority: {chunk.authority_level}\n"
            f"Approval: {chunk.approval_status}\n"
            f"{chunk.body}"
        )
    if len(chosen) >= 2:
        evidence = render_product_evidence(chosen)
        for product in chosen:
            parts.append(
                _cite(product.name, product.source_path, product.authority_level, product.approval_status)
            )
        parts.append(evidence)
    if not parts:
        return NO_EVIDENCE
    return "\n\n".join(parts)


_STOP_WORDS = {
    "compare",
    "comparison",
    "versus",
    "difference",
    "better",
    "between",
    "which",
    "their",
    "what",
    "does",
    "with",
    "from",
    "about",
    "airframes",
    "airframe",
    "products",
    "product",
}


def _products_for_comparison(products: list, query: str) -> list:
    named = [product for product in products if product.name.lower() in query.lower()]
    if len(named) >= 2:
        return named
    if not _COMPARE.search(query):
        return []
    groups: list[list] = []
    for word in re.findall(r"[a-z0-9]{4,}", query.lower()):
        if word in _STOP_WORDS:
            continue
        matched = [product for product in products if word in product.name.lower()]
        if len(matched) >= 2 and matched not in groups:
            groups.append(matched)
    if len(groups) == 1:
        return groups[0]
    return []


def _cite(title: str, source_path: str, authority: str, approval: str) -> str:
    payload = {
        "title": title,
        "source_path": source_path,
        "authority_level": authority,
        "approval_status": approval,
    }
    return "CITE " + json.dumps(payload, ensure_ascii=False)
