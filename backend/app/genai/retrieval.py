from dataclasses import dataclass

import psycopg
from pgvector import Vector

from app.config.settings import Settings
from app.genai.embeddings import embed_query
from app.knowledge.text import reciprocal_rank_fusion


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    title: str
    source_path: str
    authority_level: str
    approval_status: str
    body: str
    cosine_similarity: float | None


def search(connection: psycopg.Connection, settings: Settings, question: str) -> list[RetrievedChunk]:
    statuses = settings.visible_approval_statuses()
    query_vector = embed_query(settings, question)
    vector_rows = connection.execute(
        """
        SELECT c.id::text AS chunk_id, d.title, d.source_path, d.authority_level,
               d.approval_status, c.body,
               1 - (c.embedding <=> %s) AS cosine_similarity
        FROM document_chunks c
        JOIN documents d ON d.id = c.document_id
        WHERE d.approval_status = ANY(%s)
        ORDER BY c.embedding <=> %s
        LIMIT 20
        """,
        (Vector(query_vector), statuses, Vector(query_vector)),
    ).fetchall()
    keyword_rows = connection.execute(
        """
        SELECT c.id::text AS chunk_id, d.title, d.source_path, d.authority_level,
               d.approval_status, c.body,
               NULL::float AS cosine_similarity
        FROM document_chunks c
        JOIN documents d ON d.id = c.document_id
        WHERE d.approval_status = ANY(%s)
          AND c.search_vector @@ plainto_tsquery('english', %s)
        ORDER BY ts_rank(c.search_vector, plainto_tsquery('english', %s)) DESC
        LIMIT 20
        """,
        (statuses, question, question),
    ).fetchall()
    by_id = {row["chunk_id"]: _chunk(row) for row in [*vector_rows, *keyword_rows]}
    fused_ids = reciprocal_rank_fusion(
        [
            [row["chunk_id"] for row in vector_rows],
            [row["chunk_id"] for row in keyword_rows],
        ]
    )
    return [by_id[chunk_id] for chunk_id in fused_ids if chunk_id in by_id]


def _chunk(row: dict) -> RetrievedChunk:
    similarity = row["cosine_similarity"]
    return RetrievedChunk(
        chunk_id=row["chunk_id"],
        title=row["title"],
        source_path=row["source_path"],
        authority_level=row["authority_level"],
        approval_status=row["approval_status"],
        body=row["body"],
        cosine_similarity=None if similarity is None else float(similarity),
    )
