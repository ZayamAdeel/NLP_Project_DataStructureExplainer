import os
import tempfile

import pytest


@pytest.fixture(autouse=True)
def _isolated_home(monkeypatch):
    """Keep caches out of the repo during tests."""
    with tempfile.TemporaryDirectory() as d:
        monkeypatch.setenv("DSA_HOME", d)
        monkeypatch.setenv("DSA_PROFILE", "dev")
        yield
