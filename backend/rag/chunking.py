"""Text chunking with metadata preservation."""
from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from config import settings


def chunk_documents(documents: List[Document]) -> List[Document]:
    """
    Split documents into semantically meaningful chunks.
    
    Strategy:
    - Chunk size: 512 tokens (good balance between context and precision)
    - Overlap: 100 tokens (captures cross-chunk context)
    - Splitter: RecursiveCharacterTextSplitter (handles markdown/PDF well)
    
    Trade-offs:
    - Larger chunks (1024): Better context, higher embedding cost, lower precision
    - Smaller chunks (256): Better precision, more chunks to manage, may lose context
    - Chosen: 512 tokens with 100 overlap provides optimal balance
    """
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""]  # Try to split on paragraphs first
    )
    
    chunked_docs = []
    
    for doc in documents:
        chunks = text_splitter.split_text(doc.page_content)
        
        for i, chunk_text in enumerate(chunks):
            # Preserve original metadata and add chunk index
            chunk_metadata = doc.metadata.copy()
            chunk_metadata["chunk_index"] = i
            chunk_metadata["total_chunks"] = len(chunks)
            
            chunked_docs.append(Document(
                page_content=chunk_text,
                metadata=chunk_metadata
            ))
    
    return chunked_docs
