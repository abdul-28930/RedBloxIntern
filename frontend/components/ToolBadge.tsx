/** Tool badge component to display which tool was used */

interface ToolBadgeProps {
  tool: string | null;
}

export default function ToolBadge({ tool }: ToolBadgeProps) {
  if (!tool) {
    return null;
  }

  const toolLabels: Record<string, { label: string; emoji: string; color: string }> = {
    document_retriever: { label: "Document", emoji: "📄", color: "bg-blue-100 text-blue-800" },
    wikipedia: { label: "Wikipedia", emoji: "📖", color: "bg-green-100 text-green-800" },
    stock_market: { label: "Stock Market", emoji: "📊", color: "bg-yellow-100 text-yellow-800" },
  };

  const toolInfo = toolLabels[tool] || { label: tool, emoji: "🔧", color: "bg-gray-100 text-gray-800" };

  return (
    <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${toolInfo.color}`}>
      <span className="mr-1">{toolInfo.emoji}</span>
      {toolInfo.label}
    </span>
  );
}
