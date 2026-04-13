"""Tests for the pytest driver."""

from pathlib import Path
from unittest.mock import patch

import pytest

from tokensmasher.drivers.pytest import PytestDriver

FIXTURES = Path(__file__).parent.parent / "fixtures"


@pytest.fixture
def driver():
    return PytestDriver()


def read(name: str) -> str:
    return (FIXTURES / name).read_text()


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------


def test_detects_pytest_output(driver):
    assert driver.detect(read("pytest-success-1.txt")) is True


def test_detects_pytest_failure_output(driver):
    assert driver.detect(read("pytest-failure-1.txt")) is True


def test_does_not_detect_non_pytest(driver):
    assert driver.detect("Some random tool output\nNothing to see here\n") is False


# ---------------------------------------------------------------------------
# Success summaries
# ---------------------------------------------------------------------------


def test_success_summary(driver):
    summary = driver.summarise(read("pytest-success-1.txt"))
    assert summary == "OK — 24 passed in 0.60s"


def test_success_exit_code(driver):
    assert driver.infer_exit_code(read("pytest-success-1.txt")) == 0


# ---------------------------------------------------------------------------
# Failure summaries
# ---------------------------------------------------------------------------


def test_failure_summary_starts_with_failed(driver):
    summary = driver.summarise(read("pytest-failure-1.txt"))
    assert summary.startswith("FAILED")


def test_failure_summary_includes_summary_line(driver):
    summary = driver.summarise(read("pytest-failure-1.txt"))
    assert "2 failed, 3 passed in 0.25s" in summary


def test_failure_summary_includes_test_names(driver):
    summary = driver.summarise(read("pytest-failure-1.txt"))
    assert "test_login_with_invalid_password" in summary
    assert "test_login_with_locked_account" in summary


def test_failure_summary_includes_error_message(driver):
    summary = driver.summarise(read("pytest-failure-1.txt"))
    assert "AssertionError: assert 200 == 401" in summary


def test_failure_summary_path_is_relative(driver):
    cwd = Path("/home/user/src/myproject")
    with patch("tokensmasher.drivers.pytest.Path.cwd", return_value=cwd):
        summary = driver.summarise(read("pytest-failure-1.txt"))
    assert "tests/test_auth.py:42: AssertionError" in summary
    assert "/home/user" not in summary


def test_failure_exit_code(driver):
    assert driver.infer_exit_code(read("pytest-failure-1.txt")) == 1


# ---------------------------------------------------------------------------
# Collection error summaries
# ---------------------------------------------------------------------------


def test_error_summary_starts_with_error(driver):
    summary = driver.summarise(read("pytest-error-1.txt"))
    assert summary.startswith("ERROR")


def test_error_summary_includes_error_message(driver):
    summary = driver.summarise(read("pytest-error-1.txt"))
    assert "ModuleNotFoundError: No module named 'myproject.database'" in summary


def test_error_summary_path_is_relative(driver):
    cwd = Path("/home/user/src/myproject")
    with patch("tokensmasher.drivers.pytest.Path.cwd", return_value=cwd):
        summary = driver.summarise(read("pytest-error-1.txt"))
    assert "tests/test_database.py:3" in summary
    assert "/home/user" not in summary


def test_error_exit_code(driver):
    assert driver.infer_exit_code(read("pytest-error-1.txt")) == 1
