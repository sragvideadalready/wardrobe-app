"""
NavBar — the fixed page header used by every page in the app.

Per architecture Section 6.8 ("Page Header — Title, Back, Home"):
- Page Title — centered
- Back — top left
- Home — top right
- Spacing and sizing must be identical across every page. This is a hard
  rule, not a per-page styling choice.

NavBar is deliberately decoupled from NavigationController: it only emits
back_requested / home_requested signals when its buttons are clicked. The
app shell (or any future page) is responsible for connecting those signals
to an actual NavigationController instance. This keeps NavBar reusable and
independently testable, per Section 7's widget build order (NavBar is
priority #1, built before anything else depends on it).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

# Fixed dimensions/spacing so every page's NavBar is pixel-identical,
# per Section 6.8's hard rule. Not theme tokens (those are colors only,
# per theme/palette.py) — these are layout constants specific to this widget.
NAV_BAR_HEIGHT = 56
NAV_BAR_HORIZONTAL_MARGIN = 12
NAV_BAR_BUTTON_WIDTH = 64


class NavBar(QWidget):
    """Fixed header: Back (top-left), Title (centered), Home (top-right)."""

    back_requested = Signal()
    home_requested = Signal()

    def __init__(self, title: str = "", parent=None) -> None:
        super().__init__(parent)
        self.setFixedHeight(NAV_BAR_HEIGHT)

        self.back_button = QPushButton("Back")
        self.back_button.setFixedWidth(NAV_BAR_BUTTON_WIDTH)
        self.back_button.clicked.connect(self.back_requested.emit)

        self.home_button = QPushButton("Home")
        self.home_button.setFixedWidth(NAV_BAR_BUTTON_WIDTH)
        self.home_button.clicked.connect(self.home_requested.emit)

        self.title_label = QLabel(title)
        self.title_label.setProperty("role", "heading")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        layout = QHBoxLayout()
        layout.setContentsMargins(
            NAV_BAR_HORIZONTAL_MARGIN, 0, NAV_BAR_HORIZONTAL_MARGIN, 0
        )
        layout.addWidget(self.back_button)
        layout.addStretch()
        layout.addWidget(self.title_label)
        layout.addStretch()
        layout.addWidget(self.home_button)
        self.setLayout(layout)

    def set_title(self, title: str) -> None:
        self.title_label.setText(title)

    def set_back_visible(self, visible: bool) -> None:
        """
        Hide the Back button (e.g. on the Home/root screen, where there is
        nothing to go back to). Layout spacing stays identical — the
        button is hidden, not removed, so the header never shifts.
        """
        self.back_button.setVisible(visible)
