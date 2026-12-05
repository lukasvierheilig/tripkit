import pytest
from typer.testing import CliRunner

from tripkit.cli.main import app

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
