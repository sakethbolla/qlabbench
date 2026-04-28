import { useEffect, useState } from "react";
import { getInstruments, sendCommand } from "../api";
import type { InstrumentSnapshot } from "../types";

export function InstrumentPanel() {
  const [snap, setSnap] = useState<Record<string, InstrumentSnapshot>>({});
  const [target, setTarget] = useState<string>("signal_generator");
  const [cmd, setCmd] = useState<string>(":FREQ?");
  const [reply, setReply] = useState<string>("");
  const [err, setErr] = useState<string>("");

  const refresh = () => getInstruments().then(setSnap).catch((e) => setErr(String(e)));
  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 3000);
    return () => clearInterval(t);
  }, []);

  async function run() {
    setErr("");
    try {
      const r = (await sendCommand(target, cmd)) as { response?: string; ok?: boolean };
      setReply(r.response ?? (r.ok ? "OK" : JSON.stringify(r)));
      refresh();
    } catch (e) {
      setErr(String(e));
    }
  }

  return (
    <div className="bg-bench-panel border border-bench-border rounded p-3 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-bench-accent uppercase tracking-wider text-xs">Bench</h2>
        <button onClick={refresh} className="text-xs text-zinc-400 hover:text-white">refresh</button>
      </div>

      <div className="grid grid-cols-2 gap-2 text-[11px]">
        {Object.entries(snap).map(([name, info]) => (
          <div key={name} className="border border-bench-border rounded p-2">
            <div className="font-semibold text-zinc-200">{name}</div>
            <div className="text-zinc-500 truncate">{info.idn}</div>
            {Object.entries(info)
              .filter(([k]) => !["name", "idn"].includes(k))
              .slice(0, 4)
              .map(([k, v]) => (
                <div key={k} className="text-zinc-400 truncate">
                  <span className="text-zinc-500">{k}:</span>{" "}
                  <span>{typeof v === "number" ? v.toExponential(3) : String(v)}</span>
                </div>
              ))}
          </div>
        ))}
      </div>

      <div className="space-y-1">
        <div className="text-xs text-zinc-400">SCPI console</div>
        <div className="flex gap-2">
          <select
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            className="bg-black border border-bench-border rounded px-2 py-1 text-xs"
          >
            {Object.keys(snap).map((n) => <option key={n}>{n}</option>)}
          </select>
          <input
            value={cmd}
            onChange={(e) => setCmd(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && run()}
            className="flex-1 bg-black border border-bench-border rounded px-2 py-1 text-xs"
            placeholder=":FREQ 5.18e9"
          />
          <button onClick={run} className="px-3 py-1 bg-bench-accent/20 border border-bench-accent rounded text-xs">
            send
          </button>
        </div>
        {reply && <pre className="text-xs text-bench-ok whitespace-pre-wrap">→ {reply}</pre>}
        {err && <pre className="text-xs text-bench-warn whitespace-pre-wrap">{err}</pre>}
      </div>
    </div>
  );
}
