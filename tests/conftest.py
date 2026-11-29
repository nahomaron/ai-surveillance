import ipaddress
import socket

import pytest

from rq1.fixtures import clips

class NetworkBlocked(RuntimeError):
    """Raised when a test tries to reach a non-loopback address (review item 8, D-71 decision, 2026-11-28)."""


def _check(address):
    host = address[0] if isinstance(address, tuple) else address
    if isinstance(host, bytes):
        host = host.decode()
    if isinstance(host, str):
        try:
            if ipaddress.ip_address(host).is_loopback:
                return
        except ValueError:
            pass
    raise NetworkBlocked(f"network access blocked during tests: {address!r}")


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """No test may open a non-loopback connection or resolve an external name. Unix sockets and loopback stay allowed."""
    real_connect, real_connect_ex, real_getaddrinfo = socket.socket.connect, socket.socket.connect_ex, socket.getaddrinfo

    def connect(self, address):
        if self.family != socket.AF_UNIX:
            _check(address)
        return real_connect(self, address)

    def connect_ex(self, address):
        if self.family != socket.AF_UNIX:
            _check(address)
        return real_connect_ex(self, address)

    def getaddrinfo(host, *a, **k):
        _check((host,))
        return real_getaddrinfo(host, *a, **k)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)


@pytest.fixture(scope="session")
def clip_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("s1clips")
    clips.build_all(out)
    return out
