"""Drivers: how the acceptance scenarios operate each frontend.

The scenarios speak the domain language ("add member Anna to Summer camp")
and never touch a frontend directly. Each frontend has a driver that turns
those steps into its own interactions: ``CliDriver`` runs ``tripkit``
commands, ``TuiDriver`` presses keys in the terminal UI. Things are named,
not numbered: the drivers find IDs and rows themselves.

A step a frontend doesn't offer yet raises ``NotImplementedError`` (the
``Driver`` default); the scenario is then marked ``planned`` for that frontend.
"""

import json
from dataclasses import dataclass, field
from datetime import date
from typing import Any, override

from textual.pilot import Pilot
from textual.widgets import Input, Label
from typer.testing import CliRunner

from tripkit.cli.main import app as cli_app
from tripkit.domain.units import Unit
from tripkit.tui.trips import TripFormScreen, TripListScreen, TripScreen


def not_offered(step: str, *args: object) -> NotImplementedError:
    """The error for a step a frontend doesn't offer (yet)."""
    return NotImplementedError(f"{step}{args!r} is not offered by this frontend yet")


# --- Domain values, as the scenarios see them ----------------------------------------


@dataclass(frozen=True)
class Trip:
    name: str
    start: date | None = None
    end: date | None = None


@dataclass(frozen=True)
class Member:
    name: str
    portion: float = 1.0
    restrictions: tuple[str, ...] = ()


@dataclass(frozen=True)
class Ingredient:
    name: str
    amount: float
    unit: Unit


@dataclass(frozen=True)
class Meal:
    name: str
    ingredients: tuple[Ingredient, ...] = ()


@dataclass(frozen=True)
class ShoppingList:
    total_portions: float
    items: tuple[Ingredient, ...]
    restrictions: dict[str, tuple[str, ...]] = field(default_factory=dict[str, tuple[str, ...]])


class Driver:
    """Everything a user can do with tripkit, in domain terms.

    Each frontend's driver overrides the steps its frontend offers; the others
    raise ``NotImplementedError`` (see ``planned`` in ``conftest.py``).
    """

    # Trips
    async def create_trip(self, trip: Trip) -> None:
        raise not_offered("create_trip", trip)

    async def trips(self) -> list[Trip]:
        raise not_offered("trips")

    async def trip(self, name: str) -> Trip:
        raise not_offered("trip", name)

    async def update_trip(
        self,
        name: str,
        *,
        new_name: str | None = None,
        start: date | None = None,
        end: date | None = None,
        clear_dates: bool = False,
    ) -> None:
        raise not_offered("update_trip", name, new_name, start, end, clear_dates)

    async def delete_trip(self, name: str) -> None:
        raise not_offered("delete_trip", name)

    # Members
    async def add_member(self, trip: str, member: Member) -> None:
        raise not_offered("add_member", trip, member)

    async def members(self, trip: str) -> list[Member]:
        raise not_offered("members", trip)

    async def update_member(
        self,
        trip: str,
        name: str,
        *,
        new_name: str | None = None,
        portion: float | None = None,
        restrictions: tuple[str, ...] | None = None,
    ) -> None:
        raise not_offered("update_member", trip, name, new_name, portion, restrictions)

    async def remove_member(self, trip: str, name: str) -> None:
        raise not_offered("remove_member", trip, name)

    # Meals and ingredients
    async def add_meal(self, trip: str, name: str) -> None:
        raise not_offered("add_meal", trip, name)

    async def meals(self, trip: str) -> list[Meal]:
        raise not_offered("meals", trip)

    async def rename_meal(self, trip: str, name: str, new_name: str) -> None:
        raise not_offered("rename_meal", trip, name, new_name)

    async def remove_meal(self, trip: str, name: str) -> None:
        raise not_offered("remove_meal", trip, name)

    async def add_ingredient(self, trip: str, meal: str, ingredient: Ingredient) -> None:
        raise not_offered("add_ingredient", trip, meal, ingredient)

    async def update_ingredient(
        self,
        trip: str,
        meal: str,
        name: str,
        *,
        new_name: str | None = None,
        amount: float | None = None,
        unit: Unit | None = None,
    ) -> None:
        raise not_offered("update_ingredient", trip, meal, name, new_name, amount, unit)

    async def remove_ingredient(self, trip: str, meal: str, name: str) -> None:
        raise not_offered("remove_ingredient", trip, meal, name)

    # Shopping list
    async def shopping_list(self, trip: str) -> ShoppingList:
        raise not_offered("shopping_list", trip)


# --- CLI ------------------------------------------------------------------------------


class CliDriver(Driver):
    """Runs ``tripkit`` commands; reads results with ``--json``."""

    def __init__(self) -> None:
        self.runner: CliRunner = CliRunner()

    def run(self, *args: str) -> Any:
        """Run a command; return its JSON output (if any). Fails on a non-zero exit."""
        result = self.runner.invoke(cli_app, list(args))
        assert result.exit_code == 0, f"tripkit {' '.join(args)}: {result.stderr}"
        return json.loads(result.stdout) if "--json" in args else None

    def trip_id(self, name: str) -> str:
        return str(next(t["id"] for t in self.run("trip", "list", "--json") if t["name"] == name))

    def member_id(self, trip: str, name: str) -> str:
        members = self.run("member", "list", "--trip", self.trip_id(trip), "--json")
        return str(next(m["id"] for m in members if m["name"] == name))

    def meal(self, trip: str, name: str) -> dict[str, Any]:
        meals = self.run("meal", "list", "--trip", self.trip_id(trip), "--json")
        return next(m for m in meals if m["name"] == name)

    @staticmethod
    def to_trip(data: dict[str, Any]) -> Trip:
        def day(value: str | None) -> date | None:
            return date.fromisoformat(value) if value else None

        return Trip(data["name"], day(data["start_date"]), day(data["end_date"]))

    @staticmethod
    def to_ingredient(data: dict[str, Any]) -> Ingredient:
        return Ingredient(data["name"], data["amount"], Unit(data["unit"]))

    @override
    async def create_trip(self, trip: Trip) -> None:
        dates = [
            *(["--start", trip.start.isoformat()] if trip.start else []),
            *(["--end", trip.end.isoformat()] if trip.end else []),
        ]
        self.run("trip", "create", trip.name, *dates)

    @override
    async def trips(self) -> list[Trip]:
        return [self.to_trip(t) for t in self.run("trip", "list", "--json")]

    @override
    async def trip(self, name: str) -> Trip:
        return self.to_trip(self.run("trip", "show", self.trip_id(name), "--json"))

    @override
    async def update_trip(
        self,
        name: str,
        *,
        new_name: str | None = None,
        start: date | None = None,
        end: date | None = None,
        clear_dates: bool = False,
    ) -> None:
        options = [
            *(["--name", new_name] if new_name else []),
            *(["--start", start.isoformat()] if start else []),
            *(["--end", end.isoformat()] if end else []),
            *(["--clear-dates"] if clear_dates else []),
        ]
        self.run("trip", "update", self.trip_id(name), *options)

    @override
    async def delete_trip(self, name: str) -> None:
        self.run("trip", "delete", self.trip_id(name), "--force")

    @override
    async def add_member(self, trip: str, member: Member) -> None:
        restrictions = [option for r in member.restrictions for option in ("-r", r)]
        portion = ["--portion", str(member.portion)]
        self.run(
            "member", "add", member.name, "--trip", self.trip_id(trip), *portion, *restrictions
        )

    @override
    async def members(self, trip: str) -> list[Member]:
        return [
            Member(m["name"], m["portion_factor"], tuple(m["dietary_restrictions"]))
            for m in self.run("member", "list", "--trip", self.trip_id(trip), "--json")
        ]

    @override
    async def update_member(
        self,
        trip: str,
        name: str,
        *,
        new_name: str | None = None,
        portion: float | None = None,
        restrictions: tuple[str, ...] | None = None,
    ) -> None:
        options = [
            *(["--name", new_name] if new_name else []),
            *(["--portion", str(portion)] if portion is not None else []),
        ]
        if restrictions == ():
            options.append("--clear-restrictions")
        elif restrictions:
            options.extend(option for r in restrictions for option in ("-r", r))
        self.run("member", "update", self.member_id(trip, name), *options)

    @override
    async def remove_member(self, trip: str, name: str) -> None:
        self.run("member", "remove", self.member_id(trip, name), "--force")

    @override
    async def add_meal(self, trip: str, name: str) -> None:
        self.run("meal", "add", name, "--trip", self.trip_id(trip))

    @override
    async def meals(self, trip: str) -> list[Meal]:
        return [
            Meal(m["name"], tuple(self.to_ingredient(i) for i in m["ingredients"]))
            for m in self.run("meal", "list", "--trip", self.trip_id(trip), "--json")
        ]

    @override
    async def rename_meal(self, trip: str, name: str, new_name: str) -> None:
        self.run("meal", "update", str(self.meal(trip, name)["id"]), "--name", new_name)

    @override
    async def remove_meal(self, trip: str, name: str) -> None:
        self.run("meal", "remove", str(self.meal(trip, name)["id"]), "--force")

    @override
    async def add_ingredient(self, trip: str, meal: str, ingredient: Ingredient) -> None:
        amount, unit = str(ingredient.amount), ingredient.unit.value
        meal_id = str(self.meal(trip, meal)["id"])
        self.run("ingredient", "add", ingredient.name, amount, unit, "--meal", meal_id)

    def ingredient_id(self, trip: str, meal: str, name: str) -> str:
        ingredients: list[dict[str, Any]] = self.meal(trip, meal)["ingredients"]
        return str(next(i["id"] for i in ingredients if i["name"] == name))

    @override
    async def update_ingredient(
        self,
        trip: str,
        meal: str,
        name: str,
        *,
        new_name: str | None = None,
        amount: float | None = None,
        unit: Unit | None = None,
    ) -> None:
        options = [
            *(["--name", new_name] if new_name else []),
            *(["--amount", str(amount)] if amount is not None else []),
            *(["--unit", unit.value] if unit else []),
        ]
        self.run("ingredient", "update", self.ingredient_id(trip, meal, name), *options)

    @override
    async def remove_ingredient(self, trip: str, meal: str, name: str) -> None:
        self.run("ingredient", "remove", self.ingredient_id(trip, meal, name), "--force")

    @override
    async def shopping_list(self, trip: str) -> ShoppingList:
        data = self.run("shopping-list", "--trip", self.trip_id(trip), "--json")
        restrictions: dict[str, list[str]] = data["dietary_restrictions"]
        return ShoppingList(
            total_portions=data["total_portions"],
            items=tuple(self.to_ingredient(i) for i in data["items"]),
            restrictions={label: tuple(names) for label, names in restrictions.items()},
        )


# --- TUI ------------------------------------------------------------------------------


def parse_dates(text: str) -> tuple[date | None, date | None]:
    """Inverse of ``tripkit.tui.trips.format_dates``."""
    if text == "no dates":
        return None, None
    if text.startswith("from "):
        return date.fromisoformat(text.removeprefix("from ")), None
    if text.startswith("until "):
        return None, date.fromisoformat(text.removeprefix("until "))
    start, end = text.split(" – ")
    return date.fromisoformat(start), date.fromisoformat(end)


class TuiDriver(Driver):
    """Presses keys in the running TUI, like a user would.

    Steps the TUI doesn't offer yet are inherited from ``Driver``.
    """

    def __init__(self, pilot: Pilot[None]) -> None:
        self.pilot: Pilot[None] = pilot

    async def trip_list(self) -> TripListScreen:
        """Go back to the trip list and return it."""
        while not isinstance(self.pilot.app.screen, TripListScreen):
            await self.pilot.press("escape")
            await self.pilot.pause()
        return self.pilot.app.screen

    async def select_trip(self, name: str) -> TripListScreen:
        screen = await self.trip_list()
        table = screen.table
        rows = [str(table.get_row_at(i)[0]) for i in range(table.row_count)]
        assert name in rows, f"no trip {name!r} in the trip list: {rows}"
        table.move_cursor(row=rows.index(name))
        table.focus()
        await self.pilot.pause()
        return screen

    async def open_trip(self, name: str) -> TripScreen:
        await self.select_trip(name)
        await self.pilot.press("enter")
        await self.pilot.pause()
        screen = self.pilot.app.screen
        assert isinstance(screen, TripScreen)
        return screen

    @override
    async def create_trip(self, trip: Trip) -> None:
        await self.trip_list()
        await self.pilot.press("n")
        form = self.pilot.app.screen
        assert isinstance(form, TripFormScreen)
        form.query_one("#name", Input).value = trip.name
        form.query_one("#start-date", Input).value = trip.start.isoformat() if trip.start else ""
        form.query_one("#end-date", Input).value = trip.end.isoformat() if trip.end else ""
        await self.pilot.click("#save")
        await self.pilot.pause()
        if self.pilot.app.screen is form:  # still open: the backend refused
            raise AssertionError(str(form.query_one("#error", Label).content))

    @override
    async def trips(self) -> list[Trip]:
        table = (await self.trip_list()).table

        def day(cell: object) -> date | None:
            return None if str(cell) == "–" else date.fromisoformat(str(cell))

        return [
            Trip(str(name), day(start), day(end))
            for name, start, end in (table.get_row_at(i) for i in range(table.row_count))
        ]

    @override
    async def trip(self, name: str) -> Trip:
        screen = await self.open_trip(name)
        start, end = parse_dates(str(screen.section.border_subtitle))
        return Trip(str(screen.section.border_title), start, end)

    @override
    async def delete_trip(self, name: str) -> None:
        await self.select_trip(name)
        await self.pilot.press("d", "y")
        await self.pilot.pause()
