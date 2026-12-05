"""`tripkit meal …` commands."""

from typing import Annotated, Any

import typer
from rich.table import Table

from tripkit.cli.common import (
    JsonOption,
    call,
    confirm_or_fail,
    console,
    fail,
    format_amount,
    print_json,
)

app = typer.Typer(help="Plan the meals of a trip.", no_args_is_help=True)

TripOption = Annotated[
    int, typer.Option("--trip", "-t", help="ID of the trip (see `tripkit trip list`).")
]
MealId = Annotated[int, typer.Argument(help="ID of the meal (see `tripkit meal list`).")]


def _ingredient_summary(meal: dict[str, Any]) -> str:
    return (
        ", ".join(
            f"{i['name']} {format_amount(i['amount'], i['unit'])}" for i in meal["ingredients"]
        )
        or "-"
    )


@app.command()
def add(
    name: Annotated[str, typer.Argument(help="Name of the meal.")],
    trip: TripOption,
    json: JsonOption = False,
) -> None:
    """Add a meal to a trip. Add ingredients with `tripkit ingredient add`.

    Example: tripkit meal add "Pasta bolognese" --trip 1
    """
    meal = call("POST", f"/trips/{trip}/meals", json={"name": name})
    if json:
        print_json(meal)
    else:
        console().print(
            f"Added meal {meal['id']}: {meal['name']}. "
            f"Add ingredients with: tripkit ingredient add NAME AMOUNT UNIT --meal {meal['id']}",
            highlight=False,
        )


@app.command("list")
def list_meals(trip: TripOption, json: JsonOption = False) -> None:
    """List the meals of a trip with their ingredients (amounts per person).

    Example: tripkit meal list --trip 1
    """
    meals = call("GET", f"/trips/{trip}/meals")
    if json:
        print_json(meals)
        return
    if not meals:
        console().print(
            f'Trip {trip} has no meals yet. Add one with: tripkit meal add "NAME" --trip {trip}'
        )
        return

    table = Table("ID", "Meal", "Ingredients per person")
    for meal in meals:
        table.add_row(str(meal["id"]), meal["name"], _ingredient_summary(meal))
    console().print(table)


@app.command()
def show(meal_id: MealId, json: JsonOption = False) -> None:
    """Show a meal and its ingredients.

    Example: tripkit meal show 2
    """
    meal = call("GET", f"/meals/{meal_id}")
    if json:
        print_json(meal)
        return

    out = console()
    out.print(f"[bold]{meal['name']}[/bold]  (ID {meal['id']}, trip {meal['trip_id']})")
    if not meal["ingredients"]:
        out.print(
            f"No ingredients yet. Add one with: "
            f"tripkit ingredient add NAME AMOUNT UNIT --meal {meal['id']}",
            highlight=False,
        )
        return
    table = Table("ID", "Ingredient", "Per person")
    for ingredient in meal["ingredients"]:
        table.add_row(
            str(ingredient["id"]),
            ingredient["name"],
            format_amount(ingredient["amount"], ingredient["unit"]),
        )
    out.print(table)


@app.command()
def update(
    meal_id: MealId,
    name: Annotated[str | None, typer.Option("--name", help="New name.")] = None,
    json: JsonOption = False,
) -> None:
    """Rename a meal. Change ingredients with `tripkit ingredient …`.

    Example: tripkit meal update 2 --name "Spaghetti bolognese"
    """
    if name is None:
        fail("nothing to change. Use --name.", code=2)

    meal = call("PATCH", f"/meals/{meal_id}", json={"name": name})
    if json:
        print_json(meal)
    else:
        console().print(f"Renamed meal {meal['id']} to {meal['name']}.", highlight=False)


@app.command()
def remove(
    meal_id: MealId,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Don't ask for confirmation.")
    ] = False,
) -> None:
    """Remove a meal and its ingredients.

    Example: tripkit meal remove 2
    """
    meal = call("GET", f"/meals/{meal_id}")
    confirm_or_fail(
        f'Remove meal {meal["id"]} "{meal["name"]}" '
        f"and its {len(meal['ingredients'])} ingredients?",
        force,
    )
    call("DELETE", f"/meals/{meal_id}")
    console().print(f"Removed meal {meal['id']}.", highlight=False)
