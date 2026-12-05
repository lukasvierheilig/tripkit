"""The Members tab of the trip view, and the member form."""

from typing import ClassVar, override

from textual import getters
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Vertical
from textual.widgets import DataTable, Label, Static

from tripkit import client
from tripkit.api.schemas import MemberRead
from tripkit.domain.shopping import total_portions
from tripkit.tui.base import BaseApp, selected_id
from tripkit.tui.dialogs import ConfirmScreen, Field, FormScreen, show_backend_unavailable


def parse_portion(text: str) -> float:
    """The portion factor in ``text``; empty means 1. Raises ``ValueError`` with a message."""
    try:
        return float(text) if text else 1.0
    except ValueError:
        raise ValueError("portion factor: enter a number, e.g. 0.5 or 1.5.") from None


def parse_restrictions(text: str) -> list[str]:
    """Comma-separated labels, e.g. ``vegetarian, gluten-free``."""
    return [label.strip() for label in text.split(",") if label.strip()]


class MemberFormScreen(FormScreen[MemberRead]):
    """Add a member to a trip, or edit ``member``. Returns the saved member."""

    def __init__(self, trip_id: int, member: MemberRead | None = None) -> None:
        self.trip_id: int = trip_id
        self.member: MemberRead | None = member
        super().__init__(
            "Edit member" if member else "New member",
            [
                Field("name", "Name", "e.g. Anna", member.name if member else ""),
                Field(
                    "portion",
                    "Portion factor",
                    "1 = an average adult, e.g. 0.5 for a child",
                    f"{member.portion_factor:g}" if member else "",
                ),
                Field(
                    "restrictions",
                    "Dietary restrictions",
                    "comma-separated, e.g. vegetarian, gluten-free",
                    ", ".join(member.dietary_restrictions) if member else "",
                ),
            ],
        )

    @override
    def submit(self) -> MemberRead:
        name = self.value("name")
        portion = parse_portion(self.value("portion"))
        restrictions = parse_restrictions(self.value("restrictions"))
        if self.member:
            return client.update_member(self.member.id, name, portion, restrictions)
        return client.create_member(self.trip_id, name, portion, restrictions)


class MembersPane(Vertical):
    """The members of a trip: add (n), edit (Enter) and remove (d)."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("n", "add", "Add member"),
        Binding("d", "remove", "Remove member"),
    ]

    def __init__(self, trip_id: int) -> None:
        super().__init__(id="members-pane")
        self.trip_id: int = trip_id
        self.members: dict[int, MemberRead] = {}
        self.table: DataTable[str] = DataTable(id="members", cursor_type="row")
        self.summary: Label = Label("", id="members-summary", classes="summary")
        self.empty: Static = Static(
            "No members yet. Press n to add one.", id="members-empty", classes="empty"
        )

    @override
    def compose(self) -> ComposeResult:
        yield self.summary
        yield self.empty
        yield self.table

    def on_mount(self) -> None:
        self.table.add_columns("Name", "Portion", "Dietary restrictions")
        self.table.display = self.empty.display = False  # until loaded
        self.load()

    @property
    def selected_member(self) -> MemberRead | None:
        member_id = selected_id(self.table)
        return self.members.get(member_id) if member_id is not None else None

    def load(self, select: int | None = None) -> None:
        """Load the members again, keeping the cursor on ``select`` or the current member."""
        if select is None and (current := self.selected_member):
            select = current.id
        try:
            members = client.list_members(self.trip_id)
        except client.BackendUnavailable:
            show_backend_unavailable(self.app, self.load)
            return
        except client.ApiError as exc:
            self.notify(exc.message, severity="error")
            return

        self.members = {member.id: member for member in members}
        self.table.clear()
        for member in members:
            restrictions = ", ".join(member.dietary_restrictions) or "–"
            self.table.add_row(
                member.name, f"{member.portion_factor:g}", restrictions, key=str(member.id)
            )
        if select in self.members:
            self.table.move_cursor(row=self.table.get_row_index(str(select)))
        portions = total_portions(member.portion_factor for member in members)
        noun = "member" if len(members) == 1 else "members"
        self.summary.update(f"{len(members)} {noun} · {portions:g} portions in total")
        self.table.display = bool(members)
        self.empty.display = not members

    def action_add(self) -> None:
        self.open_form(MemberFormScreen(self.trip_id), "Added")

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        member = self.members[int(str(event.row_key.value))]
        self.open_form(MemberFormScreen(self.trip_id, member), "Saved")

    def open_form(self, form: MemberFormScreen, verb: str) -> None:
        def saved(member: MemberRead | None) -> None:
            if member:
                self.notify(f"{verb} {member.name}.")
                self.load(select=member.id)

        self.app.push_screen(form, saved)

    def action_remove(self) -> None:
        member = self.selected_member
        if member is None:
            return

        def confirmed(yes: bool | None) -> None:
            if yes:
                self.remove_member(member)

        question = f"Remove {member.name} from this trip?"
        self.app.push_screen(ConfirmScreen("Remove member", question), confirmed)

    def remove_member(self, member: MemberRead) -> None:
        try:
            client.delete_member(member.id)
        except client.BackendUnavailable:
            show_backend_unavailable(self.app, self.load)
            return
        except client.ApiError as exc:
            self.notify(exc.message, severity="error")
        else:
            self.notify(f"Removed {member.name}.")
        self.load()
