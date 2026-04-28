"""QLabBench backend.

Wires the mock instruments into a FastAPI app. Three surfaces:

  GET  /api/instruments           snapshot of every instrument's settings
  POST /api/instruments/{name}    raw SCPI write/query for the dashboard
  GET  /api/experiments           registered experiment ids and their schemas
  POST /api/runs                  start a run; returns {run_id}
  GET  /api/runs                  list recent runs (history sidebar)
  GET  /api/runs/{id}             full run including samples
  WS   /ws/runs/{run_id}          live sample stream for an active run
"""
from __future__ import annotations

import asyncio
import dataclasses
import json
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import db
from experiments import EXPERIMENTS
from instruments import (
    MockOscilloscope,
    MockSignalGenerator,
    MockSpectrumAnalyzer,
    MockVNA,
)


# Single in-process bench. In a multi-user version this would be a
# per-session registry behind an auth layer.
BENCH: dict[str, Any] = {}

# In-memory queues so the WebSocket can stream samples as the runner produces them.
RUN_QUEUES: dict[int, asyncio.Queue] = {}
RUN_BUFFERS: dict[int, list[dict]] = {}


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init()
    BENCH["oscilloscope"] = MockOscilloscope()
    BENCH["signal_generator"] = MockSignalGenerator()
    BENCH["vna"] = MockVNA()
    BENCH["spectrum_analyzer"] = MockSpectrumAnalyzer()
    yield


app = FastAPI(title="QLabBench", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RawCommand(BaseModel):
    cmd: str


class StartRunRequest(BaseModel):
    experiment: str
    params: dict[str, Any] = {}


@app.get("/api/instruments")
def list_instruments() -> dict[str, Any]:
    return {name: inst.snapshot() for name, inst in BENCH.items()}


@app.post("/api/instruments/{name}")
def instrument_command(name: str, body: RawCommand) -> dict[str, Any]:
    if name not in BENCH:
        raise HTTPException(404, f"unknown instrument '{name}'")
    inst = BENCH[name]
    cmd = body.cmd.strip()
    if cmd.endswith("?"):
        return {"response": inst.query(cmd)}
    inst.write(cmd)
    return {"ok": True, "snapshot": inst.snapshot()}


@app.get("/api/experiments")
def list_experiments() -> dict[str, Any]:
    out = {}
    for name, (_fn, params_cls) in EXPERIMENTS.items():
        out[name] = {"params_schema": params_cls.model_json_schema()}
    return out


@app.post("/api/runs")
async def start_run(req: StartRunRequest) -> dict[str, int]:
    if req.experiment not in EXPERIMENTS:
        raise HTTPException(400, f"unknown experiment '{req.experiment}'")
    fn, params_cls = EXPERIMENTS[req.experiment]
    try:
        params = params_cls(**req.params)
    except Exception as e:
        raise HTTPException(422, f"invalid params: {e}") from e

    snapshot = {name: inst.snapshot() for name, inst in BENCH.items()}
    run_id = db.create_run(req.experiment, params.model_dump(), snapshot)
    RUN_QUEUES[run_id] = asyncio.Queue()
    RUN_BUFFERS[run_id] = []

    asyncio.create_task(_drive_run(run_id, req.experiment, fn, params))
    return {"run_id": run_id}


async def _drive_run(run_id: int, experiment: str, fn, params) -> None:
    q = RUN_QUEUES[run_id]
    buf = RUN_BUFFERS[run_id]
    try:
        if experiment == "frequency_sweep":
            agen = fn(BENCH["vna"], params)
        else:
            agen = fn(BENCH["signal_generator"], BENCH["oscilloscope"], params)
        async for point in agen:
            sample = dataclasses.asdict(point) if dataclasses.is_dataclass(point) else dict(point)
            buf.append(sample)
            await q.put({"type": "sample", "data": sample})
        await q.put({"type": "done"})
        db.finish_run(run_id, "completed", buf)
    except Exception as e:
        await q.put({"type": "error", "message": str(e)})
        db.finish_run(run_id, "failed", buf)
    finally:
        await q.put(None)


@app.get("/api/runs")
def runs_list() -> list[dict]:
    return db.list_runs()


@app.get("/api/runs/{run_id}")
def run_detail(run_id: int) -> dict:
    row = db.get_run(run_id)
    if row is None:
        raise HTTPException(404, "run not found")
    return row


@app.websocket("/ws/runs/{run_id}")
async def run_ws(ws: WebSocket, run_id: int) -> None:
    await ws.accept()
    if run_id not in RUN_QUEUES:
        await ws.send_text(json.dumps({"type": "error", "message": "unknown run"}))
        await ws.close()
        return
    q = RUN_QUEUES[run_id]
    try:
        # Replay anything already buffered so a late-connecting client catches up.
        for prior in list(RUN_BUFFERS.get(run_id, [])):
            await ws.send_text(json.dumps({"type": "sample", "data": prior}))
        while True:
            msg = await q.get()
            if msg is None:
                break
            await ws.send_text(json.dumps(msg))
            if msg.get("type") in {"done", "error"}:
                break
    except WebSocketDisconnect:
        pass
    finally:
        await ws.close()
