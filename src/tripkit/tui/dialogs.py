"""Modal screens shared by the whole TUI: help, confirmation, backend unavailable."""

from collections.abc import Callable
from typing import Any, ClassVar, override

from textual import getters
from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label, Static

from tripkit import config
from tripkit.tui.base import BaseApp

HELP_KEYS: list[tuple[str, list[tuple[str, str]]]] = [
    (
        "Trip list",
        [
            ("↑ ↓", "Move the cursor"),
            ("Enter", "Open the trip"),
            ("n", "New trip"),
            ("d", "Delete the trip (asks first)"),
        ],
    ),
    ("Trip view", [("Escape", "Back to the trip list")]),
    (
        "Everywhere",
        [
            ("r", "Reload from the backend"),
            ("Escape", "Close a dialog"),
            ("?", "This help"),
            ("q", "Quit"),
        ],
    ),
]


def help_text() -> str:
    """The help as content markup: sections with a line per key."""
    lines: list[str] = []
    for section, keys in HELP_KEYS:
        lines.append(f"[b $text-primary]{section}[/]")
        lines.extend(f"  [b $text-accent]{key:<8}[/]{action}" for key, action in keys)
        lines.append("")
    lines.append("[dim]Changes made with the CLI appear after pressing r.[/]")
    return "\n".join(lines)


class HelpScreen(ModalScreen[None]):
    """The keys of the TUI."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape,question_mark", "close", "Close"),
    ]

    @override
    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-body") as body:
            body.border_title = "Help"
            yield Static(help_text())

    def action_close(self) -> None:
        self.dismiss()


class ConfirmScreen(ModalScreen[bool]):
    """Ask a yes/no question. Returns ``True`` for yes; anything else is no."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("y", "answer(True)", "Yes"),
        Binding("n,escape", "answer(False)", "No"),
    ]

    def __init__(self, heading: str, question: str) -> None:
        super().__init__()
        self.heading: str = heading
        self.question: str = question

    @override
    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-body") as body:
            body.border_title = self.heading
            yield Label(self.question, classes="text")
            with Horizontal(classes="buttons"):
                yield Button("Yes", id="yes", variant="error")
                yield Button("No", id="no", variant="primary")

    def on_mount(self) -> None:
        self.query_one("#no", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "yes")

    def action_answer(self, answer: bool) -> None:
        self.dismiss(answer)


class BackendUnavailableScreen(ModalScreen[None]):
    """Shown instead of crashing when the backend can't be reached."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("r", "retry", "Retry"),
    ]

    def __init__(self, url: str) -> None:
        super().__init__()
        self.url: str = url

    @override
    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-body -error") as body:
            body.border_title = "Backend unavailable"
            yield Label(f"Can't reach the tripkit backend at {self.url}.", classes="text")
            yield Label(
                "Start it with [b]tripkit-server[/], or set [b]TRIPKIT_API_URL[/] if it runs "
                "elsewhere.",
                classes="text muted",
            )
            with Horizontal(classes="buttons"):
                yield Button("Retry", id="retry", variant="primary")
                yield Button("Quit", id="quit")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "retry":
            self.action_retry()
        else:
            self.app.exit()

    def action_retry(self) -> None:
        self.dismiss()


def show_backend_unavailable(app: App[Any], retry: Callable[[], None]) -> None:
    """Show the backend-unavailable screen; ``retry`` runs when the user retries."""
    app.push_screen(BackendUnavailableScreen(config.api_url()), lambda _: retry())
