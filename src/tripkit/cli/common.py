"""Helpers shared by all CLI commands (output, errors, confirmation)."""

import json
import sys
from collections.abc import Callable, Sequence
from typing import Annotated, NoReturn

import typer
from pydantic import BaseModel
from rich.console import Console

from tripkit import client

JsonOption = Annotated[bool, typer.Option("--json", help="Output JSON instead of a table.")]


def console() -> Console:
    """Console for primary output (stdout). Rich honors NO_COLOR and non-terminals."""
    return Console()


def fail(message: str, code: int = 1) -> NoReturn:
    """Print an error to stderr and exit."""
    typer.echo(f"Error: {message}", err=True)
    raise typer.Exit(code)


def call[**P, R](func: Callable[P, R], *args: P.args, **kwargs: P.kwargs) -> R:
    """Call a ``tripkit.client`` function, turning failures into helpful errors.

    Example: ``trip = call(client.get_trip, trip_id)``
    """
    try:
        return func(*args, **kwargs)
    except client.BackendUnavailable as exc:
        fail(
            f"can't reach the tripkit backend at {exc}.\n"
            "Start it with `tripkit-server`, or set TRIPKIT_API_URL if it runs elsewhere."
        )
    except client.ApiError as exc:
        fail(exc.message)


def print_json(data: BaseModel | Sequence[BaseModel]) -> None:
    """Print what the backend returned, as JSON."""
    if isinstance(data, BaseModel):
        payload = data.model_dump(mode="json")
    else:
        payload = [item.model_dump(mode="json") for item in data]
    typer.echo(json.dumps(payload, indent=2))


def is_interactive() -> bool:
    """Whether we can ask the user questions."""
    return sys.stdin.isatty()


def confirm_or_fail(question: str, force: bool) -> None:
    """Ask before doing something destructive, unless ``--force`` was given."""
    if force:
        return
    if not is_interactive():
        fail("refusing to continue without confirmation; pass --force to skip the prompt.")
    if not typer.confirm(question, default=False):
        fail("aborted.")


def format_amount(amount: float, unit: str) -> str:
    """E.g. ``125 g``, ``0.5 kg``, ``2 pcs``."""
    return f"{amount:g} {unit}"
