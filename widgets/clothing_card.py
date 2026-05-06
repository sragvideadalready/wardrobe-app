"""
ClothingCard — "the one reusable card" (architecture Section 4 folder
comment), used across Categories, Favorites, Laundry, Outfit Builder, and
Compatibility (Section 7, priority #5).

Per the user's Milestone 6 visual spec: pink polaroid card, rounded
corners, clothing image, favorite button, name, brand, price, size. No
exact pixel/border spec exists in the architecture document beyond this
description — styling follows the same theme-token rules as every other
widget (QFrame[role="card"], no hardcoded hex).

Displays a subset of the Clothing Detail fixed field order (Section 6.10)
relevant to a compact card — Color and Purchase Date are Detail-page-only
fields and are not shown here, consistent with this being a summary card,
not the full detail view.

Contains no editing, deleting, or navigation business logic — purely a
display component plus an embedded FavoriteButton. As of Milestone 7, it
emits a `clicked` signal when the user taps anywhere on the card except
the FavoriteButton, so a page (e.g. CategoryDetailPage) can navigate to
Clothing Detail. ClothingCard itself decides nothing about what `clicked`
means — that is entirely up to whatever connects to the signal, per the
same event-driven pattern already used by HomeCard (Milestone 4).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

from models.clothing_item import ClothingItem
from repositories.clothing_repository import ClothingRepository
from widgets.favorite_button import FavoriteButton

CARD_IMAGE_SIZE = 140
CARD_MIN_WIDTH = 160


class ClothingCard(QFrame):
    """Pink polaroid-style card: image, favorite button, name, brand, price, size."""

    clicked = Signal()

    def __init__(
        self,
        item: ClothingItem,
        repository: ClothingRepository,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._item = item
        self.setProperty("role", "card")
        self.setMinimumWidth(CARD_MIN_WIDTH)

        self.image_label = QLabel()
        self.image_label.setFixedSize(CARD_IMAGE_SIZE, CARD_IMAGE_SIZE)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setProperty("role", "card")  # polaroid-style framed image
        self._set_image_pixmap()

        self.favorite_button = FavoriteButton(
            item_id=item.id,
            repository=repository,
            is_favorite=item.is_favorite,
        )

        image_row = QHBoxLayout()
        image_row.addStretch()
        image_row.addWidget(self.image_label)
        image_row.addStretch()

        favorite_row = QHBoxLayout()
        favorite_row.addStretch()
        favorite_row.addWidget(self.favorite_button)

        self.name_label = QLabel(item.name)
        self.name_label.setProperty("role", "heading")
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setWordWrap(True)

        # brand_label and details_label are retained as attributes so that
        # category_detail_page.py can update them in-place when an item is
        # edited (the setText calls are no-ops on hidden widgets, which is
        # safe). They are intentionally NOT added to the layout — the grid
        # view shows only image + name + heart for clean browsing.
        self.brand_label = QLabel(item.brand or "")
        self.details_label = QLabel(self._format_details(item))

        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 12)
        layout.setSpacing(6)
        layout.addLayout(favorite_row)
        layout.addLayout(image_row)
        layout.addSpacing(4)
        layout.addWidget(self.name_label)
        self.setLayout(layout)

    def _set_image_pixmap(self) -> None:
        """
        Display the item's processed image if it exists on disk, otherwise
        a neutral placeholder. Image pipeline output (Milestone 8) is not
        built yet, so most synthetic/test items will hit the placeholder
        path — this is expected and not an error condition.
        """
        image_path = self._item.processed_image_path
        if image_path and QPixmap(image_path).isNull() is False:
            pixmap = QPixmap(image_path).scaled(
                CARD_IMAGE_SIZE,
                CARD_IMAGE_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.image_label.setPixmap(pixmap)
        else:
            self.image_label.setText("\U0001F457")  # placeholder glyph (dress)

    @staticmethod
    def _format_details(item: ClothingItem) -> str:
        parts = []
        if item.price is not None:
            parts.append(f"${item.price:.2f}")
        if item.size:
            parts.append(item.size)
        return " \u00b7 ".join(parts)

    def mousePressEvent(self, event) -> None:  # noqa: N802 (Qt override naming)
        """
        Emit `clicked` for a left-click anywhere on the card. The
        FavoriteButton is a child widget that consumes its own clicks
        before they reach this handler (standard Qt event propagation),
        so tapping the heart never also triggers `clicked` here.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)
