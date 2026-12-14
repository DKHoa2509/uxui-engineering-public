"""Statistics and machine facts of the Story 6.10b benchmark (NFR-1, TR-21)."""
from __future__ import annotations

import math
import os
import platform
import sys
from collections.abc import Sequence
from typing import Any

P95 = 0.95  # NFR-1 budgets are 95th percentiles
MIN_P95_SAMPLES = 20  # AC: at least 20 runs per p95 measurement
CI_ENV = "CI"  # set by CI runners: their numbers are recorded apart from a dev machine's


def p95(samples: Sequence[float]) -> float:
    """The sample at rank ceil(0.95 * n), counted from 1, of the samples sorted ascending."""
    if not samples:
        raise ValueError("p95 of no sample")
    ordered = sorted(samples)
    return ordered[math.ceil(P95 * len(ordered)) - 1]


def machine() -> dict[str, Any]:
    """Cores, Python and OS of the machine that measured, and whether it is a CI runner."""
    return {"cores": os.cpu_count(), "python": sys.version.split()[0], "implementation": platform.python_implementation(),
            "os": platform.platform(), "runner": "ci" if os.environ.get(CI_ENV) else "dev"}
