"""pytest plugin loaded into project test runs: any attempt to use the network fails."""

import socket


def _refuse(*args, **kwargs):
    raise OSError("network access is off in project tests")


socket.socket.connect = _refuse
socket.socket.connect_ex = _refuse
socket.socket.sendto = _refuse
socket.getaddrinfo = _refuse
