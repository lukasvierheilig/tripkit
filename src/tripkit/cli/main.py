"""CLI entry point: ``tripkit``. Follows https://clig.dev/."""

from typing import Annotated

import typer

from tripkit import __version__, client
from tripkit.cli import ingredients, meals, members, shopping, trips
from tripkit.cli.common import call, console

app = typer.Typer(
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
app.add_typer(trips.app, name="trip")
app.add_typer(members.app, name="member")
app.add_typer(meals.app, name="meal")
app.add_typer(ingredients.app, name="ingredient")
app.command("shopping-list")(shopping.shopping_list)


def _print_version(value: bool) -> None:
    if value:
        typer.echo(f"tripkit {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    _version: Annotated[
        bool,
        typer.Option(
            "--version",
            help="Show the version and exit.",
            callback=_print_version,
            is_eager=True,
        ),
    ] = False,
) -> None:
    """Plan and run trips with friends from the terminal."""


@app.command()
def status() -> None:
    """Check whether the tripkit backend is reachable.

    Example: tripkit status
    """
    call(client.health)
    console().print("Backend is up.")


@app.command(deprecated=True)
def tui() -> None:
    """Open the interactive terminal UI (needs a running backend).

    The terminal UI is no longer developed and will be removed in tripkit 0.3.0;
    a web UI replaces it.
    """
    typer.echo("It will be removed in tripkit 0.3.0; a web UI replaces it.", err=True)
    # Imported here so that other commands don't pay for loading Textual.
    from tripkit.tui.app import run

    run()
