"""Session CRUD operations."""
from sqlalchemy.orm import Session
from datetime import datetime
from db.models import Session as SessionModel, Message
from typing import List, Optional


def create_session(db: Session, session_id: str) -> SessionModel:
    """Create a new session."""
    db_session = SessionModel(id=session_id, created_at=datetime.utcnow())
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    return db_session


def get_session(db: Session, session_id: str) -> Optional[SessionModel]:
    """Get session by ID."""
    return db.query(SessionModel).filter(SessionModel.id == session_id).first()


def get_or_create_session(db: Session, session_id: str) -> SessionModel:
    """Get existing session or create new one."""
    session = get_session(db, session_id)
    if not session:
        session = create_session(db, session_id)
    return session


def reset_session(db: Session, session_id: str) -> bool:
    """Reset (delete all messages) for a session."""
    session = get_session(db, session_id)
    if session:
        # Delete all messages
        db.query(Message).filter(Message.session_id == session_id).delete()
        session.summary = None
        session.last_updated = datetime.utcnow()
        db.commit()
        return True
    return False


def update_session_timestamp(db: Session, session_id: str):
    """Update session's last_updated timestamp."""
    session = get_session(db, session_id)
    if session:
        session.last_updated = datetime.utcnow()
        db.commit()
