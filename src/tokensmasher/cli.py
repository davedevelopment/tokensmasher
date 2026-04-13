"""
tokensmasher — compact output summaries for LLM agents.

Modes:
  Runner:    tokensmasher <command> [args...]
  Retrieval: tokensmasher <run_id>         (single integer argument)
  Pipe:      ... |& tokensmasher           (no arguments, stdin present)
"""

import re
import subprocess
import sys
from pathlib import Path
from tokensmasher import storage
from tokensmasher import gc as garbage_collector
from tokensmasher.drivers import detect_driver


def _get_version() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).parent,
    )
    if result.returncode == 0:
        return result.stdout.strip()
    return "unknown"


def _run_runner_mode(argv: list[str]) -> None:
    """Execute a command, capture output, store and summarise."""
    command_str = " ".join(argv)

    result = subprocess.run(
        argv,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    full_output = result.stdout
    real_exit_code: int = result.returncode

    driver = detect_driver(full_output)
    summary = driver.summarise(full_output)

    garbage_collector.maybe_collect()

    run_id = storage.store_run(
        driver=driver.name,
        command=command_str,
        exit_code=real_exit_code,
        full_output=full_output,
        summary=summary,
    )

    print(f"tokensmasher#{run_id}")
    print(summary)

    sys.exit(real_exit_code)


def _run_pipe_mode() -> None:
    """Read stdin, store and summarise. Exit 0 unless driver infers otherwise."""
    full_output = sys.stdin.read()

    driver = detect_driver(full_output)
    summary = driver.summarise(full_output)
    inferred_exit_code = driver.infer_exit_code(full_output)

    garbage_collector.maybe_collect()

    run_id = storage.store_run(
        driver=driver.name,
        command=None,
        exit_code=inferred_exit_code,
        full_output=full_output,
        summary=summary,
    )

    print(f"tokensmasher#{run_id}")
    print(summary)

    sys.exit(inferred_exit_code if inferred_exit_code is not None else 0)


def _run_retrieval_mode(run_id: str) -> None:
    """Dump the full stored output for a run ID."""
    row = storage.fetch_run(run_id)
    if row is None:
        print(f"tokensmasher: no run found with id {run_id}", file=sys.stderr)
        sys.exit(1)

    print(row["full_output"], end="")


def main() -> None:
    args = sys.argv[1:]

    if args == ["--version"]:
        print(f"tokensmasher {_get_version()}")
        return

    # Retrieval mode: single 8-char hex ID
    if len(args) == 1 and re.fullmatch(r"[0-9a-f]{8}", args[0]):
        _run_retrieval_mode(args[0])
        return

    # Runner mode: one or more non-integer arguments
    if args:
        _run_runner_mode(args)
        return

    # Pipe mode: no arguments — read from stdin
    if not sys.stdin.isatty():
        _run_pipe_mode()
        return

    # Nothing useful to do — print usage
    print(
        "Usage:\n"
        "  tokensmasher <command> [args...]   # runner mode\n"
        "  ... | tokensmasher                 # pipe mode\n"
        "  tokensmasher <run_id>              # retrieval mode",
        file=sys.stderr,
    )
    sys.exit(1)


if __name__ == "__main__":
    main()
