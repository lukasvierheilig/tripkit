"""Base class of the TUI app (theme, stylesheet) and the header of every screen.

Screens declare ``app = getters.app(BaseApp)`` so that ``self.app`` is typed
(Textual's default is ``App[Unknown]``). ``TripkitApp`` in ``app.py`` builds on
this class; keeping it separate avoids an import cycle between the app and its
screens.
"""

from pathlib import Path
from typing import ClassVar, override

from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal
from textual.theme import Theme
from textual.widgets import DataTable, Label

from tripkit import __version__, config

# Colors of the "galaxy" theme of Posting (https://posting.sh, Apache-2.0),
# whose look the TUI follows.
THEME = Theme(
    name="tripkit",
    primary="#C45AFF",
    secondary="#A684E8",
    warning="#FFD700",
    error="#FF4500",
    success="#00FA9A",
    accent="#FF69B4",
    background="#0F0F1F",
    surface="#1E1E3F",
    panel="#2D2B55",
    dark=True,
    variables={
        "input-cursor-background": "#C45AFF",
        "footer-background": "transparent",
    },
)


class BaseApp(App[None]):
    TITLE = "tripkit"
    ENABLE_COMMAND_PALETTE = False
    # Absolute, because Textual resolves relative paths next to the subclass.
    CSS_PATH = Path(__file__).with_name("tripkit.tcss")
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("q", "quit", "Quit"),
        Binding("question_mark", "help", "Help"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.register_theme(THEME)
        self.theme = THEME.name


class AppHeader(Horizontal):
    """One line on top: app name and version, and the backend it talks to."""

    @override
    def compose(self) -> ComposeResult:
        yield Label(f"[b]tripkit[/] [dim]{__version__}[/]", id="app-title")
        yield Label(config.api_url(), id="app-backend")


def selected_id(table: DataTable[str]) -> int | None:
    """The ID (row key) of the row under the cursor, ``None`` if the table is empty."""
    if not table.row_count:
        return None
    row_key, _ = table.coordinate_to_cell_key(table.cursor_coordinate)
    return int(str(row_key.value))


def fill_table(
    table: DataTable[str],
    columns: tuple[str, ...],
    rows: dict[int, tuple[str, ...]],
    select: int | None = None,
) -> None:
    """Replace the rows (ID → cells). Columns are rebuilt so their width fits the
    new content. The cursor goes to ``select``, otherwise stays at its position."""
    position = table.cursor_row
    table.clear(columns=True)
    table.add_columns(*columns)
    for row_id, cells in rows.items():
        table.add_row(*cells, key=str(row_id))
    if select in rows:
        table.move_cursor(row=table.get_row_index(str(select)))
    elif rows:
        table.move_cursor(row=min(position, len(rows) - 1))
