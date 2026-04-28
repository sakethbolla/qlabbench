from .base import Instrument


class MockSignalGenerator(Instrument):
    """Microwave / RF signal generator.

    SCPI subset:
      *IDN?, *RST
      :FREQ <Hz>     | :FREQ?
      :POW  <dBm>    | :POW?
      :OUTP ON|OFF   | :OUTP?
      :PULS:WIDT <s> | :PULS:WIDT?
      :PULS:STAT ON|OFF | :PULS:STAT?
    """

    name = "signal_generator"

    def __init__(self) -> None:
        self._freq_hz: float = 5.0e9
        self._power_dbm: float = -20.0
        self._output_on: bool = False
        self._pulse_width_s: float = 50e-9
        self._pulse_on: bool = False

    @property
    def freq_hz(self) -> float: return self._freq_hz
    @property
    def power_dbm(self) -> float: return self._power_dbm
    @property
    def pulse_width_s(self) -> float: return self._pulse_width_s
    @property
    def output_on(self) -> bool: return self._output_on

    def write(self, cmd: str) -> None:
        cmd = cmd.strip()
        if cmd == "*RST":
            self.__init__(); return
        if cmd.startswith(":FREQ "):
            self._freq_hz = float(cmd.split()[1]); return
        if cmd.startswith(":POW "):
            self._power_dbm = float(cmd.split()[1]); return
        if cmd.startswith(":OUTP "):
            self._output_on = cmd.split()[1].upper() == "ON"; return
        if cmd.startswith(":PULS:WIDT "):
            self._pulse_width_s = float(cmd.split()[1]); return
        if cmd.startswith(":PULS:STAT "):
            self._pulse_on = cmd.split()[1].upper() == "ON"; return
        raise ValueError(f"signal_generator: unsupported write '{cmd}'")

    def query(self, cmd: str) -> str:
        cmd = cmd.strip()
        if cmd == "*IDN?":
            return "QLabBench,MockSignalGenerator,SN-0002,FW1.0"
        if cmd == ":FREQ?":  return f"{self._freq_hz:.6e}"
        if cmd == ":POW?":   return f"{self._power_dbm:.3f}"
        if cmd == ":OUTP?":  return "ON" if self._output_on else "OFF"
        if cmd == ":PULS:WIDT?": return f"{self._pulse_width_s:.6e}"
        if cmd == ":PULS:STAT?": return "ON" if self._pulse_on else "OFF"
        raise ValueError(f"signal_generator: unsupported query '{cmd}'")

    def snapshot(self) -> dict:
        return {
            "name": self.name,
            "idn": self.identify(),
            "freq_hz": self._freq_hz,
            "power_dbm": self._power_dbm,
            "output_on": self._output_on,
            "pulse_width_s": self._pulse_width_s,
            "pulse_on": self._pulse_on,
        }
