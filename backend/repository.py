"""Single repository layer for all per-user tables in FastAPI.

Every function in this module REQUIRES a non-empty `user_id` and enforces
row-level ownership in every query and mutation. Route handlers must call
this module instead of querying per-user SQLModel tables directly.
"""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlmodel import Session, select

from database.engine import engine as default_engine
from database.models import AgentInteraction, DetectedPattern, UserMemory, UserPreference


def _require_user_id(user_id: str) -> str:
    if not user_id or not isinstance(user_id, str) or not user_id.strip():
        raise ValueError("repository functions require a non-empty user_id")
    return user_id.strip()


def _get_engine(db_engine=None):
    return db_engine if db_engine is not None else default_engine


def store_memory(
    user_id: str,
    content_type: str,
    content: str,
    metadata: Optional[Dict[str, Any]] = None,
    tags: Optional[List[str]] = None,
    db_engine=None,
) -> int:
    uid = _require_user_id(user_id)
    now = datetime.utcnow()
    memory = UserMemory(
        user_id=uid,
        content_type=content_type,
        content=content,
        metadata_=metadata or {},
        tags=",".join(tags or []),
        importance_score=0.5,
        created_at=now,
        updated_at=now,
    )
    with Session(_get_engine(db_engine)) as session:
        session.add(memory)
        session.commit()
        session.refresh(memory)
        return memory.id  # type: ignore[return-value]


def get_recent_memories(
    user_id: str,
    limit: int = 50,
    content_type: Optional[str] = None,
    db_engine=None,
) -> List[UserMemory]:
    uid = _require_user_id(user_id)
    with Session(_get_engine(db_engine)) as session:
        stmt = select(UserMemory).where(
            UserMemory.user_id == uid,
            UserMemory.is_archived == False,  # noqa: E712
        )
        if content_type:
            stmt = stmt.where(UserMemory.content_type == content_type)
        stmt = stmt.order_by(UserMemory.created_at.desc()).limit(limit)
        return list(session.exec(stmt).all())


def get_memory_by_id(
    user_id: str,
    memory_id: int,
    db_engine=None,
) -> Optional[UserMemory]:
    uid = _require_user_id(user_id)
    with Session(_get_engine(db_engine)) as session:
        stmt = select(UserMemory).where(
            UserMemory.id == memory_id,
            UserMemory.user_id == uid,
        )
        return session.exec(stmt).first()


def update_memory(
    user_id: str,
    memory_id: int,
    content: Optional[str] = None,
    tags: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    db_engine=None,
) -> Optional[UserMemory]:
    uid = _require_user_id(user_id)
    with Session(_get_engine(db_engine)) as session:
        stmt = select(UserMemory).where(
            UserMemory.id == memory_id,
            UserMemory.user_id == uid,
        )
        memory = session.exec(stmt).first()
        if not memory:
            return None
        if content is not None:
            memory.content = content
        if tags is not None:
            memory.tags = ",".join(tags)
        if metadata is not None:
            memory.metadata_ = metadata
        memory.updated_at = datetime.utcnow()
        session.add(memory)
        session.commit()
        session.refresh(memory)
        return memory


def delete_memory(
    user_id: str,
    memory_id: int,
    db_engine=None,
) -> bool:
    uid = _require_user_id(user_id)
    with Session(_get_engine(db_engine)) as session:
        stmt = select(UserMemory).where(
            UserMemory.id == memory_id,
            UserMemory.user_id == uid,
        )
        memory = session.exec(stmt).first()
        if not memory:
            return False
        session.delete(memory)
        session.commit()
        return True


def get_memories_by_journal(
    user_id: str,
    journal_id: str,
    limit: int = 10,
    db_engine=None,
) -> List[UserMemory]:
    uid = _require_user_id(user_id)
    with Session(_get_engine(db_engine)) as session:
        stmt = (
            select(UserMemory)
            .where(
                UserMemory.user_id == uid,
                UserMemory.metadata_.like(f'%"{journal_id}"%'),  # type: ignore[union-attr]
            )
            .order_by(UserMemory.created_at.desc())
            .limit(limit)
        )
        return list(session.exec(stmt).all())


def search_memories(
    user_id: str,
    query: str,
    limit: int = 10,
    db_engine=None,
) -> List[UserMemory]:
    uid = _require_user_id(user_id)
    with Session(_get_engine(db_engine)) as session:
        stmt = (
            select(UserMemory)
            .where(
                UserMemory.user_id == uid,
                UserMemory.content.ilike(f"%{query}%"),  # type: ignore[attr-defined]
            )
            .order_by(UserMemory.importance_score.desc(), UserMemory.created_at.desc())
            .limit(limit)
        )
        return list(session.exec(stmt).all())


def get_user_preferences(user_id: str, db_engine=None) -> UserPreference:
    uid = _require_user_id(user_id)
    with Session(_get_engine(db_engine)) as session:
        stmt = select(UserPreference).where(UserPreference.user_id == uid)
        pref = session.exec(stmt).first()
        if not pref:
            pref = UserPreference(user_id=uid)
            session.add(pref)
            session.commit()
            session.refresh(pref)
        return pref


def update_user_preferences(
    user_id: str,
    settings: Dict[str, Any],
    db_engine=None,
) -> UserPreference:
    uid = _require_user_id(user_id)
    with Session(_get_engine(db_engine)) as session:
        stmt = select(UserPreference).where(UserPreference.user_id == uid)
        pref = session.exec(stmt).first()
        if not pref:
            pref = UserPreference(user_id=uid)
        if "notification_settings" in settings:
            pref.notification_settings = settings["notification_settings"]
        if "focus_mode_settings" in settings:
            pref.focus_mode_settings = settings["focus_mode_settings"]
        pref.updated_at = datetime.utcnow()
        session.add(pref)
        session.commit()
        session.refresh(pref)
        return pref


def record_interaction_feedback(
    user_id: str,
    interaction_type: str,
    content: str,
    user_response: Optional[str] = None,
    was_helpful: Optional[bool] = None,
    related_memory_ids: Optional[List[int]] = None,
    db_engine=None,
) -> AgentInteraction:
    uid = _require_user_id(user_id)
    row = AgentInteraction(
        user_id=uid,
        interaction_type=interaction_type,
        content=content,
        user_response=user_response,
        was_helpful=was_helpful,
        related_memory_ids=related_memory_ids or [],
        created_at=datetime.utcnow(),
    )
    with Session(_get_engine(db_engine)) as session:
        session.add(row)
        session.commit()
        session.refresh(row)
        return row


def clear_all_memories(user_id: str, db_engine=None) -> int:
    uid = _require_user_id(user_id)
    with Session(_get_engine(db_engine)) as session:
        rows = list(session.exec(select(UserMemory).where(UserMemory.user_id == uid)).all())
        for r in rows:
            session.delete(r)
        session.commit()
        return len(rows)


def prune_old_memories(user_id: str, days: int = 30, db_engine=None) -> int:
    uid = _require_user_id(user_id)
    cutoff = datetime.utcnow() - timedelta(days=days)
    with Session(_get_engine(db_engine)) as session:
        rows = list(
            session.exec(
                select(UserMemory).where(
                    UserMemory.user_id == uid,
                    UserMemory.created_at < cutoff,
                )
            ).all()
        )
        for r in rows:
            session.delete(r)
        session.commit()
        return len(rows)
