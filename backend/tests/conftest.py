import shutil
import socket
from pathlib import Path

import pytest

from ace.policy import bundle
from ace.policy.guard import Guard


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Tests never reach a real service, even by mistake."""

    def refuse(*args, **kwargs):
        raise AssertionError("A test tried to use the network.")

    monkeypatch.setattr(socket, "getaddrinfo", refuse)


@pytest.fixture(scope="session")
def bundle_path(tmp_path_factory) -> Path:
    """The policies as they are now, freshly compiled."""
    if not shutil.which("opa"):
        pytest.skip("OPA is not installed")
    path = tmp_path_factory.mktemp("policies") / "bundle.tar.gz"
    bundle.build(target=path)
    return path


@pytest.fixture
def guard(bundle_path) -> Guard:
    return Guard(bundle_path)
