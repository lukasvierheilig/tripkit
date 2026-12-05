"""Helpers for the TUI tests (test_tui_*.py)."""

import httpx2
import pytest
from textual.pilot import Pilot
from textual.widgets import DataTable, Input, Label

from tripkit import client as api_client
from tripkit.tui.dialogs import FormScreen


def backend_down(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        api_client, "get_client", lambda: httpx2.Client(base_url="http://127.0.0.1:9")
    )


def backend_answers(monkeypatch: pytest.MonkeyPatch, status_code: int) -> None:
    """Make every backend call answer with ``status_code`` and a fixed message."""
    transport = httpx2.MockTransport(
        lambda _: httpx2.Response(status_code, json={"detail": "Something broke."})
    )
    monkeypatch.setattr(
        api_client,
        "get_client",
        lambda: httpx2.Client(base_url="http://backend", transport=transport),
    )


async def fill_form(pilot: Pilot[None], **values: str) -> None:
    """Set the inputs of the open form by ID; underscores stand for dashes."""
    screen = pilot.app.screen
    assert isinstance(screen, FormScreen)
    for field_id, value in values.items():
        screen.query_one(f"#{field_id.replace('_', '-')}", Input).value = value
    await pilot.pause()


def form_error(pilot: Pilot[None]) -> str:
    return str(pilot.app.screen.query_one("#error", Label).content)


def rows(table: DataTable[str]) -> list[list[str]]:
    return [[str(cell) for cell in table.get_row_at(i)] for i in range(table.row_count)]
