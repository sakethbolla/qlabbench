"""T1 relaxation measurement.

Apply a pi-pulse to bring the qubit to |1>, wait for a variable delay, then
read out. Population decays exponentially with time constant T1.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import AsyncIterator

import numpy as np
from pydantic import BaseModel, Field

from instruments import MockOscilloscope, MockSignalGenerator


class T1Params(BaseModel):
    drive_freq_hz: float = Field(5.18e9)
    drive_power_dbm: float = Field(-10.0)
    pi_pulse_s: float = Field(20e-9)
    delay_min_s: float = Field(0.0)
    delay_max_s: float = Field(50e-6)
    n_points: int = Field(31, ge=3, le=400)
    averages: int = Field(128, ge=1, le=4096)
    t1_s: float = Field(15e-6, description="Underlying T1 of the simulated qubit")
    p_init_excited: float = Field(0.97, ge=0.0, le=1.0)


@dataclass
class T1Point:
    delay_s: float
    population: float


async def t1_decay(
    sg: MockSignalGenerator,
    scope: MockOscilloscope,
    params: T1Params,
) -> AsyncIterator[T1Point]:
    sg.write(f":FREQ {params.drive_freq_hz}")
    sg.write(f":POW {params.drive_power_dbm}")
    sg.write(f":PULS:WIDT {params.pi_pulse_s}")
    sg.write(":PULS:STAT ON")
    sg.write(":OUTP ON")

    rng = np.random.default_rng()
    delays = np.linspace(params.delay_min_s, params.delay_max_s, params.n_points)
    for tau in delays:
        p_e = params.p_init_excited * np.exp(-tau / params.t1_s)
        noise = rng.normal(0, 1.0 / np.sqrt(params.averages))
        sample = float(np.clip(p_e + noise, 0.0, 1.0))

        readout = np.full(1024, 0.5 * sample - 0.25)
        scope.inject_trace(channel=1, samples=readout)

        yield T1Point(delay_s=float(tau), population=sample)
        await asyncio.sleep(0.04)

    sg.write(":OUTP OFF")
