"""`tripkit ingredient …` commands."""

from typing import Annotated, Any

import typer

from tripkit.cli.common import (
    JsonOption,
    call,
    confirm_or_fail,
    console,
    fail,
    format_amount,
    print_json,
)
from tripkit.domain.units import Unit

app = typer.Typer(help="Manage the ingredients of a meal.", no_args_is_help=True)

IngredientId = Annotated[
    int, typer.Argument(help="ID of the ingredient (see `tripkit meal show`).")
]


def _describe(ingredient: dict[str, Any]) -> str:
    return f"{ingredient['name']} ({format_amount(ingredient['amount'], ingredient['unit'])})"


@app.command()
def add(
    name: Annotated[str, typer.Argument(help="Name of the ingredient, e.g. pasta.")],
    amount: Annotated[float, typer.Argument(help="Amount per person.")],
    unit: Annotated[Unit, typer.Argument(help="Unit of the amount.")],
    meal: Annotated[
        int, typer.Option("--meal", "-m", help="ID of the meal (see `tripkit meal list`).")
    ],
    json: JsonOption = False,
) -> None:
    """Add an ingredient to a meal. Amounts are per person.

    Example: tripkit ingredient add pasta 125 g --meal 2
    """
    ingredient = call(
        "POST",
        f"/meals/{meal}/ingredients",
        json={"name": name, "amount": amount, "unit": unit.value},
    )
    if json:
        print_json(ingredient)
    else:
        console().print(
            f"Added {_describe(ingredient)} per person to meal {ingredient['meal_id']} "
            f"(ingredient ID {ingredient['id']}).",
            highlight=False,
        )


@app.command()
def update(
    ingredient_id: IngredientId,
    name: Annotated[str | None, typer.Option("--name", help="New name.")] = None,
    amount: Annotated[
        float | None, typer.Option("--amount", "-a", help="New amount per person.")
    ] = None,
    unit: Annotated[Unit | None, typer.Option("--unit", "-u", help="New unit.")] = None,
    json: JsonOption = False,
) -> None:
    """Change an ingredient. Only the given options are changed.

    Example: tripkit ingredient update 5 --amount 0.15 --unit kg
    """
    changes: dict[str, Any] = {}
    if name is not None:
        changes["name"] = name
    if amount is not None:
        changes["amount"] = amount
    if unit is not None:
        changes["unit"] = unit.value
    if not changes:
        fail("nothing to change. Use --name, --amount or --unit.", code=2)

    ingredient = call("PATCH", f"/ingredients/{ingredient_id}", json=changes)
    if json:
        print_json(ingredient)
    else:
        console().print(
            f"Updated ingredient {ingredient['id']}: {_describe(ingredient)} per person.",
            highlight=False,
        )


@app.command()
def remove(
    ingredient_id: IngredientId,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Don't ask for confirmation.")
    ] = False,
) -> None:
    """Remove an ingredient from its meal.

    Example: tripkit ingredient remove 5
    """
    ingredient = call("GET", f"/ingredients/{ingredient_id}")
    confirm_or_fail(f"Remove {_describe(ingredient)} from meal {ingredient['meal_id']}?", force)
    call("DELETE", f"/ingredients/{ingredient_id}")
    console().print(
        f"Removed {ingredient['name']} from meal {ingredient['meal_id']}.", highlight=False
    )
