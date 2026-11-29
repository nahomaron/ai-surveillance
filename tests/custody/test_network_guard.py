"""Codex regression checks for the in-process guard, used inside an offline test launcher."""
import os
import socket
import subprocess
import sys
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


CHILD = """
import http.server, socket, threading, urllib.request
s = http.server.HTTPServer(("127.0.0.1", 0), http.server.BaseHTTPRequestHandler)
threading.Thread(target=s.serve_forever, daemon=True).start()
c = socket.create_connection(("127.0.0.1", s.server_port), timeout=5); c.close()
try:
    socket.create_connection(("192.0.2.1", 443), timeout=2)
    print("EXTERNAL_OPEN")
except PermissionError:
    print("EXTERNAL_DENIED")
except OSError as e:
    print("EXTERNAL_OTHER", type(e).__name__)
"""


@pytest.mark.skipif(os.environ.get("RQ1_OFFLINE_LAUNCHER") != "1", reason="only meaningful under tools/offline_tests.sh")
def test_os_launcher_denies_external_but_allows_loopback_in_children():
    """Claude Code (D-71.4): a child process escapes the in-process guard, so the OS launcher must refuse it
    (192.0.2.1 is a documentation address) while a loopback server still works."""
    out = subprocess.run([sys.executable, "-I", "-c", CHILD], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "EXTERNAL_DENIED"


@pytest.mark.skipif(sys.platform != "darwin" or os.environ.get("RQ1_OFFLINE_LAUNCHER") != "1",
                    reason="requires the macOS offline launcher")
def test_macos_child_cannot_reach_dns_transports():
    # Send no DNS request. Probe the system resolver's IPC and a documentation IP.
    child = """
import socket
for family, kind, address in [
    (socket.AF_UNIX, socket.SOCK_STREAM, "/var/run/mDNSResponder"),
    (socket.AF_INET, socket.SOCK_DGRAM, ("192.0.2.1", 53)),
]:
    with socket.socket(family, kind) as connection:
        try:
            connection.connect(address)
        except PermissionError:
            pass
        else:
            raise AssertionError(f"DNS transport accepted: {address}")
"""
    result = subprocess.run([sys.executable, "-I", "-c", child], capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
