"""
ClothingDetailPage — per architecture Section 6.10 ("Clothing Detail Page
— Fixed Display Order, Finalized"):

    Clothing Image, Clothing Name, Brand, Color, Price, Size,
    Purchase Date, Favorite Button, Works Beautifully With,
    Edit Button, Delete Button

Displayed in exactly this order, no reordering or omission.

Milestone 10: Edit and Delete buttons wired (edit_requested,
delete_requested signals).

Milestone 12: "Works Beautifully With" replaced with real
CompatibilitySection. Emits compatible_item_requested(item_id) when a
chip is clicked, and add_compatibility_requested() when the "+ Add
Compatibility" button is tapped. The shell handles navigation for all
three action signals, keeping this page independent of
NavigationController.
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from models.clothing_item import ClothingItem
from repositories.clothing_repository import ClothingRepository
from repositories.compatibility_repository import CompatibilityRepository
from utils.icon_utils import apply_icon
from widgets.compatibility_section import CompatibilitySection
from widgets.favorite_button import FavoriteButton
from widgets.nav_bar import NavBar

DETAIL_IMAGE_SIZE = 240
CONTENT_MARGIN = 24
FIELD_SPACING = 10


class ClothingDetailPage(QWidget):
    """NavBar + fixed-order field display for a single ClothingItem."""

    edit_requested = Signal()                  # shell: push EditClothingPage
    delete_requested = Signal()                # shell: show ConfirmDeleteDialog then delete
    compatible_item_requested = Signal(int)    # shell: push ClothingDetailPage for this item
    add_compatibility_requested = Signal()     # shell: push CompatibilityManagerPage

    def __init__(
        self,
        item: ClothingItem,
        repository: ClothingRepository,
        compatibility_repository: CompatibilityRepository,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._item = item
        self._repository = repository
        self._compat_repo = compatibility_repository

        self.nav_bar = NavBar(title=item.name)

        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(
            CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN
        )
        content_layout.setSpacing(FIELD_SPACING)

        # 1. Clothing Image
        self.image_label = QLabel()
        self.image_label.setFixedSize(DETAIL_IMAGE_SIZE, DETAIL_IMAGE_SIZE)
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setProperty("role", "card")
        self._set_image_pixmap()
        content_layout.addWidget(self.image_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # 2. Clothing Name
        content_layout.addWidget(self._make_field_label(item.name, role="title"))

        # 3. Brand
        content_layout.addWidget(self._make_field_label(item.brand, prefix="Brand"))

        # 4. Color
        content_layout.addWidget(self._make_field_label(item.color, prefix="Color"))

        # 5. Price
        price_text = f"${item.price:.2f}" if item.price is not None else None
        content_layout.addWidget(self._make_field_label(price_text, prefix="Price"))

        # 6. Size
        content_layout.addWidget(self._make_field_label(item.size, prefix="Size"))

        # 7. Purchase Date
        content_layout.addWidget(self._make_field_label(item.purchase_date, prefix="Purchase Date"))

        # 8. Favorite Button
        self.favorite_button = FavoriteButton(
            item_id=item.id,
            repository=repository,
            is_favorite=item.is_favorite,
        )
        content_layout.addWidget(self.favorite_button, alignment=Qt.AlignmentFlag.AlignCenter)

        # 9. Works Beautifully With — wired in Milestone 12
        self.compatibility_section = CompatibilitySection(
            item_id=item.id,
            compatibility_repository=compatibility_repository,
            clothing_repository=repository,
        )
        self.compatibility_section.chip_clicked.connect(self.compatible_item_requested.emit)
        self.compatibility_section.add_requested.connect(self.add_compatibility_requested.emit)
        content_layout.addWidget(self.compatibility_section)

        # 10. Edit Button
        self.edit_button = QPushButton("Edit")
        self.edit_button.clicked.connect(self.edit_requested.emit)
        apply_icon(self.edit_button, "edit")
        content_layout.addWidget(self.edit_button)

        # 11. Delete Button
        self.delete_button = QPushButton("Delete")
        self.delete_button.setProperty("role", "destructive")
        self.delete_button.clicked.connect(self.delete_requested.emit)
        apply_icon(self.delete_button, "delete")
        content_layout.addWidget(self.delete_button)

        # 12. Laundry Toggle — after Delete, as a status action (approved placement).
        # Button label reflects current state; clicking directly toggles via repository
        # since no business rules constrain laundry status (Section 6.4: purely
        # informational). Label updates reactively via item_updated signal.
        self._laundry_button = QPushButton(
            "Remove from Laundry" if item.is_in_laundry else "Mark as In Laundry"
        )
        self._laundry_button.clicked.connect(self._on_laundry_toggle)
        content_layout.addWidget(self._laundry_button)

        # Subscribe to item_updated so the laundry button label stays correct
        # if laundry status changes from another path (e.g. LaundryPage unchecks it).
        self._repository.item_updated.connect(self._on_item_updated)

        content_layout.addStretch()

        content_container = QWidget()
        content_container.setLayout(content_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setWidget(content_container)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(scroll_area)
        self.setLayout(page_layout)

    def _on_laundry_toggle(self) -> None:
        """Toggle laundry status directly via repository (no service wrapper needed
        here — no business rules constrain laundry status per Section 6.4)."""
        current = self._repository.get_by_id(self._item.id)
        if current is None:
            return
        new_status = not current.is_in_laundry
        self._repository.set_in_laundry(self._item.id, new_status)
        # _on_item_updated will update the button label reactively.

    def _on_item_updated(self, item_id: int) -> None:
        """Refresh the laundry button label when this item's record changes."""
        if item_id != self._item.id:
            return
        updated = self._repository.get_by_id(item_id)
        if updated is None:
            return
        self._laundry_button.setText(
            "Remove from Laundry" if updated.is_in_laundry else "Mark as In Laundry"
        )

    def _set_image_pixmap(self) -> None:
        image_path = self._item.processed_image_path
        if image_path and not QPixmap(image_path).isNull():
            pixmap = QPixmap(image_path).scaled(
                DETAIL_IMAGE_SIZE,
                DETAIL_IMAGE_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.image_label.setPixmap(pixmap)
        else:
            self.image_label.setText("\U0001F457")

    @staticmethod
    def _make_field_label(value: str | None, prefix: str | None = None, role: str = "body") -> QLabel:
        if value:
            text = f"{prefix}: {value}" if prefix else value
        else:
            text = f"{prefix}: \u2014" if prefix else "\u2014"
        label = QLabel(text)
        if role != "body":
            label.setProperty("role", role)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setWordWrap(True)
        return label
