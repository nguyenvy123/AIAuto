// frontend/src/pages/Upload.tsx
import { useState, useRef } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { Document } from "@/lib/api";

const DOC_TYPES = ["gdd", "test_plan", "test_spec", "config"];

export function Upload() {
  const qc = useQueryClient();
  const fileRef = useRef<HTMLInputElement>(null);
  const [docType, setDocType] = useState("gdd");
  const [error, setError] = useState("");
  const [parseSuccess, setParseSuccess] = useState<{id: string; sections: number} | null>(null);

  const { data: docs } = useQuery<Document[]>({
    queryKey: ["documents"],
    queryFn: () => api.get("/documents").then(r => r.data),
  });

  const uploadMut = useMutation({
    mutationFn: (formData: FormData) => api.post("/upload", formData).then(r => r.data),
    onSuccess: (data) => {
      setParseSuccess(data);
      setError("");
      qc.invalidateQueries({ queryKey: ["documents"] });
    },
    onError: (e: any) => setError(e.response?.data?.detail || "Upload failed"),
  });

  const generateMut = useMutation({
    mutationFn: (docId: string) => api.post(`/generate/${docId}`).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["testcases"] }),
    onError: (e: any) => setError(e.response?.data?.detail || "Generation failed"),
  });

  function handleDrop(e: React.DragEvent) {
    e.preventDefault();
    const file = e.dataTransfer.files[0];
    if (file) submitFile(file);
  }

  function submitFile(file: File) {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("doc_type", docType);
    uploadMut.mutate(fd);
  }

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold mb-4">Upload Documents</h1>

      <div className="mb-4">
        <label className="block text-sm font-medium mb-1">Document Type</label>
        <select value={docType} onChange={e => setDocType(e.target.value)}
          className="border rounded px-2 py-1">
          {DOC_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      <div onDrop={handleDrop} onDragOver={e => e.preventDefault()}
        onClick={() => fileRef.current?.click()}
        className="border-2 border-dashed rounded-lg p-12 text-center cursor-pointer hover:bg-gray-100">
        <p className="text-gray-500">Drag & drop .docx, .xlsx, or .json</p>
        <p className="text-sm text-gray-400 mt-1">or click to browse</p>
        <input ref={fileRef} type="file" accept=".docx,.xlsx,.json" className="hidden"
          onChange={e => e.target.files?.[0] && submitFile(e.target.files[0])} />
      </div>

      {uploadMut.isPending && <p className="mt-2 text-blue-600">Uploading & parsing...</p>}
      {error && <p className="mt-2 text-red-600">{error}</p>}
      {parseSuccess && (
        <div className="mt-3 p-3 bg-green-50 border border-green-200 rounded flex items-center justify-between">
          <span className="text-green-700">Parsed {parseSuccess.sections} sections</span>
          <button onClick={() => generateMut.mutate(parseSuccess.id)}
            disabled={generateMut.isPending}
            className="bg-blue-600 text-white px-3 py-1 rounded text-sm disabled:opacity-50">
            {generateMut.isPending ? "Generating..." : "Generate Test Cases"}
          </button>
        </div>
      )}
      {generateMut.isSuccess && (
        <p className="mt-2 text-green-600">Generated {generateMut.data.generated} test cases</p>
      )}

      <h2 className="text-lg font-semibold mt-8 mb-2">Uploaded Documents</h2>
      {docs?.length === 0 && <p className="text-gray-400">No documents yet.</p>}
      <ul className="space-y-1">
        {docs?.map(d => (
          <li key={d.id} className="flex items-center gap-2 text-sm">
            <span className="bg-gray-200 rounded px-1">{d.type}</span>
            <span>{d.filename}</span>
            <button onClick={() => generateMut.mutate(d.id)}
              className="ml-auto text-blue-600 hover:underline text-xs">
              Re-generate
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
