"""
CategoriesPage — Categories List, per architecture Section 6.15:
Home -> Categories -> Categories List -> Category Detail.

Categories are fixed, compile-time data (architecture: users cannot
create/rename/delete categories) seeded once in Milestone 1. Category
*names and display order* are defined by config/categories_seed.py's
CATEGORY_SEED constant — the authoritative source. However, the actual
database row ids assigned to each category (needed to query
ClothingRepository.get_by_category() correctly in CategoryDetailPage) are
read directly from the categories table via a minimal, ad-hoc SELECT,
rather than assumed from seed list position. This avoids a fragile
assumption that AUTOINCREMENT id order always matches seed list order,
without introducing a full CategoryRepository class (no milestone calls
for one yet).

Selecting a category navigates to CategoryDetailPage for that category,
per the fixed navigation graph. No Add/Edit/Delete-category functionality
exists anywhere — categories are immutable.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from database.connection import get_connection
from utils.icon_utils import ICON_SIZE_CATEGORY, get_category_icon
from widgets.nav_bar import NavBar

CARD_SPACING = 16
CONTENT_MARGIN = 16


def _fetch_categories_in_order() -> list[tuple[int, str, str]]:
    """
    Return (id, display_name, slug) triples in sort_order.
    slug is used to resolve the category icon via icon_utils.get_category_icon().
    """
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT id, display_name, slug FROM categories ORDER BY sort_order;"
        ).fetchall()
    finally:
        connection.close()
    return [(row["id"], row["display_name"], row["slug"]) for row in rows]


class _CategoryListCard(QFrame):
    """A single clickable row: category icon (left) + name (centred)."""

    def __init__(
        self,
        display_name: str,
        slug: str,
        on_click: Callable[[], None],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setProperty("role", "card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._on_click = on_click

        # Icon label — loads the category SVG via the shared utility.
        # If the SVG is missing, get_category_icon() falls back to the
        # generic clothing icon, so the space is never blank.
        icon_label = QLabel()
        icon = get_category_icon(slug)
        if not icon.isNull():
            pixmap = icon.pixmap(ICON_SIZE_CATEGORY)
            icon_label.setPixmap(pixmap)
        icon_label.setFixedSize(ICON_SIZE_CATEGORY)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        name_label = QLabel(display_name)
        name_label.setProperty("role", "heading")
        name_label.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)

        row_layout = QHBoxLayout()
        row_layout.setContentsMargins(12, 8, 12, 8)
        row_layout.setSpacing(16)
        row_layout.addWidget(icon_label)
        row_layout.addWidget(name_label, stretch=1)
        self.setLayout(row_layout)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._on_click()
        super().mousePressEvent(event)


class CategoriesPage(QWidget):
    """NavBar + scrollable list of the 12 fixed categories."""

    def __init__(self, on_category_selected: Callable[[int, str], None], parent=None) -> None:
        """
        on_category_selected: callable(category_id, display_name), invoked
        when a category row is tapped. Supplied by the app shell, which
        owns navigation — this page has no knowledge of NavigationController.
        """
        super().__init__(parent)
        self.nav_bar = NavBar(title="Categories")

        list_layout = QVBoxLayout()
        list_layout.setContentsMargins(
            CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN
        )
        list_layout.setSpacing(CARD_SPACING)

        for category_id, display_name, slug in _fetch_categories_in_order():
            card = _CategoryListCard(
                display_name=display_name,
                slug=slug,
                on_click=self._make_handler(on_category_selected, category_id, display_name),
            )
            list_layout.addWidget(card)

        list_container = QWidget()
        list_container.setLayout(list_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(list_container)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(scroll_area)
        self.setLayout(page_layout)

    @staticmethod
    def _make_handler(
        on_category_selected: Callable[[int, str], None], category_id: int, display_name: str
    ) -> Callable[[], None]:
        return lambda: on_category_selected(category_id, display_name)
