/** API client for FastAPI backend */

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export interface ChatRequest {
  session_id: string;
  query: string;
}

export interface ChatResponse {
  session_id: string;
  answer: string;
  tool_used: string | null;
  sources: string[];
  confidence: number;
  timestamp: string;
}

export interface DocumentIngestResponse {
  status: string;
  documents_processed: number;
  total_chunks: number;
  document_ids: string[];
}

export async function sendChatMessage(
  sessionId: string,
  query: string
): Promise<ChatResponse> {
  const response = await fetch(`${API_URL}/chat`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      session_id: sessionId,
      query: query,
    }),
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.statusText}`);
  }

  return response.json();
}

export async function uploadDocuments(
  files: File[]
): Promise<DocumentIngestResponse> {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append("files", file);
  });

  const response = await fetch(`${API_URL}/documents/ingest`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.statusText}`);
  }

  return response.json();
}

export async function resetSession(sessionId: string): Promise<void> {
  const response = await fetch(`${API_URL}/session/reset`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      session_id: sessionId,
    }),
  });

  if (!response.ok) {
    throw new Error(`API error: ${response.statusText}`);
  }
}
