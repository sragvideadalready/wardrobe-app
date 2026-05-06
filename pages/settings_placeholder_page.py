"""
SettingsPlaceholderPage — temporary Settings destination.

Per explicit user instruction for Milestone 4: unlike the other six
placeholder destinations, the Settings placeholder may additionally host
the ThemeToggle widget (carried over from Milestone 2/3, where it lived
on the temporary verification screens). This is a deliberate, approved
exception — not scope creep — because Theme genuinely belongs under
Settings per architecture Section 6.12, and the user instructed that the
existing ThemeToggle be migrated into the real Settings UI when that
milestone is built, rather than rewritten from scratch.

No other Settings functionality (Automatic Backups, About) is implemented
here — those remain entirely out of scope until Milestone 17.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QVBoxLayout, QWidget

from database.theme_settings import get_theme_mode, set_theme_mode
from widgets.empty_state import EmptyState
from widgets.nav_bar import NavBar
from widgets.theme_toggle import ThemeToggle


class SettingsPlaceholderPage(QWidget):
    """NavBar + Page Title + ThemeToggle (temporary) + EmptyState."""

    def __init__(self, apply_theme_callback, parent=None) -> None:
        """
        apply_theme_callback: callable(theme_mode: str) -> None, invoked to
        actually restyle the running QApplication. This page does not call
        QApplication.setStyleSheet directly — apply_theme() in
        app/application.py remains the single place that does so.
        """
        super().__init__(parent)
        self._apply_theme_callback = apply_theme_callback

        self.nav_bar = NavBar(title="Settings")

        self.theme_toggle = ThemeToggle(initial_theme_mode=get_theme_mode())
        self.theme_toggle.theme_changed.connect(self._on_theme_changed)

        self.empty_state = EmptyState(
            message="More Settings options are coming soon"
        )

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.nav_bar)
        layout.addSpacing(24)
        layout.addWidget(self.theme_toggle, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(24)
        layout.addWidget(self.empty_state)
        self.setLayout(layout)

    def _on_theme_changed(self, theme_mode: str) -> None:
        self._apply_theme_callback(theme_mode)
        set_theme_mode(theme_mode)
