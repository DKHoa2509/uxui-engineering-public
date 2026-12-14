"""Story 3.2 AC 6 (NFR-2): the autouse network guard of `tests/conftest.py`.

Every test runs with `socket` connects and name lookups to network addresses raising `NetworkBlockedError`;
local channels (pipes, `AF_UNIX`, `socketpair`, loopback) keep working, and only check-update tests may opt out.
"""
from __future__ import annotations

import os
import socket
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import pytest

from tests.network_guard import ALLOW_MARKER, NetworkBlockedError, exempt, is_local_host

POOL_WORKERS = 2
NETWORK_TARGET = ("example.com", 443)


def _square(value: int) -> int:
    return value * value


def test_story_3_2_process_pool_with_two_workers_returns_every_result_under_the_guard() -> None:
    with ProcessPoolExecutor(max_workers=POOL_WORKERS) as pool:
        assert list(pool.map(_square, range(6))) == [0, 1, 4, 9, 16, 25]


def test_story_3_2_create_connection_to_a_network_address_raises_the_guard_error() -> None:
    with pytest.raises(NetworkBlockedError, match="NFR-2"):
        socket.create_connection(NETWORK_TARGET)


@pytest.mark.parametrize(
    "call",
    [
        lambda: socket.getaddrinfo("example.com", 443),
        lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect(("93.184.215.14", 443)),
        lambda: socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect_ex(("93.184.215.14", 443)),
    ],
    ids=["getaddrinfo", "connect", "connect_ex"],
)
def test_story_3_2_every_patched_entry_point_refuses_a_network_address(call) -> None:
    with pytest.raises(NetworkBlockedError):
        call()


def test_story_3_2_socketpair_and_loopback_stay_open() -> None:
    a, b = socket.socketpair()
    with a, b:
        a.sendall(b"ping")
        assert b.recv(4) == b"ping"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        with socket.create_connection(server.getsockname()) as client:
            conn, _ = server.accept()
            with conn:
                client.sendall(b"ok")
                assert conn.recv(2) == b"ok"


@pytest.mark.skipif(not hasattr(socket, "AF_UNIX") or sys.platform == "win32", reason="AF_UNIX sockets are POSIX")
def test_story_3_2_af_unix_socket_is_not_blocked() -> None:
    # AF_UNIX paths are limited to ~104 bytes; pytest's tmp_path can be longer, so use a short temp dir.
    with tempfile.TemporaryDirectory(prefix="ux") as short:
        path = os.path.join(short, "s")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.bind(path)
            server.listen(1)
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.connect(path)


@pytest.mark.parametrize(("host", "local"), [("localhost", True), ("127.0.0.1", True), ("::1", True), (None, True),
                                             ("example.com", False), ("10.0.0.1", False), ("8.8.8.8", False)])
def test_story_3_2_only_loopback_counts_as_local(host, local: bool) -> None:
    assert is_local_host(host) is local


def test_story_3_2_only_tests_of_the_update_check_command_may_opt_out(request: pytest.FixtureRequest) -> None:
    assert exempt(request.node) is False
    request.node.add_marker(getattr(pytest.mark, ALLOW_MARKER))
    with pytest.raises(pytest.UsageError, match="only check-update tests"):
        exempt(request.node)
