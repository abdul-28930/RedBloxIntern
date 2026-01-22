# LangGraph Conversational Q&A System

A LangGraph-based conversational AI system with intent-based tool routing, supporting document-based RAG, general knowledge queries, and stock market data.

## Features

- **Intent-Based Routing**: Automatically classifies queries into DOCUMENT_QA, GENERAL_KNOWLEDGE, STOCK_MARKET, or UNKNOWN
- **RAG (Retrieval-Augmented Generation)**: Document-based Q&A using Chroma vector database
- **Wikipedia Integration**: General knowledge queries via Wikipedia API
- **Stock Market Data**: Real-time or mocked stock price information
- **Session Memory**: Persistent conversation history with SQLite
- **FastAPI Backend**: RESTful API endpoints
- **Next.js Frontend**: Modern chat UI with tool indicators

## Tech Stack

- **Backend**: FastAPI (Python)
- **Frontend**: Next.js (TypeScript)
- **LLM**: OpenAI GPT-4o-mini
- **Embeddings**: OpenAI text-embedding-3-small
- **Vector DB**: Chroma
- **Database**: SQLite
- **Orchestration**: LangGraph

## Setup Instructions

### Prerequisites

- Python 3.9+
- Node.js 18+
- OpenAI API key

### Backend Setup

1. Navigate to backend directory:
```bash
cd backend
```

2. Create virtual environment:
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` file:
```bash
# Copy the example (or create manually)
# Edit .env and add your OPENAI_API_KEY
```

Create `backend/.env` with:
```env
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4o-mini
EMBEDDING_MODEL=text-embedding-3-small
DATABASE_URL=sqlite:///./sessions.db
CHROMA_PERSIST_DIR=./chroma_db
USE_REAL_STOCK_API=false
```

5. Initialize database:
```bash
python -c "from db.database import init_db; init_db()"
```

6. Run the server:
```bash
uvicorn main:app --reload
```

Backend will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Create `.env.local` file:
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

4. Run the development server:
```bash
npm run dev
```

Frontend will be available at `http://localhost:3000`

## Testing the System

1. **Upload Documents** (via API or frontend):
   - Use `POST /documents/ingest` with PDF/TXT/MD files
   - Or integrate file upload in frontend

2. **Test Different Intent Types**:
   - **Document QA**: "What does the document say about X?"
   - **General Knowledge**: "Who is Alan Turing?"
   - **Stock Market**: "What is the price of Apple stock?"
   - **Unknown**: "Hello, how are you?"

## API Endpoints

### POST `/chat`
Send a chat message and get a response.

**Request:**
```json
{
  "session_id": "user_123_sess_1",
  "query": "What is the stock price of Apple?"
}
```

**Response:**
```json
{
  "session_id": "user_123_sess_1",
  "answer": "Apple (AAPL) is currently trading at $225.50, up 1.05% today.",
  "tool_used": "stock_market",
  "sources": ["STOCK_API"],
  "confidence": 0.95,
  "timestamp": "2025-01-15T14:35:00Z"
}
```

### POST `/documents/ingest`
Upload and index documents for RAG.

**Request:** Multipart form data with files (PDF, TXT, MD)

**Response:**
```json
{
  "status": "success",
  "documents_processed": 3,
  "total_chunks": 45,
  "document_ids": ["doc_1", "doc_2", "doc_3"]
}
```

### POST `/session/reset`
Clear conversation memory for a session.

**Request:**
```json
{
  "session_id": "user_123_sess_1"
}
```

## Project Structure

```
project/
├── backend/
│   ├── main.py                 # FastAPI entry point
│   ├── config.py               # Configuration
│   ├── langgraph_agent/        # LangGraph implementation
│   ├── tools/                  # External tools (RAG, Wikipedia, Stock)
│   ├── rag/                    # Document ingestion pipeline
│   ├── memory/                 # Session memory management
│   ├── api/                    # API routes and schemas
│   └── db/                     # Database models
├── frontend/                   # Next.js frontend
└── IMPLEMENTATION_GUIDE.md     # Detailed implementation guide
```

## Development

See `IMPLEMENTATION_GUIDE.md` for detailed phase-by-phase implementation instructions.

## License

MIT
