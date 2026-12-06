"""Story tests: meals and ingredients (US-10 to US-16). See docs/user-stories.md."""

import pytest

from .cli import created_id, data, fails, ok, tripkit

pytestmark = pytest.mark.usefixtures("backend")


@pytest.fixture
def pasta_night(trip: str) -> str:
    meal = created_id("meal", "add", "Pasta night", "--trip", trip)
    ok("ingredient", "add", "pasta", "125", "g", "--meal", meal)
    ok("ingredient", "add", "tomatoes", "2", "pcs", "--meal", meal)
    return meal


def meals(trip: str) -> dict[str, list[tuple[str, float, str]]]:
    """Meal name → its ingredients as (name, amount, unit)."""
    return {
        m["name"]: [(i["name"], i["amount"], i["unit"]) for i in m["ingredients"]]
        for m in data("meal", "list", "--trip", trip)
    }


def ingredient_id(meal: str, name: str) -> str:
    ingredients = data("meal", "show", meal)["ingredients"]
    return str(next(i["id"] for i in ingredients if i["name"] == name))


def test_us10_cli_adds_a_meal(trip: str) -> None:
    assert "Added meal" in ok("meal", "add", "Pasta night", "--trip", trip)
    ok("meal", "add", "Breakfast", "--trip", trip)

    assert list(meals(trip)) == ["Pasta night", "Breakfast"]


@pytest.mark.usefixtures("pasta_night")
def test_us11_cli_shows_the_meals_and_their_ingredients(trip: str) -> None:
    listing = ok("meal", "list", "--trip", trip)
    for text in ("Pasta night", "pasta 125 g", "tomatoes 2 pcs"):
        assert text in listing


def test_us12_cli_renames_a_meal(trip: str, pasta_night: str) -> None:
    ok("meal", "update", pasta_night, "--name", "Spaghetti night")

    assert list(meals(trip)) == ["Spaghetti night"]


@pytest.mark.usefixtures("at_a_terminal")
def test_us13_cli_removes_a_meal_after_confirmation(trip: str, pasta_night: str) -> None:
    ok("member", "add", "Anna", "--trip", trip)

    assert tripkit("meal", "remove", pasta_night, answer="n\n").exit_code == 1
    assert list(meals(trip)) == ["Pasta night"]

    ok("meal", "remove", pasta_night, answer="y\n")
    assert meals(trip) == {}
    assert data("shopping-list", "--trip", trip)["items"] == []  # its ingredients are gone


def test_us14_cli_adds_ingredients(trip: str) -> None:
    meal = created_id("meal", "add", "Pasta night", "--trip", trip)

    assert "Added pasta (125 g) per person" in ok(
        "ingredient", "add", "pasta", "125", "g", "--meal", meal
    )
    assert "Amount must be at least 0.001." in fails(
        "ingredient", "add", "rice", "0", "g", "--meal", meal
    )
    assert tripkit("ingredient", "add", "rice", "1", "cups", "--meal", meal).exit_code == 2

    assert meals(trip) == {"Pasta night": [("pasta", 125, "g")]}


def test_us15_cli_edits_an_ingredient(trip: str, pasta_night: str) -> None:
    pasta = ingredient_id(pasta_night, "pasta")

    ok("ingredient", "update", pasta, "--name", "spaghetti", "-a", "0.15", "-u", "kg")

    assert meals(trip)["Pasta night"][0] == ("spaghetti", 0.15, "kg")


@pytest.mark.usefixtures("at_a_terminal")
def test_us16_cli_removes_an_ingredient_after_confirmation(trip: str, pasta_night: str) -> None:
    pasta = ingredient_id(pasta_night, "pasta")

    assert tripkit("ingredient", "remove", pasta, answer="n\n").exit_code == 1
    ok("ingredient", "remove", pasta, answer="y\n")

    assert meals(trip) == {"Pasta night": [("tomatoes", 2, "pcs")]}
