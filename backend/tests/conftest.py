import socket

import pytest


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Tests never reach a real service, even by mistake."""

    def refuse(*args, **kwargs):
        raise AssertionError("A test tried to use the network.")

    monkeypatch.setattr(socket, "getaddrinfo", refuse)
