import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class Measurement:
    result: str = "ok"


class Observability:
    @contextmanager
    def measure(self, operation: str) -> Iterator[Measurement]:
        measurement = Measurement()
        start = time.perf_counter()
        try:
            yield measurement
        except BaseException:
            measurement.result = "failed"
            raise
        finally:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.info("%s: %s in %.0f ms", operation, measurement.result, duration_ms)


observability = Observability()
