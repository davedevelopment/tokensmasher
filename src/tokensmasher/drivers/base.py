from abc import ABC, abstractmethod


class BaseDriver(ABC):
    """Abstract base class for output drivers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Short driver identifier stored in the database."""

    @abstractmethod
    def detect(self, output: str) -> bool:
        """Return True if this driver recognises the output."""

    @abstractmethod
    def summarise(self, output: str) -> str:
        """Return a compact summary of the output."""

    @abstractmethod
    def infer_exit_code(self, output: str) -> int | None:
        """Infer the exit code from the output, or None if unknown."""
