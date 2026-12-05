"""TUI: help, quitting, the backend-unavailable screen and `tripkit tui`."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from textual.widgets import Footer, HelpPanel, Label

from tripkit import __version__
from tripkit import client as api_client
from tripkit.tui.base import AppHeader
from tripkit.tui.dialogs import BackendUnavailableScreen
from tripkit.tui.trips import TripListScreen

from .conftest import RecordingApp

pytestmark = pytest.mark.anyio


@pytest.mark.usefixtures("backend")
async def test_starts_on_the_trip_list(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        assert isinstance(pilot.app.screen, TripListScreen)
        assert pilot.app.title == "tripkit"


@pytest.mark.usefixtures("backend")
async def test_header_shows_version_and_backend(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        header = pilot.app.screen.query_one(AppHeader)
        assert __version__ in str(header.query_one("#app-title", Label).content)
        assert str(header.query_one("#app-backend", Label).content) == "http://127.0.0.1:9"


@pytest.mark.usefixtures("backend")
async def test_question_mark_toggles_the_help_panel(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        await pilot.press("question_mark")
        assert pilot.app.screen.query_one(HelpPanel)

        await pilot.press("question_mark")
        await pilot.pause()
        assert not pilot.app.screen.query(HelpPanel)


@pytest.mark.usefixtures("backend")
async def test_q_quits(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        await pilot.press("q")
        await pilot.pause()
        assert not pilot.app.is_running


async def test_backend_down_shows_a_retry_screen(
    tui: RecordingApp, app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    # No `backend` fixture: requests go to a closed port.
    async with tui.run_test() as pilot:
        screen = pilot.app.screen
        assert isinstance(screen, BackendUnavailableScreen)
        assert screen.url == "http://127.0.0.1:9"
        trips = pilot.app.screen_stack[-2]
        assert isinstance(trips, TripListScreen)
        assert not trips.table.display  # nothing claims "no trips yet"
        assert not trips.query_one("#empty").display

        await pilot.press("r")  # still down: the screen comes back
        await pilot.pause()
        assert isinstance(pilot.app.screen, BackendUnavailableScreen)

        monkeypatch.setattr(api_client, "get_client", lambda: TestClient(app))
        await pilot.click("#retry")
        await pilot.pause()
        assert isinstance(pilot.app.screen, TripListScreen)


async def test_backend_down_screen_can_quit(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        await pilot.click("#quit")
        await pilot.pause()
        assert not pilot.app.is_running


async def test_q_quits_from_the_backend_down_screen(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        assert isinstance(pilot.app.screen, BackendUnavailableScreen)
        assert pilot.app.screen.query_one(Footer)  # dialogs show their own keys

        await pilot.press("q")
        await pilot.pause()
        assert not pilot.app.is_running


async def test_arrow_keys_move_between_the_buttons(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        assert pilot.app.focused is not None and pilot.app.focused.id == "retry"

        await pilot.press("right")
        assert pilot.app.focused is not None and pilot.app.focused.id == "quit"

        await pilot.press("left")
        assert pilot.app.focused is not None and pilot.app.focused.id == "retry"
