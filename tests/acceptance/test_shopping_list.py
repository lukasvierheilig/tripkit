"""Scenarios: the shopping list."""

import pytest

from tripkit.domain.units import Unit

from .drivers import Driver, Ingredient, Member, ShoppingList, Trip

pytestmark = [pytest.mark.anyio, pytest.mark.planned("tui", release="0.2.0", step="4.5")]


async def test_amounts_are_scaled_to_the_members_and_combined(driver: Driver) -> None:
    await driver.create_trip(Trip("Summer camp"))
    await driver.add_member("Summer camp", Member("Anna", 0.5, ("vegetarian",)))
    await driver.add_member("Summer camp", Member("Ben", 1.5))
    await driver.add_meal("Summer camp", "Pasta night")
    await driver.add_ingredient("Summer camp", "Pasta night", Ingredient("pasta", 125, Unit.G))
    await driver.add_meal("Summer camp", "Lunch")
    await driver.add_ingredient("Summer camp", "Lunch", Ingredient("Pasta", 0.1, Unit.KG))
    await driver.add_ingredient("Summer camp", "Lunch", Ingredient("milk", 0.6, Unit.L))

    assert await driver.shopping_list("Summer camp") == ShoppingList(
        total_portions=2.0,
        items=(Ingredient("milk", 1.2, Unit.L), Ingredient("pasta", 450, Unit.G)),
        restrictions={"vegetarian": ("Anna",)},
    )


async def test_without_members_there_is_nothing_to_buy(driver: Driver) -> None:
    await driver.create_trip(Trip("Summer camp"))
    await driver.add_meal("Summer camp", "Pasta night")
    await driver.add_ingredient("Summer camp", "Pasta night", Ingredient("pasta", 125, Unit.G))

    assert await driver.shopping_list("Summer camp") == ShoppingList(total_portions=0, items=())
