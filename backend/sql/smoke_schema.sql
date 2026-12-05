-- Throwaway schema for the local RAG smoke test.
-- Do not treat this file as the production migration.

CREATE EXTENSION IF NOT EXISTS vector;

DROP TABLE IF EXISTS smoke_chunks;

CREATE TABLE smoke_chunks (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source_title text NOT NULL,
    source_path text NOT NULL,
    authority_level text NOT NULL,
    body text NOT NULL,
    embedding vector(384) NOT NULL
);
