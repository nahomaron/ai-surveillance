"""Codex regression checks for the in-process guard, used inside an offline test launcher."""
import socket
import urllib.request

import pytest
from conftest import NetworkBlocked, _check


def test_external_http_is_refused_before_any_lookup():
    with pytest.raises(NetworkBlocked):
        urllib.request.urlopen("https://huggingface.co/", timeout=1)


def test_raw_socket_to_an_external_address_is_refused():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
        with pytest.raises(NetworkBlocked):
            connection.connect(("192.0.2.1", 443))


@pytest.mark.parametrize("host", ["127.0.0.1", "::1"])
def test_numeric_loopback_is_allowed_by_python_guard(host):
    _check((host, 12345))


@pytest.mark.parametrize("host", ["localhost.example", "127.example", "::12"])
def test_lookalike_host_is_refused(host):
    with pytest.raises(NetworkBlocked):
        socket.getaddrinfo(host, 80)
