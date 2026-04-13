import re
from pathlib import Path
from tokensmasher.drivers.base import BaseDriver


# Patterns for lines that carry no useful information for an agent.
# re.match() is used (matches from start), so no ^ needed.
_NOISE_PATTERNS = [
    re.compile(r"PHPUnit \d+"),
    re.compile(r"Runtime:"),
    re.compile(r"Configuration:"),
    re.compile(r"PHP (?:Deprecated|Warning|Notice):"),
    re.compile(r"PID:"),
    re.compile(r"Time:"),
    re.compile(r"[.DFEWRSINWS\s\d/%()\\-]+$"),  # progress bar (only noise chars)
]


def _is_noise(line: str) -> bool:
    return any(p.match(line) for p in _NOISE_PATTERNS)


def _make_relative(path_with_line: str) -> str:
    """Try to make a file:line path relative to cwd, falling back to the original."""
    file_path, _, line_num = path_with_line.rpartition(":")
    try:
        return f"{Path(file_path).relative_to(Path.cwd())}:{line_num}"
    except ValueError:
        return path_with_line


class PHPUnitDriver(BaseDriver):
    """Driver for PHPUnit test output."""

    @property
    def name(self) -> str:
        return "phpunit"

    def detect(self, output: str) -> bool:
        return bool(re.search(r"^PHPUnit \d+\.\d+", output, re.MULTILINE))

    def summarise(self, output: str) -> str:
        lines = output.splitlines()

        if self._is_success(output):
            return self._success_summary(lines)

        return self._failure_summary(output, lines)

    def infer_exit_code(self, output: str) -> int | None:
        return 0 if self._is_success(output) else 1

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _is_success(self, output: str) -> bool:
        return bool(re.search(r"^OK ", output, re.MULTILINE)) or bool(
            re.search(r"^OK, but there were issues!", output, re.MULTILINE)
        )

    def _success_summary(self, lines: list[str]) -> str:
        """Return a single OK summary line."""
        tests_line = next((l for l in lines if re.match(r"^Tests:", l)), None)

        if tests_line:
            return f"OK — {tests_line.strip()}"

        # Fallback: last non-empty line
        for line in reversed(lines):
            if line.strip():
                return f"OK — {line.strip()}"

        return "OK"

    def _failure_summary(self, output: str, lines: list[str]) -> str:
        """Return FAILURES! block with one stacktrace frame per failure."""
        tests_line = next((l for l in lines if re.match(r"^Tests:", l)), None)

        failure_blocks = [
            b.strip()
            for b in re.split(r"(?=^\d+\) )", output, flags=re.MULTILINE)
            if re.match(r"^\d+\) ", b.strip())
        ]

        # PHPUnit errored before running any tests (bad path, syntax error, etc.)
        if not failure_blocks and not tests_line:
            error_lines = [l.strip() for l in lines if l.strip() and not _is_noise(l.strip())]
            return "\n".join(error_lines) if error_lines else "PHPUnit error (retrieve full output for details)"

        parts: list[str] = ["FAILURES!"]
        if tests_line:
            parts.append(tests_line.strip())
        parts.append("")

        for block in failure_blocks:
            block_lines = block.splitlines()
            parts.append(block_lines[0].strip())  # "N) ClassName::methodName"

            message_lines: list[str] = []
            stacktrace_start: int | None = None

            for i, bl in enumerate(block_lines[1:], start=1):
                stripped = bl.strip()
                # Stack frames start with file path patterns like "/path/to/File.php:N"
                if re.match(r"^(/|[A-Za-z]:\\).+:\d+$", stripped) or re.match(
                    r"^.+\.php:\d+$", stripped
                ):
                    stacktrace_start = i
                    break
                if stripped:
                    message_lines.append(stripped)

            if message_lines:
                parts.append("\n".join(message_lines))

            # First stacktrace frame only, made relative to cwd
            if stacktrace_start is not None:
                parts.append(_make_relative(block_lines[stacktrace_start].strip()))

            parts.append("")

        return "\n".join(parts).rstrip()
