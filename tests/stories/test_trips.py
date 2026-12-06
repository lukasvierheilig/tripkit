"""Story tests: trips (US-01 to US-05). See docs/user-stories.md."""

import pytest

from .cli import created_id, data, fails, ok, tripkit

pytestmark = pytest.mark.usefixtures("backend")


def test_us01_cli_creates_a_trip() -> None:
    assert "Created trip" in ok("trip", "create", "  Summer camp  ", "--start", "2027-07-01")
    ok("trip", "create", "Ski weekend")

    trips = data("trip", "list")
    assert [(t["name"], t["start_date"], t["end_date"]) for t in trips] == [
        ("Summer camp", "2027-07-01", None),
        ("Ski weekend", None, None),
    ]


def test_us01_cli_explains_invalid_input_and_creates_nothing() -> None:
    error = fails("trip", "create", "Camp", "--start", "2027-07-14", "--end", "2027-07-01")
    assert "The end date can't be before the start date." in error
    assert "Name" in fails("trip", "create", " ")
    assert "Name" in fails("trip", "create", "x" * 201)

    assert data("trip", "list") == []


def test_us02_cli_lists_all_trips_with_their_dates() -> None:
    assert "No trips yet. Create one with: tripkit trip create" in ok("trip", "list")

    ok("trip", "create", "Summer camp", "--start", "2027-07-01", "--end", "2027-07-14")
    ok("trip", "create", "Ski weekend")

    listing = ok("trip", "list")
    assert listing.index("Summer camp") < listing.index("Ski weekend")  # oldest first
    assert "2027-07-01 – 2027-07-14" in listing


def test_us03_cli_opens_a_trip() -> None:
    trip = created_id("trip", "create", "Summer camp", "--start", "2027-07-01")

    shown = ok("trip", "show", trip)
    assert "Summer camp" in shown
    assert "2027-07-01" in shown
    # Its members, meals and shopping list are a command away, by the same ID.
    ok("member", "list", "--trip", trip)
    ok("meal", "list", "--trip", trip)
    ok("shopping-list", "--trip", trip)


def test_us04_cli_edits_a_trip() -> None:
    trip = created_id("trip", "create", "Summer camp", "--start", "2027-07-01")

    ok("trip", "update", trip, "--name", "Summer camp 2027", "--end", "2027-07-14")
    assert data("trip", "show", trip) | {"id": 0} == {
        "id": 0,
        "name": "Summer camp 2027",
        "start_date": "2027-07-01",
        "end_date": "2027-07-14",
    }

    # The rules apply to the combination of old and new values.
    assert "end date can't be before" in fails("trip", "update", trip, "--end", "2027-06-30")

    ok("trip", "update", trip, "--clear-dates")
    shown = data("trip", "show", trip)
    assert (shown["start_date"], shown["end_date"]) == (None, None)


@pytest.mark.usefixtures("at_a_terminal")
def test_us05_cli_deletes_a_trip_after_confirmation() -> None:
    trip = created_id("trip", "create", "Summer camp")
    ok("member", "add", "Anna", "--trip", trip)
    ok("meal", "add", "Pasta night", "--trip", trip)

    declined = tripkit("trip", "delete", trip, answer="n\n")
    assert declined.exit_code == 1
    assert "aborted" in declined.stderr
    assert [t["name"] for t in data("trip", "list")] == ["Summer camp"]

    ok("trip", "delete", trip, answer="y\n")
    assert data("trip", "list") == []
    assert "not found" in fails("member", "list", "--trip", trip)  # members and meals went too
