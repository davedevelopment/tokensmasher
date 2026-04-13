from tokensmasher.drivers.base import BaseDriver
from tokensmasher.drivers.phpunit import PHPUnitDriver
from tokensmasher.drivers.pytest import PytestDriver
from tokensmasher.drivers.generic import GenericDriver

__all__ = ["BaseDriver", "PHPUnitDriver", "PytestDriver", "GenericDriver"]


def detect_driver(output: str) -> BaseDriver:
    """Return the appropriate driver for the given output."""
    for driver_class in [PHPUnitDriver, PytestDriver]:
        driver = driver_class()
        if driver.detect(output):
            return driver
    return GenericDriver()
