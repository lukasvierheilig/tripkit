"""TUI: the Meals tab of the trip view, against the in-process backend."""

from collections.abc import Callable

import pytest
from sqlalchemy.orm import Session
from textual.pilot import Pilot

from tripkit.domain.units import Unit
from tripkit.models import Ingredient, Meal, Trip
from tripkit.tui.dialogs import BackendUnavailableScreen, ConfirmScreen
from tripkit.tui.meals import IngredientFormScreen, MealFormScreen, MealsPane, parse_amount
from tripkit.tui.trips import TripScreen

from .conftest import RecordingApp
from .tui_helpers import backend_answers, backend_down, fill_form, form_error, rows

pytestmark = [pytest.mark.anyio, pytest.mark.usefixtures("backend")]

CreateMeal = Callable[..., Meal]


@pytest.fixture
def trip(create_trip: Callable[..., Trip]) -> Trip:
    return create_trip(name="Summer camp")


@pytest.fixture
def pasta_night(trip: Trip, create_meal: CreateMeal) -> Meal:
    return create_meal(
        trip=trip,
        name="Pasta night",
        ingredients=[("pasta", 125, Unit.G), ("tomatoes", 2, Unit.PCS)],
    )


async def open_meals(pilot: Pilot[None]) -> MealsPane:
    """Open the first trip and switch to the Meals tab with `2`."""
    await pilot.press("enter", "2")
    await pilot.pause()
    screen = pilot.app.screen
    assert isinstance(screen, TripScreen)
    assert screen.meals.meal_table.has_focus
    return screen.meals


async def save(pilot: Pilot[None], **values: str) -> None:
    await fill_form(pilot, **values)
    await pilot.press("enter")
    await pilot.pause()


@pytest.mark.usefixtures("pasta_night")
async def test_shows_meals_and_the_ingredients_of_the_selected_one(
    tui: RecordingApp, trip: Trip, create_meal: CreateMeal
) -> None:
    create_meal(trip=trip, name="Breakfast")

    async with tui.run_test() as pilot:
        pane = await open_meals(pilot)

        assert rows(pane.meal_table) == [["Pasta night", "2"], ["Breakfast", "0"]]
        assert str(pane.summary.content) == "2 meals"
        assert rows(pane.ingredient_table) == [["pasta", "125 g"], ["tomatoes", "2 pcs"]]
        assert str(pane.ingredient_title.content) == "Ingredients of Pasta night"

        await pilot.press("tab", "tab")  # to the ingredients and back
        assert pane.meal_table.has_focus

        await pilot.press("down")
        assert rows(pane.ingredient_table) == []
        assert "Breakfast has no ingredients yet" in str(pane.ingredient_title.content)

        await pilot.press("tab", "d")  # no ingredient to remove
        assert isinstance(pilot.app.screen, TripScreen)


@pytest.mark.usefixtures("trip")
async def test_without_meals_shows_how_to_add_one(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        pane = await open_meals(pilot)

        assert pane.empty.display
        assert not pane.meal_table.display
        assert not pane.ingredient_table.display

        await pilot.press("tab", "d")  # no meal: nothing to switch to or remove
        assert pane.meal_table.has_focus
        assert isinstance(pilot.app.screen, TripScreen)

        await pilot.press("n")  # adding the first meal still works
        assert isinstance(pilot.app.screen, MealFormScreen)


async def test_adds_renames_and_removes_a_meal(
    tui: RecordingApp, trip: Trip, db_session: Session
) -> None:
    async with tui.run_test() as pilot:
        pane = await open_meals(pilot)
        await pilot.press("n")
        assert isinstance(pilot.app.screen, MealFormScreen)
        await save(pilot, name="Dinner")
        assert rows(pane.meal_table) == [["Dinner", "0"]]
        assert ("Added Dinner.", "information") in tui.notifications

        await pilot.press("enter")  # rename
        form = pilot.app.screen
        assert isinstance(form, MealFormScreen)
        assert form.value("name") == "Dinner"
        await save(pilot, name="Pasta night")
        assert rows(pane.meal_table) == [["Pasta night", "0"]]
        assert ("Renamed to Pasta night.", "information") in tui.notifications

        await pilot.press("d")
        confirm = pilot.app.screen
        assert isinstance(confirm, ConfirmScreen)
        assert confirm.question == "Remove Pasta night and its ingredients?"
        await pilot.press("y")
        await pilot.pause()
        assert rows(pane.meal_table) == []
    assert db_session.query(Meal).filter_by(trip_id=trip.id).count() == 0


@pytest.mark.usefixtures("pasta_night")
async def test_adds_edits_and_removes_an_ingredient(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        pane = await open_meals(pilot)
        await pilot.press("tab")
        assert pane.ingredient_table.has_focus

        await pilot.press("n")
        assert isinstance(pilot.app.screen, IngredientFormScreen)
        await save(pilot, name="olive oil", amount="15", unit="ML")  # unit is lowercased
        assert rows(pane.ingredient_table)[-1] == ["olive oil", "15 ml"]
        assert rows(pane.meal_table) == [["Pasta night", "3"]]
        assert ("Added olive oil.", "information") in tui.notifications

        await pilot.press("up", "up", "enter")  # edit pasta
        form = pilot.app.screen
        assert isinstance(form, IngredientFormScreen)
        assert (form.value("name"), form.value("amount"), form.value("unit")) == (
            "pasta",
            "125",
            "g",
        )
        await save(pilot, amount="0.15", unit="kg")
        assert rows(pane.ingredient_table)[0] == ["pasta", "0.15 kg"]

        await pilot.press("d")
        confirm = pilot.app.screen
        assert isinstance(confirm, ConfirmScreen)
        assert confirm.question == "Remove pasta from Pasta night?"
        await pilot.press("y")
        await pilot.pause()
        assert rows(pane.ingredient_table) == [["tomatoes", "2 pcs"], ["olive oil", "15 ml"]]
        assert pane.ingredient_table.has_focus


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"name": "rice", "amount": "lots", "unit": "g"}, "Amount must be a number"),
        ({"name": "rice", "amount": "0", "unit": "g"}, "Amount must be greater than 0."),
        (
            {"name": "rice", "amount": "1", "unit": "cups"},
            "Unit must be one of g, kg, ml, l or pcs.",
        ),
        ({"name": "", "amount": "1", "unit": "g"}, "Name can't be empty."),
    ],
    ids=["not a number", "zero", "unknown unit", "no name"],
)
@pytest.mark.usefixtures("pasta_night")
async def test_ingredient_form_shows_errors(
    tui: RecordingApp, values: dict[str, str], message: str
) -> None:
    async with tui.run_test() as pilot:
        await open_meals(pilot)
        await pilot.press("tab", "n")
        await save(pilot, **values)

        assert isinstance(pilot.app.screen, IngredientFormScreen)
        assert message in form_error(pilot)


async def test_reload_shows_meals_added_elsewhere(
    tui: RecordingApp, trip: Trip, create_meal: CreateMeal
) -> None:
    async with tui.run_test() as pilot:
        pane = await open_meals(pilot)
        create_meal(trip=trip, name="Added with the CLI")
        await pilot.press("r")

        assert rows(pane.meal_table) == [["Added with the CLI", "0"]]


async def test_removing_an_ingredient_that_is_already_gone(
    tui: RecordingApp, db_session: Session, pasta_night: Meal
) -> None:
    pasta = pasta_night.ingredients[0]
    pasta_id = pasta.id

    async with tui.run_test() as pilot:
        pane = await open_meals(pilot)
        db_session.delete(db_session.get(Ingredient, pasta_id))
        db_session.commit()
        await pilot.press("tab", "d", "y")
        await pilot.pause()

        assert tui.notifications == [(f"Ingredient {pasta_id} not found.", "error")]
        assert rows(pane.ingredient_table) == [["tomatoes", "2 pcs"]]


@pytest.mark.usefixtures("pasta_night")
async def test_backend_errors(tui: RecordingApp, monkeypatch: pytest.MonkeyPatch) -> None:
    async with tui.run_test() as pilot:
        await open_meals(pilot)
        backend_down(monkeypatch)
        await pilot.press("d", "y")  # remove the meal while the backend is down
        await pilot.pause()
        assert isinstance(pilot.app.screen, BackendUnavailableScreen)

        backend_answers(monkeypatch, 500)
        await pilot.press("r")  # retry: still failing, now with an error
        await pilot.pause()
        assert ("Something broke.", "error") in tui.notifications


@pytest.mark.usefixtures("pasta_night")
async def test_number_keys_switch_tabs_and_focus_the_list(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        pane = await open_meals(pilot)
        screen = pilot.app.screen
        assert isinstance(screen, TripScreen)

        await pilot.press("1")
        assert screen.tabs.active == "members-tab"
        assert screen.members.table.has_focus

        await pilot.press("3")
        assert screen.tabs.active == "shopping-list-tab"

        await pilot.press("2")
        assert pane.meal_table.has_focus


@pytest.mark.usefixtures("pasta_night")
async def test_cancelling_changes_nothing(tui: RecordingApp) -> None:
    async with tui.run_test() as pilot:
        pane = await open_meals(pilot)
        before = (rows(pane.meal_table), rows(pane.ingredient_table))

        await pilot.press("n", "escape")  # new meal
        await pilot.press("enter", "escape")  # rename meal
        await pilot.press("d", "n")  # remove meal: no
        await pilot.press("tab", "n", "escape")  # new ingredient
        await pilot.press("enter", "escape")  # edit ingredient
        await pilot.press("d", "n")  # remove ingredient: no
        await pilot.pause()

        assert (rows(pane.meal_table), rows(pane.ingredient_table)) == before
        assert tui.notifications == []


def test_parse_amount() -> None:
    assert parse_amount("0.5") == 0.5
    with pytest.raises(ValueError, match="must be a number"):
        parse_amount("")
