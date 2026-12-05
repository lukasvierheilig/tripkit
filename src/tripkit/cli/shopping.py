"""`tripkit shopping-list` command."""

from typing import Annotated

import typer
from rich.table import Table

from tripkit.cli.common import JsonOption, call, console, format_amount, print_json


def shopping_list(
    trip: Annotated[
        int, typer.Option("--trip", "-t", help="ID of the trip (see `tripkit trip list`).")
    ],
    json: JsonOption = False,
) -> None:
    """Show what to buy for a trip, scaled to its members' portions.

    Example: tripkit shopping-list --trip 1
    """
    data = call("GET", f"/trips/{trip}/shopping-list")
    if json:
        print_json(data)
        return

    out = console()
    name = call("GET", f"/trips/{trip}")["name"]
    portions: float = data["total_portions"]
    out.print(
        f"[bold]Shopping list for {name}[/bold]  "
        f"(trip {trip}, {portions:g} portion{'' if portions == 1 else 's'})",
        highlight=False,
    )

    if portions == 0:
        out.print("Nothing to buy yet: the trip has no members. Add one with:")
        out.print(f"  tripkit member add NAME --trip {trip}", highlight=False)
        return
    if not data["items"]:
        out.print("Nothing to buy yet: no ingredients are planned. Add a meal with:")
        out.print(f'  tripkit meal add "NAME" --trip {trip}', highlight=False)
        return

    table = Table("Item", "Amount")
    for item in data["items"]:
        table.add_row(item["name"], format_amount(item["amount"], item["unit"]))
    out.print(table)

    if data["dietary_restrictions"]:
        out.print("Dietary restrictions (not taken into account in the amounts):")
        for label, members in data["dietary_restrictions"].items():
            out.print(f"  {label}: {', '.join(members)}", highlight=False)
