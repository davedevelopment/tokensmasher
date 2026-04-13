"""End-to-end CLI tests."""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def run(*args, input=None, cwd=None, env=None):
    """Run tokensmasher with the given arguments, returning the CompletedProcess."""
    base_env = {**os.environ, **(env or {})}
    return subprocess.run(
        ["tokensmasher", *args],
        input=input,
        capture_output=True,
        text=True,
        cwd=cwd,
        env=base_env,
    )


@pytest.fixture
def tmp_db(tmp_path):
    """Yield a temp DB path so tests don't touch the real store."""
    return str(tmp_path / "test.db")


# ---------------------------------------------------------------------------
# --version
# ---------------------------------------------------------------------------


def test_version_flag():
    result = run("--version")
    assert result.returncode == 0
    assert re.match(r"^tokensmasher [0-9a-f]+$", result.stdout.strip())


# ---------------------------------------------------------------------------
# Pipe mode
# ---------------------------------------------------------------------------


def test_pipe_mode_success(tmp_db):
    output = (FIXTURES / "phpunit-success-1.txt").read_text()
    result = run(input=output, env={"TOKENSMASHER_DB_PATH": tmp_db})
    assert result.returncode == 0
    lines = result.stdout.splitlines()
    assert re.match(r"^tokensmasher#[0-9a-f]{8}$", lines[0])
    assert "OK —" in result.stdout


def test_pipe_mode_failure(tmp_db):
    output = (FIXTURES / "phpunit-failure-1.txt").read_text()
    result = run(input=output, env={"TOKENSMASHER_DB_PATH": tmp_db})
    assert result.returncode == 1
    lines = result.stdout.splitlines()
    assert re.match(r"^tokensmasher#[0-9a-f]{8}$", lines[0])
    assert "FAILURES!" in result.stdout


def test_pipe_mode_id_is_not_sequential(tmp_db):
    output = (FIXTURES / "phpunit-success-1.txt").read_text()
    env = {"TOKENSMASHER_DB_PATH": tmp_db}
    r1 = run(input=output, env=env)
    r2 = run(input=output, env=env)
    id1 = r1.stdout.splitlines()[0]
    id2 = r2.stdout.splitlines()[0]
    assert id1 != id2


# ---------------------------------------------------------------------------
# Retrieval mode
# ---------------------------------------------------------------------------


def test_retrieval_returns_full_output(tmp_db):
    original = (FIXTURES / "phpunit-success-1.txt").read_text()
    env = {"TOKENSMASHER_DB_PATH": tmp_db}
    store_result = run(input=original, env=env)
    run_id = store_result.stdout.splitlines()[0].removeprefix("tokensmasher#")

    retrieve_result = run(run_id, env=env)
    assert retrieve_result.returncode == 0
    assert original.strip() in retrieve_result.stdout


def test_retrieval_unknown_id(tmp_db):
    result = run("deadbeef", env={"TOKENSMASHER_DB_PATH": tmp_db})
    assert result.returncode == 1


# ---------------------------------------------------------------------------
# Non-hex single arg falls through to runner mode
# ---------------------------------------------------------------------------


def test_non_hex_arg_is_not_retrieval():
    # "notahex" is not 8 hex chars — should be treated as a command, not retrieval
    result = run("notahex")
    # It will fail because "notahex" isn't a real command, but exit code won't be
    # the "no run found" 1 from retrieval — it'll be a subprocess error
    assert "no run found" not in result.stderr
