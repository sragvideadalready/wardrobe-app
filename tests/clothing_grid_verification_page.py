"""
ClothingGridVerificationPage — temporary Milestone 6 verification screen.

Per explicit user instruction: the existing Categories placeholder
destination is temporarily repurposed to display ClothingSelectionGrid
populated with ~150 synthetic ClothingItem objects, so the grid's
scrolling/layout/FavoriteButton-sync behavior can be verified live through
the real running app. This is NOT real Categories page logic — no
database querying, no real category browsing. Milestone 7 replaces this
page entirely with the real Categories List -> Category Detail flow.

Synthetic items are generated in-memory only (tests/synthetic_clothing_data.py)
and are never inserted into the SQLite database. Each synthetic card's
FavoriteButton does call the real ClothingRepository.set_favorite(item_id, ...)
on click, which is a real "UPDATE clothing_items SET is_favorite = ... WHERE
id = ?" against the live database — necessary to prove the signal wiring
against the actual repository, not a mock. Since the synthetic ids are
negative and match no real row, this UPDATE simply affects zero rows (no
error, no orphaned data, nothing persisted) while still correctly
exercising the click -> repository call -> favorite_changed signal ->
button re-sync path end to end.
"""

from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from repositories.clothing_repository import ClothingRepository
from tests.synthetic_clothing_data import generate_synthetic_clothing_items
from widgets.clothing_selection_grid import ClothingSelectionGrid
from widgets.nav_bar import NavBar


class ClothingGridVerificationPage(QWidget):
    """NavBar + ClothingSelectionGrid populated with synthetic data."""

    def __init__(self, repository: ClothingRepository, parent=None) -> None:
        super().__init__(parent)
        self.nav_bar = NavBar(title="Categories (M6 Grid Preview)")

        synthetic_items = generate_synthetic_clothing_items(count=150)
        self.grid = ClothingSelectionGrid(
            items=synthetic_items,
            repository=repository,
            mode="browse",
        )

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.nav_bar)
        layout.addWidget(self.grid)
        self.setLayout(layout)
