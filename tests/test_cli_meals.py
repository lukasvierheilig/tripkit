import json
from collections.abc import Callable

import pytest
from typer.testing import CliRunner

from tripkit.cli import common
from tripkit.cli.main import app
from tripkit.domain.units import Unit
from tripkit.models import Ingredient, Meal, Trip

CreateTrip = Callable[..., Trip]
CreateMeal = Callable[..., Meal]
CreateIngredient = Callable[..., Ingredient]

runner = CliRunner()
pytestmark = pytest.mark.usefixtures("backend")


def tripkit(*args: str, input: str | None = None):
    return runner.invoke(app, list(args), input=input)


class TestMealAdd:
    def test_confirms_and_suggests_next_step(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        result = tripkit("meal", "add", "Pasta bolognese", "--trip", str(trip.id))

        assert result.exit_code == 0
        assert "Added meal" in result.stdout and "Pasta bolognese" in result.stdout
        assert "tripkit ingredient add" in result.stdout

    def test_json(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        result = tripkit("meal", "add", "Dinner", "-t", str(trip.id), "--json")

        meal = json.loads(result.stdout)
        assert meal["name"] == "Dinner"
        assert meal["ingredients"] == []

    def test_unknown_trip(self) -> None:
        result = tripkit("meal", "add", "Dinner", "--trip", "999")

        assert result.exit_code == 1
        assert "Trip 999 not found." in result.stderr


class TestMealList:
    def test_table_with_ingredients(self, create_trip: CreateTrip, create_meal: CreateMeal) -> None:
        trip = create_trip()
        create_meal(
            trip=trip,
            name="Pasta",
            ingredients=[("pasta", 125, Unit.G), ("tomatoes", 2, Unit.PCS)],
        )

        result = tripkit("meal", "list", "--trip", str(trip.id))

        assert result.exit_code == 0
        assert "Pasta" in result.stdout
        assert "pasta 125 g, tomatoes 2 pcs" in result.stdout

    def test_empty(self, create_trip: CreateTrip) -> None:
        trip = create_trip()

        assert "has no meals yet" in tripkit("meal", "list", "-t", str(trip.id)).stdout


class TestMealShow:
    def test_lists_ingredients_with_ids(self, create_meal: CreateMeal) -> None:
        meal = create_meal(name="Breakfast", ingredients=[("oats", 0.08, Unit.KG)])

        result = tripkit("meal", "show", str(meal.id))

        assert result.exit_code == 0
        assert "Breakfast" in result.stdout
        assert str(meal.ingredients[0].id) in result.stdout
        assert "0.08 kg" in result.stdout

    def test_without_ingredients_explains_how_to_add(self, create_meal: CreateMeal) -> None:
        meal = create_meal()

        assert "No ingredients yet" in tripkit("meal", "show", str(meal.id)).stdout

    def test_unknown_meal(self) -> None:
        result = tripkit("meal", "show", "999")

        assert result.exit_code == 1
        assert result.stderr == "Error: Meal 999 not found.\n"


class TestMealUpdate:
    def test_renames(self, create_meal: CreateMeal) -> None:
        meal = create_meal(name="Old")

        result = tripkit("meal", "update", str(meal.id), "--name", "New")

        assert result.exit_code == 0
        assert "Renamed meal" in result.stdout and "New" in result.stdout

    def test_nothing_to_change_is_a_usage_error(self, create_meal: CreateMeal) -> None:
        meal = create_meal()

        assert tripkit("meal", "update", str(meal.id)).exit_code == 2


class TestMealRemove:
    def test_force(self, create_meal: CreateMeal) -> None:
        meal = create_meal()

        result = tripkit("meal", "remove", str(meal.id), "--force")

        assert result.exit_code == 0
        assert tripkit("meal", "show", str(meal.id)).exit_code == 1

    def test_confirmation_mentions_ingredients(
        self, create_meal: CreateMeal, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(common, "is_interactive", lambda: True)
        meal = create_meal(name="Pasta", ingredients=[("pasta", 125, Unit.G)])

        result = tripkit("meal", "remove", str(meal.id), input="y\n")

        assert result.exit_code == 0
        assert '"Pasta" and its 1 ingredients?' in result.stdout

    def test_refuses_without_force_when_not_interactive(self, create_meal: CreateMeal) -> None:
        meal = create_meal()

        result = tripkit("meal", "remove", str(meal.id))

        assert result.exit_code == 1
        assert "--force" in result.stderr


class TestIngredientAdd:
    def test_adds_to_the_meal(self, create_meal: CreateMeal) -> None:
        meal = create_meal()

        result = tripkit("ingredient", "add", "pasta", "125", "g", "--meal", str(meal.id))

        assert result.exit_code == 0
        assert f"Added pasta (125 g) per person to meal {meal.id}" in result.stdout
        shown = json.loads(tripkit("meal", "show", str(meal.id), "--json").stdout)
        assert [(i["name"], i["amount"], i["unit"]) for i in shown["ingredients"]] == [
            ("pasta", 125, "g")
        ]

    def test_unknown_unit_is_a_usage_error(self, create_meal: CreateMeal) -> None:
        meal = create_meal()

        result = tripkit("ingredient", "add", "milk", "1", "cups", "-m", str(meal.id))

        assert result.exit_code == 2

    def test_invalid_amount_is_explained(self, create_meal: CreateMeal) -> None:
        meal = create_meal()

        result = tripkit("ingredient", "add", "salt", "0", "g", "-m", str(meal.id))

        assert result.exit_code == 1
        assert "Amount must be greater than 0." in result.stderr

    def test_unknown_meal(self) -> None:
        result = tripkit("ingredient", "add", "salt", "1", "g", "--meal", "999")

        assert result.exit_code == 1
        assert "Meal 999 not found." in result.stderr


class TestIngredientUpdate:
    def test_changes_amount_and_unit(self, create_ingredient: CreateIngredient) -> None:
        ingredient = create_ingredient(name="pasta", amount=125, unit=Unit.G)

        result = tripkit("ingredient", "update", str(ingredient.id), "-a", "0.15", "-u", "kg")

        assert result.exit_code == 0
        assert "pasta (0.15 kg) per person" in result.stdout

    def test_nothing_to_change_is_a_usage_error(self, create_ingredient: CreateIngredient) -> None:
        ingredient = create_ingredient()

        assert tripkit("ingredient", "update", str(ingredient.id)).exit_code == 2

    def test_unknown_ingredient(self) -> None:
        result = tripkit("ingredient", "update", "999", "--amount", "1")

        assert result.exit_code == 1
        assert "Ingredient 999 not found." in result.stderr


class TestIngredientRemove:
    def test_force(self, create_ingredient: CreateIngredient) -> None:
        ingredient = create_ingredient(name="salt")

        result = tripkit("ingredient", "remove", str(ingredient.id), "--force")

        assert result.exit_code == 0
        assert f"Removed salt from meal {ingredient.meal_id}." in result.stdout

    def test_asks_for_confirmation(
        self, create_ingredient: CreateIngredient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(common, "is_interactive", lambda: True)
        ingredient = create_ingredient(name="salt", amount=1, unit=Unit.G)

        result = tripkit("ingredient", "remove", str(ingredient.id), input="n\n")

        assert result.exit_code == 1
        assert f"Remove salt (1 g) from meal {ingredient.meal_id}?" in result.stdout
