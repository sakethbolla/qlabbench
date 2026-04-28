"""S21 frequency response sweep on the VNA.

Measures transmission magnitude vs frequency to find a resonator dip,
then optionally fits the loaded Q. Streams point-by-point so a partial
trace appears immediately on the dashboard.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import AsyncIterator

import numpy as np
from pydantic import BaseModel, Field

from instruments import MockVNA


class FreqSweepParams(BaseModel):
    f_start_hz: float = Field(5.10e9)
    f_stop_hz: float = Field(5.25e9)
    n_points: int = Field(401, ge=11, le=4001)
    chunk_size: int = Field(20, ge=1, description="Points per streamed update")


@dataclass
class FreqPoint:
    freq_hz: float
    s21_db: float


async def frequency_sweep(vna: MockVNA, params: FreqSweepParams) -> AsyncIterator[FreqPoint]:
    vna.write(f":SENS:FREQ:STAR {params.f_start_hz}")
    vna.write(f":SENS:FREQ:STOP {params.f_stop_hz}")
    vna.write(f":SENS:SWE:POIN {params.n_points}")
    vna.write(":CALC:PAR:DEF S21")

    raw = vna.query(":CALC:DATA? FDATA").split(",")
    arr = np.array([float(x) for x in raw])
    freqs = arr[0::2]
    mags = arr[1::2]

    for i in range(0, len(freqs), params.chunk_size):
        for f, m in zip(freqs[i : i + params.chunk_size], mags[i : i + params.chunk_size]):
            yield FreqPoint(freq_hz=float(f), s21_db=float(m))
        await asyncio.sleep(0.02)
