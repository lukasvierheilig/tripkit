"""`tripkit member …` commands."""

from typing import Annotated, Any

import typer
from rich.table import Table

from tripkit import client
from tripkit.api.schemas import MemberRead
from tripkit.cli.common import (
    JsonOption,
    call,
    confirm_or_fail,
    console,
    fail,
    heading,
    number,
    print_json,
)

app = typer.Typer(help="Manage the members of a trip.", no_args_is_help=True)

TripOption = Annotated[
    int, typer.Option("--trip", "-t", help="ID of the trip (see `tripkit trip list`).")
]
MemberId = Annotated[int, typer.Argument(help="ID of the member (see `tripkit member list`).")]


def portion_option(help: str) -> Any:
    return typer.Option("--portion", "-p", help=help, metavar="FACTOR")


def restriction_option(help: str) -> Any:
    return typer.Option("--restriction", "-r", help=help, metavar="LABEL")


def _portion(value: float) -> str:
    return number(value)


def _restrictions(member: MemberRead) -> str:
    return ", ".join(member.dietary_restrictions) or "-"


def _print_member(member: MemberRead) -> None:
    out = console()
    out.print(heading(member.name, f"  (ID {member.id}, trip {member.trip_id})"))
    out.print(f"Portion factor: {_portion(member.portion_factor)}", highlight=False)
    out.print(f"Dietary restrictions: {_restrictions(member)}", highlight=False)


@app.command()
def add(
    name: Annotated[str, typer.Argument(help="Name of the member, unique within the trip.")],
    trip: TripOption,
    portion: Annotated[
        float, portion_option("How much they eat relative to an average adult.")
    ] = 1.0,
    restriction: Annotated[
        list[str] | None, restriction_option("Dietary restriction; repeat for several.")
    ] = None,
    json: JsonOption = False,
) -> None:
    """Add a member to a trip.

    Example: tripkit member add Anna --trip 1 --portion 0.5 -r vegetarian
    """
    member = call(client.create_member, trip, name, portion, restriction or [])
    if json:
        print_json(member)
    else:
        console().print(
            f"Added {member.name} to trip {member.trip_id} (member ID {member.id}).",
            highlight=False,
        )


@app.command("list")
def list_members(trip: TripOption, json: JsonOption = False) -> None:
    """List the members of a trip.

    Example: tripkit member list --trip 1
    """
    members = call(client.list_members, trip)
    if json:
        print_json(members)
        return
    if not members:
        console().print(
            f"Trip {trip} has no members yet. Add one with: tripkit member add NAME --trip {trip}"
        )
        return

    table = Table("ID", "Name", "Portion", "Dietary restrictions")
    for member in members:
        table.add_row(
            str(member.id), member.name, _portion(member.portion_factor), _restrictions(member)
        )
    console().print(table)
    total = sum(member.portion_factor for member in members)
    members_noun = "member" if len(members) == 1 else "members"
    portions_noun = "portion" if total == 1 else "portions"
    console().print(
        f"{len(members)} {members_noun}, {_portion(total)} {portions_noun} in total.",
        highlight=False,
    )


@app.command()
def show(member_id: MemberId, json: JsonOption = False) -> None:
    """Show a member.

    Example: tripkit member show 3
    """
    member = call(client.get_member, member_id)
    if json:
        print_json(member)
    else:
        _print_member(member)


@app.command()
def update(
    member_id: MemberId,
    name: Annotated[str | None, typer.Option("--name", help="New name.")] = None,
    portion: Annotated[float | None, portion_option("New portion factor.")] = None,
    restriction: Annotated[
        list[str] | None,
        restriction_option("Replace all restrictions with these; repeat for several."),
    ] = None,
    clear_restrictions: Annotated[
        bool, typer.Option("--clear-restrictions", help="Remove all dietary restrictions.")
    ] = False,
    json: JsonOption = False,
) -> None:
    """Change a member. Only the given options are changed.

    Example: tripkit member update 3 --portion 1.5 -r vegan -r gluten-free
    """
    changes: client.MemberChanges = {}
    if clear_restrictions:
        if restriction:
            fail("--clear-restrictions can't be combined with --restriction.", code=2)
        changes["dietary_restrictions"] = []
    if name is not None:
        changes["name"] = name
    if portion is not None:
        changes["portion_factor"] = portion
    if restriction:
        changes["dietary_restrictions"] = restriction
    if not changes:
        fail(
            "nothing to change. Use --name, --portion, --restriction or --clear-restrictions.",
            code=2,
        )

    member = call(client.update_member, member_id, **changes)
    if json:
        print_json(member)
    else:
        console().print(f"Updated member {member.id}.", highlight=False)
        _print_member(member)


@app.command()
def remove(
    member_id: MemberId,
    force: Annotated[
        bool, typer.Option("--force", "-f", help="Don't ask for confirmation.")
    ] = False,
) -> None:
    """Remove a member from their trip.

    Example: tripkit member remove 3
    """
    member = call(client.get_member, member_id)
    confirm_or_fail(f"Remove {member.name} from trip {member.trip_id}?", force)
    call(client.delete_member, member_id)
    console().print(f"Removed {member.name} from trip {member.trip_id}.", highlight=False)
