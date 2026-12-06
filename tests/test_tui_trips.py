"""TUI: trip list, trip form and trip view, against the in-process backend."""

from collections.abc import Callable
from datetime import date

import pytest
from sqlalchemy.orm import Session
from textual.pilot import Pilot
from textual.widgets import Input, Static

from tripkit.models import Trip
from tripkit.tui.dialogs import BackendUnavailableScreen, ConfirmScreen
from tripkit.tui.trips import TripFormScreen, TripListScreen, TripScreen, format_dates

from .conftest import RecordingApp
from .tui_helpers import backend_answers, backend_down, fill_form, form_error, rows

pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("backend")]


def trip_list(pilot: Pilot[None]) -> TripListScreen:
    screen = pilot.app.screen
    assert isinstance(screen, TripListScreen)
    return screen


def table_rows(pilot: Pilot[None]) -> list[list[str]]:
    return rows(trip_list(pilot).table)


# --- Trip list ------------------------------------------------------------------


async def test_without_trips_shows_how_to_create_one(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        screen = trip_list(pilot)
        assert screen.query_one("#empty", Static).display
        assert not screen.table.display


async def test_lists_trips_with_dates(tui: RecordingApp, create_trip: Callable[..., Trip]) -> None:
    create_trip(name="Summer camp", start_date=date(2027, 7, 1), end_date=date(2027, 7, 14))
    create_trip(name="Ski weekend")

    async with tui.run_test() as pilot:
        assert table_rows(pilot) == [
            ["Summer camp", "2027-07-01", "2027-07-14"],
            ["Ski weekend", "–", "–"],
        ]
        assert not trip_list(pilot).query_one("#empty", Static).display
        assert trip_list(pilot).section.border_subtitle == "2 trips"


async def test_reload_shows_changes_made_elsewhere_and_keeps_the_cursor(
    tui: RecordingApp, create_trip: Callable[..., Trip]
) -> None:
    create_trip(name="First")
    create_trip(name="Second")

    async with tui.run_test() as pilot:
        await pilot.press("down")
        create_trip(name="Added with the CLI")
        await pilot.press("r")

        assert [row[0] for row in table_rows(pilot)] == ["First", "Second", "Added with the CLI"]
        selected = trip_list(pilot).selected_trip
        assert selected is not None
        assert selected.name == "Second"


async def test_unexpected_api_error_is_shown(
    tui: RecordingApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with tui.run_test() as pilot:
        backend_answers(monkeypatch, 500)
        await pilot.press("r")

        assert tui.notifications == [("Something broke.", "error")]
        assert isinstance(pilot.app.screen, TripListScreen)


# --- Creating trips ---------------------------------------------------------------


async def test_creates_a_trip(
    tui: RecordingApp, db_session: Session, create_trip: Callable[..., Trip]
) -> None:
    create_trip(name="Older trip")

    async with tui.run_test() as pilot:
        await pilot.press("n")
        await fill_form(pilot, name="Summer camp", start_date="2027-07-01", end_date="2027-07-14")
        await pilot.press("enter")
        await pilot.pause()

        assert isinstance(pilot.app.screen, TripListScreen)
        assert table_rows(pilot)[-1] == ["Summer camp", "2027-07-01", "2027-07-14"]
        selected = trip_list(pilot).selected_trip
        assert selected is not None
        assert selected.name == "Summer camp"
        assert ("Created trip “Summer camp”.", "information") in tui.notifications
    assert db_session.query(Trip).filter_by(name="Summer camp").one()


async def test_typing_goes_into_the_name_field(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        await pilot.press("n", *"Camp")
        assert pilot.app.screen.query_one("#name", Input).value == "Camp"


async def test_save_button_creates_the_trip(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        await pilot.press("n")
        await fill_form(pilot, name="Ski weekend")
        await pilot.click("#save")
        await pilot.pause()

        assert table_rows(pilot) == [["Ski weekend", "–", "–"]]


@pytest.mark.parametrize(
    ("name", "start", "end", "message"),
    [
        ("", "", "", "Name can't be empty."),
        ("Camp", "2027-07-14", "2027-07-01", "The end date can't be before the start date."),
        ("Camp", "1 July", "", "Start date must be a date in the format YYYY-MM-DD"),
        ("Camp", "", "2027-13-01", "End date must be a date in the format YYYY-MM-DD"),
    ],
)
async def test_form_shows_validation_errors(
    tui: RecordingApp, name: str, start: str, end: str, message: str
) -> None:
    async with tui.run_test() as pilot:
        await pilot.press("n")
        await fill_form(pilot, name=name, start_date=start, end_date=end)
        await pilot.press("enter")
        await pilot.pause()

        assert isinstance(pilot.app.screen, TripFormScreen)
        assert message in form_error(pilot)


@pytest.mark.parametrize("cancel", ["escape", "button"])
async def test_cancelling_the_form_creates_nothing(
    tui: RecordingApp, db_session: Session, cancel: str
) -> None:
    async with tui.run_test() as pilot:
        await pilot.press("n")
        await fill_form(pilot, name="Never mind")
        if cancel == "escape":
            await pilot.press("escape")
        else:
            await pilot.click("#cancel")
        await pilot.pause()

        assert isinstance(pilot.app.screen, TripListScreen)
    assert db_session.query(Trip).count() == 0


async def test_form_stays_open_when_the_backend_is_down(
    tui: RecordingApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    async with tui.run_test() as pilot:
        await pilot.press("n")
        await fill_form(pilot, name="Camp")
        backend_down(monkeypatch)
        await pilot.press("enter")
        await pilot.pause()
        assert isinstance(pilot.app.screen, BackendUnavailableScreen)

        await pilot.press("r")
        await pilot.pause()
        assert isinstance(pilot.app.screen, TripFormScreen)
        assert pilot.app.screen.query_one("#name", Input).value == "Camp"


# --- Deleting trips ---------------------------------------------------------------


async def test_deletes_a_trip_after_confirmation(
    tui: RecordingApp, db_session: Session, create_trip: Callable[..., Trip]
) -> None:
    create_trip(name="Keep")
    create_trip(name="Delete me")

    async with tui.run_test() as pilot:
        await pilot.press("down", "d")
        screen = pilot.app.screen
        assert isinstance(screen, ConfirmScreen)
        assert screen.question == "Delete trip “Delete me” with all its members and meals?"
        await pilot.press("y")
        await pilot.pause()

        assert table_rows(pilot) == [["Keep", "–", "–"]]
        assert trip_list(pilot).section.border_subtitle == "1 trip"
        assert ("Deleted trip “Delete me”.", "information") in tui.notifications
    assert [trip.name for trip in db_session.query(Trip)] == ["Keep"]


@pytest.mark.parametrize("answer", ["n", "escape"])
async def test_declining_keeps_the_trip(
    tui: RecordingApp, create_trip: Callable[..., Trip], answer: str
) -> None:
    create_trip(name="Keep")

    async with tui.run_test() as pilot:
        await pilot.press("d", answer)
        await pilot.pause()

        assert table_rows(pilot) == [["Keep", "–", "–"]]


async def test_confirm_buttons(tui: RecordingApp, create_trip: Callable[..., Trip]) -> None:
    create_trip(name="Keep")
    create_trip(name="Delete me")

    async with tui.run_test() as pilot:
        await pilot.press("d")
        await pilot.click("#no")
        await pilot.pause()
        assert len(table_rows(pilot)) == 2

        await pilot.press("down", "d")
        await pilot.click("#yes")
        await pilot.pause()
        assert table_rows(pilot) == [["Keep", "–", "–"]]


async def test_confirm_with_arrow_keys_and_enter(
    tui: RecordingApp, create_trip: Callable[..., Trip]
) -> None:
    create_trip(name="Delete me")

    async with tui.run_test() as pilot:
        await pilot.press("d", "left", "enter")  # "No" has the focus; left moves to "Yes"
        await pilot.pause()

        assert table_rows(pilot) == []


async def test_cursor_stays_in_place_after_deleting(
    tui: RecordingApp, create_trip: Callable[..., Trip]
) -> None:
    for name in ("First", "Second", "Third"):
        create_trip(name=name)

    async with tui.run_test() as pilot:
        await pilot.press("down", "d", "y")  # delete "Second"
        await pilot.pause()

        selected = trip_list(pilot).selected_trip
        assert selected is not None
        assert selected.name == "Third"  # the row that moved up, not "First"


async def test_name_column_shrinks_after_a_rename(
    tui: RecordingApp, db_session: Session, create_trip: Callable[..., Trip]
) -> None:
    trip = create_trip(name="A very long name for a summer camp")

    async with tui.run_test() as pilot:
        trip.name = "Camp"
        db_session.commit()
        await pilot.press("r")

        name_column = trip_list(pilot).table.ordered_columns[0]
        assert name_column.content_width == len("Camp")


async def test_delete_without_trips_does_nothing(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        await pilot.press("d")
        assert isinstance(pilot.app.screen, TripListScreen)


async def test_deleting_a_trip_that_is_already_gone(
    tui: RecordingApp,
    db_session: Session,
    create_trip: Callable[..., Trip],
) -> None:
    trip = create_trip(name="Gone")
    trip_id = trip.id

    async with tui.run_test() as pilot:
        db_session.delete(trip)
        db_session.commit()
        await pilot.press("d", "y")
        await pilot.pause()

        assert tui.notifications == [(f"Trip {trip_id} not found.", "error")]
        assert table_rows(pilot) == []


async def test_deleting_while_the_backend_is_down(
    tui: RecordingApp,
    create_trip: Callable[..., Trip],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    create_trip(name="Keep")

    async with tui.run_test() as pilot:
        backend_down(monkeypatch)
        await pilot.press("d", "y")
        await pilot.pause()

        assert isinstance(pilot.app.screen, BackendUnavailableScreen)


# --- Trip view --------------------------------------------------------------------


async def test_opens_a_trip_and_goes_back(
    tui: RecordingApp, create_trip: Callable[..., Trip]
) -> None:
    create_trip(name="Summer camp", start_date=date(2027, 7, 1), end_date=date(2027, 7, 14))

    async with tui.run_test() as pilot:
        await pilot.press("enter")
        await pilot.pause()
        screen = pilot.app.screen
        assert isinstance(screen, TripScreen)
        assert screen.section.border_title == "Summer camp"
        assert screen.section.border_subtitle == "2027-07-01 – 2027-07-14"

        await pilot.press("escape")
        await pilot.pause()
        assert isinstance(pilot.app.screen, TripListScreen)


async def test_trip_view_reload_shows_changes_made_elsewhere(
    tui: RecordingApp, db_session: Session, create_trip: Callable[..., Trip]
) -> None:
    trip = create_trip(name="Summer camp")

    async with tui.run_test() as pilot:
        await pilot.press("enter")
        trip.name = "Summer camp 2027"
        db_session.commit()
        await pilot.press("r")

        screen = pilot.app.screen
        assert isinstance(screen, TripScreen)
        assert screen.section.border_title == "Summer camp 2027"
        assert screen.section.border_subtitle == "no dates"

        await pilot.press("escape")
        await pilot.pause()
        assert table_rows(pilot) == [["Summer camp 2027", "–", "–"]]


async def test_trip_view_of_a_deleted_trip_goes_back(
    tui: RecordingApp, db_session: Session, create_trip: Callable[..., Trip]
) -> None:
    trip = create_trip(name="Gone")

    async with tui.run_test() as pilot:
        await pilot.press("enter")
        db_session.delete(trip)
        db_session.commit()
        await pilot.press("r")
        await pilot.pause()

        assert isinstance(pilot.app.screen, TripListScreen)
        assert tui.notifications == [("Trip “Gone” no longer exists.", "warning")]
        assert table_rows(pilot) == []


async def test_trip_view_backend_errors(
    tui: RecordingApp,
    create_trip: Callable[..., Trip],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    create_trip(name="Camp")

    async with tui.run_test() as pilot:
        await pilot.press("enter")
        backend_answers(monkeypatch, 500)
        await pilot.press("r")
        assert tui.notifications == [("Something broke.", "error")]
        assert isinstance(pilot.app.screen, TripScreen)

        backend_down(monkeypatch)
        await pilot.press("r")
        await pilot.pause()
        assert isinstance(pilot.app.screen, BackendUnavailableScreen)


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (date(2027, 7, 1), date(2027, 7, 14), "2027-07-01 – 2027-07-14"),
        (date(2027, 7, 1), None, "from 2027-07-01"),
        (None, date(2027, 7, 14), "until 2027-07-14"),
        (None, None, "no dates"),
    ],
)
def test_format_dates(start: date | None, end: date | None, expected: str) -> None:
    from tripkit.api.schemas import TripRead

    trip = TripRead(id=1, name="Camp", start_date=start, end_date=end)
    assert format_dates(trip) == expected


# --- Editing a trip ---------------------------------------------------------------


async def open_trip_view(pilot: Pilot[None]) -> TripScreen:
    await pilot.press("enter")
    await pilot.pause()
    screen = pilot.app.screen
    assert isinstance(screen, TripScreen)
    return screen


async def test_edits_a_trip(
    tui: RecordingApp, db_session: Session, create_trip: Callable[..., Trip]
) -> None:
    trip = create_trip(name="Summer camp", start_date=date(2027, 7, 1), end_date=date(2027, 7, 14))

    async with tui.run_test() as pilot:
        screen = await open_trip_view(pilot)
        await pilot.press("e")
        form = pilot.app.screen
        assert isinstance(form, TripFormScreen)
        assert (form.value("name"), form.value("start-date"), form.value("end-date")) == (
            "Summer camp",
            "2027-07-01",
            "2027-07-14",
        )

        await fill_form(pilot, name="Summer camp 2027", end_date="")
        await pilot.press("enter")
        await pilot.pause()

        assert pilot.app.screen is screen
        assert screen.section.border_title == "Summer camp 2027"
        assert screen.section.border_subtitle == "from 2027-07-01"
        assert ("Saved trip “Summer camp 2027”.", "information") in tui.notifications
    db_session.refresh(trip)
    assert (trip.name, trip.end_date) == ("Summer camp 2027", None)


async def test_editing_shows_validation_errors(
    tui: RecordingApp, create_trip: Callable[..., Trip]
) -> None:
    create_trip(name="Summer camp", start_date=date(2027, 7, 1))

    async with tui.run_test() as pilot:
        await open_trip_view(pilot)
        await pilot.press("e")
        await fill_form(pilot, end_date="2027-06-30")
        await pilot.press("enter")
        await pilot.pause()

        assert isinstance(pilot.app.screen, TripFormScreen)
        assert "The end date can't be before the start date." in form_error(pilot)


async def test_cancelling_an_edit_changes_nothing(
    tui: RecordingApp, create_trip: Callable[..., Trip]
) -> None:
    create_trip(name="Summer camp")

    async with tui.run_test() as pilot:
        screen = await open_trip_view(pilot)
        await pilot.press("e")
        await fill_form(pilot, name="Never mind")
        await pilot.press("escape")
        await pilot.pause()

        assert pilot.app.screen is screen
        assert screen.section.border_title == "Summer camp"
        assert tui.notifications == []
