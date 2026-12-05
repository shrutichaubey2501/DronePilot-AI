from app.catalogue.comparison import AttributeValue, CatalogueProduct
from app.config.settings import Settings
from app.db.connection import connect


def load_visible_products(settings: Settings) -> list[CatalogueProduct]:
    with connect(settings) as connection:
        rows = connection.execute(
            """
            SELECT id, slug, name, summary, approval_status, authority_level, source_path
            FROM products
            WHERE approval_status = ANY(%s)
            ORDER BY name
            """,
            (settings.visible_approval_statuses(),),
        ).fetchall()
        products: list[CatalogueProduct] = []
        for row in rows:
            attributes = connection.execute(
                """
                SELECT name, value_number, value_text, unit
                FROM product_attributes
                WHERE product_id = %s
                ORDER BY name
                """,
                (row["id"],),
            ).fetchall()
            products.append(
                CatalogueProduct(
                    slug=row["slug"],
                    name=row["name"],
                    summary=row["summary"],
                    approval_status=row["approval_status"],
                    authority_level=row["authority_level"],
                    source_path=row["source_path"],
                    attributes=tuple(
                        AttributeValue(
                            name=attribute["name"],
                            value_number=attribute["value_number"],
                            value_text=attribute["value_text"],
                            unit=attribute["unit"],
                        )
                        for attribute in attributes
                    ),
                )
            )
        return products
