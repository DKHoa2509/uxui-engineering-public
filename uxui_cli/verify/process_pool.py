"""The process pools of a verify run (`workers.pool`, `import_parse`), ended with the run (AD-2, AD-24).

`map_chunks` runs a function on chunks in `spawn` processes (the CLI's own interpreter and package, never a file of
the Consumer repo, AD-2) and gives the results in chunk order. `concurrent.futures` waits at exit for every chunk a
worker started, so a cancelled run (`deadline`) must end them itself: a semaphore tells each worker to stop at its
next file, then a worker still busy after `STOP_GRACE_SEC` is killed. Both work the same on every
platform; no signal is used to ask.
"""
from __future__ import annotations

import time
from collections.abc import Callable, Sequence
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import connection
from multiprocessing.context import SpawnContext
from multiprocessing.process import BaseProcess
from typing import Any, TypeVar

from .deadline import cancellation, follow

C = TypeVar("C")
R = TypeVar("R")
# Time a worker gets to end the file it is reading (milliseconds each): a cancelled run answers this much later at most.
STOP_GRACE_SEC = 2.0


class _Workers(SpawnContext):
    """The `spawn` start method, keeping the processes it made: the executor does not tell which ones they are."""

    def __init__(self) -> None:
        self.made: list[BaseProcess] = []

    def Process(self, *args: Any, **kwargs: Any) -> BaseProcess:
        process = super().Process(*args, **kwargs)
        self.made.append(process)
        return process

    def end(self) -> None:
        """Wait for every started process to end, then kill what is left."""
        started = [p for p in list(self.made) if p.pid is not None]
        waiting: list[Any] = [p.sentinel for p in started]
        until = time.monotonic() + STOP_GRACE_SEC
        while waiting and (left := until - time.monotonic()) > 0:
            ended = connection.wait(waiting, left)
            waiting = [s for s in waiting if s not in ended]
        for process in started:
            process.kill()


def _raised(flag: Any) -> bool:
    """Whether `flag` (a semaphore at 0 until the run is cancelled) was raised; it stays raised."""
    if not flag.acquire(block=False):
        return False
    flag.release()
    return True


def _init(flag: Any, initializer: Callable[..., None] | None, initargs: tuple[Any, ...]) -> None:
    follow(lambda: _raised(flag))
    if initializer is not None:
        initializer(*initargs)


def map_chunks(fn: Callable[[C], R], chunks: Sequence[C], count: int,
               initializer: Callable[..., None] | None = None, initargs: tuple[Any, ...] = ()) -> list[R]:
    """`fn` of each chunk, in order, in `count` processes. `fn` calls `stop_if_cancelled` between two files."""
    workers = _Workers()
    flag = workers.Semaphore(0)
    pool = ProcessPoolExecutor(count, mp_context=workers, initializer=_init, initargs=(flag, initializer, initargs))

    def stop() -> None:
        for _ in range(count):  # one each: a worker looking at it never hides it from another
            flag.release()
        pool.shutdown(wait=False, cancel_futures=True)
        workers.end()

    with pool, cancellation().on_cancel(stop):
        return list(pool.map(fn, chunks))
