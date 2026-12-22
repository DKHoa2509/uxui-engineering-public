"""Bound one verify run by `verify.timeoutSeconds` (Story 3.4a, AD-24, audit MV-15).

The check runs in a daemon thread; the caller waits at most the timeout. A run past it is reported
`NOT_RUN` / `TIMEOUT` and the process may exit at once: a daemon thread never holds the interpreter open.
An exception of the check is raised again in the caller, traceback kept.

A run nobody waits for any more (past the timeout, or the caller was interrupted) is cancelled: its loops stop at the
next file (`stop_if_cancelled`) and what it registered with `on_cancel` is called, which ends its worker processes
(`workers.process_pool`): they would hold the interpreter open and use the CPU of a server that lives on.
"""
from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Generic, TypeVar

T = TypeVar("T")

_THREAD_NAME = "uxui-verify-check"


class RunCancelled(BaseException):
    """Ends the work of a cancelled run; not an `Exception`, so that no handler of a file error keeps it going."""


class Cancellation:
    def __init__(self, cancelled: Callable[[], bool] | None = None) -> None:
        """`cancelled`: where a worker process reads the state of the run that started it."""
        self._event = threading.Event()
        self._cancelled = cancelled or self._event.is_set
        self._lock = threading.Lock()
        self._stops: list[Callable[[], None]] = []

    def check(self) -> None:
        if self._cancelled():
            raise RunCancelled

    def cancel(self) -> None:
        """Mark the run cancelled, then call what `on_cancel` holds, in this thread."""
        with self._lock:
            self._event.set()
            stops = list(self._stops)
        for stop in stops:
            stop()

    @contextmanager
    def on_cancel(self, stop: Callable[[], None]) -> Iterator[None]:
        """`stop` is called when the run is cancelled inside this block."""
        with self._lock:
            self.check()
            self._stops.append(stop)
        try:
            yield
        finally:
            with self._lock:
                self._stops.remove(stop)


_CURRENT: ContextVar[Cancellation | None] = ContextVar("uxui_verify_cancellation", default=None)


def cancellation() -> Cancellation:
    """The cancellation of the run this thread works for (one never cancelled outside a run)."""
    return _CURRENT.get() or Cancellation()


def follow(cancelled: Callable[[], bool]) -> None:
    """In a worker process: its work stops when `cancelled` answers True."""
    _CURRENT.set(Cancellation(cancelled))


def stop_if_cancelled() -> None:
    """Called between two files: raises `RunCancelled` when nobody waits for the run any more."""
    current = _CURRENT.get()
    if current is not None:
        current.check()


class _Outcome(Generic[T]):
    def __init__(self) -> None:
        self.value: T | None = None
        self.error: BaseException | None = None
        self.done = False


def run_with_deadline(fn: Callable[[], T], seconds: float) -> tuple[bool, T | None]:
    """(True, result) when `fn` returns within `seconds`; (False, None) when it is still running (now cancelled)."""
    out: _Outcome[T] = _Outcome()
    run = Cancellation()

    def target() -> None:
        _CURRENT.set(run)
        try:
            out.value = fn()
        except BaseException as e:  # handed to the caller, which raises it again
            out.error = e
        out.done = True

    worker = threading.Thread(target=target, name=_THREAD_NAME, daemon=True)
    worker.start()
    finished = False
    try:
        worker.join(seconds)
        finished = out.done
    finally:  # also when the caller is interrupted while it waits
        if not finished:
            run.cancel()
    if not finished:
        return False, None
    if out.error is not None:
        raise out.error
    return True, out.value
