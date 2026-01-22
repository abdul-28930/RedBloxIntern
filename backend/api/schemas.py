"""Pydantic schemas for API requests and responses."""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class ChatRequest(BaseModel):
    """Request schema for /chat endpoint."""
    session_id: str = Field(..., description="Session ID for conversation")
    query: str = Field(..., description="User query")


class ChatResponse(BaseModel):
    """Response schema for /chat endpoint."""
    session_id: str
    answer: str
    tool_used: Optional[str] = None
    sources: List[str] = []
    confidence: float = 0.0
    timestamp: str


class DocumentIngestRequest(BaseModel):
    """Request schema for /documents/ingest endpoint."""
    # Files are handled via multipart form data, not JSON
    pass


class DocumentIngestResponse(BaseModel):
    """Response schema for /documents/ingest endpoint."""
    status: str
    documents_processed: int
    total_chunks: int
    document_ids: List[str] = []


class SessionResetRequest(BaseModel):
    """Request schema for /session/reset endpoint."""
    session_id: str = Field(..., description="Session ID to reset")


class SessionResetResponse(BaseModel):
    """Response schema for /session/reset endpoint."""
    status: str
    message: str
    session_id: str


class HealthResponse(BaseModel):
    """Response schema for /health endpoint."""
    status: str
