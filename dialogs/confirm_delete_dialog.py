"""
ConfirmDeleteDialog — confirmation dialog before permanently deleting a
clothing item.

Per architecture Section 6.14 and the roadmap's Milestone 10 acceptance
criteria: "Delete shows a confirmation dialog; confirming removes the
item." Simple QDialog with Yes/No — no business logic here, no database
access. The caller (ClothingDetailPage via the shell) is responsible for
actually calling the repository after this returns True.
"""

from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout, QWidget


class ConfirmDeleteDialog(QDialog):
    """Modal confirmation dialog for deleting a clothing item."""

    def __init__(self, item_name: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Delete Item")

        message = QLabel(
            f"Are you sure you want to delete \"{item_name}\"?\n\n"
            "This cannot be undone."
        )
        message.setWordWrap(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Yes | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addWidget(message)
        layout.addWidget(buttons)
        self.setLayout(layout)

    @staticmethod
    def confirm(item_name: str, parent: QWidget | None = None) -> bool:
        """
        Show the dialog and return True if the user confirmed deletion,
        False if they cancelled. Convenience method so callers don't need
        to instantiate the dialog directly.
        """
        dialog = ConfirmDeleteDialog(item_name=item_name, parent=parent)
        return dialog.exec() == QDialog.DialogCode.Accepted
