"""
ThemeToggle — a reusable widget that switches between light and dark theme.

Per architecture Section 7 (widget build order), "Theme palette / provider"
is priority #2, immediately after NavBar's dependency. This widget is the
first real widget in widgets/, consistent with that order, and is the only
widget consumed by Milestone 2's verification screen.

Emits theme_changed(str) whenever the user toggles, so the app shell (or
any future Settings page) can react without this widget knowing anything
about how the rest of the app applies stylesheets — it is purely a
"tell me your choice" control, not the thing that does the applying.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QPushButton

from utils.icon_utils import ICON_SIZE_DEFAULT, apply_icon


class ThemeToggle(QPushButton):
    """A checkable button that toggles between 'light' and 'dark' theme_mode."""

    theme_changed = Signal(str)  # emits 'light' or 'dark'

    def __init__(self, initial_theme_mode: str = "light", parent=None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self._theme_mode = initial_theme_mode
        self.setChecked(initial_theme_mode == "dark")
        self._update_label()
        self.clicked.connect(self._on_clicked)

    def _on_clicked(self) -> None:
        self._theme_mode = "dark" if self.isChecked() else "light"
        self._update_label()
        self.theme_changed.emit(self._theme_mode)

    def _update_label(self) -> None:
        if self._theme_mode == "dark":
            self.setText("Light Mode")
            apply_icon(self, "sun", ICON_SIZE_DEFAULT)
        else:
            self.setText("Dark Mode")
            apply_icon(self, "moon", ICON_SIZE_DEFAULT)

    def set_theme_mode(self, theme_mode: str) -> None:
        """Programmatically set the toggle's state without emitting a signal."""
        self._theme_mode = theme_mode
        self.setChecked(theme_mode == "dark")
        self._update_label()

    @property
    def theme_mode(self) -> str:
        return self._theme_mode
