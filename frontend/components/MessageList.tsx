/** Message list component to display conversation */

import ToolBadge from "./ToolBadge";
import ReactMarkdown from "react-markdown";

export interface Message {
  role: "user" | "assistant";
  content: string;
  tool_used?: string | null;
  sources?: string[];
  timestamp?: string;
}

interface MessageListProps {
  messages: Message[];
}

export default function MessageList({ messages }: MessageListProps) {
  if (messages.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-gray-500">
        <p>Start a conversation by typing a message below.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {messages.map((message, index) => (
        <div
          key={index}
          className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}
        >
          <div
            className={`max-w-[80%] rounded-lg px-4 py-2 ${
              message.role === "user"
                ? "bg-blue-500 text-white"
                : "bg-gray-100 text-gray-900"
            }`}
          >
            <div className="flex items-start gap-2">
              <div className="flex-1">
                <ReactMarkdown className="prose prose-sm max-w-none">{message.content}</ReactMarkdown>
                {message.role === "assistant" && message.tool_used && (
                  <div className="mt-2">
                    <ToolBadge tool={message.tool_used} />
                  </div>
                )}
                {message.role === "assistant" && message.sources && message.sources.length > 0 && (
                  <div className="mt-2 text-xs opacity-75">
                    <span className="font-semibold">Sources:</span> {message.sources.join(", ")}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}
