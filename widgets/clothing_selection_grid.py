"""
ClothingSelectionGrid — fixed two-column scrollable grid of ClothingCards.

Modes (architecture Section 4 folder comment):
    browse            — display only, no selection. Used by Categories,
                        Favorites, etc.
    compatibility     — M12: items are tappable for single selection;
                        excluded items are dimmed. Emits item_selected(item_id).
    laundry           — M13: each card shows a SelectionButton (checked =
                        in laundry). Toggling calls the repository directly.
                        No card-body navigation (Laundry is checklist-only
                        per Section 6.15). Emits laundry_status_changed
                        (item_id, is_in_laundry) so LaundryPage can react.

In all modes: ClothingCard handles its own favorite toggling unchanged.
No business logic, no direct SQL.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QGridLayout, QScrollArea, QVBoxLayout, QWidget

from models.clothing_item import ClothingItem
from repositories.clothing_repository import ClothingRepository
from widgets.clothing_card import ClothingCard
from widgets.selection_button import SelectionButton

GRID_COLUMNS = 2
GRID_SPACING = 16
GRID_MARGIN = 16

_VALID_MODES = {"browse", "compatibility", "laundry"}


class ClothingSelectionGrid(QScrollArea):
    """Fixed two-column scrollable grid of ClothingCard widgets."""

    # Emitted only in compatibility mode when a selectable card is tapped.
    item_selected = Signal(int)

    # Emitted only in laundry mode when a card's selection button is toggled.
    laundry_status_changed = Signal(int, bool)   # (item_id, is_in_laundry)

    def __init__(
        self,
        items: list[ClothingItem],
        repository: ClothingRepository,
        mode: str = "browse",
        excluded_ids: set[int] | None = None,
        parent=None,
    ) -> None:
        """
        excluded_ids (compatibility mode only): item ids shown dimmed and
        made unselectable — typically the current item and already-linked items.
        """
        super().__init__(parent)

        if mode not in _VALID_MODES:
            raise NotImplementedError(
                f"ClothingSelectionGrid mode={mode!r} is not implemented yet; "
                f"valid modes: {sorted(_VALID_MODES)}"
            )

        self._mode = mode
        self._excluded_ids: set[int] = excluded_ids or set()
        self._repository = repository

        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)

        container = QWidget()
        grid_layout = QGridLayout()
        grid_layout.setContentsMargins(GRID_MARGIN, GRID_MARGIN, GRID_MARGIN, GRID_MARGIN)
        grid_layout.setHorizontalSpacing(GRID_SPACING)
        grid_layout.setVerticalSpacing(GRID_SPACING)

        self.cards: list[ClothingCard] = []
        for index, item in enumerate(items):
            if mode == "laundry":
                card = ClothingCard(item=item, repository=repository)
                cell = self._build_laundry_cell(item, card)
                row, column = divmod(index, GRID_COLUMNS)
                grid_layout.addWidget(cell, row, column)
                self.cards.append(card)
            else:
                card = ClothingCard(item=item, repository=repository)
                row, column = divmod(index, GRID_COLUMNS)
                grid_layout.addWidget(card, row, column)
                self.cards.append(card)

                if mode == "compatibility":
                    if item.id in self._excluded_ids:
                        card.setEnabled(False)
                        card.setToolTip("Already linked or this item")
                        card.setStyleSheet("opacity: 0.4;")
                    else:
                        card.clicked.connect(self._make_select_handler(item.id))

        container.setLayout(grid_layout)
        self.setWidget(container)

    def _build_laundry_cell(self, item: ClothingItem, card: ClothingCard) -> QWidget:
        """
        Wrap a pre-built ClothingCard with a SelectionButton above it.
        The SelectionButton toggles laundry status via the repository.
        card.clicked is intentionally not connected — laundry mode is
        checklist-only; no navigation from the card body (Section 6.15).
        """
        sel_btn = SelectionButton(is_selected=item.is_in_laundry)
        sel_btn.selection_changed.connect(self._make_laundry_toggle(item.id))

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(sel_btn)
        layout.addWidget(card)

        cell = QWidget()
        cell.setLayout(layout)
        return cell

    def _make_laundry_toggle(self, item_id: int):
        def handler(is_selected: bool) -> None:
            self._repository.set_in_laundry(item_id, is_selected)
            self.laundry_status_changed.emit(item_id, is_selected)
        return handler

    def _make_select_handler(self, item_id: int):
        return lambda: self.item_selected.emit(item_id)
