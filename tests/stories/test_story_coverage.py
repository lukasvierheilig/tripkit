"""Every ✅ in the status table of docs/user-stories.md has a story test, and
every story test belongs to a story and frontend marked ✅."""

import re
from pathlib import Path

STORIES = Path(__file__).parents[2] / "docs" / "user-stories.md"
FRONTENDS = ("cli", "web")  # the columns of the status table, in this order

# | [US-01](#…) Create a trip | ✅ | 🕓 6.1 |
ROW = re.compile(r"^\| \[US-(\d\d)\]\([^)]*\)[^|]*\|(.*)\|\s*$", re.MULTILINE)
TEST = re.compile(r"^\s*(?:async )?def test_us(\d\d)_(\w+?)_", re.MULTILINE)


def marked_done() -> set[tuple[str, str]]:
    """(story number, frontend) for every ✅ in the status table."""
    done: set[tuple[str, str]] = set()
    for number, cells in ROW.findall(STORIES.read_text()):
        statuses = [cell.strip() for cell in cells.split("|")]  # one per frontend
        done |= {(number, f) for f, s in zip(FRONTENDS, statuses, strict=True) if s == "✅"}
    return done


def story_tests() -> set[tuple[str, str]]:
    """(story number, frontend) for every story test in tests/stories/."""
    return {
        (number, frontend)
        for path in Path(__file__).parent.glob("test_*.py")
        for number, frontend in TEST.findall(path.read_text())
    }


def test_the_status_table_lists_all_stories() -> None:
    numbers = {number for number, _ in ROW.findall(STORIES.read_text())}
    assert numbers == {f"{n:02}" for n in range(1, len(numbers) + 1)}


def test_every_story_marked_done_has_a_story_test() -> None:
    missing = marked_done() - story_tests()
    assert not missing, f"✅ without a story test: {sorted(missing)}"


def test_every_story_test_belongs_to_a_story_marked_done() -> None:
    stray = story_tests() - marked_done()
    assert not stray, f"story tests for stories not marked ✅: {sorted(stray)}"
