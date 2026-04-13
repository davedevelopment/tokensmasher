"""Tests for driver detection."""

from tokensmasher.drivers import detect_driver
from tokensmasher.drivers.generic import GenericDriver
from tokensmasher.drivers.phpunit import PHPUnitDriver
from tokensmasher.drivers.pytest import PytestDriver


def test_phpunit_output_selects_phpunit_driver():
    output = "PHPUnit 11.5.42 by Sebastian Bergmann and contributors.\n\nOK (1 test, 1 assertion)\n"
    assert isinstance(detect_driver(output), PHPUnitDriver)


def test_pytest_output_selects_pytest_driver():
    output = "============================= test session starts ==============================\nplatform linux -- Python 3.12.3, pytest-9.0.3\n\n1 passed in 0.05s\n"
    assert isinstance(detect_driver(output), PytestDriver)


def test_unknown_output_selects_generic_driver():
    output = "Some other tool output\nLine 2\nLine 3\n"
    assert isinstance(detect_driver(output), GenericDriver)
