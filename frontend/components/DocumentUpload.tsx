"use client";

import { useState } from "react";
import { uploadDocuments } from "../lib/api";

export default function DocumentUpload() {
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFiles(Array.from(e.target.files));
      setMessage(null);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files) {
      setFiles(Array.from(e.dataTransfer.files));
      setMessage(null);
    }
  };

  const handleUpload = async () => {
    if (files.length === 0) return;

    setUploading(true);
    setMessage(null);

    try {
      const result = await uploadDocuments(files);
      setMessage({
        type: "success",
        text: `Successfully uploaded ${result.documents_processed} document(s) with ${result.total_chunks} chunks.`,
      });
      setFiles([]);
    } catch (error) {
      setMessage({
        type: "error",
        text: `Upload failed: ${error instanceof Error ? error.message : "Unknown error"}`,
      });
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4">
      <h3 className="text-lg font-semibold mb-3">Upload Documents</h3>
      
      <div
        onDrop={handleDrop}
        onDragOver={(e) => e.preventDefault()}
        className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center cursor-pointer hover:border-blue-500 transition"
      >
        <input
          type="file"
          multiple
          accept=".pdf,.txt,.md,.markdown"
          onChange={handleFileSelect}
          className="hidden"
          id="file-upload"
        />
        <label htmlFor="file-upload" className="cursor-pointer">
          <p className="text-gray-600">Drag & drop files here or click to select</p>
          <p className="text-sm text-gray-500 mt-2">Supports: PDF, TXT, MD</p>
        </label>
      </div>

      {files.length > 0 && (
        <div className="mt-4">
          <p className="text-sm font-medium mb-2">Selected files:</p>
          <ul className="list-disc list-inside text-sm text-gray-600">
            {files.map((file, idx) => (
              <li key={idx}>{file.name}</li>
            ))}
          </ul>
          <button
            onClick={handleUpload}
            disabled={uploading}
            className="mt-3 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50"
          >
            {uploading ? "Uploading..." : "Upload Documents"}
          </button>
        </div>
      )}

      {message && (
        <div
          className={`mt-4 p-3 rounded ${
            message.type === "success" ? "bg-green-100 text-green-800" : "bg-red-100 text-red-800"
          }`}
        >
          {message.text}
        </div>
      )}
    </div>
  );
}
