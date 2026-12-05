import json
import logging

import truststore

truststore.inject_into_ssl()

import requests
from langchain.tools import tool
from tavily import TavilyClient

from app.config.settings import Settings
from app.genai.tools.catalogue import NO_EVIDENCE

logger = logging.getLogger("drone_chatbot")


def build_company_search_tool(settings: Settings):
    domains = settings.company_domains()

    @tool
    def search_company_sites(query: str) -> str:
        """Search the company websites, starting with InsideFPV.

        Use this for company background, product explanations, training, support, and blog posts.
        Results are not catalogue specifications.

        Args:
            query: A short search query for the company site.
        """
        return search_company_sites_text(settings.tavily_api_key, domains, query)

    return search_company_sites


def search_company_sites_text(api_key: str, domains: list[str], query: str) -> str:
    if not api_key:
        return "Company search is unavailable until TAVILY_API_KEY is set."
    if not domains:
        return NO_EVIDENCE
    payload = _search(
        api_key,
        query=query,
        max_results=4,
        include_domains=domains,
        include_domains_mode="restrict",
        include_answer=False,
        include_raw_content=False,
    )
    if payload is None:
        return "Company search is unavailable right now."
    return _render(payload, "external", "external")


def build_web_search_tool(settings: Settings):
    @tool
    def search_web(query: str) -> str:
        """Search the public web for a general question.

        Use this only when the catalogue and the company sites do not contain the answer.
        Web pages are not company specifications.

        Args:
            query: A short general search query.
        """
        return search_web_text(settings.tavily_api_key, query)

    return search_web


def search_web_text(api_key: str, query: str) -> str:
    if not api_key:
        return "Web search is unavailable until TAVILY_API_KEY is set."
    payload = _search(
        api_key,
        query=query,
        max_results=4,
        include_answer=False,
        include_raw_content=False,
    )
    if payload is None:
        return "Web search is unavailable right now."
    return _render(payload, "general", "general")


def _search(api_key: str, **kwargs) -> dict | None:
    try:
        return TavilyClient(api_key=api_key).search(**kwargs)
    except requests.RequestException:
        logger.exception("Tavily search failed")
        return None


def _render(payload: dict, authority: str, approval: str) -> str:
    results = payload.get("results") or []
    parts: list[str] = []
    for result in results:
        url = str(result.get("url") or "")
        title = str(result.get("title") or url or "Web result")
        content = str(result.get("content") or "").strip()
        if not content:
            continue
        parts.append(
            "CITE "
            + json.dumps(
                {
                    "title": title,
                    "source_path": url,
                    "authority_level": authority,
                    "approval_status": approval,
                },
                ensure_ascii=False,
            )
        )
        parts.append(f"Title: {title}\nURL: {url}\nAuthority: {authority}\n{content}")
    if not parts:
        return NO_EVIDENCE
    return "\n\n".join(parts)
