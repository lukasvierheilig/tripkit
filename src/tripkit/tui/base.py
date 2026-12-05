"""Base class of the TUI app: theme and stylesheet.

Screens declare ``app = getters.app(BaseApp)`` so that ``self.app`` is typed
(Textual's default is ``App[Unknown]``). ``TripkitApp`` in ``app.py`` builds on
this class; keeping it separate avoids an import cycle between the app and its
screens.
"""

from pathlib import Path
from typing import ClassVar

from textual.app import App
from textual.binding import Binding, BindingType
from textual.theme import Theme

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
