"""
ImagePickerDialog — wraps QFileDialog for selecting a clothing image.

Per architecture Section 6.14: the user selects an image as part of the
Add Clothing workflow. This dialog is a thin wrapper around the native
QFileDialog — no custom UI, no cropping (not in scope for M9), no cloud
upload. Returns the selected file path as a string, or None if the user
cancelled.

No business logic here — validation of whether the file is actually a
readable image lives in ClothingService, not in this dialog.
"""

from __future__ import annotations

from PySide6.QtWidgets import QFileDialog, QWidget

IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.webp *.bmp *.tiff *.tif)"


def pick_image(parent: QWidget | None = None) -> str | None:
    """
    Open the native file picker filtered to common image formats.
    Returns the selected file path, or None if the user cancelled.
    """
    path, _ = QFileDialog.getOpenFileName(
        parent,
        "Choose a clothing image",
        "",
        IMAGE_FILTER,
    )
    return path if path else None
