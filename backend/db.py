"""SQLite-backed run history.

A "run" is one experiment execution. We persist the configuration, the
serialized instrument snapshots, and the full sample buffer as JSON so
the dashboard can re-plot or export any past run.
"""
from __future__ import annotations

import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

DB_PATH = Path(__file__).parent / "qlabbench.db"


def init() -> None:
    with _conn() as cx:
        cx.execute(
            """
            CREATE TABLE IF NOT EXISTS runs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                experiment  TEXT    NOT NULL,
                started_at  REAL    NOT NULL,
                finished_at REAL,
                status      TEXT    NOT NULL,
                params      TEXT    NOT NULL,
                instruments TEXT    NOT NULL,
                samples     TEXT    NOT NULL DEFAULT '[]'
            )
            """
        )


@contextmanager
def _conn() -> Iterator[sqlite3.Connection]:
    cx = sqlite3.connect(DB_PATH)
    cx.execute("PRAGMA journal_mode=WAL")
    cx.row_factory = sqlite3.Row
    try:
        yield cx
        cx.commit()
    finally:
        cx.close()


def create_run(experiment: str, params: dict, instruments: dict) -> int:
    with _conn() as cx:
        cur = cx.execute(
            "INSERT INTO runs (experiment, started_at, status, params, instruments) "
            "VALUES (?, ?, ?, ?, ?)",
            (experiment, time.time(), "running", json.dumps(params), json.dumps(instruments)),
        )
        return int(cur.lastrowid)


def finish_run(run_id: int, status: str, samples: list[dict]) -> None:
    with _conn() as cx:
        cx.execute(
            "UPDATE runs SET finished_at = ?, status = ?, samples = ? WHERE id = ?",
            (time.time(), status, json.dumps(samples), run_id),
        )


def list_runs(limit: int = 50) -> list[dict[str, Any]]:
    with _conn() as cx:
        rows = cx.execute(
            "SELECT id, experiment, started_at, finished_at, status FROM runs "
            "ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_run(run_id: int) -> dict[str, Any] | None:
    with _conn() as cx:
        row = cx.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if row is None:
            return None
        out = dict(row)
        out["params"] = json.loads(out["params"])
        out["instruments"] = json.loads(out["instruments"])
        out["samples"] = json.loads(out["samples"])
        return out
