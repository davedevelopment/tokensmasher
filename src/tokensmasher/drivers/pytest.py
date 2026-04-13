import re
from pathlib import Path
from tokensmasher.drivers.base import BaseDriver


class PytestDriver(BaseDriver):
    """Driver for pytest output."""

    @property
    def name(self) -> str:
        return "pytest"

    def detect(self, output: str) -> bool:
        return bool(re.search(r"=+ test session starts =+", output))

    def summarise(self, output: str) -> str:
        summary_line = self._summary_line(output)

        if self._is_success(output):
            return f"OK — {summary_line}" if summary_line else "OK"

        if self._is_collection_error(output):
            return self._error_summary(output, summary_line)

        return self._failure_summary(output, summary_line)

    def infer_exit_code(self, output: str) -> int | None:
        return 0 if self._is_success(output) else 1

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _summary_line(self, output: str) -> str | None:
        """Extract the final summary text from the last ==...== line."""
        for line in reversed(output.splitlines()):
            m = re.match(r"=+ (.+?) =+\s*$", line.strip())
            if m:
                return m.group(1)
        return None

    def _is_success(self, output: str) -> bool:
        summary = self._summary_line(output)
        if not summary:
            return False
        return "passed" in summary and "failed" not in summary and "error" not in summary

    def _is_collection_error(self, output: str) -> bool:
        summary = self._summary_line(output)
        if not summary:
            return False
        return "error" in summary and "failed" not in summary

    def _failure_summary(self, output: str, summary_line: str | None) -> str:
        parts = ["FAILED"]
        if summary_line:
            parts.append(summary_line)
        parts.append("")

        failures_match = re.search(
            r"=+ FAILURES =+(.+?)(?=\n={10,}|\n!{10,}|\Z)", output, re.DOTALL
        )
        if not failures_match:
            return "\n".join(parts).rstrip()

        # Split on ___ test_name ___ separators; result alternates name/content
        blocks = re.split(r"_{3,}\s+(.+?)\s+_{3,}", failures_match.group(1))
        i = 1
        while i < len(blocks) - 1:
            test_name = blocks[i].strip()
            block_content = blocks[i + 1]
            i += 2

            e_lines = [
                re.sub(r"^E\s+", "", line).strip()
                for line in block_content.splitlines()
                if re.match(r"E\s+\S", line)
            ]
            file_ref = next(
                (line.strip() for line in block_content.splitlines()
                 if re.match(r"\S.+\.py:\d+: \w", line.strip())),
                None,
            )

            parts.append(test_name)
            if e_lines:
                parts.append(e_lines[0])
            if file_ref:
                parts.append(_make_relative(file_ref))
            parts.append("")

        return "\n".join(parts).rstrip()

    def _error_summary(self, output: str, summary_line: str | None) -> str:
        parts = ["ERROR"]
        if summary_line:
            parts.append(summary_line)
        parts.append("")

        error_match = re.search(
            r"=+ ERRORS =+(.+?)(?=\n={10,}|\n!{10,}|\Z)", output, re.DOTALL
        )
        if not error_match:
            return "\n".join(parts).rstrip()

        error_text = error_match.group(1)
        e_lines = [
            re.sub(r"^E\s+", "", line).strip()
            for line in error_text.splitlines()
            if re.match(r"E\s+\S", line)
        ]
        # Prefer a file ref that can be made relative (i.e. in the project)
        file_ref = _find_project_file_ref(error_text)

        if e_lines:
            parts.append(e_lines[-1])
        if file_ref:
            parts.append(_make_relative(file_ref))

        return "\n".join(parts).rstrip()


def _make_relative(path_with_detail: str) -> str:
    """Make the file path portion of a 'path.py:line: ...' string relative to cwd."""
    m = re.match(r"(.+\.py):(\d+)(.*)", path_with_detail)
    if not m:
        return path_with_detail
    file_path, line_num, rest = m.groups()
    try:
        return f"{Path(file_path).relative_to(Path.cwd())}:{line_num}{rest}"
    except ValueError:
        return path_with_detail


def _find_project_file_ref(text: str) -> str | None:
    """Return the first file:line reference in text that can be made relative to cwd."""
    cwd = Path.cwd()
    for line in text.splitlines():
        stripped = line.strip()
        m = re.match(r"(.+\.py):(\d+):", stripped)
        if m:
            try:
                Path(m.group(1)).relative_to(cwd)
                return stripped
            except ValueError:
                continue
    return None
