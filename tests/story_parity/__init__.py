"""Checks of CLI and MCP output against its recorded shape: fields later stories added are asserted, then set aside."""
from __future__ import annotations

from .doctor_view import doctor_view
from .precedence_view import precedence_view
from .stack_view import stack_view
from .versions import VERSION_TOKEN, code_version, mask_versions

__all__ = [
    "doctor_view",
    "precedence_view",
    "stack_view",
    "VERSION_TOKEN",
    "code_version",
    "mask_versions",
]
