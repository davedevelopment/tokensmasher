from tokensmasher.drivers.base import BaseDriver


class GenericDriver(BaseDriver):
    """Fallback driver for unrecognised output."""

    TAIL_LINES = 20

    @property
    def name(self) -> str:
        return "generic"

    def detect(self, output: str) -> bool:
        # Always matches — used as the fallback
        return True

    def summarise(self, output: str) -> str:
        lines = [l for l in output.splitlines() if l.strip()]
        tail = lines[-self.TAIL_LINES :]
        return "\n".join(tail)

    def infer_exit_code(self, output: str) -> int | None:
        return None
