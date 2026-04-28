import numpy as np

from .base import Instrument


class MockOscilloscope(Instrument):
    """4-channel digital storage oscilloscope.

    Implements a SCPI-style subset:
      *IDN?, *RST
      :ACQ:RATE <Hz> | :ACQ:RATE?
      :ACQ:POIN <n>  | :ACQ:POIN?
      :CHAN<n>:RANG <V> | :CHAN<n>:RANG?
      :TRIG:LEV <V>  | :TRIG:LEV?
      :MEAS:VOLT? CHAN<n>     -> mean voltage of last acquired trace
      :ACQ:DATA? CHAN<n>      -> comma-separated samples of last trace
    """

    name = "oscilloscope"

    def __init__(self) -> None:
        self._sample_rate_hz: float = 200e6
        self._n_points: int = 4096
        self._range_v: dict[int, float] = {1: 1.0, 2: 1.0, 3: 1.0, 4: 1.0}
        self._trigger_level_v: float = 0.0
        self._last_trace: dict[int, np.ndarray] = {}
        self._injected_signal: dict[int, np.ndarray] | None = None

    def inject_trace(self, channel: int, samples: np.ndarray) -> None:
        """Used by experiment code to push a synthetic measurement onto a channel.

        On real hardware this is what the AFE+ADC produces; here we let the
        experiment specify the underlying signal so downstream :MEAS commands
        return physically meaningful values.
        """
        if self._injected_signal is None:
            self._injected_signal = {}
        self._injected_signal[channel] = samples.astype(float)

    def write(self, cmd: str) -> None:
        cmd = cmd.strip()
        if cmd == "*RST":
            self.__init__()
            return
        if cmd.startswith(":ACQ:RATE "):
            self._sample_rate_hz = float(cmd.split()[1])
            return
        if cmd.startswith(":ACQ:POIN "):
            self._n_points = int(cmd.split()[1])
            return
        if cmd.startswith(":TRIG:LEV "):
            self._trigger_level_v = float(cmd.split()[1])
            return
        if cmd.startswith(":CHAN") and ":RANG" in cmd:
            head, value = cmd.split()
            ch = int(head[5])
            self._range_v[ch] = float(value)
            return
        raise ValueError(f"oscilloscope: unsupported write '{cmd}'")

    def query(self, cmd: str) -> str:
        cmd = cmd.strip()
        if cmd == "*IDN?":
            return "QLabBench,MockOscilloscope,SN-0001,FW1.0"
        if cmd == ":ACQ:RATE?":
            return f"{self._sample_rate_hz:.6e}"
        if cmd == ":ACQ:POIN?":
            return str(self._n_points)
        if cmd == ":TRIG:LEV?":
            return f"{self._trigger_level_v:.6f}"
        if cmd.startswith(":CHAN") and cmd.endswith(":RANG?"):
            ch = int(cmd[5])
            return f"{self._range_v[ch]:.6f}"
        if cmd.startswith(":MEAS:VOLT? CHAN"):
            ch = int(cmd[-1])
            trace = self._acquire(ch)
            return f"{float(np.mean(trace)):.9f}"
        if cmd.startswith(":ACQ:DATA? CHAN"):
            ch = int(cmd[-1])
            trace = self._acquire(ch)
            return ",".join(f"{v:.6f}" for v in trace)
        raise ValueError(f"oscilloscope: unsupported query '{cmd}'")

    def _acquire(self, channel: int) -> np.ndarray:
        if self._injected_signal and channel in self._injected_signal:
            sig = self._injected_signal[channel]
            if sig.size != self._n_points:
                xp = np.linspace(0, 1, sig.size)
                xq = np.linspace(0, 1, self._n_points)
                sig = np.interp(xq, xp, sig)
        else:
            t = np.arange(self._n_points) / self._sample_rate_hz
            sig = 0.05 * np.sin(2 * np.pi * 1e6 * t)
        noise = np.random.default_rng().normal(0, 0.003, size=self._n_points)
        trace = np.clip(sig + noise, -self._range_v[channel], self._range_v[channel])
        self._last_trace[channel] = trace
        return trace

    def snapshot(self) -> dict:
        return {
            "name": self.name,
            "idn": self.identify(),
            "sample_rate_hz": self._sample_rate_hz,
            "n_points": self._n_points,
            "range_v": dict(self._range_v),
            "trigger_level_v": self._trigger_level_v,
        }
