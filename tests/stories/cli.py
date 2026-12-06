"""Running `tripkit` in story tests, the way a user types it."""

import json
from typing import Any

from typer.testing import CliRunner, Result

from tripkit.cli.main import app

runner = CliRunner()


def tripkit(*args: str, answer: str | None = None) -> Result:
    """Run a command; ``answer`` is typed at a confirmation prompt."""
    return runner.invoke(app, list(args), input=answer)


def ok(*args: str, answer: str | None = None) -> str:
    """Run a command that must succeed; return what it printed."""
    result = tripkit(*args, answer=answer)
    assert result.exit_code == 0, f"tripkit {' '.join(args)}: {result.stderr}"
    return result.stdout


def fails(*args: str) -> str:
    """Run a command that must fail; return its error message."""
    result = tripkit(*args)
    assert result.exit_code == 1, f"tripkit {' '.join(args)} should fail"
    return result.stderr


def data(*args: str) -> Any:
    """The ``--json`` output of a command."""
    return json.loads(ok(*args, "--json"))


def created_id(*args: str) -> str:
    """Run a create command with ``--json`` and return the new ID."""
    return str(data(*args)["id"])
