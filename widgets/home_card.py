"""
HomeCard — a large, clickable card representing one Home Page option.

Used exclusively by pages/home_page.py for its 7 fixed cards (architecture
Section 6.9). Displays a category icon above the title label; icon is
resolved via the shared icon_utils.get_home_card_icon() so no paths are
hardcoded here. If the icon file is missing, the card shows title-only
with no gap (icon label is hidden rather than blank).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from utils.icon_utils import ICON_SIZE_HOME_CARD, get_home_card_icon

CARD_MIN_HEIGHT = 100


class HomeCard(QFrame):
    """A large, vertically-stacked, clickable card: icon above title."""

    clicked = Signal()

    def __init__(self, title: str, parent=None) -> None:
        super().__init__(parent)
        self.setProperty("role", "card")
        self.setMinimumHeight(CARD_MIN_HEIGHT)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Icon — loaded via shared utility; hidden (not added) if missing
        icon = get_home_card_icon(title)
        if not icon.isNull():
            icon_label = QLabel()
            pixmap = icon.pixmap(ICON_SIZE_HOME_CARD)
            icon_label.setPixmap(pixmap)
            icon_label.setFixedSize(ICON_SIZE_HOME_CARD)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(icon_label, alignment=Qt.AlignmentFlag.AlignCenter)

        title_label = QLabel(title)
        title_label.setProperty("role", "heading")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        self.setLayout(layout)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)
