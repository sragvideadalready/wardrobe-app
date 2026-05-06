"""
HomePage — the root page of the application.

Per architecture Section 6.9 ("Home Page, Finalized"): contains only the
following seven cards, and nothing else — Today's Outfit, Outfit Builder,
Laundry, Categories, Favorites, Statistics, Settings. No dashboard
widgets, shortcuts, search bar, or recommendations.

The "Today's Outfit Not Logged Yet" banner is placeholder data only for
this milestone — no Today's Outfit logic (M14) is implemented here. It is
a separate small banner above the card stack, per explicit instruction.

Home always hides its own Back button (it is the root — there is nothing
to go back to). Home's own Home button remains visible for header
consistency across pages but is a no-op when already on Home, since
NavigationController.go_home() called from the root simply re-confirms
the current root with no visible change.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

from widgets.home_card import HomeCard
from widgets.nav_bar import NavBar

# Fixed, in order, per architecture Section 6.9. Do not add, remove, or
# reorder without an explicit architecture decision.
HOME_CARD_TITLES = [
    "Today's Outfit",
    "Outfit Builder",
    "Laundry",
    "Categories",
    "Favorites",
    "Statistics",
    "Settings",
]

CARD_SPACING = 20
CONTENT_MARGIN = 20

NOT_LOGGED_BANNER_TEXT = "Today's Outfit Not Logged Yet"


class HomePage(QWidget):
    """
    Root page: NavBar (Back hidden) + Today's-Outfit banner (placeholder)
    + seven vertically stacked cards inside a scrollable area.

    card_click_handlers: dict mapping each title in HOME_CARD_TITLES to a
    zero-arg callable, invoked when that card is clicked. Supplied by the
    app shell, which owns navigation — HomePage itself does not know about
    NavigationController or any specific destination page.
    """

    def __init__(self, card_click_handlers: dict[str, Callable[[], None]], parent=None) -> None:
        super().__init__(parent)
        self.nav_bar = NavBar(title="My Wardrobe")
        self.nav_bar.set_back_visible(False)  # Home is root; nothing to go back to

        self.banner_label = QLabel(NOT_LOGGED_BANNER_TEXT)
        self.banner_label.setProperty("role", "secondary")
        self.banner_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.banner_label.setWordWrap(True)

        cards_layout = QVBoxLayout()
        cards_layout.setContentsMargins(
            CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN
        )
        cards_layout.setSpacing(CARD_SPACING)

        self.cards: dict[str, HomeCard] = {}
        for title in HOME_CARD_TITLES:
            card = HomeCard(title=title)
            handler = card_click_handlers.get(title)
            if handler is not None:
                card.clicked.connect(handler)
            self.cards[title] = card
            cards_layout.addWidget(card)

        cards_container = QWidget()
        cards_container.setLayout(cards_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(cards_container)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addSpacing(12)
        page_layout.addWidget(self.banner_label)
        page_layout.addSpacing(8)
        page_layout.addWidget(scroll_area)
        self.setLayout(page_layout)

    def set_banner_text(self, text: str) -> None:
        """
        Update the Today's Outfit banner text. Exposed now so Milestone 14
        can wire real logged/not-logged state without modifying HomePage's
        internals — only this single setter needs to be called.
        """
        self.banner_label.setText(text)
