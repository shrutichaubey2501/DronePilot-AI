import hashlib
import json
import logging
import secrets
from collections import defaultdict, deque
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from starlette.requests import Request

from app.config.settings import Settings
from app.db.connection import connect
from app.genai.graph import run_turn

logger = logging.getLogger("drone_chatbot")
_REQUESTS: dict[str, deque[datetime]] = defaultdict(deque)
RATE_LIMIT = 30
RATE_WINDOW = timedelta(minutes=1)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    client_request_id: str = Field(min_length=8, max_length=80)
    web_search_enabled: bool = False


class FeedbackRequest(BaseModel):
    message_id: UUID
    rating: str = Field(pattern="^(up|down)$")
    comment: str | None = Field(default=None, max_length=1000)


def build_router(settings: Settings) -> APIRouter:
    router = APIRouter(prefix="/api/v1")

    @router.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "live"}

    @router.get("/health/ready")
    def ready() -> dict[str, str]:
        try:
            with connect(settings) as connection:
                row = connection.execute(
                    "SELECT extversion FROM pg_extension WHERE extname = 'vector'"
                ).fetchone()
        except Exception as error:
            logger.warning("readiness check failed: %s", type(error).__name__)
            raise HTTPException(status_code=503, detail="database unavailable") from None
        if row is None:
            raise HTTPException(status_code=503, detail="vector extension unavailable")
        return {"status": "ready", "pgvector": row["extversion"]}

    @router.post("/sessions", status_code=201)
    def create_session() -> dict[str, str]:
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        expires_at = datetime.now(UTC) + timedelta(hours=settings.session_ttl_hours)
        with connect(settings) as connection:
            row = connection.execute(
                """
                INSERT INTO chat_sessions (token_hash, expires_at)
                VALUES (%s, %s)
                RETURNING id, expires_at
                """,
                (token_hash, expires_at),
            ).fetchone()
            connection.commit()
        return {
            "session_id": str(row["id"]),
            "token": token,
            "expires_at": row["expires_at"].isoformat(),
        }

    @router.get("/sessions/{session_id}/messages")
    def list_messages(
        session_id: UUID,
        x_session_token: str = Header(alias="X-Session-Token"),
    ) -> dict[str, list[dict[str, str]]]:
        with connect(settings) as connection:
            session = _session(connection, x_session_token)
            if session["id"] != session_id:
                raise HTTPException(status_code=404, detail="session not found")
            rows = connection.execute(
                """
                SELECT id, role, content, created_at
                FROM chat_messages
                WHERE session_id = %s
                ORDER BY created_at
                """,
                (session_id,),
            ).fetchall()
        return {
            "messages": [
                {
                    "id": str(row["id"]),
                    "role": row["role"],
                    "content": row["content"],
                    "created_at": row["created_at"].isoformat(),
                }
                for row in rows
            ]
        }

    @router.get("/products")
    def list_products() -> dict[str, list[dict[str, object]]]:
        with connect(settings) as connection:
            rows = connection.execute(
                """
                SELECT p.slug, p.name, p.summary, p.approval_status, p.authority_level,
                       COALESCE(
                           json_agg(
                               json_build_object(
                                   'name', a.name,
                                   'value_number', a.value_number,
                                   'value_text', a.value_text,
                                   'unit', a.unit
                               )
                               ORDER BY a.name
                           ) FILTER (WHERE a.id IS NOT NULL),
                           '[]'
                       ) AS attributes
                FROM products p
                LEFT JOIN product_attributes a ON a.product_id = p.id
                WHERE p.approval_status = ANY(%s)
                GROUP BY p.id
                ORDER BY p.name
                """,
                (settings.visible_approval_statuses(),),
            ).fetchall()
        return {"products": rows}

    @router.post("/feedback", status_code=201)
    def feedback(
        payload: FeedbackRequest,
        x_session_token: str = Header(alias="X-Session-Token"),
    ) -> dict[str, str]:
        with connect(settings) as connection:
            session = _session(connection, x_session_token)
            owned = connection.execute(
                """
                SELECT id FROM chat_messages
                WHERE id = %s AND session_id = %s AND role = 'assistant'
                """,
                (payload.message_id, session["id"]),
            ).fetchone()
            if owned is None:
                raise HTTPException(status_code=404, detail="message not found")
            connection.execute(
                """
                INSERT INTO message_feedback (message_id, rating, comment)
                VALUES (%s, %s, %s)
                """,
                (payload.message_id, payload.rating, payload.comment),
            )
            connection.commit()
        return {"status": "recorded"}

    @router.post("/chat")
    def chat(
        payload: ChatRequest,
        request: Request,
        x_session_token: str = Header(alias="X-Session-Token"),
    ) -> StreamingResponse:
        _limit(request, x_session_token)
        if len(payload.message) > settings.max_message_chars:
            raise HTTPException(status_code=422, detail="message is too long")
        with connect(settings) as connection:
            session = _session(connection, x_session_token)
            replay = _existing_reply(connection, session["id"], payload.client_request_id)
        if replay is not None:
            return StreamingResponse(
                _replay(replay),
                media_type="text/event-stream",
            )
        return StreamingResponse(
            _chat_events(settings, session["id"], payload),
            media_type="text/event-stream",
        )

    return router


def _session(connection, token: str) -> dict:
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    row = connection.execute(
        """
        SELECT id, expires_at FROM chat_sessions
        WHERE token_hash = %s AND expires_at > now()
        """,
        (token_hash,),
    ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="session is missing or expired")
    return row


def _existing_reply(connection, session_id, client_request_id: str) -> dict | None:
    return connection.execute(
        """
        SELECT id, content FROM chat_messages
        WHERE session_id = %s AND role = 'assistant' AND client_request_id = %s
        """,
        (session_id, client_request_id),
    ).fetchone()


def _chat_events(settings: Settings, session_id, payload: ChatRequest) -> Iterator[str]:
    try:
        yield _sse("status", {"stage": "routing"})
        yield _sse("status", {"stage": "searching"})
        turn = run_turn(settings, payload.message, payload.web_search_enabled)
        yield _sse("status", {"stage": "generating"})
        for citation in turn.citations:
            yield _sse("citation", citation)
        for piece in _pieces(turn.answer):
            yield _sse("token", {"text": piece})
        message_id = _save_exchange(settings, session_id, payload, turn.answer)
        yield _sse("final", {"message_id": str(message_id), "route": turn.route})
    except HTTPException as error:
        yield _sse("error", {"message": str(error.detail)})
    except Exception:
        logger.exception("chat failed")
        yield _sse("error", {"message": "The assistant could not complete that reply."})


def _pieces(answer: str, size: int = 24) -> Iterator[str]:
    for start in range(0, len(answer), size):
        yield answer[start : start + size]


def _replay(message: dict) -> Iterator[str]:
    yield _sse("token", {"text": message["content"]})
    yield _sse("final", {"message_id": str(message["id"]), "route": "replay"})


def _save_exchange(settings: Settings, session_id, payload: ChatRequest, answer: str):
    with connect(settings) as connection:
        connection.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, client_request_id)
            VALUES (%s, 'user', %s, %s)
            ON CONFLICT (session_id, role, client_request_id) DO NOTHING
            """,
            (session_id, payload.message, payload.client_request_id),
        )
        row = connection.execute(
            """
            INSERT INTO chat_messages (session_id, role, content, client_request_id)
            VALUES (%s, 'assistant', %s, %s)
            ON CONFLICT (session_id, role, client_request_id) DO UPDATE SET content = EXCLUDED.content
            RETURNING id
            """,
            (session_id, answer, payload.client_request_id),
        ).fetchone()
        connection.commit()
    return row["id"]


def _limit(request: Request, token: str) -> None:
    key = hashlib.sha256(f"{request.client.host if request.client else ''}:{token}".encode()).hexdigest()
    now = datetime.now(UTC)
    bucket = _REQUESTS[key]
    while bucket and now - bucket[0] > RATE_WINDOW:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT:
        raise HTTPException(status_code=429, detail="too many requests")
    bucket.append(now)


def _sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"
