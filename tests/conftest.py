import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tripkit.api import create_app
from tripkit.cli import client as cli_client


@pytest.fixture
def app(tmp_path) -> FastAPI:
    """An API instance backed by a fresh SQLite database per test."""
    return create_app(f"sqlite:///{tmp_path / 'test.db'}")


@pytest.fixture
def api(app: FastAPI) -> TestClient:
    """HTTP client for calling the API in-process."""
    return TestClient(app)


@pytest.fixture
def backend(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    """Route CLI requests to the in-process API instead of a real server."""
    monkeypatch.setattr(cli_client, "get_client", lambda: TestClient(app))
    return app
