"""FastAPI route handlers."""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List
import uuid
from datetime import datetime

from api.schemas import (
    ChatRequest,
    ChatResponse,
    DocumentIngestResponse,
    SessionResetRequest,
    SessionResetResponse
)
from langgraph_agent.graph import graph
from db.database import get_db
from memory.session_store import reset_session
from rag.ingestion import load_document, create_langchain_documents
from rag.chunking import chunk_documents
from rag.vectordb import add_documents_to_vectorstore
from tools.document_retriever import retrieve_documents

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db: Session = Depends(get_db)):
    """
    Main chat endpoint that invokes LangGraph workflow.
    
    This endpoint:
    1. Takes user query and session_id
    2. Invokes LangGraph workflow
    3. Returns answer with tool used and sources
    """
    try:
        # Prepare initial state
        initial_state = {
            "session_id": request.session_id,
            "user_message": request.query,
            "messages": [],
            "intent": "UNKNOWN",
            "confidence": 0.0,
            "retrieved_chunks": [],
            "tool_used": None,
            "tool_result": None,
            "answer": "",
            "sources": [],
            "timestamp": None
        }
        
        # Invoke LangGraph
        config = {"configurable": {"thread_id": request.session_id}}
        result = graph.invoke(initial_state, config=config)
        
        # Build response
        response = ChatResponse(
            session_id=result["session_id"],
            answer=result["answer"],
            tool_used=result.get("tool_used"),
            sources=result.get("sources", []),
            confidence=result.get("confidence", 0.0),
            timestamp=result.get("timestamp", datetime.utcnow().isoformat())
        )
        
        return response
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing chat request: {str(e)}")


@router.post("/documents/ingest", response_model=DocumentIngestResponse)
async def ingest_documents(files: List[UploadFile] = File(...)):
    """
    Upload and index documents for RAG.
    
    Supports: PDF, TXT, MD files
    Process: Load → Chunk → Embed → Store in Chroma
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    documents_processed = 0
    total_chunks = 0
    document_ids = []
    
    try:
        for file in files:
            # Save uploaded file temporarily
            file_ext = file.filename.split(".")[-1].lower()
            if file_ext not in ["pdf", "txt", "md", "markdown"]:
                continue  # Skip unsupported files
            
            # Read file content
            content = await file.read()
            
            # Save to temp file
            import tempfile
            import os
            with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file_ext}") as tmp_file:
                tmp_file.write(content)
                tmp_file_path = tmp_file.name
            
            try:
                # Load document
                doc_dict = load_document(tmp_file_path)
                
                # Convert to LangChain documents
                langchain_docs = create_langchain_documents([doc_dict])
                
                # Chunk documents
                chunked_docs = chunk_documents(langchain_docs)
                
                # Add to vectorstore
                ids = add_documents_to_vectorstore(chunked_docs)
                
                documents_processed += 1
                total_chunks += len(chunked_docs)
                document_ids.extend([doc.metadata.get("document_id", "unknown") for doc in chunked_docs])
                
            finally:
                # Clean up temp file
                if os.path.exists(tmp_file_path):
                    os.unlink(tmp_file_path)
        
        return DocumentIngestResponse(
            status="success",
            documents_processed=documents_processed,
            total_chunks=total_chunks,
            document_ids=list(set(document_ids))  # Unique document IDs
        )
    
    except Exception as e:
        import traceback
        error_detail = str(e)
        traceback.print_exc()  # Print full traceback to server console
        raise HTTPException(status_code=500, detail=f"Error ingesting documents: {error_detail}")


@router.post("/session/reset", response_model=SessionResetResponse)
async def reset_session_endpoint(request: SessionResetRequest, db: Session = Depends(get_db)):
    """
    Reset conversation memory for a session.
    
    This clears all messages for the given session_id.
    """
    try:
        success = reset_session(db, request.session_id)
        
        if success:
            return SessionResetResponse(
                status="success",
                message="Session reset successfully",
                session_id=request.session_id
            )
        else:
            return SessionResetResponse(
                status="not_found",
                message=f"Session {request.session_id} not found",
                session_id=request.session_id
            )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error resetting session: {str(e)}")


@router.get("/sessions/{session_id}")
async def get_session_history(session_id: str, db: Session = Depends(get_db)):
    """Get conversation history for a session."""
    try:
        from memory.message_history import get_messages
        
        messages = get_messages(db, session_id)
        
        return {
            "session_id": session_id,
            "messages": messages,
            "count": len(messages)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving session: {str(e)}")
