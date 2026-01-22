import "./globals.css";

export const metadata = {
  title: "LangGraph Conversational Q&A System",
  description: "AI-powered conversational system with intent-based routing",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
