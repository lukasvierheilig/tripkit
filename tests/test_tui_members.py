"""TUI: the Members tab of the trip view, against the in-process backend."""

from collections.abc import Callable

import pytest
from sqlalchemy.orm import Session
from textual.pilot import Pilot

from tripkit.models import Member, Trip
from tripkit.tui.dialogs import BackendUnavailableScreen, ConfirmScreen
from tripkit.tui.members import MemberFormScreen, MembersPane, parse_restrictions
from tripkit.tui.trips import TripScreen

from .conftest import RecordingApp
from .tui_helpers import backend_answers, backend_down, fill_form, form_error, rows

pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("backend")]

CreateTrip = Callable[..., Trip]
CreateMember = Callable[..., Member]


async def open_members(pilot: Pilot[None]) -> MembersPane:
    """Open the first trip; its Members tab is shown first."""
    await pilot.press("enter")
    await pilot.pause()
    screen = pilot.app.screen
    assert isinstance(screen, TripScreen)
    return screen.members


def summary(pane: MembersPane) -> str:
    return str(pane.summary.content)


@pytest.fixture
def trip(create_trip: CreateTrip) -> Trip:
    return create_trip(name="Summer camp")


async def test_shows_members_and_total_portions(
    tui: RecordingApp, trip: Trip, create_member: CreateMember
) -> None:
    create_member(trip=trip, name="Anna", portion_factor=0.5, dietary_restrictions=["vegan"])
    create_member(trip=trip, name="Ben", portion_factor=1.5)

    async with tui.run_test() as pilot:
        pane = await open_members(pilot)

        assert rows(pane.table) == [["Anna", "0.5", "vegan"], ["Ben", "1.5", "–"]]
        assert summary(pane) == "2 members · 2 portions in total"
        assert not pane.empty.display


@pytest.mark.usefixtures("trip")
async def test_without_members_shows_how_to_add_one(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        pane = await open_members(pilot)

        assert pane.empty.display
        assert not pane.table.display
        assert summary(pane) == "0 members · 0 portions in total"


async def test_adds_a_member(tui: RecordingApp, trip: Trip, db_session: Session) -> None:
    async with tui.run_test() as pilot:
        pane = await open_members(pilot)
        await pilot.press("n")
        assert isinstance(pilot.app.screen, MemberFormScreen)
        await fill_form(pilot, name="Anna", portion="0.5", restrictions="vegetarian, Gluten-free")
        await pilot.press("enter")
        await pilot.pause()

        assert rows(pane.table) == [["Anna", "0.5", "vegetarian, gluten-free"]]
        assert summary(pane) == "1 member · 0.5 portions in total"
        assert ("Added Anna.", "information") in tui.notifications
    member = db_session.query(Member).one()
    assert (member.trip_id, member.name) == (trip.id, "Anna")


@pytest.mark.usefixtures("trip")
async def test_portion_factor_defaults_to_one(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        pane = await open_members(pilot)
        await pilot.press("n")
        await fill_form(pilot, name="Ben")
        await pilot.press("enter")
        await pilot.pause()

        assert rows(pane.table) == [["Ben", "1", "–"]]
        assert summary(pane) == "1 member · 1 portion in total"


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"name": "Anna", "portion": "half"}, "portion factor: enter a number"),
        ({"name": "Anna", "portion": "nan"}, "numbers must be finite"),
        ({"name": "Anna", "portion": "11"}, "portion_factor: Input should be less than or equal"),
        ({"name": "anna"}, "already"),
        ({"name": ""}, "name: String should have at least 1 character"),
    ],
    ids=["not a number", "nan", "too large", "name taken", "no name"],
)
async def test_form_shows_errors(
    tui: RecordingApp,
    trip: Trip,
    create_member: CreateMember,
    values: dict[str, str],
    message: str,
) -> None:
    create_member(trip=trip, name="Anna")

    async with tui.run_test() as pilot:
        await open_members(pilot)
        await pilot.press("n")
        await fill_form(pilot, **values)
        await pilot.press("enter")
        await pilot.pause()

        assert isinstance(pilot.app.screen, MemberFormScreen)
        assert message in form_error(pilot)


async def test_edits_a_member_with_enter(
    tui: RecordingApp, trip: Trip, create_member: CreateMember
) -> None:
    create_member(trip=trip, name="Anna", portion_factor=0.5, dietary_restrictions=["vegan"])

    async with tui.run_test() as pilot:
        pane = await open_members(pilot)
        await pilot.press("enter")
        form = pilot.app.screen
        assert isinstance(form, MemberFormScreen)
        assert (form.value("name"), form.value("portion"), form.value("restrictions")) == (
            "Anna",
            "0.5",
            "vegan",
        )

        await fill_form(pilot, portion="1.5", restrictions="")
        await pilot.click("#save")
        await pilot.pause()

        assert rows(pane.table) == [["Anna", "1.5", "–"]]
        assert ("Saved Anna.", "information") in tui.notifications


@pytest.mark.usefixtures("trip")
async def test_cancelling_the_form_adds_nothing(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        pane = await open_members(pilot)
        await pilot.press("n")
        await fill_form(pilot, name="Never mind")
        await pilot.press("escape")
        await pilot.pause()

        assert isinstance(pilot.app.screen, TripScreen)
        assert rows(pane.table) == []
        assert tui.notifications == []


async def test_removes_a_member_after_confirmation(
    tui: RecordingApp, trip: Trip, create_member: CreateMember
) -> None:
    create_member(trip=trip, name="Anna")
    create_member(trip=trip, name="Ben")

    async with tui.run_test() as pilot:
        pane = await open_members(pilot)
        await pilot.press("d")
        screen = pilot.app.screen
        assert isinstance(screen, ConfirmScreen)
        assert screen.question == "Remove Anna from this trip?"

        await pilot.press("n")  # no: nothing happens
        await pilot.pause()
        assert len(rows(pane.table)) == 2

        await pilot.press("d", "y")
        await pilot.pause()
        assert rows(pane.table) == [["Ben", "1", "–"]]
        assert ("Removed Anna.", "information") in tui.notifications


async def test_cursor_stays_in_place_after_removing(
    tui: RecordingApp, trip: Trip, create_member: CreateMember
) -> None:
    for name in ("Anna", "Ben", "Cleo"):
        create_member(trip=trip, name=name)

    async with tui.run_test() as pilot:
        pane = await open_members(pilot)
        await pilot.press("down", "down", "d", "y")  # remove Cleo, the last one
        await pilot.pause()

        assert pane.selected_member is not None
        assert pane.selected_member.name == "Ben"  # not back to Anna


@pytest.mark.usefixtures("trip")
async def test_remove_without_members_does_nothing(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        await open_members(pilot)
        await pilot.press("d")
        assert isinstance(pilot.app.screen, TripScreen)


async def test_removing_a_member_that_is_already_gone(
    tui: RecordingApp, db_session: Session, trip: Trip, create_member: CreateMember
) -> None:
    anna = create_member(trip=trip, name="Anna")
    anna_id = anna.id

    async with tui.run_test() as pilot:
        pane = await open_members(pilot)
        db_session.delete(anna)
        db_session.commit()
        await pilot.press("d", "y")
        await pilot.pause()

        assert tui.notifications == [(f"Member {anna_id} not found.", "error")]
        assert rows(pane.table) == []


async def test_reload_shows_members_added_elsewhere(
    tui: RecordingApp, trip: Trip, create_member: CreateMember
) -> None:
    async with tui.run_test() as pilot:
        pane = await open_members(pilot)
        create_member(trip=trip, name="Added with the CLI")
        await pilot.press("r")

        assert rows(pane.table) == [["Added with the CLI", "1", "–"]]


@pytest.mark.usefixtures("trip")
async def test_backend_errors_while_loading(
    tui: RecordingApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with tui.run_test() as pilot:
        backend_answers(monkeypatch, 500)
        await open_members(pilot)
        assert set(tui.notifications) == {("Something broke.", "error")}

        await pilot.press("escape")
        backend_down(monkeypatch)
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(pilot.app.screen, BackendUnavailableScreen)


async def test_removing_while_the_backend_is_down(
    tui: RecordingApp, trip: Trip, create_member: CreateMember, monkeypatch: pytest.MonkeyPatch
) -> None:
    create_member(trip=trip, name="Anna")

    async with tui.run_test() as pilot:
        await open_members(pilot)
        backend_down(monkeypatch)
        await pilot.press("d", "y")
        await pilot.pause()

        assert isinstance(pilot.app.screen, BackendUnavailableScreen)


def test_parse_restrictions() -> None:
    assert parse_restrictions(" vegan, , Gluten-free ,") == ["vegan", "Gluten-free"]
