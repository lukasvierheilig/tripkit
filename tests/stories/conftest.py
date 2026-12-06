"""Fixtures for the story tests."""

import pytest
from fastapi import FastAPI

from tripkit.cli import common

from .cli import created_id


@pytest.fixture
def at_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    """Let CLI commands ask for confirmation, as they do in a terminal."""
    monkeypatch.setattr(common, "is_interactive", lambda: True)


@pytest.fixture
def trip(backend: FastAPI) -> str:
    """The ID of a trip "Summer camp", created with the CLI."""
    _ = backend  # the CLI talks to the in-process backend
    return created_id("trip", "create", "Summer camp")
