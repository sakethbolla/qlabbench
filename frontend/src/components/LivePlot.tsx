import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { streamRun, getRun } from "../api";
import type { Sample } from "../types";

interface Props {
  runId: number | null;
  experiment: string | null;
}

const AXES: Record<string, { x: string; y: string; xLabel: string; yLabel: string }> = {
  rabi:             { x: "pulse_s",  y: "population", xLabel: "Pulse width (s)", yLabel: "P(|1>)" },
  t1:               { x: "delay_s",  y: "population", xLabel: "Delay (s)",       yLabel: "P(|1>)" },
  frequency_sweep:  { x: "freq_hz",  y: "s21_db",     xLabel: "Frequency (Hz)",  yLabel: "|S21| (dB)" },
};

export function LivePlot({ runId, experiment }: Props) {
  const [samples, setSamples] = useState<Sample[]>([]);
  const [status, setStatus] = useState<string>("idle");

  useEffect(() => {
    setSamples([]);
    if (!runId) return;
    setStatus("streaming");
    const close = streamRun(runId, (m) => {
      if (m.type === "sample" && m.data) {
        setSamples((prev) => [...prev, m.data!]);
      } else if (m.type === "done") {
        setStatus("done");
        getRun(runId).then((r) => setSamples(r.samples));
      } else if (m.type === "error") {
        setStatus("error: " + m.message);
      }
    });
    return () => close();
  }, [runId]);

  const axes = experiment ? AXES[experiment] : null;
  const dataMemo = useMemo(() => samples, [samples]);

  return (
    <div className="bg-bench-panel border border-bench-border rounded p-3 flex-1 flex flex-col">
      <div className="flex justify-between items-center mb-2">
        <h2 className="text-bench-accent uppercase tracking-wider text-xs">Live trace</h2>
        <span className="text-xs text-zinc-500">
          run {runId ?? "—"} · {samples.length} pts · {status}
        </span>
      </div>
      <div className="flex-1 min-h-[280px]">
        {axes ? (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={dataMemo} margin={{ top: 10, right: 16, left: 12, bottom: 24 }}>
              <CartesianGrid stroke="#1f262e" strokeDasharray="3 3" />
              <XAxis
                dataKey={axes.x}
                stroke="#6b7280"
                tickFormatter={(v) => Number(v).toExponential(2)}
                label={{ value: axes.xLabel, position: "insideBottom", offset: -8, fill: "#6b7280", fontSize: 11 }}
              />
              <YAxis
                stroke="#6b7280"
                domain={experiment === "frequency_sweep" ? ["auto", "auto"] : [0, 1]}
                label={{ value: axes.yLabel, angle: -90, position: "insideLeft", fill: "#6b7280", fontSize: 11 }}
              />
              <Tooltip
                contentStyle={{ background: "#13171c", border: "1px solid #1f262e", fontSize: 11 }}
                formatter={(v: number) => v.toExponential(4)}
              />
              <Line
                type="monotone"
                dataKey={axes.y}
                stroke="#7dd3fc"
                strokeWidth={1.5}
                dot={{ r: 2, fill: "#7dd3fc" }}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <div className="h-full flex items-center justify-center text-zinc-600 text-xs">
            Start an experiment to stream samples here.
          </div>
        )}
      </div>
    </div>
  );
}
