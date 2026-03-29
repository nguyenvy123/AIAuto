// frontend/src/pages/TestCases.tsx
import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { TestCase } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  pending_review: "bg-yellow-100 text-yellow-800",
  approved: "bg-green-100 text-green-800",
  rejected: "bg-red-100 text-red-800",
};

export function TestCases() {
  const qc = useQueryClient();
  const [filter, setFilter] = useState("all");
  const [editing, setEditing] = useState<string | null>(null);
  const [editExpected, setEditExpected] = useState("");

  const { data: testcases = [] } = useQuery<TestCase[]>({
    queryKey: ["testcases", filter],
    queryFn: () => api.get("/testcases", { params: filter !== "all" ? { status: filter } : {} }).then(r => r.data),
  });

  const updateMut = useMutation({
    mutationFn: ({ id, body }: { id: string; body: object }) =>
      api.patch(`/testcases/${id}`, body).then(r => r.data),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["testcases"] }),
  });

  function approve(id: string) { updateMut.mutate({ id, body: { status: "approved" } }); }
  function reject(id: string) { updateMut.mutate({ id, body: { status: "rejected" } }); }
  function saveEdit(id: string) {
    updateMut.mutate({ id, body: { expected: editExpected, status: "approved" } });
    setEditing(null);
  }

  const FILTERS = ["all", "pending_review", "approved", "rejected"];

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Test Cases</h1>
      <div className="flex gap-2 mb-4">
        {FILTERS.map(f => (
          <button key={f} onClick={() => setFilter(f)}
            className={`px-3 py-1 rounded text-sm ${filter === f ? "bg-blue-600 text-white" : "bg-gray-200"}`}>
            {f}
          </button>
        ))}
      </div>
      {testcases.length === 0 && <p className="text-gray-400">No test cases found.</p>}
      <div className="space-y-2">
        {testcases.map(tc => (
          <div key={tc.id} className="border rounded p-3 bg-white">
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-mono text-xs text-gray-500">{tc.id}</span>
                  <span className={`text-xs px-1 rounded ${STATUS_COLORS[tc.status]}`}>{tc.status}</span>
                  <span className="text-xs bg-gray-100 px-1 rounded">{tc.type}</span>
                  <span className="text-xs bg-orange-100 px-1 rounded">{tc.priority}</span>
                  {tc.is_edited_by_qa && <span className="text-xs bg-purple-100 text-purple-700 px-1 rounded">Edited by QA</span>}
                </div>
                <p className="font-medium text-sm">{tc.title}</p>
                {editing === tc.id ? (
                  <div className="mt-2">
                    <textarea value={editExpected} onChange={e => setEditExpected(e.target.value)}
                      className="w-full border rounded p-1 text-sm" rows={2} />
                    <div className="flex gap-2 mt-1">
                      <button onClick={() => saveEdit(tc.id)} className="text-xs bg-green-600 text-white px-2 py-1 rounded">Save & Approve</button>
                      <button onClick={() => setEditing(null)} className="text-xs bg-gray-300 px-2 py-1 rounded">Cancel</button>
                    </div>
                  </div>
                ) : (
                  <p className="text-xs text-gray-500 mt-1">Expected: {tc.expected}</p>
                )}
              </div>
              <div className="flex gap-1 shrink-0">
                <button onClick={() => approve(tc.id)}
                  className="text-xs bg-green-500 text-white px-2 py-1 rounded hover:bg-green-600">✓</button>
                <button onClick={() => { setEditing(tc.id); setEditExpected(tc.expected); }}
                  className="text-xs bg-blue-500 text-white px-2 py-1 rounded hover:bg-blue-600">Edit</button>
                <button onClick={() => reject(tc.id)}
                  className="text-xs bg-red-500 text-white px-2 py-1 rounded hover:bg-red-600">✗</button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
