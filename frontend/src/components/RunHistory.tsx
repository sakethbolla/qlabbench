import { useEffect, useState } from "react";
import { listRuns } from "../api";
import type { RunSummary } from "../types";

interface Props {
  selected: number | null;
  onSelect: (id: number, experiment: string) => void;
  refreshKey: number;
}

export function RunHistory({ selected, onSelect, refreshKey }: Props) {
  const [runs, setRuns] = useState<RunSummary[]>([]);

  useEffect(() => {
    let active = true;
    const refresh = () => listRuns().then((r) => { if (active) setRuns(r); });
    refresh();
    const t = setInterval(refresh, 2000);
    return () => { active = false; clearInterval(t); };
  }, [refreshKey]);

  return (
    <div className="bg-bench-panel border border-bench-border rounded p-3 space-y-2 overflow-y-auto">
      <h2 className="text-bench-accent uppercase tracking-wider text-xs">History</h2>
      {runs.length === 0 && <div className="text-xs text-zinc-600">no runs yet</div>}
      {runs.map((r) => (
        <button
          key={r.id}
          onClick={() => onSelect(r.id, r.experiment)}
          className={
            "block w-full text-left text-xs border rounded p-2 " +
            (selected === r.id
              ? "border-bench-accent bg-bench-accent/10"
              : "border-bench-border hover:border-zinc-600")
          }
        >
          <div className="flex justify-between">
            <span className="font-semibold">#{r.id} {r.experiment}</span>
            <span
              className={
                r.status === "running" ? "text-bench-warn"
                : r.status === "completed" ? "text-bench-ok"
                : "text-red-400"
              }
            >
              {r.status}
            </span>
          </div>
          <div className="text-zinc-500 mt-0.5">
            {new Date(r.started_at * 1000).toLocaleTimeString()}
          </div>
        </button>
      ))}
    </div>
  );
}
