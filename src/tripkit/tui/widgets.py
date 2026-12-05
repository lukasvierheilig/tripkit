"""Widgets used on every screen."""

from typing import override

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Label

from tripkit import __version__, config


class AppHeader(Horizontal):
    """One line on top: app name and version, and the backend it talks to."""

    @override
    def compose(self) -> ComposeResult:
        yield Label(f"[b]tripkit[/] [dim]{__version__}[/]", id="app-title")
        yield Label(config.api_url(), id="app-backend")
