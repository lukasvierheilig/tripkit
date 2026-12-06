import json
from collections.abc import Callable
from datetime import date

import pytest
from typer.testing import CliRunner

from tripkit.cli import common
from tripkit.cli.main import app
from tripkit.models import Trip

CreateTrip = Callable[..., Trip]

runner = CliRunner()
pytestmark = pytest.mark.usefixtures("backend")


def tripkit(*args: str, input: str | None = None):
    return runner.invoke(app, list(args), input=input)


class TestCreate:
    def test_confirms_creation(self) -> None:
        result = tripkit("trip", "create", "Summer camp", "--start", "2027-07-01")

        assert result.exit_code == 0
        assert result.stdout.startswith("Created trip ")
        assert "Summer camp" in result.stdout

    def test_json_output(self) -> None:
        result = tripkit("trip", "create", "Summer camp", "--end", "2027-07-05", "--json")

        trip = json.loads(result.stdout)
        assert trip["name"] == "Summer camp"
        assert trip["start_date"] is None
        assert trip["end_date"] == "2027-07-05"

    def test_invalid_date_format_is_a_usage_error(self) -> None:
        result = tripkit("trip", "create", "Trip", "--start", "01.07.2027")

        assert result.exit_code == 2

    def test_backend_validation_error_is_shown(self) -> None:
        result = tripkit("trip", "create", "Trip", "--start", "2027-07-05", "--end", "2027-07-01")

        assert result.exit_code == 1
        assert result.stdout == ""
        assert "The end date can't be before the start date." in result.stderr


class TestPrinting:
    def test_names_are_printed_as_typed(self) -> None:
        """Rich markup in a name must not be interpreted."""
        created = tripkit("trip", "create", "[bold]Camp[/bold] [red]x")
        listed = tripkit("trip", "list")
        shown = tripkit("trip", "show", "1")

        for result in (created, listed, shown):
            assert "[bold]Camp[/bold] [red]x" in result.stdout


class TestList:
    def test_empty_list_explains_how_to_start(self) -> None:
        result = tripkit("trip", "list")

        assert result.exit_code == 0
        assert "No trips yet" in result.stdout

    def test_shows_trips_in_a_table(self, create_trip: CreateTrip) -> None:
        create_trip(name="Ski trip", start_date=date(2027, 2, 1), end_date=date(2027, 2, 7))
        create_trip(name="Summer camp")

        result = tripkit("trip", "list")

        assert result.exit_code == 0
        assert "Ski trip" in result.stdout
        assert "2027-02-01 – 2027-02-07" in result.stdout
        assert "Summer camp" in result.stdout

    def test_json_output(self, create_trip: CreateTrip) -> None:
        trip = create_trip(name="Ski trip")

        result = tripkit("trip", "list", "--json")

        assert json.loads(result.stdout) == [
            {"id": trip.id, "name": "Ski trip", "start_date": None, "end_date": None}
        ]


class TestShow:
    def test_shows_the_trip(self, create_trip: CreateTrip) -> None:
        trip = create_trip(name="Ski trip", start_date=date(2027, 2, 1))

        result = tripkit("trip", "show", str(trip.id))

        assert result.exit_code == 0
        assert "Ski trip" in result.stdout
        assert "2027-02-01 – ?" in result.stdout

    def test_unknown_trip(self) -> None:
        result = tripkit("trip", "show", "999")

        assert result.exit_code == 1
        assert result.stderr == "Error: Trip 999 not found.\n"


class TestUpdate:
    def test_changes_the_given_fields(self, create_trip: CreateTrip) -> None:
        trip = create_trip(name="Old", start_date=date(2027, 7, 1))

        result = tripkit("trip", "update", str(trip.id), "--name", "New", "--json")

        assert result.exit_code == 0
        assert json.loads(result.stdout)["name"] == "New"
        assert json.loads(result.stdout)["start_date"] == "2027-07-01"

    def test_clear_dates(self, create_trip: CreateTrip) -> None:
        trip = create_trip(start_date=date(2027, 7, 1), end_date=date(2027, 7, 5))

        result = tripkit("trip", "update", str(trip.id), "--clear-dates", "--json")

        assert json.loads(result.stdout)["start_date"] is None
        assert json.loads(result.stdout)["end_date"] is None

    def test_nothing_to_change_is_a_usage_error(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        result = tripkit("trip", "update", str(trip.id))

        assert result.exit_code == 2
        assert "nothing to change" in result.stderr

    def test_clear_dates_conflicts_with_new_dates(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        result = tripkit("trip", "update", str(trip.id), "--clear-dates", "--start", "2027-07-01")

        assert result.exit_code == 2


class TestDelete:
    def test_force_deletes_without_asking(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        result = tripkit("trip", "delete", str(trip.id), "--force")

        assert result.exit_code == 0
        assert f"Deleted trip {trip.id}." in result.stdout
        assert tripkit("trip", "show", str(trip.id)).exit_code == 1

    def test_asks_for_confirmation(
        self, create_trip: CreateTrip, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(common, "is_interactive", lambda: True)
        trip = create_trip(name="Ski trip")

        result = tripkit("trip", "delete", str(trip.id), input="y\n")

        assert result.exit_code == 0
        assert "Delete trip" in result.stdout and '"Ski trip"' in result.stdout
        assert tripkit("trip", "show", str(trip.id)).exit_code == 1

    def test_declining_keeps_the_trip(
        self, create_trip: CreateTrip, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(common, "is_interactive", lambda: True)
        trip = create_trip()

        result = tripkit("trip", "delete", str(trip.id), input="n\n")

        assert result.exit_code == 1
        assert "aborted" in result.stderr
        assert tripkit("trip", "show", str(trip.id)).exit_code == 0

    def test_refuses_without_force_when_not_interactive(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        result = tripkit("trip", "delete", str(trip.id))

        assert result.exit_code == 1
        assert "--force" in result.stderr
        assert tripkit("trip", "show", str(trip.id)).exit_code == 0

    def test_unknown_trip(self) -> None:
        result = tripkit("trip", "delete", "999", "--force")

        assert result.exit_code == 1
        assert "Trip 999 not found." in result.stderr
