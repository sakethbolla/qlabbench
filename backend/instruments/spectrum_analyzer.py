import numpy as np

from .base import Instrument


class MockSpectrumAnalyzer(Instrument):
    """Swept spectrum analyzer producing power-vs-frequency traces.

    SCPI subset:
      *IDN?, *RST
      :FREQ:CENT <Hz>   | :FREQ:CENT?
      :FREQ:SPAN <Hz>   | :FREQ:SPAN?
      :SWE:POIN  <n>    | :SWE:POIN?
      :TRAC:DATA? TRACE1  -> "<f0>,<dbm0>,<f1>,<dbm1>, ..."
    """

    name = "spectrum_analyzer"

    def __init__(self) -> None:
        self._f_center: float = 5.18e9
        self._f_span: float = 100e6
        self._n_points: int = 1001
        self._tone_hz: float = 5.18e9
        self._tone_dbm: float = -30.0
        self._noise_floor_dbm: float = -95.0

    def inject_tone(self, freq_hz: float, dbm: float) -> None:
        self._tone_hz = freq_hz
        self._tone_dbm = dbm

    def write(self, cmd: str) -> None:
        cmd = cmd.strip()
        if cmd == "*RST":
            self.__init__(); return
        if cmd.startswith(":FREQ:CENT "):
            self._f_center = float(cmd.split()[1]); return
        if cmd.startswith(":FREQ:SPAN "):
            self._f_span = float(cmd.split()[1]); return
        if cmd.startswith(":SWE:POIN "):
            self._n_points = int(cmd.split()[1]); return
        raise ValueError(f"spectrum_analyzer: unsupported write '{cmd}'")

    def query(self, cmd: str) -> str:
        cmd = cmd.strip()
        if cmd == "*IDN?":
            return "QLabBench,MockSpectrumAnalyzer,SN-0004,FW1.0"
        if cmd == ":FREQ:CENT?": return f"{self._f_center:.6e}"
        if cmd == ":FREQ:SPAN?": return f"{self._f_span:.6e}"
        if cmd == ":SWE:POIN?":  return str(self._n_points)
        if cmd == ":TRAC:DATA? TRACE1":
            f_lo = self._f_center - self._f_span / 2
            f_hi = self._f_center + self._f_span / 2
            freqs = np.linspace(f_lo, f_hi, self._n_points)
            rbw = self._f_span / self._n_points
            sigma = max(rbw, 1e3)
            tone_shape = self._tone_dbm + 10 * np.log10(
                np.exp(-0.5 * ((freqs - self._tone_hz) / sigma) ** 2) + 1e-12
            )
            floor = self._noise_floor_dbm + np.random.default_rng().normal(0, 0.4, size=freqs.size)
            trace_dbm = np.maximum(tone_shape, floor)
            interleaved = np.empty(2 * self._n_points)
            interleaved[0::2] = freqs
            interleaved[1::2] = trace_dbm
            return ",".join(f"{v:.6e}" for v in interleaved)
        raise ValueError(f"spectrum_analyzer: unsupported query '{cmd}'")

    def snapshot(self) -> dict:
        return {
            "name": self.name,
            "idn": self.identify(),
            "f_center_hz": self._f_center,
            "f_span_hz": self._f_span,
            "n_points": self._n_points,
        }
