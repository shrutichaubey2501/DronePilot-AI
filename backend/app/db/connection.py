import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from app.config.settings import Settings, load_settings


def connect(settings: Settings | None = None) -> psycopg.Connection:
    active = settings or load_settings()
    connection = psycopg.connect(active.database_url, row_factory=dict_row)
    register_vector(connection)
    return connection
