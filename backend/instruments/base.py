from abc import ABC, abstractmethod
from typing import Any


class Instrument(ABC):
    """Common interface for any benchtop instrument.

    Mirrors the surface a PyVISA `Resource` exposes so that mock devices
    and real hardware are interchangeable from the experiment code's
    point of view.
    """

    name: str = "instrument"

    @abstractmethod
    def query(self, cmd: str) -> str: ...

    @abstractmethod
    def write(self, cmd: str) -> None: ...

    def identify(self) -> str:
        return self.query("*IDN?")

    def reset(self) -> None:
        self.write("*RST")

    def snapshot(self) -> dict[str, Any]:
        """Return a serializable dump of the current settings, for logging."""
        return {"name": self.name, "idn": self.identify()}
