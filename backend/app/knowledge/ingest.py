import psycopg
from pgvector import Vector

from app.config.settings import DATA_ROOT, Settings
from app.db.connection import connect
from app.genai.embeddings import embed_passages
from app.knowledge.catalogue_file import CATALOGUE_FILENAME, parse_catalogue
from app.knowledge.document import ParsedDocument, parse_document
from app.knowledge.text import chunk_text, content_hash

__all__ = ["ParsedDocument", "ingest", "parse_document"]


def ingest(settings: Settings) -> dict[str, int]:
    path = DATA_ROOT / "documents" / CATALOGUE_FILENAME
    if not path.exists():
        raise RuntimeError(f"Catalogue file is missing: {path}")
    document, entries = parse_catalogue(path.read_text(encoding="utf-8"))
    counts = {"documents": 0, "unchanged": 0, "products": 0}
    with connect(settings) as connection:
        _delete_retired(connection)
        source_id = _store_source(connection, document)
        keep_paths = [entry.source_path for entry in entries]
        keep_slugs = [entry.slug for entry in entries]
        connection.execute(
            """
            DELETE FROM documents
            WHERE source_path LIKE %s AND NOT (source_path = ANY(%s))
            """,
            (f"{CATALOGUE_FILENAME}#%", keep_paths),
        )
        connection.execute(
            """
            DELETE FROM products
            WHERE source_path = %s AND NOT (slug = ANY(%s))
            """,
            (CATALOGUE_FILENAME, keep_slugs),
        )
        for entry in entries:
            changed = _store_entry(connection, settings, document, source_id, entry)
            counts["documents" if changed else "unchanged"] += 1
            _store_product(
                connection,
                {
                    "slug": entry.slug,
                    "name": entry.name,
                    "summary": entry.summary,
                    "approval_status": document.approval_status,
                    "authority_level": document.authority_level,
                    "source_path": CATALOGUE_FILENAME,
                    "attributes": [
                        {
                            "name": attribute.name,
                            "value_number": attribute.value_number,
                            "value_text": attribute.value_text,
                            "unit": attribute.unit,
                        }
                        for attribute in entry.attributes
                    ],
                },
            )
            counts["products"] += 1
        connection.commit()
    return counts


def _delete_retired(connection: psycopg.Connection) -> None:
    connection.execute(
        "DELETE FROM documents WHERE source_path NOT LIKE %s",
        (f"{CATALOGUE_FILENAME}%",),
    )
    connection.execute(
        "DELETE FROM products WHERE source_path <> %s",
        (CATALOGUE_FILENAME,),
    )
    connection.execute(
        "DELETE FROM sources WHERE source_path <> %s",
        (CATALOGUE_FILENAME,),
    )


def _store_source(connection: psycopg.Connection, document: ParsedDocument) -> str:
    digest = content_hash(document.body)
    row = connection.execute(
        """
        INSERT INTO sources (
            title, source_url, source_type, authority_level, approval_status, content_hash, source_path
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (source_path) DO UPDATE SET
            title = EXCLUDED.title,
            source_url = EXCLUDED.source_url,
            source_type = EXCLUDED.source_type,
            authority_level = EXCLUDED.authority_level,
            approval_status = EXCLUDED.approval_status,
            content_hash = EXCLUDED.content_hash,
            updated_at = now()
        RETURNING id
        """,
        (
            document.title,
            document.source_url or None,
            document.source_type,
            document.authority_level,
            document.approval_status,
            digest,
            document.source_path,
        ),
    ).fetchone()
    return row["id"]


def _store_entry(connection, settings: Settings, document: ParsedDocument, source_id, entry) -> bool:
    digest = content_hash(entry.body)
    existing = connection.execute(
        "SELECT id, content_hash FROM documents WHERE source_path = %s",
        (entry.source_path,),
    ).fetchone()
    if existing and existing["content_hash"] == digest:
        return False
    stored = connection.execute(
        """
        INSERT INTO documents (
            source_id, title, source_path, body, content_hash, approval_status, authority_level
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (source_path) DO UPDATE SET
            source_id = EXCLUDED.source_id,
            title = EXCLUDED.title,
            body = EXCLUDED.body,
            content_hash = EXCLUDED.content_hash,
            approval_status = EXCLUDED.approval_status,
            authority_level = EXCLUDED.authority_level,
            ingested_at = now()
        RETURNING id
        """,
        (
            source_id,
            entry.name,
            entry.source_path,
            entry.body,
            digest,
            document.approval_status,
            document.authority_level,
        ),
    ).fetchone()
    chunks = chunk_text(entry.body)
    vectors = embed_passages(settings, chunks)
    connection.execute("DELETE FROM document_chunks WHERE document_id = %s", (stored["id"],))
    for index, (chunk, vector) in enumerate(zip(chunks, vectors, strict=True)):
        connection.execute(
            """
            INSERT INTO document_chunks (
                document_id, source_id, chunk_index, body, embedding
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (stored["id"], source_id, index, chunk, Vector(vector)),
        )
    return True


def _store_product(connection: psycopg.Connection, product: dict) -> None:
    stored = connection.execute(
        """
        INSERT INTO products (
            slug, name, summary, approval_status, authority_level, source_path
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (slug) DO UPDATE SET
            name = EXCLUDED.name,
            summary = EXCLUDED.summary,
            approval_status = EXCLUDED.approval_status,
            authority_level = EXCLUDED.authority_level,
            source_path = EXCLUDED.source_path
        RETURNING id
        """,
        (
            product["slug"],
            product["name"],
            product["summary"],
            product["approval_status"],
            product["authority_level"],
            product["source_path"],
        ),
    ).fetchone()
    connection.execute(
        "DELETE FROM product_attributes WHERE product_id = %s",
        (stored["id"],),
    )
    for attribute in product.get("attributes", []):
        connection.execute(
            """
            INSERT INTO product_attributes (product_id, name, value_number, value_text, unit)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                stored["id"],
                attribute["name"],
                attribute.get("value_number"),
                attribute.get("value_text"),
                attribute.get("unit"),
            ),
        )


def main() -> None:
    counts = ingest(load_settings_for_cli())
    print(
        "Ingested "
        f"{counts['documents']} changed documents, "
        f"{counts['unchanged']} unchanged, "
        f"{counts['products']} products."
    )


def load_settings_for_cli() -> Settings:
    from app.config.settings import load_settings

    return load_settings()


if __name__ == "__main__":
    main()
