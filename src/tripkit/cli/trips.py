"""`tripkit trip …` commands."""

from datetime import datetime
from typing import Annotated, Any

import typer
from rich.table import Table

from tripkit.cli.common import (
    JsonOption,
    call,
    confirm_or_fail,
    console,
    fail,
    print_json,
)

app = typer.Typer(help="Manage trips.", no_args_is_help=True)

TripId = Annotated[int, typer.Argument(help="ID of the trip (see `tripkit trip list`).")]


def date_option(flag: str, help: str) -> Any:
    """A ``--flag YYYY-MM-DD`` option."""
    return typer.Option(flag, help=help, formats=["%Y-%m-%d"], metavar="YYYY-MM-DD")


def _iso(value: datetime | None) -> str | None:
    return value.date().isoformat() if value else None


def _date_range(trip: dict[str, Any]) -> str:
    start, end = trip["start_date"], trip["end_date"]
    if not start and not end:
        return "-"
    return f"{start or '?'} – {end or '?'}"


def _print_trip(trip: dict[str, Any]) -> None:
    out = console()
    out.print(f"[bold]{trip['name']}[/bold]  (ID {trip['id']})", highlight=False)
    out.print(f"Dates: {_date_range(trip)}", highlight=False)


@app.command()
def create(
    name: Annotated[str, typer.Argument(help="Name of the trip.")],
    start: Annotated[datetime | None, date_option("--start", "First day of the trip.")] = None,
    end: Annotated[datetime | None, date_option("--end", "Last day of the trip.")] = None,
    json: JsonOption = False,
) -> None:
    """Create a trip.

    Example: tripkit trip create "Summer camp" --start 2027-07-01 --end 2027-07-05
    """
    trip = call(
        "POST",
        "/trips",
        json={"name": name, "start_date": _iso(start), "end_date": _iso(end)},
    )
    if json:
        print_json(trip)
    else:
        console().print(f"Created trip {trip['id']}: {trip['name']}", highlight=False)


@app.command("list")
def list_trips(json: JsonOption = False) -> None:
    """List all trips.

    Example: tripkit trip list
    """
    trips = call("GET", "/trips")
    if json:
        print_json(trips)
        return
    if not trips:
        console().print('No trips yet. Create one with: tripkit trip create "My trip"')
        return

    table = Table("ID", "Name", "Dates")
    for trip in trips:
        table.add_row(str(trip["id"]), trip["name"], _date_range(trip))
    console().print(table)


@app.command()
def show(trip_id: TripId, json: JsonOption = False) -> None:
    """Show a trip.

    Example: tripkit trip show 1
    """
    trip = call("GET", f"/trips/{trip_id}")
    if json:
        print_json(trip)
    else:
        _print_trip(trip)


@app.command()
def update(
    trip_id: TripId,
    name: Annotated[str | None, typer.Option("--name", help="New name.")] = None,
    start: Annotated[datetime | None, date_option("--start", "New first day.")] = None,
    end: Annotated[datetime | None, date_option("--end", "New last day.")] = None,
    clear_dates: Annotated[
        bool, typer.Option("--clear-dates", help="Remove start and end date.")
    ] = False,
    json: JsonOption = False,
) -> None:
    """Change a trip. Only the given options are changed.

    Example: tripkit trip update 1 --name "Summer camp 2027" --end 2027-07-06
    """
    changes: dict[str, Any] = {}
    if clear_dates:
        if start or end:
            fail("--clear-dates can't be combined with --start or --end.", code=2)
        changes |= {"start_date": None, "end_date": None}
    if name is not None:
        changes["name"] = name
    if start:
        changes["start_date"] = _iso(start)
    if end:
        changes["end_date"] = _iso(end)
    if not changes:
        fail("nothing to change. Use --name, --start, --end or --clear-dates.", code=2)

    trip = call("PATCH", f"/trips/{trip_id}", json=changes)
    if json:
        print_json(trip)
    else:
        console().print(f"Updated trip {trip['id']}.", highlight=False)
        _print_trip(trip)


@app.command()
def delete(
    trip_id: TripId,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Don't ask for confirmation.")
    ] = False,
) -> None:
    """Delete a trip and everything that belongs to it.

    Example: tripkit trip delete 1
    """
    trip = call("GET", f"/trips/{trip_id}")
    confirm_or_fail(f'Delete trip {trip["id"]} "{trip["name"]}" and all its data?', force)
    call("DELETE", f"/trips/{trip_id}")
    console().print(f"Deleted trip {trip['id']}.", highlight=False)
