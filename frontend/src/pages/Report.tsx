// frontend/src/pages/Report.tsx
import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { TestResult } from "@/lib/api";

export function Report() {
  const [summaries, setSummaries] = useState<Record<string, string>>({});
  const [submitted, setSubmitted] = useState<Record<string, { key: string; url: string }>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});

  const { data: results = [] } = useQuery<TestResult[]>({
    queryKey: ["results"],
    queryFn: () => api.get("/results").then(r => r.data),
  });

  const failed = results.filter(r => r.status === "fail" || r.status === "error");

  const submitMut = useMutation({
    mutationFn: ({ result_id, summary }: { result_id: string; summary: string }) =>
      api.post("/jira/submit", { result_id, summary }).then(r => r.data),
    onSuccess: (data, vars) => {
      setSubmitted(s => ({ ...s, [vars.result_id]: data }));
      setErrors(e => { const n = { ...e }; delete n[vars.result_id]; return n; });
    },
    onError: (e: any, vars) => {
      setErrors(err => ({ ...err, [vars.result_id]: e.response?.data?.detail || "Submit failed" }));
    },
  });

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Bug Report</h1>
      {failed.length === 0 && <p className="text-gray-400">No failed tests to report.</p>}
      <div className="space-y-3">
        {failed.map(r => (
          <div key={r.id} className="border rounded p-3 bg-white">
            <div className="flex items-center gap-2 mb-2">
              <span className={`text-xs px-1 rounded ${r.status === "fail" ? "bg-red-100 text-red-800" : "bg-orange-100 text-orange-800"}`}>
                {r.status}
              </span>
              <span className="font-mono text-sm">{r.test_case_id}</span>
            </div>
            {r.actual_result && <p className="text-xs text-gray-500 mb-2">{r.actual_result}</p>}
            <input
              value={summaries[r.id] ?? `[AUTO] ${r.test_case_id} - ${r.status}`}
              onChange={e => setSummaries(s => ({ ...s, [r.id]: e.target.value }))}
              className="w-full border rounded px-2 py-1 text-sm mb-2"
              placeholder="Jira ticket summary..."
            />
            {submitted[r.id] ? (
              <a href={submitted[r.id].url} target="_blank" rel="noreferrer"
                className="text-blue-600 text-sm hover:underline">
                ✓ {submitted[r.id].key} — View in Jira
              </a>
            ) : (
              <>
                <button onClick={() => submitMut.mutate({ result_id: r.id, summary: summaries[r.id] || "" })}
                  disabled={submitMut.isPending}
                  className="bg-blue-600 text-white px-3 py-1 rounded text-sm disabled:opacity-50">
                  Submit to Jira
                </button>
                {errors[r.id] && <p className="text-red-500 text-xs mt-1">{errors[r.id]}</p>}
              </>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
