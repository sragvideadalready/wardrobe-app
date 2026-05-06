"""
CategoryDetailPage — clothing grid for one category, per architecture
Section 6.15: Categories List -> Category Detail (clothing grid).

Milestone 7: queries ClothingRepository.get_by_category() for real data,
shows EmptyState when the category has no items, tapping a card navigates
to Clothing Detail via ClothingCard.clicked.

Milestone 9 additions (as planned in the roadmap's M9 "Files modified"
list and in the M7 docstring "Add Clothing button added in Milestone 9"):
- "Add Clothing" button above the grid.
- Subscribes to repository.item_added signal to insert a new ClothingCard
  immediately when a save completes — no page recreation, no manual
  refresh. This satisfies "the new ClothingCard should immediately appear."
- on_add_clothing callback, supplied by the app shell, navigates to
  EditClothingPage.

Does NOT yet include: Edit/Delete on individual items (Milestone 10),
or Compatibility (Milestone 12B).
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QPushButton, QVBoxLayout, QWidget

from repositories.clothing_repository import ClothingRepository
from utils.icon_utils import apply_icon
from widgets.clothing_card import ClothingCard
from widgets.clothing_selection_grid import ClothingSelectionGrid
from widgets.empty_state import EmptyState
from widgets.nav_bar import NavBar


class CategoryDetailPage(QWidget):
    """NavBar + Add Clothing button + (grid or EmptyState), live-updating via signals."""

    def __init__(
        self,
        category_id: int,
        category_name: str,
        repository: ClothingRepository,
        on_item_selected: Callable[[int], None],
        on_add_clothing: Callable[[], None],
        parent=None,
    ) -> None:
        """
        on_item_selected: callable(item_id) — navigate to Clothing Detail.
        on_add_clothing: callable() — navigate to EditClothingPage (Add mode).
        Both are supplied by the app shell; this page has no direct
        knowledge of NavigationController.
        """
        super().__init__(parent)
        self._category_id = category_id
        self._repository = repository
        self._on_item_selected = on_item_selected
        self._on_add_clothing = on_add_clothing

        self.nav_bar = NavBar(title=category_name)

        # "Add Clothing" button — lives inside Category Detail per Section 6.15.
        self._add_button = QPushButton("Add Clothing")
        apply_icon(self._add_button, "add")
        self._add_button.clicked.connect(on_add_clothing)

        # content_layout holds either EmptyState or ClothingSelectionGrid.
        self.content_layout = QVBoxLayout()
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(self._add_button, alignment=Qt.AlignmentFlag.AlignCenter)
        page_layout.addLayout(self.content_layout)
        self.setLayout(page_layout)

        # Subscribe to all relevant signals before rendering, so we never
        # miss an event that fires between construction and display.
        self._repository.item_added.connect(self._on_item_added)
        self._repository.item_deleted.connect(self._on_item_deleted)
        self._repository.item_updated.connect(self._on_item_updated)

        self._grid: ClothingSelectionGrid | None = None
        self._render_content()

    def _render_content(self) -> None:
        """Build the initial grid or EmptyState from current repository data."""
        items = self._repository.get_by_category(self._category_id)

        if not items:
            self._empty_state = EmptyState(message="No items in this category yet")
            self.content_layout.addWidget(self._empty_state)
            self._grid = None
            return

        self._grid = ClothingSelectionGrid(
            items=items,
            repository=self._repository,
            mode="browse",
        )
        for card, item in zip(self._grid.cards, items):
            card.clicked.connect(self._make_item_handler(item.id))
        self.content_layout.addWidget(self._grid)

    def _on_item_added(self, new_item_id: int) -> None:
        """
        React to repository.item_added by fetching the new item and
        appending its card to the grid — without recreating the page.

        Only acts on items that belong to this category; items added to
        other categories are ignored (signal is emitted globally by the
        repository, not per-category).
        """
        new_item = self._repository.get_by_id(new_item_id)
        if new_item is None or new_item.category_id != self._category_id:
            return

        if self._grid is None:
            # Page was showing EmptyState — remove it and build a real grid
            # with just this one item, then wire it up normally.
            while self.content_layout.count():
                child = self.content_layout.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()

            self._grid = ClothingSelectionGrid(
                items=[new_item],
                repository=self._repository,
                mode="browse",
            )
            self._grid.cards[0].clicked.connect(
                self._make_item_handler(new_item.id)
            )
            self.content_layout.addWidget(self._grid)
        else:
            # Grid already exists — append a single card directly into the
            # grid's layout without rebuilding the entire grid, so existing
            # cards' scroll position and state are preserved.
            new_card = ClothingCard(item=new_item, repository=self._repository)
            new_card.clicked.connect(self._make_item_handler(new_item.id))

            grid_layout = self._grid.widget().layout()
            existing_card_count = len(self._grid.cards)
            row, col = divmod(existing_card_count, 2)  # GRID_COLUMNS = 2
            grid_layout.addWidget(new_card, row, col)
            self._grid.cards.append(new_card)

    def _make_item_handler(self, item_id: int) -> Callable[[], None]:
        return lambda: self._on_item_selected(item_id)

    def _on_item_deleted(self, deleted_item_id: int) -> None:
        """
        React to repository.item_deleted by removing the corresponding
        card from the grid. If this was the last card, replace the grid
        with EmptyState. Only acts on items belonging to this category.
        """
        if self._grid is None:
            return

        # Find the card for this item by matching the item id we stored
        # when wiring clicked signals (via zip(cards, items)).
        card_to_remove = None
        for card in self._grid.cards:
            if getattr(card, "_item", None) is not None and card._item.id == deleted_item_id:
                card_to_remove = card
                break

        if card_to_remove is None:
            return  # item not in this category's grid

        # Remove from the layout and the cards list
        grid_layout = self._grid.widget().layout()
        grid_layout.removeWidget(card_to_remove)
        card_to_remove.deleteLater()
        self._grid.cards.remove(card_to_remove)

        if not self._grid.cards:
            # Last card removed — replace grid with EmptyState
            while self.content_layout.count():
                child = self.content_layout.takeAt(0)
                if child.widget():
                    child.widget().deleteLater()
            self._grid = None
            empty_state = EmptyState(message="No items in this category yet")
            self.content_layout.addWidget(empty_state)

    def _on_item_updated(self, updated_item_id: int) -> None:
        """
        React to repository.item_updated by refreshing the matching card's
        displayed data. Fetches the updated item from the repository and
        updates the card's labels in place — no grid rebuild, no
        scroll-position disruption. Only acts on items in this category.
        """
        if self._grid is None:
            return

        updated_item = self._repository.get_by_id(updated_item_id)
        if updated_item is None or updated_item.category_id != self._category_id:
            return

        for card in self._grid.cards:
            if getattr(card, "_item", None) is not None and card._item.id == updated_item_id:
                card._item = updated_item
                card.name_label.setText(updated_item.name)
                card.brand_label.setText(updated_item.brand or "")
                card.details_label.setText(card._format_details(updated_item))
                card._set_image_pixmap()
                break
