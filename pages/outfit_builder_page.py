"""
OutfitBuilderPage -- Outfit Builder with Manual and Assisted modes.

Per architecture Section 6.2: "completely independent of Today's Outfit."
This page NEVER writes to outfit_log, NEVER modifies wear_count, and
NEVER calls OutfitService. It is purely a planning and visualization tool.

Two modes share the same slot-based builder UI:

Manual:
    User fills each slot (Top/Bottom/Shoes/Handbag) via the category-first
    picker (same flow as TodaysOutfitPage). No pre-filling.

Assisted:
    User picks any one seed item first. The page queries
    CompatibilityService.get_compatible_items(seed_id) and pre-fills
    remaining slots from that list. If no compatible item exists for a
    slot, a friendly message is shown and the Choose button stays active.
    The user can always override any suggestion.

Preview:
    Composed live (using outfit_composer.py) whenever a slot changes.
    Shown as a scaled QPixmap. Uses only processed transparent PNGs.

Export:
    QFileDialog (save) -> PIL writes PNG to chosen location.

Internal stack:
    0 -- mode picker (Manual / Assisted)
    1 -- slot builder + preview
    2 -- category list (picker)
    3 -- category detail grid (compatibility selection mode)
"""

from __future__ import annotations

from io import BytesIO

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from database.connection import get_connection
from repositories.clothing_repository import ClothingRepository
from services.compatibility_service import CompatibilityService
from utils.outfit_composer import (
    BACKGROUND_SOFT_PINK,
    BACKGROUND_TRANSPARENT,
    BACKGROUND_WHITE,
    VALID_BACKGROUNDS,
    compose_outfit,
    save_composition,
)
from utils.icon_utils import apply_icon
from widgets.clothing_selection_grid import ClothingSelectionGrid
from widgets.nav_bar import NavBar
from widgets.outfit_slot_row import OutfitSlotRow

SLOT_KEYS = ["top_id", "bottom_id", "shoes_id", "handbag_id"]
SLOT_NAMES = ["Top", "Bottom", "Shoes", "Handbag"]
BG_LABELS = {
    BACKGROUND_TRANSPARENT: "Transparent",
    BACKGROUND_WHITE: "White",
    BACKGROUND_SOFT_PINK: "Soft Pink",
}
PREVIEW_W = 270
PREVIEW_H = 330


def _fetch_categories():
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, display_name FROM categories ORDER BY sort_order;"
        ).fetchall()
    finally:
        conn.close()
    return [(r["id"], r["display_name"]) for r in rows]


class OutfitBuilderPage(QWidget):
    """Outfit Builder: Manual + Assisted modes, preview, export."""

    def __init__(
        self,
        clothing_repository: ClothingRepository,
        compatibility_service: CompatibilityService,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._clothing_repo = clothing_repository
        self._compat_service = compatibility_service
        self._mode: str | None = None          # "manual" or "assisted"
        self._current_slot: str | None = None  # slot being picked
        self._slots: dict[str, int | None] = {k: None for k in SLOT_KEYS}

        # Assisted-mode shuffle state
        self._seed_slot: str | None = None             # which slot holds the fixed seed
        self._shuffle_candidates: dict[str, list] = {} # full candidate lists per slot
        self._shuffle_indices: dict[str, int] = {}     # current index per slot
        self._manually_chosen: set[str] = set()        # slots the user overrode manually

        self.nav_bar = NavBar(title="Outfit Builder")

        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_mode_picker())  # 0
        self._stack.addWidget(QWidget())                  # 1 placeholder
        self._stack.addWidget(QWidget())                  # 2 placeholder
        self._stack.addWidget(QWidget())                  # 3 placeholder

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(self._stack)
        self.setLayout(page_layout)

    # ------------------------------------------------------------------ #
    # Mode picker (index 0)
    # ------------------------------------------------------------------ #

    def _build_mode_picker(self) -> QWidget:
        heading = QLabel("Choose a mode")
        heading.setProperty("role", "title")
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        desc_manual = QLabel(
            "Manual\n\nChoose each clothing item yourself."
        )
        desc_manual.setWordWrap(True)
        desc_manual.setAlignment(Qt.AlignmentFlag.AlignCenter)

        desc_assisted = QLabel(
            "Assisted\n\nPick one item and get suggestions\nbased on your compatibility links."
        )
        desc_assisted.setWordWrap(True)
        desc_assisted.setAlignment(Qt.AlignmentFlag.AlignCenter)

        btn_manual = QPushButton("Manual")
        btn_manual.clicked.connect(lambda: self._start_manual())

        btn_assisted = QPushButton("Assisted")
        btn_assisted.clicked.connect(lambda: self._start_assisted())

        manual_card = QFrame()
        manual_card.setProperty("role", "card")
        ml = QVBoxLayout()
        ml.addWidget(desc_manual)
        ml.addWidget(btn_manual)
        manual_card.setLayout(ml)

        assisted_card = QFrame()
        assisted_card.setProperty("role", "card")
        al = QVBoxLayout()
        al.addWidget(desc_assisted)
        al.addWidget(btn_assisted)
        assisted_card.setLayout(al)

        layout = QVBoxLayout()
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(24)
        layout.addStretch()
        layout.addWidget(heading)
        layout.addWidget(manual_card)
        layout.addWidget(assisted_card)
        layout.addStretch()

        w = QWidget()
        w.setLayout(layout)
        return w

    # ------------------------------------------------------------------ #
    # Builder UI (index 1)
    # ------------------------------------------------------------------ #

    def _build_builder_ui(self) -> QWidget:
        back_btn = QPushButton("< Choose Mode")
        back_btn.clicked.connect(lambda: self._stack.setCurrentIndex(0))

        self._slot_rows: dict[str, OutfitSlotRow] = {}
        slots_layout = QVBoxLayout()
        slots_layout.setSpacing(12)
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
            slots_layout.addWidget(row)
        self._refresh_all_slots()

        # Background selector
        bg_label = QLabel("Background:")
        bg_label.setProperty("role", "secondary")
        self._bg_combo = QComboBox()
        for key in VALID_BACKGROUNDS:
            self._bg_combo.addItem(BG_LABELS[key], userData=key)
        self._bg_combo.currentIndexChanged.connect(self._refresh_preview)

        bg_row = QHBoxLayout()
        bg_row.addWidget(bg_label)
        bg_row.addWidget(self._bg_combo)
        bg_row.addStretch()

        # Preview
        self._preview_label = QLabel()
        self._preview_label.setFixedSize(PREVIEW_W, PREVIEW_H)
        self._preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_label.setProperty("role", "card")
        self._preview_label.setText("Preview will appear here\nonce items are selected")

        export_btn = QPushButton("Export as PNG")
        apply_icon(export_btn, "export")
        export_btn.clicked.connect(self._on_export)

        self._shuffle_btn = QPushButton("Shuffle ↺")
        self._shuffle_btn.clicked.connect(self._on_shuffle)
        self._shuffle_btn.setVisible(False)  # shown only in assisted mode after seed is set

        right_layout = QVBoxLayout()
        right_layout.addWidget(self._preview_label)
        right_layout.addLayout(bg_row)
        right_layout.addWidget(self._shuffle_btn)
        right_layout.addWidget(export_btn)
        right_layout.addStretch()

        content_layout = QHBoxLayout()
        content_layout.setSpacing(16)
        content_layout.addLayout(slots_layout, stretch=2)
        content_layout.addLayout(right_layout, stretch=1)

        content_widget = QWidget()
        content_widget.setLayout(content_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(content_widget)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        layout = QVBoxLayout()
        layout.setContentsMargins(16, 8, 16, 16)
        layout.setSpacing(8)
        layout.addWidget(back_btn)
        layout.addWidget(scroll)

        w = QWidget()
        w.setLayout(layout)
        return w

    def _refresh_all_slots(self) -> None:
        for slot_key in SLOT_KEYS:
            item_id = self._slots[slot_key]
            item = self._clothing_repo.get_by_id(item_id) if item_id else None
            self._slot_rows[slot_key].update_item(item)
        self._refresh_preview()

    def _refresh_preview(self) -> None:
        if not hasattr(self, "_preview_label") or not hasattr(self, "_bg_combo"):
            return

        bg = self._bg_combo.currentData() if hasattr(self, "_bg_combo") else BACKGROUND_TRANSPARENT

        def item(key):
            iid = self._slots.get(key)
            return self._clothing_repo.get_by_id(iid) if iid else None

        composed = compose_outfit(
            top_item=item("top_id"),
            bottom_item=item("bottom_id"),
            shoes_item=item("shoes_id"),
            handbag_item=item("handbag_id"),
            background=bg,
        )

        # Convert PIL image to QPixmap via bytes
        buf = BytesIO()
        composed.save(buf, format="PNG")
        buf.seek(0)
        pix = QPixmap()
        pix.loadFromData(buf.read())
        if not pix.isNull():
            pix = pix.scaled(
                PREVIEW_W, PREVIEW_H,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._preview_label.setPixmap(pix)
            self._preview_label.setText("")
        else:
            self._preview_label.setPixmap(QPixmap())
            self._preview_label.setText("Preview unavailable")

    # ------------------------------------------------------------------ #
    # Mode entry points
    # ------------------------------------------------------------------ #

    def _start_manual(self) -> None:
        self._mode = "manual"
        self._slots = {k: None for k in SLOT_KEYS}
        builder = self._build_builder_ui()
        self._replace_stack_widget(1, builder)
        self._stack.setCurrentIndex(1)

    def _start_assisted(self) -> None:
        self._mode = "assisted"
        self._slots = {k: None for k in SLOT_KEYS}
        self._seed_slot = None
        self._shuffle_candidates = {}
        self._shuffle_indices = {}
        self._manually_chosen = set()
        builder = self._build_builder_ui()
        self._replace_stack_widget(1, builder)
        self._stack.setCurrentIndex(1)
        for key in SLOT_KEYS:
            self._slot_rows[key].set_hint("Choose any item to get category-matched suggestions")

    def _apply_assisted_suggestions(self, seed_id: int) -> None:
        """
        After seed item is chosen, fill remaining slots using category-aware
        compatibility logic. Also populates the shuffle candidate lists so
        the Shuffle button can cycle through alternatives.
        """
        seed_item = self._clothing_repo.get_by_id(seed_id)
        if seed_item is None:
            return

        # Get first-pick suggestions (displayed immediately)
        suggestions = self._compat_service.get_assisted_outfit_slots(
            seed_item=seed_item,
            clothing_repository=self._clothing_repo,
        )

        # Get full candidate lists for shuffle cycling
        self._shuffle_candidates = self._compat_service.get_slot_candidates(
            seed_item=seed_item,
            clothing_repository=self._clothing_repo,
        )
        # Start each slot at index 0 (the same item shown on first fill)
        self._shuffle_indices = {k: 0 for k in SLOT_KEYS}

        slot_name_map = dict(zip(SLOT_KEYS, SLOT_NAMES))

        for slot_key, suggested_item in suggestions.items():
            if self._slots[slot_key] is not None:
                continue  # seed slot — don't overwrite
            if suggested_item is not None:
                self._slots[slot_key] = suggested_item.id
            else:
                slot_name = slot_name_map.get(slot_key, slot_key)
                self._slot_rows[slot_key].set_hint(
                    f"No compatible {slot_name} found. Please choose manually."
                )

        self._refresh_all_slots()

        # Reveal the Shuffle button now that suggestions are applied
        if hasattr(self, "_shuffle_btn"):
            self._shuffle_btn.setVisible(True)

    # ------------------------------------------------------------------ #
    # Category picker (index 2)
    # ------------------------------------------------------------------ #

    def _on_choose_slot(self, slot_key: str) -> None:
        self._current_slot = slot_key
        self._show_category_list()

    def _show_category_list(self) -> None:
        slot_name = SLOT_NAMES[SLOT_KEYS.index(self._current_slot)]
        categories = _fetch_categories()

        back_btn = QPushButton("< Back to Builder")
        back_btn.clicked.connect(lambda: self._stack.setCurrentIndex(1))

        heading = QLabel(f"Choose {slot_name}")
        heading.setProperty("role", "heading")

        list_layout = QVBoxLayout()
        list_layout.setContentsMargins(16, 16, 16, 16)
        list_layout.setSpacing(12)
        list_layout.addWidget(back_btn)
        list_layout.addWidget(heading)

        for cat_id, display_name in categories:
            card = QFrame()
            card.setProperty("role", "card")
            card.setCursor(Qt.CursorShape.PointingHandCursor)
            lbl = QLabel(display_name)
            lbl.setProperty("role", "heading")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            inner = QVBoxLayout()
            inner.addWidget(lbl)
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

        self._replace_stack_widget(2, scroll)
        self._stack.setCurrentIndex(2)

    def _make_cat_press(self, cat_id: int, display_name: str):
        def handler(event=None):
            if event and hasattr(event, "button"):
                if event.button() != Qt.MouseButton.LeftButton:
                    return
            self._show_category_detail(cat_id, display_name)
        return handler

    # ------------------------------------------------------------------ #
    # Category detail picker (index 3)
    # ------------------------------------------------------------------ #

    def _show_category_detail(self, category_id: int, category_name: str) -> None:
        items = self._clothing_repo.get_by_category(category_id)

        back_btn = QPushButton(f"< {category_name}")
        back_btn.clicked.connect(lambda: self._stack.setCurrentIndex(2))

        if not items:
            from widgets.empty_state import EmptyState
            content: QWidget = EmptyState(message=f"No items in {category_name} yet.")
        else:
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

        self._replace_stack_widget(3, wrapper)
        self._stack.setCurrentIndex(3)

    def _on_item_selected(self, item_id: int) -> None:
        if self._current_slot is not None:
            is_first_pick = (self._mode == "assisted" and
                             all(v is None for v in self._slots.values()))
            self._slots[self._current_slot] = item_id
            item = self._clothing_repo.get_by_id(item_id)
            self._slot_rows[self._current_slot].update_item(item)

            if is_first_pick:
                # This is the seed — record which slot it occupies
                self._seed_slot = self._current_slot
                self._current_slot = None
                self._apply_assisted_suggestions(item_id)
            else:
                # Manual override in assisted mode — flag this slot
                if self._mode == "assisted":
                    self._manually_chosen.add(self._current_slot)
                self._current_slot = None
        self._stack.setCurrentIndex(1)
        self._refresh_preview()

    def _on_clear_slot(self, slot_key: str) -> None:
        self._slots[slot_key] = None
        self._slot_rows[slot_key].update_item(None)
        # Clearing a manually-chosen slot returns it to shuffle control
        self._manually_chosen.discard(slot_key)
        self._refresh_preview()

    def _on_shuffle(self) -> None:
        """
        Advance each non-seed, non-manually-chosen slot to the next
        compatible item in its candidate list. Wraps around. Slots with
        0 or 1 candidate are left unchanged. Preview updates immediately.
        """
        if not self._shuffle_candidates:
            return

        for slot_key in SLOT_KEYS:
            # Never touch the seed slot or manually-chosen slots
            if slot_key == self._seed_slot:
                continue
            if slot_key in self._manually_chosen:
                continue

            candidates = self._shuffle_candidates.get(slot_key, [])
            if len(candidates) <= 1:
                # 0 candidates: already empty. 1 candidate: nothing to cycle.
                continue

            # Advance index and wrap
            current_idx = self._shuffle_indices.get(slot_key, 0)
            next_idx = (current_idx + 1) % len(candidates)
            self._shuffle_indices[slot_key] = next_idx
            self._slots[slot_key] = candidates[next_idx].id

        self._refresh_all_slots()

    # ------------------------------------------------------------------ #
    # Export
    # ------------------------------------------------------------------ #

    def _on_export(self) -> None:
        bg = self._bg_combo.currentData()

        def item(key):
            iid = self._slots.get(key)
            return self._clothing_repo.get_by_id(iid) if iid else None

        composed = compose_outfit(
            top_item=item("top_id"),
            bottom_item=item("bottom_id"),
            shoes_item=item("shoes_id"),
            handbag_item=item("handbag_id"),
            background=bg,
        )

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Outfit",
            "outfit.png",
            "PNG Images (*.png)",
        )
        if not path:
            return

        try:
            save_composition(composed, path)
            QMessageBox.information(self, "Exported", f"Outfit saved to:\n{path}")
        except Exception as exc:
            QMessageBox.warning(self, "Export failed", str(exc))

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _replace_stack_widget(self, index: int, new_widget: QWidget) -> None:
        old = self._stack.widget(index)
        self._stack.removeWidget(old)
        old.deleteLater()
        self._stack.insertWidget(index, new_widget)
