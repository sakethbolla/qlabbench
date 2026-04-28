# QLabBench

A full-stack web dashboard for automating quantum measurement workflows on simulated lab instruments.

QLabBench gives you a realistic environment to prototype measurement automation — driving an oscilloscope, RF source, vector network analyzer, and spectrum analyzer over a SCPI-style interface — without needing physical hardware on the bench. Experiments run on the backend, stream live data over WebSockets, and persist run history in SQLite for later inspection.

## Why

Real cryogenic + RF measurement stacks are expensive, shared, and frequently offline. A common bottleneck for student researchers is *not* writing the science — it is wiring up reliable instrument drivers, sweep loops, error handling, and a UI to actually launch and monitor experiments. QLabBench is a sandbox for building that software layer end-to-end. Once you have a clean abstraction for `Instrument.query("MEAS:VOLT?")`, swapping a `MockOscilloscope` for a real Tektronix over PyVISA is a one-file change.

## Architecture

```
            ┌─────────────────┐         WebSocket          ┌──────────────────┐
            │  React + Vite   │ ◄─────  live samples  ───► │  FastAPI server  │
            │   dashboard     │                            │                  │
            │                 │ ─────  REST: start run ──► │  ExperimentRunner│
            └─────────────────┘                            └────────┬─────────┘
                                                                    │
                                                          ┌─────────┴─────────┐
                                                          │  Instrument base  │
                                                          │   (SCPI shim)     │
                                                          └─────────┬─────────┘
                                                                    │
                                       ┌───────────────┬────────────┼────────────┬───────────────┐
                                       ▼               ▼            ▼            ▼               ▼
                                  Oscilloscope   SignalGen        VNA       SpectrumAn      (real device)
                                   (mock)         (mock)        (mock)       (mock)         via PyVISA
```

- **Backend** (`backend/`): FastAPI + Pydantic. Each mock instrument exposes a `query()` / `write()` interface that mirrors a SCPI command set, so experiment code is written against the same surface you would use against real hardware.
- **Experiments** (`backend/experiments/`): Self-contained measurement routines (Rabi pulse-length sweep, T1 relaxation, S21 frequency response). Each one yields samples as it runs so the frontend can plot live.
- **Persistence** (`backend/db.py`): SQLite stores every run with its parameters, instrument config, and full sample buffer. Useful for re-plotting, comparing sweeps, and exporting to CSV.
- **Frontend** (`frontend/`): React 18 + TypeScript + Vite + Tailwind. Three panels — instrument config, experiment runner, and a live plot fed by the WebSocket stream — plus a history sidebar.

## Quick start

```bash
# backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# frontend (separate shell)
cd frontend
npm install
npm run dev    # opens http://localhost:5173
```

## Running an experiment

1. Open the dashboard, configure the signal generator (e.g. 5.2 GHz drive, -10 dBm) and oscilloscope (200 MS/s, 4096 samples).
2. Pick an experiment — `Rabi sweep` sweeps drive pulse length from 0 to 200 ns and measures excited-state population per point.
3. Click **Run**. The plot streams in as each sweep point completes; the run is saved to the local SQLite db when it finishes.
4. Open `History` to re-plot or export any prior run as JSON / CSV.

## Connecting real hardware

The mock instruments derive from `instruments/base.py:Instrument`. To connect a real device, write a small adapter that wraps PyVISA:

```python
import pyvisa
from instruments.base import Instrument

class TektronixMSO(Instrument):
    def __init__(self, resource: str):
        self._dev = pyvisa.ResourceManager().open_resource(resource)
    def query(self, cmd: str) -> str:  return self._dev.query(cmd)
    def write(self, cmd: str) -> None: self._dev.write(cmd)
```

Then register it in `main.py` in place of `MockOscilloscope`. No experiment code changes.

## Roadmap

- Calibration manager (per-instrument offset / gain corrections persisted across runs)
- Pulse sequence builder with a visual timeline
- Export to HDF5 with measurement metadata
- Optional auth + multi-user run namespacing

## License

MIT.
