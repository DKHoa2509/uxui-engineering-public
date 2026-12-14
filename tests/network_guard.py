"""Story 3.2 AC 6 (NFR-2): no test of the suite reaches the network.

`install(monkeypatch)` replaces `socket.socket.connect`, `socket.socket.connect_ex`, `socket.create_connection`
and `socket.getaddrinfo` in the test process with versions that raise `NetworkBlockedError` when the target is
a network address. Local channels stay open: `AF_UNIX` sockets, `socket.socketpair()` (never connects), the
loopback interface (`localhost`, `127.0.0.0/8`, `::1`; local browser and IPC servers of the suite) and pipes.
Child processes are not patched; the CLI they run has no network code outside `check-update`.

Standard library only: `tests/conftest.py` uses it under the baseline interpreter of the proof job.
"""
from __future__ import annotations

import ipaddress
import socket
from typing import Any

import pytest

# Only tests of `check-update` (the one command that may reach a release catalog) may opt out.
ALLOW_MARKER = "allow_network"
ALLOWED_TEST_NAME_PART = "check_update"
LOCAL_HOST_NAMES = frozenset({"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback"})


class NetworkBlockedError(OSError):
    """A test tried to reach a network address (NFR-2)."""


def is_local_host(host: object) -> bool:
    if host is None:
        return True  # getaddrinfo(None, port): the local passive address
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    if not isinstance(host, str):
        return False
    name = host.strip("[]").split("%", 1)[0].lower()
    if name in LOCAL_HOST_NAMES or name == "":
        return True
    try:
        return ipaddress.ip_address(name).is_loopback
    except ValueError:
        return False


def _blocked(what: str, target: object) -> NetworkBlockedError:
    return NetworkBlockedError(f"network access blocked by the test suite (NFR-2): {what} {target!r}")


def _check_address(sock_family: int, address: Any, what: str) -> None:
    if getattr(socket, "AF_UNIX", None) is not None and sock_family == socket.AF_UNIX:
        return
    host = address[0] if isinstance(address, tuple) and address else address
    if not is_local_host(host):
        raise _blocked(what, address)


def install(monkeypatch: pytest.MonkeyPatch) -> None:
    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_create_connection = socket.create_connection
    real_getaddrinfo = socket.getaddrinfo

    def connect(self: socket.socket, address: Any) -> None:
        _check_address(self.family, address, "connect")
        return real_connect(self, address)

    def connect_ex(self: socket.socket, address: Any) -> int:
        _check_address(self.family, address, "connect_ex")
        return real_connect_ex(self, address)

    def create_connection(address: Any, *args: Any, **kwargs: Any) -> socket.socket:
        _check_address(socket.AF_INET, address, "create_connection")
        return real_create_connection(address, *args, **kwargs)

    def getaddrinfo(host: Any, *args: Any, **kwargs: Any) -> Any:
        if not is_local_host(host):
            raise _blocked("getaddrinfo", host)
        return real_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "create_connection", create_connection)
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)


def exempt(node: pytest.Item) -> bool:
    """True for a `check-update` test carrying the opt-out marker; the marker on any other test is an error."""
    if node.get_closest_marker(ALLOW_MARKER) is None:
        return False
    if ALLOWED_TEST_NAME_PART not in node.name:
        raise pytest.UsageError(f"{node.nodeid}: only check-update tests may use @pytest.mark.{ALLOW_MARKER}")
    return True
