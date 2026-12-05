"""Scenarios: trips."""

from datetime import date

import pytest

from .drivers import Driver, Trip

pytestmark = pytest.mark.anyio

SUMMER_CAMP = Trip("Summer camp", date(2027, 7, 1), date(2027, 7, 14))


async def test_create_and_list_trips(driver: Driver) -> None:
    await driver.create_trip(SUMMER_CAMP)
    await driver.create_trip(Trip("Ski weekend"))

    assert await driver.trips() == [SUMMER_CAMP, Trip("Ski weekend")]


async def test_show_a_trip(driver: Driver) -> None:
    await driver.create_trip(SUMMER_CAMP)

    assert await driver.trip("Summer camp") == SUMMER_CAMP


@pytest.mark.planned("tui", release="0.2.0", step="4.3")
async def test_rename_and_reschedule_a_trip(driver: Driver) -> None:
    await driver.create_trip(SUMMER_CAMP)

    await driver.update_trip("Summer camp", new_name="Summer camp 2027", end=date(2027, 7, 6))

    assert await driver.trip("Summer camp 2027") == Trip(
        "Summer camp 2027", date(2027, 7, 1), date(2027, 7, 6)
    )


@pytest.mark.planned("tui", release="0.2.0", step="4.3")
async def test_clear_the_dates_of_a_trip(driver: Driver) -> None:
    await driver.create_trip(SUMMER_CAMP)

    await driver.update_trip("Summer camp", clear_dates=True)

    assert await driver.trip("Summer camp") == Trip("Summer camp")


async def test_delete_a_trip(driver: Driver) -> None:
    await driver.create_trip(SUMMER_CAMP)
    await driver.create_trip(Trip("Ski weekend"))

    await driver.delete_trip("Summer camp")

    assert await driver.trips() == [Trip("Ski weekend")]
