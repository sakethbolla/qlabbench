import { useState } from "react";
import { ExperimentRunner } from "./components/ExperimentRunner";
import { InstrumentPanel } from "./components/InstrumentPanel";
import { LivePlot } from "./components/LivePlot";
import { RunHistory } from "./components/RunHistory";

export default function App() {
  const [activeRun, setActiveRun] = useState<number | null>(null);
  const [activeExp, setActiveExp] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);

  function selectRun(id: number, experiment: string) {
    setActiveRun(id);
    setActiveExp(experiment);
  }

  return (
    <div className="h-screen grid grid-cols-[280px_1fr_360px] grid-rows-[44px_1fr] gap-2 p-2">
      <header className="col-span-3 flex items-center justify-between px-2">
        <div className="flex items-baseline gap-3">
          <span className="text-bench-accent font-semibold text-base">QLabBench</span>
          <span className="text-zinc-500 text-xs">measurement automation dashboard</span>
        </div>
        <span className="text-xs text-zinc-600">localhost</span>
      </header>

      <RunHistory selected={activeRun} onSelect={selectRun} refreshKey={refreshKey} />

      <main className="flex flex-col gap-2">
        <ExperimentRunner
          onStarted={(id, exp) => {
            selectRun(id, exp);
            setRefreshKey((k) => k + 1);
          }}
        />
        <LivePlot runId={activeRun} experiment={activeExp} />
      </main>

      <InstrumentPanel />
    </div>
  );
}
