"""Scenarios: members of a trip."""

import pytest

from .drivers import Driver, Member, Trip

pytestmark = [pytest.mark.anyio, pytest.mark.planned("tui", release="0.2.0", step="4.3")]


@pytest.fixture
async def summer_camp(driver: Driver) -> str:
    await driver.create_trip(Trip("Summer camp"))
    return "Summer camp"


async def test_add_members_with_portions_and_restrictions(driver: Driver, summer_camp: str) -> None:
    await driver.add_member(summer_camp, Member("Anna", 0.5, ("vegetarian",)))
    await driver.add_member(summer_camp, Member("Ben"))

    assert await driver.members(summer_camp) == [
        Member("Anna", 0.5, ("vegetarian",)),
        Member("Ben"),
    ]


async def test_change_a_member(driver: Driver, summer_camp: str) -> None:
    await driver.add_member(summer_camp, Member("Anna", 0.5, ("vegetarian",)))

    await driver.update_member(
        summer_camp, "Anna", new_name="Anna B.", portion=1.5, restrictions=("vegan",)
    )

    assert await driver.members(summer_camp) == [Member("Anna B.", 1.5, ("vegan",))]


async def test_clear_the_restrictions_of_a_member(driver: Driver, summer_camp: str) -> None:
    await driver.add_member(summer_camp, Member("Anna", 1.0, ("vegetarian",)))

    await driver.update_member(summer_camp, "Anna", restrictions=())

    assert await driver.members(summer_camp) == [Member("Anna")]


async def test_remove_a_member(driver: Driver, summer_camp: str) -> None:
    await driver.add_member(summer_camp, Member("Anna"))
    await driver.add_member(summer_camp, Member("Ben"))

    await driver.remove_member(summer_camp, "Anna")

    assert await driver.members(summer_camp) == [Member("Ben")]
