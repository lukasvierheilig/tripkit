"""Trip screens: the trip list (start screen), the trip form and the trip view."""

from datetime import date
from typing import ClassVar, override

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import (
    DataTable,
    Footer,
    Static,
    TabbedContent,
    TabPane,
)

from tripkit import client
from tripkit.api.schemas import TripRead
from tripkit.tui.base import AppHeader, BaseApp, fill_table, selected_id
from tripkit.tui.dialogs import ConfirmScreen, Field, FormScreen, show_backend_unavailable
from tripkit.tui.meals import MealsPane
from tripkit.tui.members import MembersPane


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
        # Neither the table nor "no trips yet" until the trips are loaded.
        self.table.display = False
        self.query_one("#empty").display = False
        self.reload()

    @property
    def selected_trip(self) -> TripRead | None:
        trip_id = selected_id(self.table)
        return self.trips.get(trip_id) if trip_id is not None else None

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
        rows = {t.id: (t.name, str(t.start_date or "–"), str(t.end_date or "–")) for t in trips}
        fill_table(table, ("Name", "Start", "End"), rows, select)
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


def parse_date(text: str, label: str) -> date | None:
    """The date in ``text``, ``None`` if empty. Raises ``ValueError`` with a message."""
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise ValueError(
            f"{label} must be a date in the format YYYY-MM-DD, e.g. 2027-07-01."
        ) from None


class TripFormScreen(FormScreen[TripRead]):
    """Create a trip, or edit ``trip``. Returns the saved trip."""

    def __init__(self, trip: TripRead | None = None) -> None:
        self.trip: TripRead | None = trip
        start, end = (trip.start_date, trip.end_date) if trip else (None, None)
        super().__init__(
            "Edit trip" if trip else "New trip",
            [
                Field("name", "Name", "e.g. Summer camp 2027", trip.name if trip else ""),
                Field("start-date", "Start date", "YYYY-MM-DD (optional)", iso(start)),
                Field("end-date", "End date", "YYYY-MM-DD (optional)", iso(end)),
            ],
        )

    @override
    def submit(self) -> TripRead:
        name = self.value("name")
        start_date = parse_date(self.value("start-date"), "Start date")
        end_date = parse_date(self.value("end-date"), "End date")
        if self.trip:
            return client.update_trip(
                self.trip.id, name=name, start_date=start_date, end_date=end_date
            )
        return client.create_trip(name, start_date, end_date)


def iso(day: date | None) -> str:
    return day.isoformat() if day else ""


class TripScreen(Screen[None]):
    """One trip, with tabs for members, meals and the shopping list."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("escape", "back", "Back"),
        Binding("e", "edit", "Edit trip"),
        Binding("r", "reload", "Reload"),
        Binding("1", "show_tab('members-tab')", "Members", show=False),
        Binding("2", "show_tab('meals-tab')", "Meals", show=False),
        Binding("3", "show_tab('shopping-list-tab')", "Shopping list", show=False),
    ]

    def __init__(self, trip: TripRead) -> None:
        super().__init__()
        self.trip: TripRead = trip
        self.section: Vertical = Vertical(id="trip-section", classes="section")
        self.tabs: TabbedContent = TabbedContent()
        self.members: MembersPane = MembersPane(trip.id)
        self.meals: MealsPane = MealsPane(trip.id)

    @override
    def compose(self) -> ComposeResult:
        yield AppHeader()
        with Vertical(classes="body"), self.section, self.tabs:
            with TabPane("1 Members", id="members-tab"):
                yield self.members
            with TabPane("2 Meals", id="meals-tab"):
                yield self.meals
            with TabPane("3 Shopping list", id="shopping-list-tab"):
                yield Static("The shopping list will be shown here.", classes="empty")
        yield Footer()

    def on_mount(self) -> None:
        self.show_trip()
        self.members.table.focus()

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
        self.members.load()
        self.meals.load()

    def action_show_tab(self, tab_id: str) -> None:
        self.tabs.active = tab_id

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        """Focus the list of the new tab, so its keys work right away."""
        tables = {"members-tab": self.members.table, "meals-tab": self.meals.meal_table}
        if table := tables.get(str(event.pane.id)):
            table.focus()

    def action_edit(self) -> None:
        def saved(trip: TripRead | None) -> None:
            if trip:
                self.trip = trip
                self.show_trip()
                self.notify(f"Saved trip “{trip.name}”.")

        self.app.push_screen(TripFormScreen(self.trip), saved)

    def action_back(self) -> None:
        self.dismiss()
