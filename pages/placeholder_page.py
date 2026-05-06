"""
PlaceholderPage — a generic, reusable placeholder destination page.

Per the user's Milestone 4 instructions: every Home Page card except
Settings navigates to a page containing only NavBar, Page Title, and
EmptyState — no business logic, no database interaction. This single
class is reused for all six such destinations (Today's Outfit, Outfit
Builder, Laundry, Categories, Favorites, Statistics) rather than creating
six near-identical files. Settings has its own page (see
settings_placeholder_page.py) because it temporarily also hosts the
ThemeToggle, per explicit instruction.

Each real milestone (M11 Favorites, M13 Laundry, etc.) will eventually
replace the specific PlaceholderPage instance pushed for that card with a
real page — this class itself is not meant to be deleted, since it may
still be useful as a pattern reference, but instances of it will be
swapped out one at a time.
"""

from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from widgets.empty_state import EmptyState
from widgets.nav_bar import NavBar


class PlaceholderPage(QWidget):
    """NavBar + Page Title + EmptyState. Nothing else."""

    def __init__(self, title: str, empty_message: str, parent=None) -> None:
        super().__init__(parent)
        self.nav_bar = NavBar(title=title)
        self.empty_state = EmptyState(message=empty_message)

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.nav_bar)
        layout.addWidget(self.empty_state)
        self.setLayout(layout)
