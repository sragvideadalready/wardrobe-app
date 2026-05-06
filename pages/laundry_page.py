"""
LaundryPage — displays all clothing items currently in laundry, per
architecture Section 6.15: Home -> Laundry (flat checklist, no drill-down).

"Laundry is checklist-only by design. It does not link to Clothing Detail
or any other page." (Section 6.15). Users check an item once washed;
it leaves the list immediately.

Uses ClothingSelectionGrid in laundry mode — each card has a
SelectionButton. Unchecking = washed = removed from laundry list.

Live update strategy: re-queries get_in_laundry() on every item_updated
signal. Same deliberate re-query approach as FavoritesPage: simpler than
incremental, correct at typical wardrobe sizes, avoids state-sync bugs.

Subscribes to:
- repository.item_updated  -> re-render (laundry status may have changed)
- repository.item_deleted  -> re-render (deleted item should disappear)
"""

from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from repositories.clothing_repository import ClothingRepository
from widgets.clothing_selection_grid import ClothingSelectionGrid
from widgets.empty_state import EmptyState
from widgets.nav_bar import NavBar


class LaundryPage(QWidget):
    """NavBar + live-updating laundry checklist, or EmptyState."""

    def __init__(self, repository: ClothingRepository, parent=None) -> None:
        super().__init__(parent)
        self._repository = repository

        self.nav_bar = NavBar(title="Laundry")

        self._content_layout = QVBoxLayout()
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        self._content_layout.setSpacing(0)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addLayout(self._content_layout)
        self.setLayout(page_layout)

        # Connect before first render — same rationale as FavoritesPage.
        self._repository.item_updated.connect(self._on_item_updated)
        self._repository.item_deleted.connect(self._on_item_deleted)

        self._render()

    def _clear_content(self) -> None:
        while self._content_layout.count():
            child = self._content_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def _render(self) -> None:
        self._clear_content()
        items = self._repository.get_in_laundry()

        if not items:
            empty = EmptyState(message="No items in laundry.\nMark items from their detail page.")
            self._content_layout.addWidget(empty)
            return

        grid = ClothingSelectionGrid(
            items=items,
            repository=self._repository,
            mode="laundry",
        )
        self._content_layout.addWidget(grid)

    def _on_item_updated(self, _item_id: int) -> None:
        """Re-render when any item is updated — its laundry status may have changed."""
        self._render()

    def _on_item_deleted(self, _item_id: int) -> None:
        """Re-render when any item is deleted, in case it was in laundry."""
        self._render()
