"""Reusable decorators for timing, logging, and caching."""

import functools
import logging
import time
from collections.abc import Callable
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")

logger = logging.getLogger("metroflow")


def measure_execution_time(func: Callable[P, R]) -> Callable[P, R]:
    """Measure and log the execution time of a function in milliseconds."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            logger.info("%s executed in %.2f ms", func.__qualname__, elapsed_ms)

    return wrapper


def log_call(func: Callable[P, R]) -> Callable[P, R]:
    """Log function invocation and any raised exception."""

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        logger.debug("Calling %s", func.__qualname__)
        try:
            result = func(*args, **kwargs)
            logger.debug("Completed %s", func.__qualname__)
            return result
        except Exception as exc:
            logger.error("Error in %s: %s", func.__qualname__, exc)
            raise

    return wrapper
