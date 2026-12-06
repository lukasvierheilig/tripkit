import pytest
import typer.main
from typer.core import TyperGroup
from typer.testing import CliRunner

import tripkit
from tripkit.cli.main import app
from tripkit.tui import app as tui_module

runner = CliRunner()


@pytest.mark.usefixtures("backend")
def test_status_reports_backend_up() -> None:
    result = runner.invoke(app, ["status"])

    assert result.exit_code == 0
    assert "Backend is up." in result.stdout


def test_status_fails_helpfully_when_backend_is_down() -> None:
    # Port 9 (discard) is reliably closed on a dev machine.
    result = runner.invoke(app, ["status"], env={"TRIPKIT_API_URL": "http://127.0.0.1:9"})

    assert result.exit_code == 1
    assert result.stdout == ""
    assert "can't reach the tripkit backend" in result.stderr
    assert "tripkit-server" in result.stderr


def test_help_is_available_with_short_flag() -> None:
    result = runner.invoke(app, ["-h"])

    assert result.exit_code == 0
    assert "status" in result.stdout


def test_trip_commands_fail_helpfully_when_backend_is_down() -> None:
    result = runner.invoke(app, ["trip", "list"])  # conftest points the CLI at a closed port

    assert result.exit_code == 1
    assert "can't reach the tripkit backend" in result.stderr


def test_prints_version() -> None:
    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.stdout == f"tripkit {tripkit.__version__}\n"


def test_tui_command_starts_the_tui(monkeypatch: pytest.MonkeyPatch) -> None:
    started: list[bool] = []

    def fake_run(_: tui_module.TripkitApp) -> None:
        started.append(True)

    monkeypatch.setattr(tui_module.TripkitApp, "run", fake_run)

    result = runner.invoke(app, ["tui"])

    assert result.exit_code == 0
    assert started == [True]
    assert "deprecated" in result.stderr
    assert "removed in tripkit 0.3.0" in result.stderr


def test_help_marks_the_tui_as_deprecated() -> None:
    # Checks the command, not the help layout: in CI (GITHUB_ACTIONS), Rich colors
    # the help, so the text has escape codes between the words.
    command = typer.main.get_command(app)
    assert isinstance(command, TyperGroup)
    assert command.commands["tui"].deprecated
