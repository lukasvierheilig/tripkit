import json
from collections.abc import Callable

import pytest
from typer.testing import CliRunner

from tripkit.cli import common
from tripkit.cli.main import app
from tripkit.models import Member, Trip

CreateTrip = Callable[..., Trip]
CreateMember = Callable[..., Member]

runner = CliRunner()
pytestmark = pytest.mark.usefixtures("backend")


def tripkit(*args: str, input: str | None = None):
    return runner.invoke(app, list(args), input=input)


class TestAdd:
    @pytest.mark.parametrize("value", ["nan", "inf"])
    def test_rejects_non_finite_portion_factor(self, create_trip: CreateTrip, value: str) -> None:
        trip = create_trip()

        result = tripkit("member", "add", "Anna", "--trip", str(trip.id), "--portion", value)

        assert result.exit_code == 1
        assert "Numbers must be finite" in result.stderr

    def test_confirms_and_stores_all_fields(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        result = tripkit(
            "member", "add", "Anna", "--trip", str(trip.id),
            "--portion", "0.5", "-r", "vegetarian", "-r", "gluten-free",
        )  # fmt: skip

        assert result.exit_code == 0
        assert f"Added Anna to trip {trip.id}" in result.stdout
        member = json.loads(tripkit("member", "list", "-t", str(trip.id), "--json").stdout)[0]
        assert member["portion_factor"] == 0.5
        assert member["dietary_restrictions"] == ["vegetarian", "gluten-free"]

    def test_trip_is_required(self) -> None:
        result = tripkit("member", "add", "Anna")

        assert result.exit_code == 2

    def test_duplicate_name_is_an_error(self, create_member: CreateMember) -> None:
        anna = create_member(name="Anna")

        result = tripkit("member", "add", "anna", "--trip", str(anna.trip_id))

        assert result.exit_code == 1
        assert 'A member named "anna" already exists' in result.stderr

    def test_invalid_portion_is_explained(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        result = tripkit("member", "add", "Anna", "--trip", str(trip.id), "--portion", "0")

        assert result.exit_code == 1
        assert "Portion factor" in result.stderr

    def test_unknown_trip(self) -> None:
        result = tripkit("member", "add", "Anna", "--trip", "999")

        assert result.exit_code == 1
        assert "Trip 999 not found." in result.stderr


class TestList:
    def test_table_with_total_portions(
        self, create_trip: CreateTrip, create_member: CreateMember
    ) -> None:
        trip = create_trip()
        create_member(trip=trip, name="Anna", portion_factor=0.5, dietary_restrictions=["vegan"])
        create_member(trip=trip, name="Ben", portion_factor=1.5)

        result = tripkit("member", "list", "--trip", str(trip.id))

        assert result.exit_code == 0
        assert "Anna" in result.stdout and "vegan" in result.stdout
        assert "Ben" in result.stdout
        assert "2 members, 2 portions in total." in result.stdout

    def test_singular_for_one(self, create_member: CreateMember) -> None:
        member = create_member(portion_factor=1)

        result = tripkit("member", "list", "--trip", str(member.trip_id))

        assert "1 member, 1 portion in total." in result.stdout

    def test_empty_trip_explains_how_to_add(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        result = tripkit("member", "list", "--trip", str(trip.id))

        assert "has no members yet" in result.stdout


class TestShow:
    def test_shows_the_member(self, create_member: CreateMember) -> None:
        member = create_member(name="Anna", portion_factor=1.5, dietary_restrictions=["vegan"])

        result = tripkit("member", "show", str(member.id))

        assert result.exit_code == 0
        assert "Anna" in result.stdout
        assert "Portion factor: 1.5" in result.stdout
        assert "Dietary restrictions: vegan" in result.stdout

    def test_unknown_member(self) -> None:
        result = tripkit("member", "show", "999")

        assert result.exit_code == 1
        assert result.stderr == "Error: Member 999 not found.\n"


class TestUpdate:
    def test_replaces_restrictions(self, create_member: CreateMember) -> None:
        member = create_member(dietary_restrictions=["vegan"])

        result = tripkit(
            "member", "update", str(member.id), "-r", "vegetarian", "-r", "nut-free", "--json"
        )

        assert json.loads(result.stdout)["dietary_restrictions"] == ["vegetarian", "nut-free"]

    def test_clear_restrictions(self, create_member: CreateMember) -> None:
        member = create_member(dietary_restrictions=["vegan"])

        result = tripkit("member", "update", str(member.id), "--clear-restrictions", "--json")

        assert json.loads(result.stdout)["dietary_restrictions"] == []

    def test_portion_and_name(self, create_member: CreateMember) -> None:
        member = create_member(name="Anna")

        result = tripkit("member", "update", str(member.id), "--name", "Anne", "-p", "2")

        assert result.exit_code == 0
        assert "Anne" in result.stdout
        assert "Portion factor: 2" in result.stdout

    def test_nothing_to_change_is_a_usage_error(self, create_member: CreateMember) -> None:
        member = create_member()

        result = tripkit("member", "update", str(member.id))

        assert result.exit_code == 2
        assert "nothing to change" in result.stderr

    def test_clear_conflicts_with_new_restrictions(self, create_member: CreateMember) -> None:
        member = create_member()

        result = tripkit("member", "update", str(member.id), "--clear-restrictions", "-r", "vegan")

        assert result.exit_code == 2


class TestRemove:
    def test_force_removes_without_asking(self, create_member: CreateMember) -> None:
        member = create_member(name="Anna")

        result = tripkit("member", "remove", str(member.id), "--force")

        assert result.exit_code == 0
        assert f"Removed Anna from trip {member.trip_id}." in result.stdout
        assert tripkit("member", "show", str(member.id)).exit_code == 1

    def test_asks_for_confirmation(
        self, create_member: CreateMember, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(common, "is_interactive", lambda: True)
        member = create_member(name="Anna")

        result = tripkit("member", "remove", str(member.id), input="n\n")

        assert result.exit_code == 1
        assert f"Remove Anna from trip {member.trip_id}?" in result.stdout
        assert tripkit("member", "show", str(member.id)).exit_code == 0

    def test_refuses_without_force_when_not_interactive(self, create_member: CreateMember) -> None:
        member = create_member()

        result = tripkit("member", "remove", str(member.id))

        assert result.exit_code == 1
        assert "--force" in result.stderr
