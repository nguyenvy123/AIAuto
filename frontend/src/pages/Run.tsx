// frontend/src/pages/Run.tsx
import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { connectRunWs } from "@/lib/ws";
import type { WsMessage } from "@/lib/ws";
import { useAppStore } from "@/store";
import type { TestCase } from "@/lib/api";

export function Run() {
  const [logs, setLogs] = useState<string[]>([]);
  const [running, setRunning] = useState(false);
  const [total, setTotal] = useState(0);
  const [done, setDone] = useState(0);
  const { setActiveRunId, clearRunResults } = useAppStore();

  const { data: approved = [] } = useQuery<TestCase[]>({
    queryKey: ["testcases", "approved"],
    queryFn: () => api.get("/testcases", { params: { status: "approved" } }).then(r => r.data),
  });

  const startMut = useMutation({
    mutationFn: () => api.post("/runs", {}).then(r => r.data),
    onSuccess: (data) => {
      clearRunResults();
      setLogs([`Run started: ${data.run_id} (${data.test_case_count} cases)`]);
      setRunning(true);
      setDone(0);
      setActiveRunId(data.run_id);
      connectRunWs(data.run_id, handleWsMsg, () => setRunning(false));
    },
  });

  function handleWsMsg(msg: WsMessage) {
    if (msg.type === "start") { setTotal(msg.total); setLogs(l => [...l, `Total: ${msg.total} test cases`]); }
    else if (msg.type === "progress") setLogs(l => [...l, `[${msg.index + 1}] Running: ${msg.title}`]);
    else if (msg.type === "result") {
      setDone(d => d + 1);
      setLogs(l => [...l, `  → ${msg.status.toUpperCase()}${msg.actual_result ? ": " + msg.actual_result : ""}`]);
    }
    else if (msg.type === "done") { setRunning(false); setLogs(l => [...l, "✓ Run complete"]); }
    else if (msg.type === "error") { setRunning(false); setLogs(l => [...l, `ERROR: ${msg.message}`]); }
  }

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold mb-4">Run Tests</h1>
      <p className="text-sm text-gray-500 mb-4">{approved.length} approved test case(s) ready</p>
      <button onClick={() => startMut.mutate()} disabled={running || approved.length === 0}
        className="bg-blue-600 text-white px-4 py-2 rounded disabled:opacity-50">
        {running ? "Running..." : "Start Run"}
      </button>
      {running && total > 0 && (
        <div className="mt-3">
          <div className="w-full bg-gray-200 rounded h-2">
            <div className="bg-blue-500 h-2 rounded transition-all" style={{ width: `${(done / total) * 100}%` }} />
          </div>
          <p className="text-xs text-gray-500 mt-1">{done} / {total}</p>
        </div>
      )}
      <div className="mt-4 bg-gray-900 text-green-400 font-mono text-xs p-3 rounded h-64 overflow-auto">
        {logs.map((l, i) => <div key={i}>{l}</div>)}
        {logs.length === 0 && <span className="text-gray-600">Logs will appear here...</span>}
      </div>
    </div>
  );
}
