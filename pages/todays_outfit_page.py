"""
TodaysOutfitPage — four-slot outfit selection and logging.

Per architecture Section 6.1: "four separate, sequential grid passes —
one each for Top, Bottom, Shoes, and the optional Handbag." Each slot is
filled by browsing Categories -> Category Detail (selection mode), the
same category-first flow used by CompatibilityManagerPage. The app never
infers a slot from an item's category automatically.

If today's outfit was already logged, opens in edit mode (pre-filled).
Saving calls OutfitService.save_today_outfit(), which applies the
correct wear-count delta and upserts the outfit_log row. Emits
outfit_saved() after a successful save so the shell can update the
Home banner and navigate back.

Internal layout (QStackedWidget):
    index 0 — slot summary (4 slot rows + Save button)
    index 1 — category list picker
    index 2 — category detail picker (compatibility-mode grid)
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
from services.outfit_service import OutfitService
from widgets.clothing_selection_grid import ClothingSelectionGrid
from widgets.nav_bar import NavBar
from widgets.outfit_slot_row import OutfitSlotRow

SLOT_NAMES = ["Top", "Bottom", "Shoes", "Handbag"]  # Handbag is optional
SLOT_KEYS = ["top_id", "bottom_id", "shoes_id", "handbag_id"]


def _fetch_categories():
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT id, display_name FROM categories ORDER BY sort_order;"
        ).fetchall()
    finally:
        connection.close()
    return [(row["id"], row["display_name"]) for row in rows]


class TodaysOutfitPage(QWidget):
    """Four-slot outfit form, sequential category-first selection, pre-fills on edit."""

    outfit_saved = Signal()  # shell connects: update Home banner + navigate back

    def __init__(
        self,
        outfit_service: OutfitService,
        clothing_repository: ClothingRepository,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._outfit_service = outfit_service
        self._clothing_repo = clothing_repository
        self._current_slot: str | None = None   # key from SLOT_KEYS, while picking

        # Selected item ids per slot — None = not chosen
        self._slots: dict[str, int | None] = {k: None for k in SLOT_KEYS}

        # Pre-fill from today's existing outfit if already logged
        existing = outfit_service.get_today_outfit()
        if existing:
            self._slots["top_id"] = existing.top_id
            self._slots["bottom_id"] = existing.bottom_id
            self._slots["shoes_id"] = existing.shoes_id
            self._slots["handbag_id"] = existing.handbag_id

        self.nav_bar = NavBar(title="Today's Outfit")

        self._stack = QStackedWidget()
        self._summary_widget = self._build_summary()
        self._cat_list_widget = QWidget()   # placeholder, rebuilt when needed
        self._cat_detail_widget = QWidget() # placeholder, rebuilt when needed
        self._stack.addWidget(self._summary_widget)   # index 0
        self._stack.addWidget(self._cat_list_widget)  # index 1
        self._stack.addWidget(self._cat_detail_widget)  # index 2

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(self._stack)
        self.setLayout(page_layout)

    # ------------------------------------------------------------------ #
    # Summary screen (index 0)
    # ------------------------------------------------------------------ #

    def _build_summary(self) -> QWidget:
        """Build the slot-summary view with Choose/Clear buttons and Save."""
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        self._slot_rows: dict[str, OutfitSlotRow] = {}
        for slot_key, slot_name in zip(SLOT_KEYS, SLOT_NAMES):
            optional = (slot_name == "Handbag")
            row = OutfitSlotRow(
                slot_key=slot_key,
                slot_name=slot_name,
                optional=optional,
                on_choose=self._on_choose_slot,
                on_clear=self._on_clear_slot,
            )
            self._slot_rows[slot_key] = row
            layout.addWidget(row)
            self._refresh_slot_row(slot_key)

        self._save_button = QPushButton("Save Outfit")
        self._save_button.clicked.connect(self._on_save)
        layout.addSpacing(8)
        layout.addWidget(self._save_button)
        layout.addStretch()

        container = QWidget()
        container.setLayout(layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(container)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        return scroll

    def _refresh_slot_row(self, slot_key: str) -> None:
        """Update a slot row to reflect the current selection."""
        item_id = self._slots[slot_key]
        item = self._clothing_repo.get_by_id(item_id) if item_id else None
        self._slot_rows[slot_key].update_item(item)

    # ------------------------------------------------------------------ #
    # Category list picker (index 1)
    # ------------------------------------------------------------------ #

    def _show_category_list(self, slot_key: str) -> None:
        self._current_slot = slot_key
        slot_name = SLOT_NAMES[SLOT_KEYS.index(slot_key)]

        categories = _fetch_categories()
        list_layout = QVBoxLayout()
        list_layout.setContentsMargins(16, 16, 16, 16)
        list_layout.setSpacing(12)

        back_btn = QPushButton(f"< Back to Outfit")
        back_btn.clicked.connect(lambda: self._stack.setCurrentIndex(0))
        list_layout.addWidget(back_btn)

        heading = QLabel(f"Choose {slot_name}")
        heading.setProperty("role", "heading")
        list_layout.addWidget(heading)

        for cat_id, display_name in categories:
            card = QFrame()
            card.setProperty("role", "card")
            card.setCursor(Qt.CursorShape.PointingHandCursor)
            label = QLabel(display_name)
            label.setProperty("role", "heading")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            inner = QVBoxLayout()
            inner.addWidget(label)
            card.setLayout(inner)
            card.mousePressEvent = self._make_cat_press(cat_id, display_name)
            list_layout.addWidget(card)

        list_layout.addStretch()
        container = QWidget()
        container.setLayout(list_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(container)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        self._replace_stack_widget(1, scroll)
        self._stack.setCurrentIndex(1)

    def _make_cat_press(self, cat_id: int, display_name: str):
        def handler(event=None):
            if event and hasattr(event, "button"):
                if event.button() != Qt.MouseButton.LeftButton:
                    return
            self._show_category_detail(cat_id, display_name)
        return handler

    # ------------------------------------------------------------------ #
    # Category detail picker (index 2)
    # ------------------------------------------------------------------ #

    def _show_category_detail(self, category_id: int, category_name: str) -> None:
        items = self._clothing_repo.get_by_category(category_id)

        back_btn = QPushButton(f"< {category_name}")
        back_btn.clicked.connect(lambda: self._stack.setCurrentIndex(1))

        if not items:
            from widgets.empty_state import EmptyState
            content: QWidget = EmptyState(message=f"No items in {category_name} yet.")
        else:
            # Use compatibility mode for single-item selection; no excluded ids needed
            grid = ClothingSelectionGrid(
                items=items,
                repository=self._clothing_repo,
                mode="compatibility",
                excluded_ids=set(),
            )
            grid.item_selected.connect(self._on_item_selected)
            content = grid

        wrapper_layout = QVBoxLayout()
        wrapper_layout.setContentsMargins(0, 0, 0, 0)
        wrapper_layout.setSpacing(0)
        wrapper_layout.addWidget(back_btn)
        wrapper_layout.addWidget(content)
        wrapper = QWidget()
        wrapper.setLayout(wrapper_layout)

        self._replace_stack_widget(2, wrapper)
        self._stack.setCurrentIndex(2)

    def _on_item_selected(self, item_id: int) -> None:
        """Called when the user taps an item in the category detail grid."""
        if self._current_slot is not None:
            self._slots[self._current_slot] = item_id
            self._refresh_slot_row(self._current_slot)
            self._current_slot = None
        self._stack.setCurrentIndex(0)

    # ------------------------------------------------------------------ #
    # Slot interactions
    # ------------------------------------------------------------------ #

    def _on_choose_slot(self, slot_key: str) -> None:
        self._show_category_list(slot_key)

    def _on_clear_slot(self, slot_key: str) -> None:
        self._slots[slot_key] = None
        self._refresh_slot_row(slot_key)

    # ------------------------------------------------------------------ #
    # Save
    # ------------------------------------------------------------------ #

    def _on_save(self) -> None:
        """Validate required slots, then delegate to OutfitService."""
        required = {k: self._slots[k] for k in ["top_id", "bottom_id", "shoes_id"]}
        missing = [SLOT_NAMES[SLOT_KEYS.index(k)] for k, v in required.items() if v is None]
        if missing:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self,
                "Incomplete outfit",
                f"Please select: {', '.join(missing)}",
            )
            return

        self._outfit_service.save_today_outfit(
            top_id=self._slots["top_id"],
            bottom_id=self._slots["bottom_id"],
            shoes_id=self._slots["shoes_id"],
            handbag_id=self._slots["handbag_id"],
        )
        self.outfit_saved.emit()

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _replace_stack_widget(self, index: int, new_widget: QWidget) -> None:
        old = self._stack.widget(index)
        self._stack.removeWidget(old)
        old.deleteLater()
        self._stack.insertWidget(index, new_widget)



