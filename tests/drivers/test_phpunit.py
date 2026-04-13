"""Tests for the PHPUnit driver."""

from pathlib import Path
from unittest.mock import patch

import pytest

from tokensmasher.drivers.phpunit import PHPUnitDriver

FIXTURES = Path(__file__).parent.parent / "fixtures"


@pytest.fixture
def driver():
    return PHPUnitDriver()


def read(name: str) -> str:
    return (FIXTURES / name).read_text()


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------


def test_detects_phpunit_output(driver):
    assert driver.detect(read("phpunit-success-1.txt")) is True


def test_detects_phpunit_failure_output(driver):
    assert driver.detect(read("phpunit-failure-1.txt")) is True


def test_does_not_detect_non_phpunit(driver):
    assert driver.detect("Some random tool output\nNothing to see here\n") is False


# ---------------------------------------------------------------------------
# Success summaries
# ---------------------------------------------------------------------------


def test_success_summary_with_deprecations(driver):
    summary = driver.summarise(read("phpunit-success-1.txt"))
    assert summary == "OK — Tests: 22, Assertions: 62, Deprecations: 5."


def test_success_summary_with_many_issues(driver):
    summary = driver.summarise(read("phpunit-success-2.txt"))
    assert summary == (
        "OK — Tests: 5360, Assertions: 46496, Warnings: 3, Deprecations: 8, "
        "PHPUnit Deprecations: 4, Notices: 1, Skipped: 7."
    )


def test_success_exit_code(driver):
    assert driver.infer_exit_code(read("phpunit-success-1.txt")) == 0
    assert driver.infer_exit_code(read("phpunit-success-2.txt")) == 0


# ---------------------------------------------------------------------------
# Failure summaries
# ---------------------------------------------------------------------------


def test_failure_summary_starts_with_failures(driver):
    summary = driver.summarise(read("phpunit-failure-1.txt"))
    assert summary.startswith("FAILURES!")


def test_failure_summary_includes_tests_line(driver):
    summary = driver.summarise(read("phpunit-failure-1.txt"))
    assert "Tests: 22, Assertions: 62, Failures: 1, Deprecations: 5." in summary


def test_failure_summary_includes_test_name(driver):
    summary = driver.summarise(read("phpunit-failure-1.txt"))
    assert "smoke_test_password_grant" in summary


def test_failure_summary_includes_assertion_message(driver):
    summary = driver.summarise(read("phpunit-failure-1.txt"))
    assert "Failed asserting that 0 is equal to 1 or is greater than 1." in summary


def test_failure_summary_path_is_relative(driver):
    cwd = Path("/home/user/src/myapp/www.example.com")
    with patch("tokensmasher.drivers.phpunit.Path.cwd", return_value=cwd):
        summary = driver.summarise(read("phpunit-failure-1.txt"))
    assert "tests/integration/Acme/Test/Api/Controller/AccessTokenControllerTest.php:193" in summary
    assert "/home/user" not in summary


def test_failure_exit_code(driver):
    assert driver.infer_exit_code(read("phpunit-failure-1.txt")) == 1


# ---------------------------------------------------------------------------
# Complete failure (PHPUnit errors before running any tests)
# ---------------------------------------------------------------------------


def test_complete_failure_shows_error_message(driver):
    summary = driver.summarise(read("phpunit-complete-failure.txt"))
    assert 'Test file "testsu" not found' in summary


def test_complete_failure_does_not_show_phpunit_header(driver):
    summary = driver.summarise(read("phpunit-complete-failure.txt"))
    assert "Sebastian Bergmann" not in summary


def test_complete_failure_exit_code(driver):
    assert driver.infer_exit_code(read("phpunit-complete-failure.txt")) == 1
