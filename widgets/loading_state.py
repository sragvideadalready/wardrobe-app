"""
LoadingState — shown while a data fetch or async operation is in progress
(e.g. background removal), per architecture Section 6.7 ("Loading" state).

Displays the bow mascot (assets/mascot/bow.png) with a message beneath it,
defaulting to "Loading... Please Wait" per the user's explicit instruction,
overridable via the message parameter.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from config.settings import MASCOT_DIR

DEFAULT_LOADING_MESSAGE = "Loading... Please Wait"
MASCOT_IMAGE_PATH = MASCOT_DIR / "bow.png"
MASCOT_DISPLAY_SIZE = 140


class LoadingState(QWidget):
    """Bow mascot + message, shown during async data loading."""

    def __init__(self, message: str = DEFAULT_LOADING_MESSAGE, parent=None) -> None:
        super().__init__(parent)

        self.mascot_label = QLabel()
        self.mascot_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._set_mascot_pixmap()

        self.message_label = QLabel(message)
        self.message_label.setProperty("role", "secondary")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message_label.setWordWrap(True)

        layout = QVBoxLayout()
        layout.setContentsMargins(32, 32, 32, 32)
        layout.setSpacing(16)
        layout.addStretch()
        layout.addWidget(self.mascot_label)
        layout.addWidget(self.message_label)
        layout.addStretch()
        self.setLayout(layout)

    def _set_mascot_pixmap(self) -> None:
        if MASCOT_IMAGE_PATH.exists():
            pixmap = QPixmap(str(MASCOT_IMAGE_PATH))
            pixmap = pixmap.scaled(
                MASCOT_DISPLAY_SIZE,
                MASCOT_DISPLAY_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.mascot_label.setPixmap(pixmap)
        else:
            # bow.png not yet provided — degrade gracefully rather than
            # crash, so the rest of the app remains usable while art is
            # pending upload to assets/mascot/bow.png.
            self.mascot_label.setText("🎀")

    def set_message(self, message: str) -> None:
        self.message_label.setText(message)
