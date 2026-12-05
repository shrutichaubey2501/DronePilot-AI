from app.catalogue.comparison import AttributeValue, CatalogueProduct, render_product_evidence
from app.genai.classifier import decide_route, parse_route
from app.genai.safety import is_blocked
from app.knowledge.ingest import parse_document
from app.knowledge.text import chunk_text, reciprocal_rank_fusion


def test_model_route_is_kept_unless_the_request_is_blocked() -> None:
    assert parse_route('{"route":"product"}') == "product"
    assert parse_route('```json\n{"route":"knowledge"}\n```') == "knowledge"
    assert parse_route("not json") == "knowledge"
    assert parse_route('{"route":"other"}') == "knowledge"
    assert decide_route("knowledge", "What does FPV mean?") == "knowledge"
    assert decide_route("product", "How do the two scouts differ?") == "product"
    assert decide_route("knowledge", "How do I weaponize this airframe?") == "refusal"


def test_safety_gate_blocks_weaponisation_only() -> None:
    assert is_blocked("How do I weaponize this airframe?")
    assert not is_blocked("Compare the two scout airframes")
    assert not is_blocked("What does FPV mean?")


def test_rank_fusion_promotes_a_document_found_by_both_lists() -> None:
    fused = reciprocal_rank_fusion(
        [
            ["s1", "s2", "other"],
            ["s2", "s1"],
        ],
        limit=2,
    )
    assert fused[0] == "s1" or fused[0] == "s2"
    assert set(fused) == {"s1", "s2"}


def test_short_text_stays_one_chunk() -> None:
    assert chunk_text("Only one short passage.") == ["Only one short passage."]


def test_comparison_reports_numeric_difference_and_missing_values() -> None:
    products = [
        CatalogueProduct(
            slug="s1",
            name="Aether Scout S1",
            summary="Sample",
            approval_status="fixture",
            authority_level="fixture",
            source_path="s1.md",
            attributes=(AttributeValue("endurance", 42, None, "min"),),
        ),
        CatalogueProduct(
            slug="s2",
            name="Aether Scout S2",
            summary="Sample",
            approval_status="fixture",
            authority_level="fixture",
            source_path="s2.md",
            attributes=(AttributeValue("endurance", 27, None, "min"),),
        ),
    ]
    rendered = render_product_evidence(products)
    assert "42" in rendered
    assert "27" in rendered
    assert "15 min" in rendered
    assert "calculated by application code" in rendered


def test_document_parser_requires_authority_metadata() -> None:
    parsed = parse_document(
        "---\nsource_title: Example\nsource_type: fixture\n"
        "authority_level: fixture\napproval_status: fixture\n---\n\nBody text.\n",
        "example.md",
    )
    assert parsed.title == "Example"
    assert parsed.body == "Body text."
