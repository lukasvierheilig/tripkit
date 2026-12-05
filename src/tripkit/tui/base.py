"""Base class of the TUI app.

Screens declare ``app = getters.app(BaseApp)`` so that ``self.app`` is typed
(Textual's default is ``App[Unknown]``). ``TripkitApp`` in ``app.py`` builds on
this class; keeping it separate avoids an import cycle between the app and its
screens.
"""

from typing import ClassVar

from textual.app import App
from textual.binding import Binding, BindingType


class BaseApp(App[None]):
    TITLE = "tripkit"
    CSS = """
    ModalScreen {
        align: center middle;
    }
    .dialog {
        width: 70;
        height: auto;
        max-height: 90%;
        padding: 1 2;
        border: thick $primary;
        background: $surface;
    }
    .buttons {
        height: auto;
        margin-top: 1;
    }
    .buttons Button {
        margin-right: 1;
    }
    .error {
        color: $error;
    }
    .empty {
        padding: 1 2;
        color: $text-muted;
    }
    """
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("q", "quit", "Quit"),
        Binding("question_mark", "help", "Help"),
    ]
