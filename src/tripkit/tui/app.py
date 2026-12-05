"""The tripkit TUI, started with ``tripkit tui``.

Like the CLI, the TUI is only a client of the backend: it talks to the API
through ``tripkit.client`` and contains no business logic.
"""

from tripkit.tui.base import BaseApp
from tripkit.tui.trips import TripListScreen


class TripkitApp(BaseApp):
    def on_mount(self) -> None:
        self.push_screen(TripListScreen())

    def action_help(self) -> None:
        """Toggle Textual's help panel, which lists the keys of the current screen."""
        if self.screen.query("HelpPanel"):
            self.action_hide_help_panel()
        else:
            self.action_show_help_panel()


def run() -> None:
    TripkitApp().run()
