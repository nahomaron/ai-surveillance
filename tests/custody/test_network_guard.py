"""Review item 8 (Owner, 2026-11-28): the suite itself must stop a test from reaching the network."""
import socket
import urllib.request

import pytest
from conftest import NetworkBlocked


def test_external_http_is_refused_before_any_lookup():
    with pytest.raises(NetworkBlocked):
        urllib.request.urlopen("https://huggingface.co/", timeout=1)


def test_raw_socket_to_an_external_address_is_refused():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        with pytest.raises(NetworkBlocked):
            s.connect(("93.184.216.34", 443))
    finally:
        s.close()


def test_loopback_is_still_allowed():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    c = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        c.connect(srv.getsockname())
    finally:
        c.close()
        srv.close()
