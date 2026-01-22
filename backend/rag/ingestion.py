"""Document loading and text extraction."""
import os
from typing import List, Dict
from pathlib import Path
from datetime import datetime
try:
    import fitz  # PyMuPDF
except ImportError:
    raise ImportError("PyMuPDF (pymupdf) is not installed. Please run: pip install pymupdf")

try:
    from PIL import Image
except ImportError:
    raise ImportError("Pillow is not installed. Please run: pip install pillow")

import io

# Optional OCR support
try:
    import pytesseract
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
from langchain_core.documents import Document


def load_pdf(file_path: str) -> str:
    """Extract text from PDF file using PyMuPDF with OCR fallback."""
    text = ""
    try:
        doc = fitz.open(file_path)
        for page_num, page in enumerate(doc):
            page_text = page.get_text()
            
            # If page has very little text, try OCR (if available)
            if len(page_text.strip()) < 50 and OCR_AVAILABLE:
                try:
                    # Render page as image
                    pix = page.get_pixmap()
                    img_data = pix.tobytes("png")
                    img = Image.open(io.BytesIO(img_data))
                    
                    # OCR fallback
                    ocr_text = pytesseract.image_to_string(img)
                    page_text = ocr_text if ocr_text.strip() else page_text
                except:
                    pass  # Keep original text if OCR fails
            
            text += f"\n--- Page {page_num + 1} ---\n"
            text += page_text
        
        doc.close()
    except Exception as e:
        raise ValueError(f"Error reading PDF {file_path}: {e}")
    return text


def load_txt(file_path: str) -> str:
    """Load text from .txt file."""
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()
    except Exception as e:
        raise ValueError(f"Error reading TXT {file_path}: {e}")


def load_markdown(file_path: str) -> str:
    """Load text from .md file."""
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            return file.read()
    except Exception as e:
        raise ValueError(f"Error reading Markdown {file_path}: {e}")


def load_document(file_path: str) -> Dict:
    """Load document based on file extension."""
    path = Path(file_path)
    file_ext = path.suffix.lower()
    file_name = path.name
    
    if file_ext == ".pdf":
        text = load_pdf(file_path)
    elif file_ext == ".txt":
        text = load_txt(file_path)
    elif file_ext in [".md", ".markdown"]:
        text = load_markdown(file_path)
    else:
        raise ValueError(f"Unsupported file format: {file_ext}")
    
    return {
        "text": text,
        "file_name": file_name,
        "file_path": file_path,
        "file_type": file_ext[1:]  # Remove the dot
    }


def load_documents_from_directory(directory: str) -> List[Dict]:
    """Load all supported documents from a directory."""
    documents = []
    supported_extensions = {".pdf", ".txt", ".md", ".markdown"}
    
    for file_path in Path(directory).rglob("*"):
        if file_path.suffix.lower() in supported_extensions:
            try:
                doc = load_document(str(file_path))
                documents.append(doc)
            except Exception as e:
                print(f"Error loading {file_path}: {e}")
    
    return documents


def create_langchain_documents(documents: List[Dict]) -> List[Document]:
    """Convert document dicts to LangChain Document objects."""
    langchain_docs = []
    
    for doc in documents:
        # Split by pages if PDF (rough approximation)
        if doc["file_type"] == "pdf":
            pages = doc["text"].split("--- Page")
            for i, page_text in enumerate(pages):
                if page_text.strip():
                    page_num = i + 1 if i > 0 else 1
                    langchain_docs.append(Document(
                        page_content=page_text.strip(),
                        metadata={
                            "document_name": doc["file_name"],
                            "document_id": f"{doc['file_name']}_{page_num}",
                            "page_number": page_num,
                            "file_type": doc["file_type"],
                            "upload_timestamp": datetime.utcnow().isoformat()
                        }
                    ))
        else:
            # For TXT and MD, treat as single document
            langchain_docs.append(Document(
                page_content=doc["text"],
                metadata={
                    "document_name": doc["file_name"],
                    "document_id": doc["file_name"],
                    "page_number": 1,
                    "file_type": doc["file_type"],
                    "upload_timestamp": datetime.utcnow().isoformat()
                }
            ))
    
    return langchain_docs
