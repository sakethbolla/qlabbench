"""Rabi pulse-length sweep.

Drives the qubit at its transition frequency for a varying pulse width and
records excited-state population. The result is a sinusoid in pulse width
whose period gives the Rabi frequency — used in calibration to find the
pulse length that performs a pi-rotation.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import AsyncIterator

import numpy as np
from pydantic import BaseModel, Field

from instruments import MockOscilloscope, MockSignalGenerator


class RabiParams(BaseModel):
    drive_freq_hz: float = Field(5.18e9, description="Qubit transition frequency")
    drive_power_dbm: float = Field(-10.0)
    pulse_min_s: float = Field(0.0)
    pulse_max_s: float = Field(200e-9)
    n_points: int = Field(41, ge=3, le=400)
    averages: int = Field(64, ge=1, le=2048)
    rabi_freq_hz: float = Field(50e6, description="Underlying Rabi rate of the simulated qubit")
    t2_star_s: float = Field(2e-6, description="Coherence time used to envelope the oscillation")


@dataclass
class RabiPoint:
    pulse_s: float
    population: float


async def rabi_sweep(
    sg: MockSignalGenerator,
    scope: MockOscilloscope,
    params: RabiParams,
) -> AsyncIterator[RabiPoint]:
    sg.write(f":FREQ {params.drive_freq_hz}")
    sg.write(f":POW {params.drive_power_dbm}")
    sg.write(":OUTP ON")
    sg.write(":PULS:STAT ON")

    rng = np.random.default_rng()
    pulses = np.linspace(params.pulse_min_s, params.pulse_max_s, params.n_points)
    for tau in pulses:
        sg.write(f":PULS:WIDT {tau}")
        # Underlying physics: P_e = (1 - cos(Omega * tau) * exp(-tau / T2*)) / 2
        envelope = np.exp(-tau / params.t2_star_s)
        p_e = 0.5 * (1.0 - np.cos(2 * np.pi * params.rabi_freq_hz * tau) * envelope)
        # Shot noise from the averaged readout.
        noise = rng.normal(0, 1.0 / np.sqrt(params.averages))
        sample = float(np.clip(p_e + noise, 0.0, 1.0))

        # Push a synthetic readout pulse onto the scope so :MEAS:VOLT? has data.
        n = 1024
        readout = np.full(n, 0.5 * sample - 0.25)
        scope.inject_trace(channel=1, samples=readout)

        yield RabiPoint(pulse_s=float(tau), population=sample)
        await asyncio.sleep(0.04)

    sg.write(":OUTP OFF")
