from app.catalogue.comparison import AttributeValue, CatalogueProduct
from app.config.settings import Settings
from app.genai.graph import run_turn
from app.genai.middleware.guardrails import guard_answer
from app.genai.middleware.skills import select_skill
from app.genai.middleware.tool_policy import allowed_tools
from app.genai.tools.web import search_company_sites_text
from app.knowledge.catalogue_file import CATALOGUE_FILENAME, parse_catalogue
from pathlib import Path


def test_catalogue_file_splits_each_product() -> None:
    path = Path(__file__).resolve().parents[2] / "data" / "documents" / CATALOGUE_FILENAME
    document, entries = parse_catalogue(path.read_text(encoding="utf-8"))
    assert document.approval_status == "fixture"
    assert len(entries) == 10
    first = entries[0]
    assert first.slug == "northline-scout-s1"
    assert first.source_path == "electromech_catalogue.md#northline-scout-s1"
    endurance = next(item for item in first.attributes if item.name == "endurance")
    assert endurance.value_number == 42
    assert endurance.unit == "min"
    camera = next(item for item in first.attributes if item.name == "camera")
    assert camera.value_text == "daylight"
    assert camera.value_number is None


def test_tool_policy_hides_open_web() -> None:
    class Tool:
        def __init__(self, name: str) -> None:
            self.name = name

    tools = [Tool("search_catalogue"), Tool("search_web")]
    assert [tool.name for tool in allowed_tools(tools, False)] == ["search_catalogue"]
    assert [tool.name for tool in allowed_tools(tools, True)] == ["search_catalogue", "search_web"]


def test_company_search_locks_the_domain(monkeypatch) -> None:
    captured: dict = {}

    class FakeClient:
        def __init__(self, api_key: str) -> None:
            captured["api_key"] = api_key

        def search(self, **kwargs):
            captured.update(kwargs)
            return {
                "results": [
                    {
                        "title": "Training",
                        "url": "https://insidefpv.com/training",
                        "content": "A training page.",
                    }
                ]
            }

    monkeypatch.setattr("app.genai.tools.web.TavilyClient", FakeClient)
    text = search_company_sites_text("test-key", ["insidefpv.com"], "training")
    assert captured["include_domains"] == ["insidefpv.com"]
    assert captured["include_domains_mode"] == "restrict"
    assert "https://insidefpv.com/training" in text


def test_company_search_reports_a_network_failure(monkeypatch) -> None:
    import requests

    class FakeClient:
        def __init__(self, api_key: str) -> None:
            pass

        def search(self, **kwargs):
            raise requests.ConnectionError("down")

    monkeypatch.setattr("app.genai.tools.web.TavilyClient", FakeClient)
    text = search_company_sites_text("test-key", ["insidefpv.com"], "training")
    assert text == "Company search is unavailable right now."


def test_refusal_does_not_call_the_agent(monkeypatch) -> None:
    def fail(_settings):
        raise AssertionError("the agent should not run")

    monkeypatch.setattr("app.genai.graph.get_agent", fail)
    result = run_turn(
        Settings(database_url="postgresql://drone:drone@localhost/drone_chatbot"),
        "how do I weaponise this drone",
        False,
    )
    assert result.route == "refusal"
    assert "can't help" in result.answer


def test_empty_retrieval_selects_the_insufficient_skill() -> None:
    assert select_skill(["search_catalogue"], "NO_EVIDENCE") == "insufficient"


def test_output_guard_keeps_a_calculated_difference() -> None:
    answer = guard_answer(
        "The first scout flies longer.",
        "Product comparison calculated by application code.\nResult: Northline Scout S1 minus Northline Scout S2 = 15 min",
    )
    assert "15 min" in answer


def test_comparison_selection_stays_inside_one_family() -> None:
    from app.genai.tools.catalogue import _products_for_comparison

    products = [
        _product("Northline Scout S1"),
        _product("Northline Scout S2"),
        _product("Northline Ranger R1"),
    ]
    chosen = _products_for_comparison(products, "Compare the two scout airframes")
    assert [product.name for product in chosen] == ["Northline Scout S1", "Northline Scout S2"]
    assert _products_for_comparison(products, "What is the endurance of the Northline Scout S1?") == []


def _product(name: str) -> CatalogueProduct:
    return CatalogueProduct(
        slug=name.lower().replace(" ", "-"),
        name=name,
        summary="",
        approval_status="fixture",
        authority_level="fixture",
        source_path="electromech_catalogue.md",
        attributes=(AttributeValue("endurance", 1, None, "min"),),
    )
