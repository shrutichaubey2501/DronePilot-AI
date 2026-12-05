from dataclasses import dataclass


@dataclass(frozen=True)
class AttributeValue:
    name: str
    value_number: float | None
    value_text: str | None
    unit: str | None


@dataclass(frozen=True)
class CatalogueProduct:
    slug: str
    name: str
    summary: str
    approval_status: str
    authority_level: str
    source_path: str
    attributes: tuple[AttributeValue, ...]


def select_products(products: list[CatalogueProduct], message: str) -> list[CatalogueProduct]:
    lowered = message.lower()
    mentioned = [product for product in products if product.name.lower() in lowered]
    return mentioned or products


def render_product_evidence(products: list[CatalogueProduct]) -> str:
    if not products:
        return ""
    if len(products) == 1:
        return _render_single(products[0])
    return _render_comparison(products)


def _render_single(product: CatalogueProduct) -> str:
    lines = [
        f"Recorded attributes for {product.name}.",
        "These values were read from the product catalogue, not calculated by the model.",
        f"Approval: {product.approval_status}. Authority: {product.authority_level}.",
        product.summary,
    ]
    for attribute in product.attributes:
        lines.append(f"- {_label(attribute.name)}: {_format_value(attribute)}")
    if not product.attributes:
        lines.append("- No attributes are recorded.")
    return "\n".join(lines)


def _render_comparison(products: list[CatalogueProduct]) -> str:
    lines = [
        "Product comparison calculated by application code.",
        "Explain these values only. Do not recompute them or fill gaps.",
    ]
    names = [product.name for product in products]
    attribute_names: list[str] = []
    for product in products:
        for attribute in product.attributes:
            if attribute.name not in attribute_names:
                attribute_names.append(attribute.name)
    for name in attribute_names:
        lines.append(f"{_label(name)}:")
        values = [_attribute(product, name) for product in products]
        for product, attribute in zip(products, values, strict=True):
            rendered = "unknown" if attribute is None else _format_value(attribute)
            lines.append(f"- {product.name}: {rendered}")
        lines.append(f"- Result: {_difference(names, values)}")
    return "\n".join(lines)


def _attribute(product: CatalogueProduct, name: str) -> AttributeValue | None:
    for attribute in product.attributes:
        if attribute.name == name:
            return attribute
    return None


def _difference(names: list[str], values: list[AttributeValue | None]) -> str:
    if any(value is None or value.value_number is None for value in values):
        return "unknown, because at least one recorded value is missing"
    units = {value.unit for value in values if value is not None}
    if len(units) != 1:
        return "unknown, because the units do not match"
    if len(values) != 2:
        return "listed above; no single pairwise difference was calculated"
    first, second = values[0], values[1]
    assert first is not None and second is not None
    assert first.value_number is not None and second.value_number is not None
    delta = first.value_number - second.value_number
    unit = first.unit or ""
    return f"{names[0]} minus {names[1]} = {delta:g} {unit}".strip()


def _format_value(attribute: AttributeValue) -> str:
    if attribute.value_number is not None:
        unit = f" {attribute.unit}" if attribute.unit else ""
        return f"{attribute.value_number:g}{unit}"
    if attribute.value_text:
        return attribute.value_text
    return "unknown"


def _label(name: str) -> str:
    return name.replace("_", " ").capitalize()
