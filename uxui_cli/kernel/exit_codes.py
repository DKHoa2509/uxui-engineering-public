"""Process exit codes of PRD §3 / SPEC §7. Only `kernel` may name these (AD-5)."""
from __future__ import annotations

EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_INVALID = 2
EXIT_UNAVAILABLE = 3
EXIT_CONFLICT = 4
EXIT_INTERNAL = 5
