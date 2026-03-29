// frontend/src/pages/Results.tsx
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import type { TestResult } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  pass: "bg-green-100 text-green-800",
  fail: "bg-red-100 text-red-800",
  error: "bg-orange-100 text-orange-800",
};

export function Results() {
  const [selected, setSelected] = useState<TestResult | null>(null);

  const { data: results = [] } = useQuery<TestResult[]>({
    queryKey: ["results"],
    queryFn: () => api.get("/results").then(r => r.data),
  });

  return (
    <div>
      <h1 className="text-2xl font-bold mb-4">Test Results</h1>
      <div className="flex gap-4">
        <div className="flex-1 space-y-1">
          {results.length === 0 && <p className="text-gray-400">No results yet. Run a test first.</p>}
          {results.map(r => (
            <div key={r.id} onClick={() => setSelected(r)}
              className={`border rounded p-2 cursor-pointer hover:bg-gray-50 flex items-center gap-2 ${selected?.id === r.id ? "ring-2 ring-blue-400" : ""}`}>
              <span className={`text-xs px-1 rounded ${STATUS_COLORS[r.status]}`}>{r.status}</span>
              <span className="text-sm font-mono">{r.test_case_id}</span>
              {r.actual_result && <span className="text-xs text-gray-500 truncate">{r.actual_result}</span>}
            </div>
          ))}
        </div>
        {selected && (
          <div className="w-80 border rounded p-3 bg-white text-sm">
            <h2 className="font-semibold mb-2">{selected.test_case_id}</h2>
            <p><span className="text-gray-500">Status:</span> {selected.status}</p>
            {selected.failed_step_index != null && (
              <p><span className="text-gray-500">Failed at step:</span> {selected.failed_step_index}</p>
            )}
            {selected.actual_result && (
              <p className="mt-1"><span className="text-gray-500">Actual:</span> {selected.actual_result}</p>
            )}
            {selected.screenshot_path && (
              <img src={`/screenshots/${selected.screenshot_path.split('/').pop()}`} alt="screenshot"
                className="mt-2 border rounded max-w-full" />
            )}
          </div>
        )}
      </div>
    </div>
  );
}
