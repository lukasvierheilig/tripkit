"""The tripkit TUI, started with ``tripkit tui``.

Like the CLI, the TUI is only a client of the backend: it talks to the API
through ``tripkit.client`` and contains no business logic.
"""

from tripkit.tui.base import BaseApp
from tripkit.tui.dialogs import HelpScreen
from tripkit.tui.trips import TripListScreen


class TripkitApp(BaseApp):
    def on_mount(self) -> None:
        self.push_screen(TripListScreen())

    def action_help(self) -> None:
        if not isinstance(self.screen, HelpScreen):
            self.push_screen(HelpScreen())


def run() -> None:
    TripkitApp().run()
