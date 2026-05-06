"""
CompatibilityManagerPage — the compatibility item-picker.

Per architecture Section 6.6 and Section 6.15, the flow is:
    Clothing Detail -> "+ Add Compatibility" -> CompatibilityManagerPage
        -> Browse Categories -> Category Detail (compatibility mode)
        -> tap item -> link created -> back to Clothing Detail

This page hosts an internal mini-stack (its own QStackedWidget) for the
categories-list -> category-detail drill-down, so the main
NavigationController only sees one page-push rather than two. Back from
the picker always returns to Clothing Detail cleanly.

Emits item_selected(item_id) when the user taps a selectable card in a
category. The shell connects this to actually create the link and pop.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from database.connection import get_connection
from repositories.clothing_repository import ClothingRepository
from widgets.clothing_selection_grid import ClothingSelectionGrid
from widgets.empty_state import EmptyState
from utils.icon_utils import ICON_SIZE_CATEGORY, get_category_icon
from widgets.nav_bar import NavBar


def _fetch_categories() -> list[tuple[int, str, str]]:
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT id, display_name, slug FROM categories ORDER BY sort_order;"
        ).fetchall()
    finally:
        connection.close()
    return [(row["id"], row["display_name"], row["slug"]) for row in rows]


class CompatibilityManagerPage(QWidget):
    """Category-first picker: browse categories, drill into one, pick an item."""

    item_selected = Signal(int)  # the item id the user chose to link

    def __init__(
        self,
        current_item_id: int,
        excluded_item_ids: set[int],
        clothing_repository: ClothingRepository,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._current_item_id = current_item_id
        self._excluded_ids: set[int] = excluded_item_ids | {current_item_id}
        self._clothing_repo = clothing_repository

        self.nav_bar = NavBar(title="Add Compatibility")

        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_categories_list())

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(self._stack)
        self.setLayout(page_layout)

    def _build_categories_list(self) -> QWidget:
        categories = _fetch_categories()
        if not categories:
            return EmptyState(message="No categories found.")

        list_layout = QVBoxLayout()
        list_layout.setContentsMargins(16, 16, 16, 16)
        list_layout.setSpacing(12)

        for cat_id, display_name, slug in categories:
            card = QFrame()
            card.setProperty("role", "card")
            card.setCursor(Qt.CursorShape.PointingHandCursor)
            icon_label = QLabel()
            icon = get_category_icon(slug)
            if not icon.isNull():
                icon_label.setPixmap(icon.pixmap(ICON_SIZE_CATEGORY))
            icon_label.setFixedSize(ICON_SIZE_CATEGORY)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label = QLabel(display_name)
            label.setProperty("role", "heading")
            label.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
            inner = QHBoxLayout()
            inner.setContentsMargins(12, 8, 12, 8)
            inner.setSpacing(16)
            inner.addWidget(icon_label)
            inner.addWidget(label, stretch=1)
            card.setLayout(inner)
            card.mousePressEvent = self._make_category_press(cat_id, display_name)
            list_layout.addWidget(card)

        list_layout.addStretch()

        container = QWidget()
        container.setLayout(list_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(container)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        return scroll

    def _make_category_press(self, cat_id: int, display_name: str):
        def handler(event=None):
            if event is not None and hasattr(event, "button"):
                if event.button() != Qt.MouseButton.LeftButton:
                    return
            self._show_category(cat_id, display_name)
        return handler

    def _show_category(self, category_id: int, category_name: str) -> None:
        """Replace index 1 with a category's items in compatibility selection mode."""
        items = self._clothing_repo.get_by_category(category_id)

        back_btn = QPushButton(f"< {category_name}")
        back_btn.clicked.connect(lambda: self._stack.setCurrentIndex(0))

        if not items:
            content: QWidget = EmptyState(message=f"No items in {category_name} yet.")
        else:
            grid = ClothingSelectionGrid(
                items=items,
                repository=self._clothing_repo,
                mode="compatibility",
                excluded_ids=self._excluded_ids,
            )
            grid.item_selected.connect(self.item_selected.emit)
            content = grid

        wrapper_layout = QVBoxLayout()
        wrapper_layout.setContentsMargins(0, 0, 0, 0)
        wrapper_layout.setSpacing(0)
        wrapper_layout.addWidget(back_btn)
        wrapper_layout.addWidget(content)
        wrapper = QWidget()
        wrapper.setLayout(wrapper_layout)

        if self._stack.count() > 1:
            old = self._stack.widget(1)
            self._stack.removeWidget(old)
            old.deleteLater()

        self._stack.addWidget(wrapper)
        self._stack.setCurrentIndex(1)
