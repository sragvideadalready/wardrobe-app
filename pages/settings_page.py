"""
SettingsPage -- the real Settings page, replacing SettingsPlaceholderPage.

Per architecture Section 6.11 ("Settings Page -- Fixed Contents"):
  - Theme -- Light / Dark
  - Automatic Backups -- Create Backup, Restore Backup
  - About

No additional settings are introduced (Section 6.11 explicitly prohibits
this without explicit approval).

ThemeToggle migration: per explicit M4 instruction, the existing
ThemeToggle widget is migrated into this real Settings UI rather than
rewritten. The apply_theme_callback pattern from SettingsPlaceholderPage
is preserved unchanged.

BackupService handles all filesystem operations. This page handles only
user interaction (file dialogs, confirmation dialogs, success/error
feedback). No business logic here.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from database.theme_settings import get_theme_mode, set_theme_mode
from services.backup_service import BackupService
from utils.icon_utils import apply_icon
from widgets.nav_bar import NavBar
from widgets.theme_toggle import ThemeToggle

APP_VERSION = "1.0"
CONTENT_MARGIN = 20
SECTION_SPACING = 32


def _section_heading(text: str) -> QLabel:
    label = QLabel(text)
    label.setProperty("role", "heading")
    return label


class SettingsPage(QWidget):
    """
    The real Settings page per Section 6.11:
    Theme | Automatic Backups | About.
    """

    def __init__(self, apply_theme_callback, backup_service: BackupService, parent=None) -> None:
        """
        apply_theme_callback: callable(theme_mode: str) -> None
            Single source of truth for stylesheet application (lives in
            app/application.py:apply_theme). Preserved from the placeholder.
        backup_service: BackupService instance for create/restore operations.
        """
        super().__init__(parent)
        self._apply_theme_callback = apply_theme_callback
        self._backup_service = backup_service

        self.nav_bar = NavBar(title="Settings")

        layout = QVBoxLayout()
        layout.setContentsMargins(CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN, CONTENT_MARGIN)
        layout.setSpacing(SECTION_SPACING)

        # -- Section 1: Theme --
        layout.addWidget(_section_heading("Theme"))

        self.theme_toggle = ThemeToggle(initial_theme_mode=get_theme_mode())
        self.theme_toggle.theme_changed.connect(self._on_theme_changed)
        layout.addWidget(self.theme_toggle, alignment=Qt.AlignmentFlag.AlignLeft)

        # -- Section 2: Automatic Backups --
        layout.addWidget(_section_heading("Backup & Restore"))

        self._last_backup_label = QLabel(
            f"Last backup: {self._backup_service.get_last_backup_display()}"
        )
        self._last_backup_label.setProperty("role", "secondary")
        layout.addWidget(self._last_backup_label)

        create_btn = QPushButton("Create Backup")
        apply_icon(create_btn, "backup")
        create_btn.clicked.connect(self._on_create_backup)
        layout.addWidget(create_btn)

        restore_btn = QPushButton("Restore Backup")
        apply_icon(restore_btn, "restore")
        restore_btn.clicked.connect(self._on_restore_backup)
        layout.addWidget(restore_btn)

        # -- Section 3: About --
        layout.addWidget(_section_heading("About"))

        about_label = QLabel(
            f"WardrobeOS\nVersion {APP_VERSION}\n\n"
            "Your personal wardrobe management app."
        )
        about_label.setProperty("role", "secondary")
        about_label.setWordWrap(True)
        layout.addWidget(about_label)

        layout.addStretch()

        container = QWidget()
        container.setLayout(layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(container)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)

        page_layout = QVBoxLayout()
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)
        page_layout.addWidget(self.nav_bar)
        page_layout.addWidget(scroll)
        self.setLayout(page_layout)

    def _on_theme_changed(self, theme_mode: str) -> None:
        """Apply + persist theme. Single source of truth remains in application.py."""
        self._apply_theme_callback(theme_mode)
        set_theme_mode(theme_mode)

    # ------------------------------------------------------------------ #
    # Backup
    # ------------------------------------------------------------------ #

    def _on_create_backup(self) -> None:
        from datetime import date
        default_name = f"wardrobe_backup_{date.today().isoformat()}.zip"
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Create Backup",
            default_name,
            "Backup Archives (*.zip)",
        )
        if not path:
            return

        try:
            self._backup_service.create_backup(path)
            self._last_backup_label.setText(
                f"Last backup: {self._backup_service.get_last_backup_display()}"
            )
            QMessageBox.information(
                self,
                "Backup Created",
                f"Backup saved successfully to:\n{path}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Backup Failed", str(exc))

    # ------------------------------------------------------------------ #
    # Restore
    # ------------------------------------------------------------------ #

    def _on_restore_backup(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Restore Backup",
            "",
            "Backup Archives (*.zip)",
        )
        if not path:
            return

        # Mandatory confirmation before destructive restore
        confirmed = _RestoreConfirmDialog.confirm(parent=self)
        if not confirmed:
            return

        try:
            self._backup_service.restore_backup(path)
            QMessageBox.information(
                self,
                "Restore Complete",
                "Backup restored successfully.\n\n"
                "Please restart the application to see your restored wardrobe.",
            )
        except (FileNotFoundError, ValueError) as exc:
            QMessageBox.critical(self, "Restore Failed", str(exc))
        except Exception as exc:
            QMessageBox.critical(
                self, "Restore Failed",
                f"An unexpected error occurred:\n{exc}"
            )


class _RestoreConfirmDialog(QDialog):
    """Confirmation dialog before performing a destructive restore."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Confirm Restore")

        message = QLabel(
            "Restoring a backup will replace your current wardrobe data\n"
            "and all clothing images with the backup contents.\n\n"
            "This cannot be undone.\n\n"
            "Are you sure you want to continue?"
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
    def confirm(parent=None) -> bool:
        return _RestoreConfirmDialog(parent=parent).exec() == QDialog.DialogCode.Accepted
