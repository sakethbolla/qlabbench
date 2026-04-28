from .rabi import rabi_sweep, RabiParams
from .t1_decay import t1_decay, T1Params
from .frequency_sweep import frequency_sweep, FreqSweepParams

EXPERIMENTS = {
    "rabi": (rabi_sweep, RabiParams),
    "t1": (t1_decay, T1Params),
    "frequency_sweep": (frequency_sweep, FreqSweepParams),
}

__all__ = [
    "EXPERIMENTS",
    "rabi_sweep", "RabiParams",
    "t1_decay", "T1Params",
    "frequency_sweep", "FreqSweepParams",
]
