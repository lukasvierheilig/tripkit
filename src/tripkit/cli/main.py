"""CLI entry point: ``tripkit``. Follows https://clig.dev/."""

import typer

from tripkit.cli import trips
from tripkit.cli.common import call, console

app = typer.Typer(
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)
app.add_typer(trips.app, name="trip")


@app.callback()
def main() -> None:
    """Plan and run trips with friends from the terminal."""


@app.command()
def status() -> None:
    """Check whether the tripkit backend is reachable.

    Example: tripkit status
    """
    call("GET", "/health")
    console().print("Backend is up.")
