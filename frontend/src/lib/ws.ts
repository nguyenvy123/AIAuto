// frontend/src/lib/ws.ts
export type WsMessage =
  | { type: "start"; total: number }
  | { type: "progress"; index: number; tc_id: string; title: string }
  | { type: "result"; tc_id: string; status: string; actual_result: string }
  | { type: "done"; run_id: string }
  | { type: "error"; message: string };

export function connectRunWs(
  runId: string,
  onMessage: (msg: WsMessage) => void,
  onClose: () => void
): WebSocket {
  const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${window.location.host}/api/ws/run/${runId}`);
  ws.onmessage = (e) => onMessage(JSON.parse(e.data));
  ws.onclose = onClose;
  return ws;
}
