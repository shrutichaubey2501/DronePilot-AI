from functools import cache

from app.config.settings import BGE_QUERY_PREFIX, EMBEDDING_DIMENSIONS, Settings


@cache
def _load_model(model_name: str):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(model_name, device="cpu")


def embed_passages(settings: Settings, texts: list[str]) -> list[list[float]]:
    model = _load_model(settings.embedding_model)
    vectors = model.encode(
        texts,
        prompt="",
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return [_vector(vector) for vector in vectors]


def embed_query(settings: Settings, question: str) -> list[float]:
    model = _load_model(settings.embedding_model)
    vector = model.encode(
        [f"{BGE_QUERY_PREFIX}{question}"],
        prompt="",
        normalize_embeddings=True,
        show_progress_bar=False,
    )[0]
    return _vector(vector)


def _vector(vector: object) -> list[float]:
    values = vector.tolist() if hasattr(vector, "tolist") else list(vector)  # type: ignore[arg-type]
    if len(values) != EMBEDDING_DIMENSIONS:
        raise RuntimeError(
            f"Expected {EMBEDDING_DIMENSIONS} embedding dimensions, got {len(values)}"
        )
    return [float(value) for value in values]
