"""
EditClothingPage — Add Clothing (M9) and Edit Clothing (M10) form.

Per architecture Section 6.14 and the roadmap: a single page reused for
both modes. Add mode: empty form, calls ClothingService.create_clothing_item_sync().
Edit mode: pre-filled form (existing_item != None), calls
ClothingService.update_clothing_item_sync(). In edit mode the image is
optional — leaving it unchanged keeps the existing image paths.

Emits `clothing_saved(int)` in Add mode (carries the new item's id),
or `clothing_updated(int)` in Edit mode (carries the updated item's id).
The application shell connects to these signals and handles navigation —
this page is completely independent of NavigationController.

Business logic lives in ClothingService, not here. This page only handles
UI state transitions and user interaction.
"""

from __future__ import annotations

from PySide6.QtCore import QThread, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from dialogs.image_picker_dialog import pick_image
from models.clothing_item import ClothingItem
from services.clothing_service import AddClothingData, ClothingService, EditClothingData
from utils.icon_utils import apply_icon
from widgets.loading_state import LoadingState
from widgets.nav_bar import NavBar

PREVIEW_IMAGE_SIZE = 160


class _AddThread(QThread):
    """Runs create_clothing_item_sync() off the UI thread."""
    succeeded = Signal(int)
    failed = Signal(str)

    def __init__(self, service: ClothingService, data: AddClothingData, parent=None) -> None:
        super().__init__(parent)
        self._service = service
        self._data = data

    def run(self) -> None:
        try:
            new_id = self._service.create_clothing_item_sync(self._data)
            self.succeeded.emit(new_id)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class _EditThread(QThread):
    """Runs update_clothing_item_sync() off the UI thread."""
    succeeded = Signal(int)   # carries item_id
    failed = Signal(str)

    def __init__(self, service: ClothingService, data: EditClothingData, parent=None) -> None:
        super().__init__(parent)
        self._service = service
        self._data = data

    def run(self) -> None:
        try:
            self._service.update_clothing_item_sync(self._data)
            self.succeeded.emit(self._data.item_id)
        except Exception as exc:  # noqa: BLE001
            self.failed.emit(str(exc))


class EditClothingPage(QWidget):
    """
    Add/Edit form. Emits:
    - clothing_saved(item_id)   — after a successful Add
    - clothing_updated(item_id) — after a successful Edit
    """

    clothing_saved = Signal(int)    # Add mode: new item id
    clothing_updated = Signal(int)  # Edit mode: updated item id

    def __init__(
        self,
        category_id: int,
        category_name: str,
        clothing_service: ClothingService,
        existing_item: ClothingItem | None = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._category_id = category_id
        self._category_name = category_name
        self._clothing_service = clothing_service
        self._existing_item = existing_item
        self._is_edit_mode = existing_item is not None
        self._selected_image_path: str | None = None
        self._active_thread: QThread | None = None

        if self._is_edit_mode:
            title = f"Edit {existing_item.name}"
        else:
            title = f"Add to {category_name}"

        self.nav_bar = NavBar(title=title)

        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_form())
        self._loading_state = LoadingState(message="Processing image...")
        self._stack.addWidget(self._loading_state)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(self._stack)
        self.setLayout(page_layout)

        if self._is_edit_mode:
            self._prefill(existing_item)

    def _build_form(self) -> QWidget:
        self._image_preview = QLabel()
        self._image_preview.setFixedSize(PREVIEW_IMAGE_SIZE, PREVIEW_IMAGE_SIZE)
        self._image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._image_preview.setProperty("role", "card")
        self._image_preview.setText("No image selected")

        self._pick_button = QPushButton(
            "Change Image" if self._is_edit_mode else "Choose Image"
        )
        self._pick_button.clicked.connect(self._on_pick_image)
        apply_icon(self._pick_button, "camera")

        self._name_field = self._make_field("Name *")
        self._brand_field = self._make_field("Brand")
        self._color_field = self._make_field("Color")
        self._price_field = self._make_field("Price (e.g. 29.99)")
        self._size_field = self._make_field("Size")
        self._purchase_date_field = self._make_field("Purchase Date (e.g. 2026-01-15)")
        self._notes_field = self._make_field("Notes (optional)")

        save_button = QPushButton("Save")
        save_button.clicked.connect(self._on_save)

        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)
        layout.addWidget(self._image_preview, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self._pick_button)
        layout.addWidget(QLabel("Name *"))
        layout.addWidget(self._name_field)
        layout.addWidget(QLabel("Brand"))
        layout.addWidget(self._brand_field)
        layout.addWidget(QLabel("Color"))
        layout.addWidget(self._color_field)
        layout.addWidget(QLabel("Price"))
        layout.addWidget(self._price_field)
        layout.addWidget(QLabel("Size"))
        layout.addWidget(self._size_field)
        layout.addWidget(QLabel("Purchase Date"))
        layout.addWidget(self._purchase_date_field)
        layout.addWidget(QLabel("Notes"))
        layout.addWidget(self._notes_field)
        layout.addSpacing(8)
        layout.addWidget(save_button)
        layout.addStretch()

        container = QWidget()
        container.setLayout(layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(container)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        return scroll

    def _prefill(self, item: ClothingItem) -> None:
        """Populate form fields from an existing ClothingItem (edit mode)."""
        self._name_field.setText(item.name or "")
        self._brand_field.setText(item.brand or "")
        self._color_field.setText(item.color or "")
        self._price_field.setText(str(item.price) if item.price is not None else "")
        self._size_field.setText(item.size or "")
        self._purchase_date_field.setText(item.purchase_date or "")
        self._notes_field.setText(item.notes or "")

        # Show the existing processed image as the preview
        image_path = item.processed_image_path or item.original_image_path
        if image_path:
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(
                    PREVIEW_IMAGE_SIZE, PREVIEW_IMAGE_SIZE,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self._image_preview.setPixmap(pixmap)
                return
        self._image_preview.setText("No image")

    @staticmethod
    def _make_field(placeholder: str) -> QLineEdit:
        field = QLineEdit()
        field.setPlaceholderText(placeholder)
        return field

    def _on_pick_image(self) -> None:
        path = pick_image(parent=self)
        if not path:
            return
        self._selected_image_path = path
        pixmap = QPixmap(path)
        if not pixmap.isNull():
            pixmap = pixmap.scaled(
                PREVIEW_IMAGE_SIZE, PREVIEW_IMAGE_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._image_preview.setPixmap(pixmap)
        else:
            self._image_preview.setText("Preview unavailable")

    def _on_save(self) -> None:
        self._stack.setCurrentIndex(1)
        self.nav_bar.setEnabled(False)

        if self._is_edit_mode:
            data = EditClothingData(
                item_id=self._existing_item.id,
                name=self._name_field.text(),
                brand=self._brand_field.text(),
                color=self._color_field.text(),
                price_text=self._price_field.text(),
                size=self._size_field.text(),
                purchase_date=self._purchase_date_field.text(),
                notes=self._notes_field.text(),
                new_image_path=self._selected_image_path,  # None = keep existing
            )
            errors = self._clothing_service.validate_edit(data)
            if errors:
                self._restore_form_with_error(errors[0].message)
                return

            thread = _EditThread(service=self._clothing_service, data=data, parent=self)
            thread.succeeded.connect(self._on_edit_success)
            thread.failed.connect(self._on_pipeline_failed)
        else:
            data = AddClothingData(
                category_id=self._category_id,
                name=self._name_field.text(),
                image_path=self._selected_image_path or "",
                brand=self._brand_field.text(),
                color=self._color_field.text(),
                price_text=self._price_field.text(),
                size=self._size_field.text(),
                purchase_date=self._purchase_date_field.text(),
                notes=self._notes_field.text(),
            )
            errors = self._clothing_service.validate(data)
            if errors:
                self._restore_form_with_error(errors[0].message)
                return

            thread = _AddThread(service=self._clothing_service, data=data, parent=self)
            thread.succeeded.connect(self._on_add_success)
            thread.failed.connect(self._on_pipeline_failed)

        self._active_thread = thread
        thread.start()

    def _restore_form_with_error(self, message: str) -> None:
        self._stack.setCurrentIndex(0)
        self.nav_bar.setEnabled(True)
        QMessageBox.warning(self, "Cannot save", message)

    def _on_add_success(self, new_item_id: int) -> None:
        self._active_thread = None
        self.nav_bar.setEnabled(True)
        self.clothing_saved.emit(new_item_id)

    def _on_edit_success(self, item_id: int) -> None:
        self._active_thread = None
        self.nav_bar.setEnabled(True)
        self.clothing_updated.emit(item_id)

    def _on_pipeline_failed(self, error_message: str) -> None:
        self._active_thread = None
        self.nav_bar.setEnabled(True)
        self._stack.setCurrentIndex(0)
        QMessageBox.warning(
            self,
            "Could not save clothing item",
            f"{error_message}\n\nYour image has been preserved. Please try again.",
        )
