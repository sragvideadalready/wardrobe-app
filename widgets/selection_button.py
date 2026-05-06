"""
SelectionButton — circular toggle button, cream/pink states.

Per architecture Section 7 (widget build order, priority #3) and the
folder-structure comment: "circular, cream/pink states." Used for
selection-style interactions in Laundry, Today's Outfit, and Compatibility
selection (all future milestones) — this widget itself contains no
business logic about what selection means in any of those contexts; it is
purely a checkable circular button that reports its state via a signal.

Styled entirely from theme/palette.py tokens (selection_pink for the
selected state, card_background for unselected) — no hardcoded hex values.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QPushButton

SELECTION_BUTTON_DIAMETER = 32


class SelectionButton(QPushButton):
    """A circular checkable button: cream when unselected, pink when selected."""

    selection_changed = Signal(bool)

    def __init__(self, is_selected: bool = False, parent=None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(is_selected)
        self.setFixedSize(SELECTION_BUTTON_DIAMETER, SELECTION_BUTTON_DIAMETER)
        self.setProperty("role", "selection-circle")
        self.setStyleSheet(
            f"QPushButton {{ border-radius: {SELECTION_BUTTON_DIAMETER // 2}px; }}"
        )
        self.toggled.connect(self.selection_changed.emit)

    def set_selected(self, is_selected: bool) -> None:
        """Programmatically set state without re-emitting selection_changed twice."""
        self.setChecked(is_selected)

    @property
    def is_selected(self) -> bool:
        return self.isChecked()
