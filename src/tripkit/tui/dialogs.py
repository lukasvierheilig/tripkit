"""Modal screens shared by the whole TUI: forms, confirmation, backend unavailable."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, ClassVar, override

from textual import getters
from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Footer, Input, Label

from tripkit import client, config
from tripkit.tui.base import BaseApp

# Buttons only react to Tab by default; in button dialogs the arrows move too.
ARROW_KEYS: list[BindingType] = [
    Binding("left", "app.focus_previous", show=False),
    Binding("right", "app.focus_next", show=False),
]


@dataclass(frozen=True)
class Field:
    id: str
    label: str
    placeholder: str = ""
    value: str = ""


class FormScreen[T](ModalScreen[T | None]):
    """A form that sends its values to the backend.

    Subclasses implement ``submit()``: read the fields with ``value()``, call the
    client and return the result. A ``ValueError`` (input the TUI can't parse)
    or an ``ApiError`` (the backend refused) is shown in the form, which stays
    open. The form returns the result, or ``None`` when cancelled.
    """

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "cancel", "Cancel"),
    ]

    def __init__(self, heading: str, fields: list[Field]) -> None:
        super().__init__()
        self.heading: str = heading
        self.fields: list[Field] = fields

    def submit(self) -> T:
        raise NotImplementedError

    @override
    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-body") as body:
            body.border_title = self.heading
            for field in self.fields:
                yield Label(field.label, classes="field-label")
                yield Input(field.value, placeholder=field.placeholder, id=field.id)
            yield Label("", id="error", classes="text form-error")
            with Horizontal(classes="buttons"):
                yield Button("Save", id="save", variant="primary")
                yield Button("Cancel", id="cancel")
        yield Footer()

    def value(self, field_id: str) -> str:
        return self.query_one(f"#{field_id}", Input).value.strip()

    def save(self) -> None:
        try:
            result = self.submit()
        except client.BackendUnavailable:
            show_backend_unavailable(self.app, lambda: None)  # the form stays open
            return
        except (ValueError, client.ApiError) as exc:
            message = exc.message if isinstance(exc, client.ApiError) else str(exc)
            self.query_one("#error", Label).update(message)
            return
        self.dismiss(result)

    def on_input_submitted(self, _: Input.Submitted) -> None:
        self.save()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            self.save()
        else:
            self.action_cancel()

    def action_cancel(self) -> None:
        self.dismiss(None)


class ConfirmScreen(ModalScreen[bool]):
    """Ask a yes/no question. Returns ``True`` for yes; anything else is no."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("y", "answer(True)", "Yes"),
        Binding("n,escape", "answer(False)", "No"),
        *ARROW_KEYS,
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
        yield Footer()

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
        Binding("q", "app.quit", "Quit"),
        *ARROW_KEYS,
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
        yield Footer()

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
