"""Bound one verify run by `verify.timeoutSeconds` (Story 3.4a, AD-24, audit MV-15).

The check runs in a daemon thread; the caller waits at most the timeout. A run past it is reported
`NOT_RUN` / `TIMEOUT` and the process may exit at once: a daemon thread never holds the interpreter open.
An exception of the check is raised again in the caller, traceback kept.
"""
from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Generic, TypeVar

T = TypeVar("T")

_THREAD_NAME = "uxui-verify-check"


class _Outcome(Generic[T]):
    def __init__(self) -> None:
        self.value: T | None = None
        self.error: BaseException | None = None
        self.done = False


def run_with_deadline(fn: Callable[[], T], seconds: float) -> tuple[bool, T | None]:
    """(True, result) when `fn` returns within `seconds`; (False, None) when it is still running."""
    out: _Outcome[T] = _Outcome()

    def target() -> None:
        try:
            out.value = fn()
        except BaseException as e:  # handed to the caller, which raises it again
            out.error = e
        out.done = True

    worker = threading.Thread(target=target, name=_THREAD_NAME, daemon=True)
    worker.start()
    worker.join(seconds)
    if not out.done:
        return False, None
    if out.error is not None:
        raise out.error
    return True, out.value
