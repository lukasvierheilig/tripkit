import json
from collections.abc import Callable

import pytest
from typer.testing import CliRunner

from tripkit.cli.common import format_amount
from tripkit.cli.main import app
from tripkit.domain.units import Unit
from tripkit.models import Meal, Member, Trip

CreateTrip = Callable[..., Trip]
CreateMember = Callable[..., Member]
CreateMeal = Callable[..., Meal]

runner = CliRunner()
pytestmark = pytest.mark.usefixtures("backend")


def tripkit(*args: str):
    return runner.invoke(app, list(args))


@pytest.fixture
def planned_trip(
    create_trip: CreateTrip, create_member: CreateMember, create_meal: CreateMeal
) -> Trip:
    trip = create_trip(name="Summer camp")
    create_member(trip=trip, name="Anna", portion_factor=0.5, dietary_restrictions=["vegetarian"])
    create_member(trip=trip, name="Ben", portion_factor=2)
    create_meal(trip=trip, ingredients=[("pasta", 400, Unit.G), ("eggs", 1, Unit.PCS)])
    return trip


def test_shows_items_and_restrictions(planned_trip: Trip) -> None:
    result = tripkit("shopping-list", "--trip", str(planned_trip.id))

    assert result.exit_code == 0
    assert "Shopping list for Summer camp" in result.stdout
    assert "2.5 portions" in result.stdout
    assert "1 kg" in result.stdout  # pasta: 400 g * 2.5
    assert "3 pcs" in result.stdout  # eggs: 2.5 rounded up
    assert "vegetarian: Anna" in result.stdout


def test_json(planned_trip: Trip) -> None:
    result = tripkit("shopping-list", "-t", str(planned_trip.id), "--json")

    data = json.loads(result.stdout)
    assert data["total_portions"] == 2.5
    assert data["items"] == [
        {"name": "eggs", "amount": 3, "unit": "pcs"},
        {"name": "pasta", "amount": 1, "unit": "kg"},
    ]


def test_without_members_explains_why_nothing_is_listed(
    create_trip: CreateTrip, create_meal: CreateMeal
) -> None:
    trip = create_trip()
    create_meal(trip=trip, ingredients=[("pasta", 125, Unit.G)])

    result = tripkit("shopping-list", "--trip", str(trip.id))

    assert result.exit_code == 0
    assert "the trip has no members" in result.stdout
    assert "tripkit member add" in result.stdout


def test_without_ingredients_explains_why_nothing_is_listed(
    create_trip: CreateTrip, create_member: CreateMember
) -> None:
    trip = create_trip()
    create_member(trip=trip)

    result = tripkit("shopping-list", "--trip", str(trip.id))

    assert "1 portion)" in result.stdout
    assert "no ingredients are planned" in result.stdout
    assert "tripkit meal add" in result.stdout


def test_without_restrictions_has_no_restrictions_section(
    create_trip: CreateTrip, create_member: CreateMember, create_meal: CreateMeal
) -> None:
    trip = create_trip()
    create_member(trip=trip)
    create_meal(trip=trip, ingredients=[("rice", 100, Unit.G)])

    result = tripkit("shopping-list", "--trip", str(trip.id))

    assert "rice" in result.stdout
    assert "Dietary restrictions" not in result.stdout


def test_unknown_trip() -> None:
    result = tripkit("shopping-list", "--trip", "999")

    assert result.exit_code == 1
    assert result.stderr == "Error: Trip 999 not found.\n"


@pytest.mark.parametrize(
    ("value", "unit", "expected"),
    [
        (125, "g", "125 g"),
        (0.5, "kg", "0.5 kg"),
        (1234.567, "kg", "1234.567 kg"),  # not rounded to 1234.57
        (50_000_000, "kg", "50000000 kg"),  # not 5e+07
        (0.001, "kg", "0.001 kg"),
    ],
)
def test_amounts_are_written_out(value: float, unit: str, expected: str) -> None:
    assert format_amount(value, unit) == expected
