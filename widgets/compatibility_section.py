"""
CompatibilitySection — the "Works Beautifully With" block inside
ClothingDetailPage.

Per architecture Section 6.6 (priority #8): renders the set of
CompatibilityChips for a given item, a heading, and an "+ Add
Compatibility" button. Subscribes to compatibility_repository.
compatibility_changed to re-render live whenever any link involving this
item changes — no manual refresh, per architecture Section 3.

Emits:
- chip_clicked(item_id)  -> shell navigates to that item's Clothing Detail
- add_requested()        -> shell opens CompatibilityManagerPage
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from repositories.clothing_repository import ClothingRepository
from repositories.compatibility_repository import CompatibilityRepository
from widgets.compatibility_chip import CompatibilityChip


class CompatibilitySection(QWidget):
    """Heading + chip row + Add button; live-updates via compatibility_changed."""

    chip_clicked = Signal(int)   # item_id to navigate to
    add_requested = Signal()     # open the compatibility picker

    def __init__(
        self,
        item_id: int,
        compatibility_repository: CompatibilityRepository,
        clothing_repository: ClothingRepository,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._item_id = item_id
        self._compat_repo = compatibility_repository
        self._clothing_repo = clothing_repository

        heading = QLabel("Works Beautifully With")
        heading.setProperty("role", "heading")

        add_button = QPushButton("+ Add Compatibility")
        add_button.clicked.connect(self.add_requested.emit)

        self._chips_container = QWidget()
        self._chips_layout = QHBoxLayout()
        self._chips_layout.setContentsMargins(0, 0, 0, 0)
        self._chips_layout.setSpacing(8)
        self._chips_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self._chips_container.setLayout(self._chips_layout)

        self._empty_label = QLabel("No compatible items yet")
        self._empty_label.setProperty("role", "caption")

        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(heading)
        layout.addWidget(self._chips_container)
        layout.addWidget(self._empty_label)
        layout.addWidget(add_button)
        self.setLayout(layout)

        # Subscribe before first render to avoid missing a signal that
        # fires between construction and display.
        self._compat_repo.compatibility_changed.connect(self._on_compatibility_changed)

        self._render()

    def _clear_chips(self) -> None:
        while self._chips_layout.count():
            child = self._chips_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def _render(self) -> None:
        self._clear_chips()
        items = self._compat_repo.get_compatible_items(self._item_id, self._clothing_repo)

        if items:
            self._empty_label.hide()
            for item in items:
                chip = CompatibilityChip(item_id=item.id, item_name=item.name)
                chip.chip_clicked.connect(self.chip_clicked.emit)
                chip.remove_requested.connect(self._on_remove_requested)
                self._chips_layout.addWidget(chip)
        else:
            self._empty_label.show()

    def _on_compatibility_changed(self, item_id_a: int, item_id_b: int, is_linked: bool) -> None:
        """Re-render only if this change involves the current item."""
        if self._item_id in (item_id_a, item_id_b):
            self._render()

    def _on_remove_requested(self, other_item_id: int) -> None:
        """Remove the link directly via the repository."""
        self._compat_repo.remove_link(self._item_id, other_item_id)
