"""CLI entry point: ``tripkit``. Follows https://clig.dev/."""

import typer

from tripkit.cli import client

app = typer.Typer(
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)


@app.callback()
def main() -> None:
    """Plan and run trips with friends from the terminal."""


@app.command()
def status() -> None:
    """Check whether the tripkit backend is reachable.

    Example: tripkit status
    """
    try:
        response = client.get("/health")
    except client.BackendUnavailable as exc:
        typer.echo(
            f"Error: can't reach the tripkit backend at {exc}.\n"
            "Start it with `tripkit-server`, or set TRIPKIT_API_URL if it runs elsewhere.",
            err=True,
        )
        raise typer.Exit(code=1) from None

    if response.is_success:
        typer.echo("Backend is up.")
    else:
        typer.echo(f"Error: backend responded with HTTP {response.status_code}.", err=True)
        raise typer.Exit(code=1)
