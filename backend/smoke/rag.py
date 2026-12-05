from dataclasses import dataclass
from pathlib import Path

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

from smoke.settings import (
    BACKEND_ROOT,
    BGE_QUERY_PREFIX,
    EMBEDDING_DIMENSIONS,
    Settings,
)


@dataclass(frozen=True)
class Fixture:
    source_title: str
    authority_level: str
    source_path: str
    body: str


@dataclass(frozen=True)
class RetrievedChunk:
    source_title: str
    source_path: str
    authority_level: str
    body: str
    cosine_similarity: float


def load_fixtures(directory: Path | None = None) -> list[Fixture]:
    fixture_dir = directory or (BACKEND_ROOT / "fixtures")
    paths = sorted(fixture_dir.glob("*.md"))
    if len(paths) != 3:
        raise RuntimeError(f"Expected 3 fixtures in {fixture_dir}, found {len(paths)}")
    return [_parse_fixture(path) for path in paths]


def _parse_fixture(path: Path) -> Fixture:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path.name} is missing frontmatter")
    end = text.find("\n---\n", 4)
    if end == -1:
        raise ValueError(f"{path.name} frontmatter is not closed")
    header = text[4:end]
    body = text[end + 5 :].strip()
    meta: dict[str, str] = {}
    for line in header.splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"{path.name} has an invalid frontmatter line: {line}")
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip().strip('"')
    title = meta.get("source_title")
    authority = meta.get("authority_level")
    if not title or not authority or not body:
        raise ValueError(f"{path.name} is missing title, authority, or body")
    return Fixture(
        source_title=title,
        authority_level=authority,
        source_path=path.name,
        body=body,
    )


def _sql_statements(schema: str) -> list[str]:
    statements: list[str] = []
    for chunk in schema.split(";"):
        lines = [
            line for line in chunk.splitlines() if not line.strip().startswith("--")
        ]
        statement = "\n".join(lines).strip()
        if statement:
            statements.append(statement)
    return statements


def load_embedding_model(settings: Settings) -> SentenceTransformer:
    model = SentenceTransformer(settings.embedding_model, device="cpu")
    prompts = getattr(model, "prompts", None) or {}
    print(f"embedding model: {settings.embedding_model}")
    print(f"embedding prompts seen: {prompts or '{}'}")
    print("query prefix applied once, manually; passages are stored without it")
    return model


def embed_passages(model: SentenceTransformer, fixtures: list[Fixture]) -> list[list[float]]:
    vectors = model.encode(
        [fixture.body for fixture in fixtures],
        prompt="",
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return [_as_vector(vector) for vector in vectors]


def embed_query(model: SentenceTransformer, question: str) -> list[float]:
    vector = model.encode(
        [f"{BGE_QUERY_PREFIX}{question}"],
        prompt="",
        normalize_embeddings=True,
        show_progress_bar=False,
    )[0]
    return _as_vector(vector)


def _as_vector(vector: object) -> list[float]:
    values = vector.tolist() if hasattr(vector, "tolist") else list(vector)  # type: ignore[arg-type]
    if len(values) != EMBEDDING_DIMENSIONS:
        raise RuntimeError(f"Expected {EMBEDDING_DIMENSIONS} dimensions, got {len(values)}")
    return [float(value) for value in values]


def apply_schema(connection: psycopg.Connection) -> str:
    schema = (BACKEND_ROOT / "sql" / "smoke_schema.sql").read_text(encoding="utf-8")
    for statement in _sql_statements(schema):
        connection.execute(statement)
    row = connection.execute(
        "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
    ).fetchone()
    if row is None:
        raise RuntimeError("pgvector extension is not installed")
    return str(row[0])


def index_fixtures(
    connection: psycopg.Connection,
    fixtures: list[Fixture],
    embeddings: list[list[float]],
) -> None:
    with connection.cursor() as cursor:
        for fixture, embedding in zip(fixtures, embeddings, strict=True):
            cursor.execute(
                """
                INSERT INTO smoke_chunks (
                    source_title, source_path, authority_level, body, embedding
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    fixture.source_title,
                    fixture.source_path,
                    fixture.authority_level,
                    fixture.body,
                    Vector(embedding),
                ),
            )
    connection.commit()


def retrieve(
    connection: psycopg.Connection,
    query_embedding: list[float],
    limit: int = 2,
) -> list[RetrievedChunk]:
    rows = connection.execute(
        """
        SELECT source_title, source_path, authority_level, body,
               1 - (embedding <=> %s) AS cosine_similarity
        FROM smoke_chunks
        ORDER BY embedding <=> %s
        LIMIT %s
        """,
        (Vector(query_embedding), Vector(query_embedding), limit),
    ).fetchall()
    return [
        RetrievedChunk(
            source_title=row[0],
            source_path=row[1],
            authority_level=row[2],
            body=row[3],
            cosine_similarity=float(row[4]),
        )
        for row in rows
    ]


def connect(settings: Settings) -> psycopg.Connection:
    connection = psycopg.connect(settings.database_url)
    register_vector(connection)
    return connection


def context_block(chunks: list[RetrievedChunk]) -> str:
    parts: list[str] = []
    for chunk in chunks:
        parts.append(
            f"Source title: {chunk.source_title}\n"
            f"Authority: {chunk.authority_level}\n"
            f"{chunk.body}"
        )
    return "\n\n".join(parts)
