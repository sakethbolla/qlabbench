import numpy as np

from .base import Instrument


class MockVNA(Instrument):
    """2-port vector network analyzer producing S21 magnitude / phase.

    The mock models a single-pole resonator dip near `resonance_hz` with
    quality factor `q`, plus thermal noise. Useful for frequency-response
    experiments and resonator characterization.

    SCPI subset:
      *IDN?, *RST
      :SENS:FREQ:STAR <Hz>  | :SENS:FREQ:STAR?
      :SENS:FREQ:STOP <Hz>  | :SENS:FREQ:STOP?
      :SENS:SWE:POIN  <n>   | :SENS:SWE:POIN?
      :CALC:PAR:DEF S21
      :CALC:DATA? FDATA       -> "<f0>,<mag_db_0>,<f1>,<mag_db_1>, ..."
    """

    name = "vna"

    def __init__(self) -> None:
        self._f_start: float = 4.5e9
        self._f_stop: float = 5.5e9
        self._n_points: int = 401
        self._param: str = "S21"
        # Embedded "device under test" — a resonator the experiment is probing.
        self._dut_resonance_hz: float = 5.18e9
        self._dut_q: float = 8000.0
        self._dut_depth_db: float = 18.0

    def configure_dut(self, resonance_hz: float, q: float, depth_db: float) -> None:
        self._dut_resonance_hz = resonance_hz
        self._dut_q = q
        self._dut_depth_db = depth_db

    def write(self, cmd: str) -> None:
        cmd = cmd.strip()
        if cmd == "*RST":
            self.__init__(); return
        if cmd.startswith(":SENS:FREQ:STAR "):
            self._f_start = float(cmd.split()[1]); return
        if cmd.startswith(":SENS:FREQ:STOP "):
            self._f_stop = float(cmd.split()[1]); return
        if cmd.startswith(":SENS:SWE:POIN "):
            self._n_points = int(cmd.split()[1]); return
        if cmd.startswith(":CALC:PAR:DEF "):
            self._param = cmd.split()[1].upper(); return
        raise ValueError(f"vna: unsupported write '{cmd}'")

    def query(self, cmd: str) -> str:
        cmd = cmd.strip()
        if cmd == "*IDN?":
            return "QLabBench,MockVNA,SN-0003,FW1.0"
        if cmd == ":SENS:FREQ:STAR?": return f"{self._f_start:.6e}"
        if cmd == ":SENS:FREQ:STOP?": return f"{self._f_stop:.6e}"
        if cmd == ":SENS:SWE:POIN?":  return str(self._n_points)
        if cmd == ":CALC:DATA? FDATA":
            freqs = np.linspace(self._f_start, self._f_stop, self._n_points)
            mag_db = self._s21_mag_db(freqs)
            interleaved = np.empty(2 * self._n_points)
            interleaved[0::2] = freqs
            interleaved[1::2] = mag_db
            return ",".join(f"{v:.6e}" for v in interleaved)
        raise ValueError(f"vna: unsupported query '{cmd}'")

    def _s21_mag_db(self, freqs: np.ndarray) -> np.ndarray:
        f0 = self._dut_resonance_hz
        kappa = f0 / self._dut_q
        # Lorentzian transmission dip in linear power, converted to dB.
        depth_lin = 10 ** (-self._dut_depth_db / 10)
        denom = 1 + ((freqs - f0) / (kappa / 2.0)) ** 2
        s21_lin = 1.0 - (1.0 - depth_lin) / denom
        rng = np.random.default_rng()
        return 10 * np.log10(s21_lin) + rng.normal(0, 0.05, size=freqs.size)

    def snapshot(self) -> dict:
        return {
            "name": self.name,
            "idn": self.identify(),
            "f_start_hz": self._f_start,
            "f_stop_hz": self._f_stop,
            "n_points": self._n_points,
            "param": self._param,
            "dut_resonance_hz": self._dut_resonance_hz,
            "dut_q": self._dut_q,
        }
