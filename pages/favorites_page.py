"""
FavoritesPage — displays all favorited clothing items, live-updating via
repository signals.

Per architecture Section 6.15: Home -> Favorites -> Grid of Favorites ->
tap item -> Clothing Detail. Reuses ClothingSelectionGrid (browse mode),
ClothingCard, EmptyState, and NavBar — no new widgets.

Live update strategy: re-queries repository.get_favorites() on every
favorite_changed signal rather than maintaining incremental card state.
This is simpler, avoids state-sync bugs, and is correct at typical
wardrobe sizes (tens of items, not thousands). Chosen deliberately over
the incremental approach used in CategoryDetailPage.

Connects to:
- repository.favorite_changed  -> re-render when any favorite status flips
- repository.item_deleted      -> re-render to remove any deleted favorites

Emits:
- item_selected(int)  -> shell connects this to push ClothingDetailPage
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QVBoxLayout, QWidget

from repositories.clothing_repository import ClothingRepository
from widgets.clothing_selection_grid import ClothingSelectionGrid
from widgets.empty_state import EmptyState
from widgets.nav_bar import NavBar


class FavoritesPage(QWidget):
    """NavBar + live-updating grid of favorited items, or EmptyState."""

    item_selected = Signal(int)   # carries clothing_item_id; shell pushes ClothingDetailPage

    def __init__(self, repository: ClothingRepository, parent=None) -> None:
        super().__init__(parent)
        self._repository = repository

        self.nav_bar = NavBar(title="Favorites")

        self._content_layout = QVBoxLayout()
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(0)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addLayout(self._content_layout)
        self.setLayout(page_layout)

        self._grid: ClothingSelectionGrid | None = None

        # Connect before first render so no signal is missed between
        # construction and the page becoming visible.
        self._repository.favorite_changed.connect(self._on_favorite_changed)
        self._repository.item_deleted.connect(self._on_item_deleted)

        self._render()

    def _clear_content(self) -> None:
        """Remove whatever is currently in the content area."""
        while self._content_layout.count():
            child = self._content_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()
        self._grid = None

    def _render(self) -> None:
        """Build the full content area from the current favorites list."""
        self._clear_content()
        items = self._repository.get_favorites()

        if not items:
            empty = EmptyState(message="No favorites yet.\nTap the heart on any item to add it here.")
            self._content_layout.addWidget(empty)
            return

        self._grid = ClothingSelectionGrid(
            items=items,
            repository=self._repository,
            mode="browse",
        )
        for card, item in zip(self._grid.cards, items):
            card.clicked.connect(self._make_handler(item.id))
        self._content_layout.addWidget(self._grid)

    def _make_handler(self, item_id: int):
        return lambda: self.item_selected.emit(item_id)

    def _on_favorite_changed(self, item_id: int, is_favorite: bool) -> None:
        """
        Re-render whenever any item's favorite status changes — covers
        both adding and removing from favorites. See module docstring
        for the deliberate re-query design decision.
        """
        self._render()

    def _on_item_deleted(self, deleted_item_id: int) -> None:
        """Re-render when any item is deleted, in case it was a favorite."""
        self._render()
