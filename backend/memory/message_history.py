"""Conversation memory management with summarization."""
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Dict, Optional
from db.models import Message, Session as SessionModel
from memory.session_store import get_or_create_session
from config import settings
from openai import OpenAI

client = OpenAI(api_key=settings.openai_api_key)


def add_message(
    db: Session,
    session_id: str,
    role: str,
    content: str,
    tool_used: Optional[str] = None
) -> Message:
    """Add a message to the conversation history."""
    # Ensure session exists
    get_or_create_session(db, session_id)
    
    # Create message
    message = Message(
        session_id=session_id,
        role=role,
        content=content,
        tool_used=tool_used,
        timestamp=datetime.utcnow()
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    
    # Update session timestamp
    from memory.session_store import update_session_timestamp
    update_session_timestamp(db, session_id)
    
    return message


def get_messages(
    db: Session,
    session_id: str,
    limit: Optional[int] = None
) -> List[Dict]:
    """Get conversation history for a session."""
    query = db.query(Message).filter(Message.session_id == session_id).order_by(Message.timestamp.asc())
    
    if limit:
        query = query.limit(limit)
    
    messages = query.all()
    
    # Format messages for LangGraph
    return [
        {
            "role": msg.role,
            "content": msg.content,
            "tool_used": msg.tool_used,
            "timestamp": msg.timestamp.isoformat()
        }
        for msg in messages
    ]


def get_recent_messages_with_summary(
    db: Session,
    session_id: str,
    max_recent: int = 10
) -> Dict:
    """Get recent messages plus summary of older ones."""
    session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
    
    # Get recent messages
    recent_messages = get_messages(db, session_id, limit=max_recent)
    
    # Get total message count
    total_count = db.query(Message).filter(Message.session_id == session_id).count()
    
    result = {
        "recent_messages": recent_messages,
        "summary": session.summary if session else None,
        "total_count": total_count
    }
    
    return result


def summarize_old_messages(db: Session, session_id: str, keep_recent: int = 20):
    """Summarize old messages when conversation gets too long."""
    total_messages = db.query(Message).filter(Message.session_id == session_id).count()
    
    if total_messages <= keep_recent:
        return  # No need to summarize
    
    # Get old messages (everything except the most recent keep_recent)
    old_messages = (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.timestamp.asc())
        .limit(total_messages - keep_recent)
        .all()
    )
    
    if not old_messages:
        return
    
    # Create summary prompt
    messages_text = "\n".join([
        f"{msg.role}: {msg.content}" for msg in old_messages
    ])
    
    summary_prompt = f"""Summarize the following conversation history in 2-3 sentences:
    
{messages_text}

Summary:"""
    
    try:
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=[{"role": "user", "content": summary_prompt}],
            max_tokens=150
        )
        summary = response.choices[0].message.content
        
        # Update session summary
        session = db.query(SessionModel).filter(SessionModel.id == session_id).first()
        if session:
            existing_summary = session.summary or ""
            session.summary = f"{existing_summary}\n{summary}".strip()
            db.commit()
        
        # Delete old messages
        for msg in old_messages:
            db.delete(msg)
        db.commit()
        
    except Exception as e:
        print(f"Error summarizing messages: {e}")
        # If summarization fails, just delete old messages
        for msg in old_messages:
            db.delete(msg)
        db.commit()


def get_conversation_context(
    db: Session,
    session_id: str,
    max_tokens: int = 2000
) -> List[Dict]:
    """Get conversation context for LLM, respecting token limits."""
    # Get recent messages with summary
    data = get_recent_messages_with_summary(db, session_id, max_recent=10)
    
    messages = []
    
    # Add summary if exists
    if data["summary"]:
        messages.append({
            "role": "system",
            "content": f"Previous conversation summary: {data['summary']}"
        })
    
    # Add recent messages
    for msg in data["recent_messages"]:
        messages.append({
            "role": msg["role"],
            "content": msg["content"]
        })
    
    # Check if we need to summarize (rough token estimate: 1 token ≈ 4 chars)
    total_chars = sum(len(str(m.get("content", ""))) for m in messages)
    estimated_tokens = total_chars / 4
    
    if estimated_tokens > max_tokens:
        # Trigger summarization
        summarize_old_messages(db, session_id, keep_recent=10)
        # Recursively get again (will have fewer messages now)
        return get_conversation_context(db, session_id, max_tokens)
    
    return messages
