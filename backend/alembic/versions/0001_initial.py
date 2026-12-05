"""Initial catalogue, retrieval, and chat tables."""

from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


UPGRADE = [
    "CREATE EXTENSION IF NOT EXISTS vector",
    """
    CREATE TABLE sources (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        title text NOT NULL,
        source_url text,
        source_path text NOT NULL UNIQUE,
        source_type text NOT NULL,
        authority_level text NOT NULL,
        approval_status text NOT NULL,
        content_hash text NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE documents (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        source_id uuid NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
        title text NOT NULL,
        source_path text NOT NULL UNIQUE,
        body text NOT NULL,
        content_hash text NOT NULL,
        approval_status text NOT NULL,
        authority_level text NOT NULL,
        ingested_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE document_chunks (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        document_id uuid NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
        source_id uuid NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
        chunk_index integer NOT NULL,
        body text NOT NULL,
        embedding vector(384) NOT NULL,
        search_vector tsvector GENERATED ALWAYS AS (to_tsvector('english', body)) STORED,
        UNIQUE (document_id, chunk_index)
    )
    """,
    """
    CREATE INDEX document_chunks_embedding_idx
        ON document_chunks USING hnsw (embedding vector_cosine_ops)
    """,
    "CREATE INDEX document_chunks_search_idx ON document_chunks USING gin (search_vector)",
    "CREATE INDEX documents_approval_idx ON documents (approval_status)",
    """
    CREATE TABLE products (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        slug text NOT NULL UNIQUE,
        name text NOT NULL,
        summary text NOT NULL,
        approval_status text NOT NULL,
        authority_level text NOT NULL,
        source_path text NOT NULL
    )
    """,
    """
    CREATE TABLE product_attributes (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        product_id uuid NOT NULL REFERENCES products(id) ON DELETE CASCADE,
        name text NOT NULL,
        value_number double precision,
        value_text text,
        unit text,
        UNIQUE (product_id, name)
    )
    """,
    "CREATE INDEX products_approval_idx ON products (approval_status)",
    """
    CREATE TABLE chat_sessions (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        token_hash text NOT NULL UNIQUE,
        expires_at timestamptz NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now()
    )
    """,
    """
    CREATE TABLE chat_messages (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        session_id uuid NOT NULL REFERENCES chat_sessions(id) ON DELETE CASCADE,
        role text NOT NULL,
        content text NOT NULL,
        client_request_id text,
        created_at timestamptz NOT NULL DEFAULT now(),
        UNIQUE (session_id, role, client_request_id)
    )
    """,
    "CREATE INDEX chat_messages_session_idx ON chat_messages (session_id, created_at)",
    """
    CREATE TABLE message_feedback (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
        message_id uuid NOT NULL REFERENCES chat_messages(id) ON DELETE CASCADE,
        rating text NOT NULL,
        comment text,
        created_at timestamptz NOT NULL DEFAULT now(),
        CHECK (rating IN ('up', 'down'))
    )
    """,
]

DOWNGRADE = [
    "DROP TABLE IF EXISTS message_feedback",
    "DROP TABLE IF EXISTS chat_messages",
    "DROP TABLE IF EXISTS chat_sessions",
    "DROP TABLE IF EXISTS product_attributes",
    "DROP TABLE IF EXISTS products",
    "DROP TABLE IF EXISTS document_chunks",
    "DROP TABLE IF EXISTS documents",
    "DROP TABLE IF EXISTS sources",
]


def upgrade() -> None:
    for statement in UPGRADE:
        op.execute(statement)


def downgrade() -> None:
    for statement in DOWNGRADE:
        op.execute(statement)
