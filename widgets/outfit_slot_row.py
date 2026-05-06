"""
OutfitSlotRow — a single outfit slot row widget shared by TodaysOutfitPage
and OutfitBuilderPage.

Extracted from pages/todays_outfit_page.py's private _SlotRow class in
Milestone 15 so OutfitBuilderPage can reuse it without duplicating UI,
per the "no duplicated UI" architecture rule.

Displays: thumbnail | slot name + item name | Choose + Clear buttons.
Calls on_choose(slot_key) / on_clear(slot_key) when buttons are tapped.
No business logic — purely a display+interaction component.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

THUMB_SIZE = 60


class OutfitSlotRow(QFrame):
    """Thumbnail + name label + Choose + Clear buttons for one outfit slot."""

    def __init__(
        self,
        slot_key: str,
        slot_name: str,
        optional: bool,
        on_choose: Callable[[str], None],
        on_clear: Callable[[str], None],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._slot_key = slot_key
        self._optional = optional
        self.setProperty("role", "card")

        label_text = f"{slot_name} {'(optional)' if optional else '*'}"
        self._heading = QLabel(label_text)
        self._heading.setProperty("role", "heading")

        self._thumb = QLabel()
        self._thumb.setFixedSize(THUMB_SIZE, THUMB_SIZE)
        self._thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._thumb.setProperty("role", "card")
        self._thumb.setText("-")

        self._item_label = QLabel("Not selected")
        self._item_label.setProperty("role", "secondary")
        self._item_label.setWordWrap(True)

        choose_btn = QPushButton("Choose")
        choose_btn.clicked.connect(lambda: on_choose(slot_key))

        self._clear_btn = QPushButton("Clear")
        self._clear_btn.clicked.connect(lambda: on_clear(slot_key))
        self._clear_btn.setVisible(False)

        info_layout = QVBoxLayout()
        info_layout.addWidget(self._heading)
        info_layout.addWidget(self._item_label)

        btn_layout = QVBoxLayout()
        btn_layout.addWidget(choose_btn)
        btn_layout.addWidget(self._clear_btn)
        btn_layout.addStretch()

        row_layout = QHBoxLayout()
        row_layout.addWidget(self._thumb)
        row_layout.addLayout(info_layout, stretch=1)
        row_layout.addLayout(btn_layout)
        self.setLayout(row_layout)

    def update_item(self, item) -> None:
        """Update display to reflect the given ClothingItem (or None if unset)."""
        if item is None:
            self._thumb.setText("-")
            self._item_label.setText("Not selected")
            self._clear_btn.setVisible(False)
        else:
            self._item_label.setText(item.name)
            self._clear_btn.setVisible(True)
            img_path = item.processed_image_path or item.original_image_path
            if img_path:
                pix = QPixmap(img_path)
                if not pix.isNull():
                    pix = pix.scaled(
                        THUMB_SIZE, THUMB_SIZE,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    self._thumb.setPixmap(pix)
                    return
            self._thumb.setText("\U0001F457")

    def set_hint(self, message: str) -> None:
        """Show an informational hint (e.g. 'No compatible items found.')."""
        self._item_label.setText(message)
