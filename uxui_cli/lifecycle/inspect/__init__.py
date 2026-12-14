"""lifecycle.inspect barrel: read-only Consumer repo state for `context` (AD-1; Stories 2.1c, 4.1a).

The only child barrel importable from outside `lifecycle` (`cli`, `mcp`, `context`). Nothing here writes
to the Consumer repo. Story 4.1a moved the `status` and `doctor` services to `context`; this barrel gives
them the Consumer repo paths and the Ownership manifest readers they need.
"""
from __future__ import annotations

from ..journal_health import REPAIR_COMMAND, journal_problem
from ..layout import ACTIVE_TX_REL, VENDOR_REL
from ..ownership import MANAGED_MANIFEST_REL, detect_managed_drift, load_managed_manifest

__all__ = ["ACTIVE_TX_REL", "MANAGED_MANIFEST_REL", "REPAIR_COMMAND", "VENDOR_REL", "detect_managed_drift",
           "journal_problem", "load_managed_manifest"]
