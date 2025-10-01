# db_memory.py (MySQL, user-scoped conversations) — cleaned
from __future__ import annotations
import os
from functools import lru_cache
from typing import Optional, List, Tuple
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError

def _mysql_url() -> str:
    host = os.getenv("MYSQL_HOST")
    port = os.getenv("MYSQL_PORT")
    db   = os.getenv("MYSQL_DB")
    user = os.getenv("MYSQL_USER")
    pwd  = os.getenv("MYSQL_PWD")
    if not user or not pwd:
        raise RuntimeError("MYSQL_USER / MYSQL_PWD not set in environment.")
    return f"mysql+pymysql://{user}:{pwd}@{host}:{port}/{db}?charset=utf8mb4"

@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return create_engine(
        _mysql_url(),
        pool_size=5,
        max_overflow=5,
        pool_recycle=1800,
        pool_pre_ping=True,
    )

def init_db() -> None:
    # Tables should already exist via DDL. No-op here.
    pass

def list_conversations(user_id: int) -> List[Tuple[int, str]]:
    """
    Return this user's conversations as [(id, name), ...], newest first.
    Requires conversations.created_at to exist; otherwise change ORDER BY to id DESC.
    """
    sql = """
      SELECT id, name
      FROM conversations
      WHERE user_id = :uid
      ORDER BY created_at DESC, id DESC
    """
    with get_engine().connect() as conn:
        rows = conn.execute(text(sql), {"uid": user_id}).all()
        return [(r.id, r.name) for r in rows]

def get_or_create_conversation(user_id: int, name: str) -> int:
    """
    Get an existing conversation id for this (user_id, name), or create one.
    Safe against duplicates caused by concurrent inserts / reruns.
    """
    name = name.strip()
    with get_engine().begin() as conn:
        row = conn.execute(
            text("SELECT id FROM conversations WHERE user_id = :uid AND name = :n"),
            {"uid": user_id, "n": name}
        ).one_or_none()
        if row:
            return row[0]
        try:
            res = conn.execute(
                text("INSERT INTO conversations (user_id, name) VALUES (:uid, :n)"),
                {"uid": user_id, "n": name}
            )
            return res.lastrowid
        except IntegrityError:
            row = conn.execute(
                text("SELECT id FROM conversations WHERE user_id = :uid AND name = :n"),
                {"uid": user_id, "n": name}
            ).one()
            return row[0]

def get_conversation_id(user_id: int, name: str) -> Optional[int]:
    """
    Return the id for (user_id, name), or None if it doesn't exist.
    """
    sql = "SELECT id FROM conversations WHERE user_id = :uid AND name = :n"
    with get_engine().connect() as conn:
        row = conn.execute(text(sql), {"uid": user_id, "n": name.strip()}).one_or_none()
        return row[0] if row else None

def load_messages(convo_id: int):
    sql = """
      SELECT role, content
      FROM messages
      WHERE conversation_id = :cid
      ORDER BY id ASC
    """
    with get_engine().connect() as conn:
        return [(r.role, r.content) for r in conn.execute(text(sql), {"cid": convo_id})]

def save_message(convo_id: int, role: str, text_content: str) -> None:
    with get_engine().begin() as conn:
        conn.execute(
            text("""
              INSERT INTO messages (conversation_id, role, content)
              VALUES (:cid, :role, :content)
            """),
            {"cid": convo_id, "role": role, "content": text_content}
        )

def delete_conversation(convo_id: int, user_id: int) -> None:
    """
    Safety delete: only remove if it belongs to the current user.
    (Assumes FK ON DELETE CASCADE removes messages.)
    """
    with get_engine().begin() as conn:
        conn.execute(
            text("DELETE FROM conversations WHERE id = :cid AND user_id = :uid"),
            {"cid": convo_id, "uid": user_id}
        )
