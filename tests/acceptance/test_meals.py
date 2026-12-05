"""Scenarios: meals and their ingredients."""

import pytest

from tripkit.domain.units import Unit

from .drivers import Driver, Ingredient, Meal, Trip

pytestmark = [pytest.mark.anyio, pytest.mark.planned("tui", release="0.2.0", step="4.4")]

PASTA = Ingredient("pasta", 125, Unit.G)
TOMATOES = Ingredient("tomatoes", 2, Unit.PCS)


@pytest.fixture
async def summer_camp(driver: Driver) -> str:
    await driver.create_trip(Trip("Summer camp"))
    return "Summer camp"


async def test_plan_meals_with_ingredients(driver: Driver, summer_camp: str) -> None:
    await driver.add_meal(summer_camp, "Pasta night")
    await driver.add_ingredient(summer_camp, "Pasta night", PASTA)
    await driver.add_ingredient(summer_camp, "Pasta night", TOMATOES)
    await driver.add_meal(summer_camp, "Breakfast")

    assert await driver.meals(summer_camp) == [
        Meal("Pasta night", (PASTA, TOMATOES)),
        Meal("Breakfast"),
    ]


async def test_rename_a_meal(driver: Driver, summer_camp: str) -> None:
    await driver.add_meal(summer_camp, "Dinner")

    await driver.rename_meal(summer_camp, "Dinner", "Pasta night")

    assert await driver.meals(summer_camp) == [Meal("Pasta night")]


async def test_remove_a_meal(driver: Driver, summer_camp: str) -> None:
    await driver.add_meal(summer_camp, "Breakfast")
    await driver.add_meal(summer_camp, "Dinner")

    await driver.remove_meal(summer_camp, "Breakfast")

    assert await driver.meals(summer_camp) == [Meal("Dinner")]


async def test_change_an_ingredient(driver: Driver, summer_camp: str) -> None:
    await driver.add_meal(summer_camp, "Pasta night")
    await driver.add_ingredient(summer_camp, "Pasta night", PASTA)

    await driver.update_ingredient(
        summer_camp, "Pasta night", "pasta", new_name="spaghetti", amount=0.15, unit=Unit.KG
    )

    assert await driver.meals(summer_camp) == [
        Meal("Pasta night", (Ingredient("spaghetti", 0.15, Unit.KG),))
    ]


async def test_remove_an_ingredient(driver: Driver, summer_camp: str) -> None:
    await driver.add_meal(summer_camp, "Pasta night")
    await driver.add_ingredient(summer_camp, "Pasta night", PASTA)
    await driver.add_ingredient(summer_camp, "Pasta night", TOMATOES)

    await driver.remove_ingredient(summer_camp, "Pasta night", "pasta")

    assert await driver.meals(summer_camp) == [Meal("Pasta night", (TOMATOES,))]
