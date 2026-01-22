"use client";

import { useState, useEffect } from "react";
import ChatBox from "../components/ChatBox";
import MessageList, { Message } from "../components/MessageList";
import DocumentUpload from "../components/DocumentUpload";
import { sendChatMessage } from "../lib/api";

function generateSessionId(): string {
  return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [sessionId, setSessionId] = useState<string>("");
  const [loading, setLoading] = useState(false);

  // Initialize session ID
  useEffect(() => {
    const storedSessionId = localStorage.getItem("sessionId");
    if (storedSessionId) {
      setSessionId(storedSessionId);
    } else {
      const newSessionId = generateSessionId();
      setSessionId(newSessionId);
      localStorage.setItem("sessionId", newSessionId);
    }
  }, []);

  const handleSend = async (message: string) => {
    if (!message.trim() || !sessionId) return;

    // Add user message immediately
    const userMessage: Message = {
      role: "user",
      content: message,
    };
    setMessages((prev) => [...prev, userMessage]);
    setLoading(true);

    try {
      // Send to API
      const response = await sendChatMessage(sessionId, message);

      // Add assistant response
      const assistantMessage: Message = {
        role: "assistant",
        content: response.answer,
        tool_used: response.tool_used,
        sources: response.sources,
        timestamp: response.timestamp,
      };
      setMessages((prev) => [...prev, assistantMessage]);
    } catch (error) {
      console.error("Error sending message:", error);
      const errorMessage: Message = {
        role: "assistant",
        content: "Sorry, I encountered an error. Please try again.",
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200 px-6 py-4">
        <h1 className="text-2xl font-bold text-gray-900">
          LangGraph Conversational Q&A System
        </h1>
        <p className="text-sm text-gray-600 mt-1">
          Ask questions about documents, general knowledge, or stock market data
        </p>
      </header>

      {/* Document Upload Section */}
      <section className="bg-white border-b border-gray-200 px-6 py-4">
        <DocumentUpload />
      </section>

      {/* Messages Area */}
      <main className="flex-1 overflow-y-auto px-6 py-4">
        <MessageList messages={messages} />
        {loading && (
          <div className="flex justify-start mt-4">
            <div className="bg-gray-100 rounded-lg px-4 py-2">
              <p className="text-gray-600">Thinking...</p>
            </div>
          </div>
        )}
      </main>

      {/* Chat Input */}
      <footer className="bg-white border-t border-gray-200 px-6 py-4">
        <ChatBox onSend={handleSend} disabled={loading} />
      </footer>
    </div>
  );
}
