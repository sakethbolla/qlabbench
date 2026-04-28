import type { InstrumentSnapshot, RunDetail, RunSummary } from "./types";

export async function getInstruments(): Promise<Record<string, InstrumentSnapshot>> {
  const r = await fetch("/api/instruments");
  return r.json();
}

export async function sendCommand(name: string, cmd: string): Promise<unknown> {
  const r = await fetch(`/api/instruments/${name}`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ cmd }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function startRun(experiment: string, params: Record<string, unknown>): Promise<number> {
  const r = await fetch("/api/runs", {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ experiment, params }),
  });
  if (!r.ok) throw new Error(await r.text());
  const j = await r.json();
  return j.run_id;
}

export async function listRuns(): Promise<RunSummary[]> {
  return (await fetch("/api/runs")).json();
}

export async function getRun(id: number): Promise<RunDetail> {
  return (await fetch(`/api/runs/${id}`)).json();
}

export function streamRun(
  runId: number,
  onMessage: (m: { type: string; data?: Record<string, number>; message?: string }) => void
): () => void {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/ws/runs/${runId}`);
  ws.onmessage = (ev) => onMessage(JSON.parse(ev.data));
  return () => ws.close();
}
