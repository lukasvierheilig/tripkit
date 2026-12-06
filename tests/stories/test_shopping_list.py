"""Story tests: the shopping list (US-17, US-18). See docs/user-stories.md."""

import pytest

from .cli import created_id, data, ok

pytestmark = pytest.mark.usefixtures("backend")


@pytest.fixture
def trip(trip: str) -> str:
    """The trip with two meals; the members are added by each test."""
    dinner = created_id("meal", "add", "Pasta night", "--trip", trip)
    ok("ingredient", "add", "Pasta", "125", "g", "--meal", dinner)
    ok("ingredient", "add", "milk", "0.4", "l", "--meal", dinner)
    lunch = created_id("meal", "add", "Lunch", "--trip", trip)
    ok("ingredient", "add", "pasta ", "0.2", "kg", "--meal", lunch)
    ok("ingredient", "add", "eggs", "1.5", "pcs", "--meal", lunch)
    return trip


def test_us17_cli_shows_what_to_buy(trip: str) -> None:
    ok("member", "add", "Anna", "--trip", trip, "-p", "0.5")
    ok("member", "add", "Ben", "--trip", trip, "-p", "1.5")
    ok("member", "add", "Cleo", "--trip", trip, "-p", "1.5")  # 3.5 portions

    shopping_list = data("shopping-list", "--trip", trip)

    assert shopping_list["total_portions"] == 3.5
    assert [(i["name"], i["amount"], i["unit"]) for i in shopping_list["items"]] == [
        ("eggs", 6, "pcs"),  # 1.5 × 3.5 = 5.25, rounded up
        ("milk", 1.4, "l"),  # 0.4 l × 3.5 = 1400 ml, shown in l
        ("Pasta", 1.138, "kg"),  # (125 g + 200 g) × 3.5 = 1137.5 g → 1138 g; one line
    ]
    printed = ok("shopping-list", "--trip", trip)
    assert "3.5 portions" in printed
    assert "1.138 kg" in printed


def test_us17_cli_explains_an_empty_list(trip: str) -> None:
    printed = ok("shopping-list", "--trip", trip)

    assert data("shopping-list", "--trip", trip)["items"] == []
    assert "no members" in printed.lower()


def test_us18_cli_shows_who_has_which_dietary_restriction(trip: str) -> None:
    ok("member", "add", "Anna", "--trip", trip, "-r", "vegetarian", "-r", "gluten-free")
    ok("member", "add", "Ben", "--trip", trip, "-r", "vegetarian")

    printed = ok("shopping-list", "--trip", trip)

    assert "vegetarian: Anna, Ben" in printed
    assert "gluten-free: Anna" in printed
