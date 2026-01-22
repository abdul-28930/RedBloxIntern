"""LangGraph state schema definition."""
from typing import TypedDict, List, Dict, Optional, Literal


class AgentState(TypedDict):
    """
    State schema for the LangGraph agent.
    
    This state is passed between nodes and contains all information
    needed for the conversational Q&A workflow.
    """
    # Session and user input
    session_id: str
    user_message: str
    
    # Conversation history
    messages: List[Dict]  # Format: [{"role": "user|assistant", "content": "...", ...}]
    
    # Intent classification
    intent: Literal["DOCUMENT_QA", "GENERAL_KNOWLEDGE", "STOCK_MARKET", "UNKNOWN"]
    confidence: float  # 0.0 to 1.0
    
    # Document retrieval (RAG)
    retrieved_chunks: List[Dict]  # Format: [{"content": "...", "metadata": {...}, "similarity_score": ...}]
    
    # Tool execution
    tool_used: Optional[str]  # "document_retriever" | "wikipedia" | "stock_market" | None
    tool_result: Optional[Dict]  # Raw tool output
    
    # Final response
    answer: str
    sources: List[str]  # Source references (document names, URLs, etc.)
    
    # Metadata
    timestamp: Optional[str]  # ISO format timestamp
