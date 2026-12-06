"""Story tests: using tripkit (US-19 to US-21). See docs/user-stories.md."""

import pytest

from .cli import created_id, data, ok, tripkit


def test_us20_cli_explains_how_to_start_the_backend() -> None:
    # No `backend` fixture: tests point the CLI at a closed port.
    for command in (["status"], ["trip", "list"]):
        result = tripkit(*command)
        assert result.exit_code == 1
        assert "can't reach the tripkit backend" in result.stderr
        assert "tripkit-server" in result.stderr


@pytest.mark.usefixtures("backend")
def test_us21_cli_outputs_json_for_scripts() -> None:
    trip = created_id("trip", "create", "Summer camp")
    ok("member", "add", "Anna", "--trip", trip)
    meal = created_id("meal", "add", "Pasta night", "--trip", trip)
    ok("ingredient", "add", "pasta", "125", "g", "--meal", meal)

    assert data("trip", "list")[0]["name"] == "Summer camp"
    assert data("member", "list", "--trip", trip)[0]["name"] == "Anna"
    assert data("meal", "list", "--trip", trip)[0]["ingredients"][0]["name"] == "pasta"
    assert data("shopping-list", "--trip", trip)["items"][0]["amount"] == 125
