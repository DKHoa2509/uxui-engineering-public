"""Error classes. Each carries a Reason code; its exit code comes from the enum via `exit_code` (AD-5)."""
from __future__ import annotations

from typing import Any, Mapping

from .reason_codes import Status, reason
from .results import exit_code as _exit_code


class UxuiError(Exception):
    reason_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, *, reason_code: str | None = None, paths: list[str] | None = None,
                 fields: Mapping[str, Any] | None = None):
        super().__init__(message)
        if reason_code is not None:
            self.reason_code = reason_code
        # Story 2.4: project-relative paths the error is about; the CLI error Envelope lists them in `paths`.
        self.paths: list[str] = list(paths or [])
        # Story 2.5: added Envelope fields the error carries (e.g. `modifiedManagedFiles`), after the alpha.1 ones.
        self.fields: dict[str, Any] = dict(fields or {})
        reason(self.reason_code)  # unknown code -> ValueError: every raised code must be in the enum

    @property
    def exit_code(self) -> int:
        """Non-verify commands print `status: "ERROR"`; the exit code is the Reason code's."""
        return _exit_code(Status.ERROR, self.reason_code)


class InvalidError(UxuiError):
    reason_code = "INVALID_INPUT"


class UnavailableError(UxuiError):
    reason_code = "DEPENDENCY_UNAVAILABLE"


class ConflictError(UxuiError):
    reason_code = "CONFLICT_OR_TRUST_FAILURE"


def require(condition: Any, message: str, *, exc_cls: type[UxuiError] = InvalidError, reason_code: str | None = None) -> None:
    if not condition:
        raise exc_cls(message, reason_code=reason_code)
