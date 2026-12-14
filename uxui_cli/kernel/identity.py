"""Framework identity besides the version: product name, runtime API range, default origin repo."""
from __future__ import annotations

PRODUCT_NAME = "uxui-engineering"
RUNTIME_API_VERSION = 1
SUPPORTED_API_RANGE = (1, 1)
ORIGIN_REPO_DEFAULT = "local/uxui-engineering"
# Story 3.6 (AD-5, AD-20): the oldest Runtime this CLI install reads (version constant of AD-15: `version.py`, which
# must stay one assignment). 4.0.0-alpha.1 is the first v4 Runtime; an older Pin is `RUNTIME_UNSUPPORTED`.
MIN_SUPPORTED_RUNTIME = "4.0.0-alpha.1"
