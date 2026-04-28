import { useState } from "react";
import { startRun } from "../api";

const PRESETS: Record<string, { label: string; params: Record<string, unknown> }> = {
  rabi: {
    label: "Rabi sweep",
    params: {
      drive_freq_hz: 5.18e9,
      drive_power_dbm: -10,
      pulse_min_s: 0,
      pulse_max_s: 200e-9,
      n_points: 41,
      averages: 64,
      rabi_freq_hz: 50e6,
    },
  },
  t1: {
    label: "T1 decay",
    params: {
      drive_freq_hz: 5.18e9,
      pi_pulse_s: 20e-9,
      delay_min_s: 0,
      delay_max_s: 50e-6,
      n_points: 31,
      averages: 128,
      t1_s: 15e-6,
    },
  },
  frequency_sweep: {
    label: "S21 frequency sweep",
    params: {
      f_start_hz: 5.10e9,
      f_stop_hz: 5.25e9,
      n_points: 401,
      chunk_size: 20,
    },
  },
};

interface Props {
  onStarted: (runId: number, experiment: string) => void;
}

export function ExperimentRunner({ onStarted }: Props) {
  const [exp, setExp] = useState<keyof typeof PRESETS>("rabi");
  const [paramText, setParamText] = useState<string>(JSON.stringify(PRESETS.rabi.params, null, 2));
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  function pickExp(e: keyof typeof PRESETS) {
    setExp(e);
    setParamText(JSON.stringify(PRESETS[e].params, null, 2));
    setErr("");
  }

  async function run() {
    setBusy(true);
    setErr("");
    try {
      const params = JSON.parse(paramText);
      const id = await startRun(exp, params);
      onStarted(id, exp);
    } catch (e) {
      setErr(String(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="bg-bench-panel border border-bench-border rounded p-3 space-y-3">
      <h2 className="text-bench-accent uppercase tracking-wider text-xs">Experiment</h2>
      <div className="flex gap-2">
        {Object.entries(PRESETS).map(([key, info]) => (
          <button
            key={key}
            onClick={() => pickExp(key as keyof typeof PRESETS)}
            className={
              "px-3 py-1 text-xs border rounded " +
              (exp === key
                ? "bg-bench-accent/20 border-bench-accent text-white"
                : "border-bench-border text-zinc-400 hover:text-white")
            }
          >
            {info.label}
          </button>
        ))}
      </div>
      <textarea
        value={paramText}
        onChange={(e) => setParamText(e.target.value)}
        spellCheck={false}
        rows={10}
        className="w-full bg-black border border-bench-border rounded p-2 text-xs font-mono"
      />
      <div className="flex justify-between items-center">
        <button
          onClick={run}
          disabled={busy}
          className="px-4 py-1.5 bg-bench-accent text-black rounded text-xs font-semibold disabled:opacity-50"
        >
          {busy ? "starting…" : "Run"}
        </button>
        {err && <span className="text-xs text-bench-warn">{err}</span>}
      </div>
    </div>
  );
}
