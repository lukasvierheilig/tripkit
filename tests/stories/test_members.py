"""Story tests: members (US-06 to US-09). See docs/user-stories.md."""

import pytest

from .cli import created_id, data, fails, ok, tripkit

pytestmark = pytest.mark.usefixtures("backend")


def members(trip: str) -> list[tuple[str, float, list[str]]]:
    return [
        (m["name"], m["portion_factor"], m["dietary_restrictions"])
        for m in data("member", "list", "--trip", trip)
    ]


def test_us06_cli_adds_members(trip: str) -> None:
    added = ok(
        "member", "add", "Anna", "--trip", trip, "-p", "0.5", "-r", "Vegetarian", "-r", "vegetarian"
    )
    assert "Added Anna" in added
    ok("member", "add", "Ben", "--trip", trip)  # portion factor defaults to 1

    assert members(trip) == [("Anna", 0.5, ["vegetarian"]), ("Ben", 1.0, [])]


def test_us06_cli_explains_invalid_members(trip: str) -> None:
    ok("member", "add", "Anna", "--trip", trip)

    assert "already exists" in fails("member", "add", "anna", "--trip", trip)  # ignoring case
    assert "Portion factor" in fails("member", "add", "Ben", "--trip", trip, "-p", "0")
    assert "Portion factor" in fails("member", "add", "Ben", "--trip", trip, "-p", "11")
    assert "Name" in fails("member", "add", " ", "--trip", trip)

    assert [name for name, _, _ in members(trip)] == ["Anna"]


def test_us07_cli_shows_the_members_and_total_portions(trip: str) -> None:
    ok("member", "add", "Anna", "--trip", trip, "-p", "0.5", "-r", "vegan")
    ok("member", "add", "Ben", "--trip", trip, "-p", "1.5")

    listing = ok("member", "list", "--trip", trip)
    for text in ("Anna", "0.5", "vegan", "Ben", "1.5", "2 portions in total"):
        assert text in listing


def test_us08_cli_edits_a_member(trip: str) -> None:
    anna = created_id("member", "add", "Anna", "--trip", trip, "-p", "0.5", "-r", "vegan")

    ok("member", "update", anna, "--name", "Anna B.", "-p", "1.5", "-r", "vegetarian")
    assert members(trip) == [("Anna B.", 1.5, ["vegetarian"])]

    ok("member", "update", anna, "--clear-restrictions")
    assert members(trip) == [("Anna B.", 1.5, [])]


@pytest.mark.usefixtures("at_a_terminal")
def test_us09_cli_removes_a_member_after_confirmation(trip: str) -> None:
    anna = created_id("member", "add", "Anna", "--trip", trip)
    ok("member", "add", "Ben", "--trip", trip)

    assert tripkit("member", "remove", anna, answer="n\n").exit_code == 1
    assert len(members(trip)) == 2

    ok("member", "remove", anna, answer="y\n")
    assert [name for name, _, _ in members(trip)] == ["Ben"]
