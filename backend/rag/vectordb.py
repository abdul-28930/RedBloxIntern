"""Chroma vector database initialization and operations."""
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from typing import List, Dict, Tuple
from config import settings
import os


# Initialize embeddings
embeddings = OpenAIEmbeddings(
    model=settings.embedding_model,
    openai_api_key=settings.openai_api_key
)


def get_vectorstore() -> Chroma:
    """Get or create Chroma vectorstore."""
    persist_directory = settings.chroma_persist_dir
    
    # Create directory if it doesn't exist
    os.makedirs(persist_directory, exist_ok=True)
    
    # Initialize Chroma
    vectorstore = Chroma(
        embedding_function=embeddings,
        persist_directory=persist_directory
    )
    
    return vectorstore


def add_documents_to_vectorstore(documents: List[Document]) -> List[str]:
    """Add documents to vectorstore and return document IDs."""
    vectorstore = get_vectorstore()
    
    # Add documents (automatically persisted when persist_directory is set)
    ids = vectorstore.add_documents(documents)
    
    return ids


def search_documents(
    query: str,
    k: int = None,
    similarity_threshold: float = None
) -> List[Tuple[Document, float]]:
    """
    Search for similar documents.
    
    Returns:
        List of tuples (Document, similarity_score)
    """
    if k is None:
        k = settings.top_k_retrieval
    if similarity_threshold is None:
        similarity_threshold = settings.similarity_threshold
    
    vectorstore = get_vectorstore()
    
    # Search with scores
    results = vectorstore.similarity_search_with_score(query, k=k)
    
    # Return all top-k results (Chroma already returns most similar)
    filtered_results = results
    
    return filtered_results


def get_retrieval_context(query: str, k: int = None) -> List[Dict]:
    """
    Get retrieval context for RAG.
    
    Args:
        query: Search query
        k: Number of results to retrieve (defaults to config)
    
    Returns:
        List of dicts with content and metadata
    """
    results = search_documents(query, k=k)
    
    context = []
    for doc, score in results:
        context.append({
            "content": doc.page_content,
            "metadata": doc.metadata,
            "similarity_score": float(score)
        })
    
    return context


def clear_vectorstore():
    """Clear all documents from vectorstore (for testing/reset)."""
    vectorstore = get_vectorstore()
    # Chroma doesn't have a direct clear method, so we delete the directory
    import shutil
    if os.path.exists(settings.chroma_persist_dir):
        shutil.rmtree(settings.chroma_persist_dir)
    os.makedirs(settings.chroma_persist_dir, exist_ok=True)
