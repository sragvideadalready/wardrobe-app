"""
CompatibilityChip — a clickable rounded pill showing a compatible item's
name, with a removable ✕ button.

Per architecture Section 6.6 and Section 7 (priority #7): "clickable
rounded tag." Clicking the chip navigates to that item's Clothing Detail.
The ✕ removes the compatibility link. Both actions emit signals; the
parent (CompatibilitySection) handles the actual removal — this widget
contains no business logic.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton

from utils.icon_utils import ICON_SIZE_SMALL, apply_icon_only


class CompatibilityChip(QFrame):
    """Rounded pill with item name (clickable) and remove button."""

    chip_clicked = Signal(int)      # emits item_id -> navigate to Clothing Detail
    remove_requested = Signal(int)  # emits item_id -> remove the compatibility link

    def __init__(self, item_id: int, item_name: str, parent=None) -> None:
        super().__init__(parent)
        self._item_id = item_id

        self.setProperty("role", "card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        name_label = QLabel(item_name)
        name_label.setProperty("role", "body")
        name_label.setWordWrap(False)

        remove_btn = QPushButton("✕")
        remove_btn.setFixedSize(22, 22)
        remove_btn.setFlat(True)
        remove_btn.setProperty("role", "icon-button")
        remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        remove_btn.clicked.connect(lambda: self.remove_requested.emit(self._item_id))
        apply_icon_only(remove_btn, "close", ICON_SIZE_SMALL)

        layout = QHBoxLayout()
        layout.setContentsMargins(10, 6, 6, 6)
        layout.setSpacing(6)
        layout.addWidget(name_label)
        layout.addWidget(remove_btn)
        self.setLayout(layout)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if child is None or not isinstance(child, QPushButton):
                self.chip_clicked.emit(self._item_id)
        super().mousePressEvent(event)
