"""Trip screens: the trip list (start screen), the trip form and the trip view."""

from datetime import date
from typing import ClassVar, override

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import (
    Button,
    DataTable,
    Footer,
    Input,
    Label,
    Static,
    TabbedContent,
    TabPane,
)

from tripkit import client
from tripkit.api.schemas import TripRead
from tripkit.tui.base import BaseApp
from tripkit.tui.dialogs import ConfirmScreen, show_backend_unavailable
from tripkit.tui.widgets import AppHeader


def format_dates(trip: TripRead) -> str:
    """E.g. ``2027-07-01 – 2027-07-14``, ``from 2027-07-01``, or ``no dates``."""
    start, end = trip.start_date, trip.end_date
    if start and end:
        return f"{start} – {end}"
    if start:
        return f"from {start}"
    if end:
        return f"until {end}"
    return "no dates"


class TripListScreen(Screen[None]):
    """Start screen: all trips."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("n", "new", "New trip"),
        Binding("d", "delete", "Delete"),
        Binding("r", "reload", "Reload"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.trips: dict[int, TripRead] = {}
        self.table: DataTable[str] = DataTable(id="trips", cursor_type="row")
        self.section: Vertical = Vertical(id="trips-section", classes="section")

    @override
    def compose(self) -> ComposeResult:
        yield AppHeader()
        with Vertical(classes="body"), self.section:
            yield Static("No trips yet. Press n to create one.", id="empty", classes="empty")
            yield self.table
        yield Footer()

    def on_mount(self) -> None:
        self.section.border_title = "Trips"
        self.table.add_columns("Name", "Start", "End")
        # Neither the table nor "no trips yet" until the trips are loaded.
        self.table.display = False
        self.query_one("#empty").display = False
        self.reload()

    @property
    def selected_trip(self) -> TripRead | None:
        table = self.table
        if not self.trips:
            return None
        row_key, _ = table.coordinate_to_cell_key(table.cursor_coordinate)
        return self.trips[int(str(row_key.value))]

    def reload(self, select: int | None = None) -> None:
        """Load the trips again, keeping the cursor on ``select`` or the current trip."""
        if select is None and (current := self.selected_trip):
            select = current.id
        try:
            trips = client.list_trips()
        except client.BackendUnavailable:
            show_backend_unavailable(self.app, self.reload)
            return
        except client.ApiError as exc:
            self.notify(exc.message, severity="error")
            return

        self.trips = {trip.id: trip for trip in trips}
        table = self.table
        table.clear()
        for trip in trips:
            table.add_row(
                trip.name,
                str(trip.start_date or "–"),
                str(trip.end_date or "–"),
                key=str(trip.id),
            )
        if select in self.trips:
            table.move_cursor(row=table.get_row_index(str(select)))
        self.section.border_subtitle = f"{len(trips)} trip{'' if len(trips) == 1 else 's'}"
        table.display = bool(trips)
        self.query_one("#empty").display = not trips
        table.focus()

    def action_reload(self) -> None:
        self.reload()

    def action_new(self) -> None:
        def created(trip: TripRead | None) -> None:
            if trip:
                self.notify(f"Created trip “{trip.name}”.")
                self.reload(select=trip.id)

        self.app.push_screen(TripFormScreen(), created)

    def action_delete(self) -> None:
        trip = self.selected_trip
        if trip is None:
            return

        def confirmed(yes: bool | None) -> None:
            if yes:
                self.delete(trip)

        question = f"Delete trip “{trip.name}” with all its members and meals?"
        self.app.push_screen(ConfirmScreen("Delete trip", question), confirmed)

    def delete(self, trip: TripRead) -> None:
        try:
            client.delete_trip(trip.id)
        except client.BackendUnavailable:
            show_backend_unavailable(self.app, self.reload)
            return
        except client.ApiError as exc:
            self.notify(exc.message, severity="error")
        else:
            self.notify(f"Deleted trip “{trip.name}”.")
        self.reload()

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        trip = self.trips[int(str(event.row_key.value))]

        def closed(_: None) -> None:
            self.reload()

        self.app.push_screen(TripScreen(trip), closed)


class TripFormScreen(ModalScreen[TripRead | None]):
    """Create a trip. Returns the created trip, or ``None`` when cancelled."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "cancel", "Cancel"),
    ]

    @override
    def compose(self) -> ComposeResult:
        with Vertical(classes="modal-body") as body:
            body.border_title = "New trip"
            yield Label("Name", classes="field-label")
            yield Input(placeholder="e.g. Summer camp 2027", id="name")
            yield Label("Start date", classes="field-label")
            yield Input(placeholder="YYYY-MM-DD (optional)", id="start-date")
            yield Label("End date", classes="field-label")
            yield Input(placeholder="YYYY-MM-DD (optional)", id="end-date")
            yield Label("", id="error", classes="text form-error")
            with Horizontal(classes="buttons"):
                yield Button("Save", id="save", variant="primary")
                yield Button("Cancel", id="cancel")

    def show_error(self, message: str) -> None:
        self.query_one("#error", Label).update(message)

    def parse_date(self, input_id: str, label: str) -> date | None:
        """The date in the input, ``None`` if empty. Raises ``ValueError`` with a message."""
        text = self.query_one(f"#{input_id}", Input).value.strip()
        if not text:
            return None
        try:
            return date.fromisoformat(text)
        except ValueError:
            raise ValueError(f"{label}: use the format YYYY-MM-DD, e.g. 2027-07-01.") from None

    def save(self) -> None:
        try:
            start_date = self.parse_date("start-date", "start date")
            end_date = self.parse_date("end-date", "end date")
        except ValueError as exc:
            self.show_error(str(exc))
            return

        name = self.query_one("#name", Input).value
        try:
            trip = client.create_trip(name, start_date, end_date)
        except client.BackendUnavailable:
            show_backend_unavailable(self.app, lambda: None)  # the form stays open
            return
        except client.ApiError as exc:
            self.show_error(exc.message)
            return
        self.dismiss(trip)

    def on_input_submitted(self, _: Input.Submitted) -> None:
        self.save()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "save":
            self.save()
        else:
            self.action_cancel()

    def action_cancel(self) -> None:
        self.dismiss(None)


class TripScreen(Screen[None]):
    """One trip. The tabs are filled in by the next TUI steps."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "back", "Back"),
        Binding("r", "reload", "Reload"),
    ]

    def __init__(self, trip: TripRead) -> None:
        super().__init__()
        self.trip: TripRead = trip
        self.section: Vertical = Vertical(id="trip-section", classes="section")

    @override
    def compose(self) -> ComposeResult:
        yield AppHeader()
        with Vertical(classes="body"), self.section, TabbedContent():
            with TabPane("Members", id="members"):
                yield Static("Members will be shown here.", classes="empty")
            with TabPane("Meals", id="meals"):
                yield Static("Meals will be shown here.", classes="empty")
            with TabPane("Shopping list", id="shopping-list"):
                yield Static("The shopping list will be shown here.", classes="empty")
        yield Footer()

    def on_mount(self) -> None:
        self.show_trip()

    def show_trip(self) -> None:
        self.section.border_title = self.trip.name
        self.section.border_subtitle = format_dates(self.trip)

    def action_reload(self) -> None:
        try:
            self.trip = client.get_trip(self.trip.id)
        except client.BackendUnavailable:
            show_backend_unavailable(self.app, self.action_reload)
            return
        except client.ApiError as exc:
            if exc.status_code == 404:
                self.notify(f"Trip “{self.trip.name}” no longer exists.", severity="warning")
                self.dismiss()
            else:
                self.notify(exc.message, severity="error")
            return
        self.show_trip()

    def action_back(self) -> None:
        self.dismiss()
