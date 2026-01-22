"""Document retrieval tool for RAG."""
from typing import List, Dict
from rag.vectordb import get_retrieval_context, search_documents
from config import settings


def retrieve_documents(query: str, k: int = None) -> List[Dict]:
    """
    Retrieve top-k relevant document chunks from vector database.
    
    Args:
        query: User query
        k: Number of chunks to retrieve (defaults to config)
    
    Returns:
        List of dicts with:
        - content: Chunk text
        - metadata: Document name, page number, etc.
        - similarity_score: Relevance score
    """
    if k is None:
        k = settings.top_k_retrieval
    
    # Check if query is asking for summary/comprehensive explanation
    query_lower = query.lower()
    is_summary_query = any(phrase in query_lower for phrase in [
        "explain everything", "summarize", "what is this", "what is the document",
        "tell me about", "overview", "complete", "all", "entire"
    ])
    
    # For summary queries, get many more chunks
    if is_summary_query:
        k = 50  # Get many more chunks for comprehensive summary
    
    # Get retrieval context
    context = get_retrieval_context(query, k=k)
    
    # Filter to most recent document only
    if context:
        # Find most recent document by upload_timestamp
        most_recent_timestamp = None
        most_recent_doc_name = None
        for item in context:
            timestamp_str = item["metadata"].get("upload_timestamp")
            if timestamp_str:
                if most_recent_timestamp is None or timestamp_str > most_recent_timestamp:
                    most_recent_timestamp = timestamp_str
                    most_recent_doc_name = item["metadata"].get("document_name")
        
        # Filter to only chunks from most recent document
        if most_recent_doc_name:
            context = [item for item in context if item["metadata"].get("document_name") == most_recent_doc_name]
    
    # Format for tool output
    results = []
    for item in context:
        results.append({
            "content": item["content"],
            "document_name": item["metadata"].get("document_name", "Unknown"),
            "page_number": item["metadata"].get("page_number", 1),
            "document_id": item["metadata"].get("document_id", "Unknown"),
            "similarity_score": item["similarity_score"]
        })
    
    return results


def format_retrieved_chunks_for_llm(chunks: List[Dict]) -> str:
    """Format retrieved chunks as context string for LLM."""
    if not chunks:
        return ""
    
    formatted = "Retrieved Document Context:\n\n"
    for i, chunk in enumerate(chunks, 1):
        formatted += f"[Document {i}]\n"
        formatted += f"Source: {chunk['document_name']} (Page {chunk['page_number']})\n"
        formatted += f"Content: {chunk['content']}\n\n"
    
    return formatted
