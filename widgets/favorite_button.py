"""
FavoriteButton — heart toggle for marking a clothing item as a favorite.

Per architecture Section 8 ("Favorite Button Animation, Revised"):
- Small scale-up on tap
- Smooth color transition (cream -> pink fill)
- No particle effects of any kind (sparkle/particle explicitly removed)

Per the user's Milestone 6 instruction: "should update instantly through
the repository signals." This button calls ClothingRepository.set_favorite()
on click (its only write), and also subscribes to
ClothingRepository.favorite_changed so it stays correct if the same item's
favorite state changes elsewhere (e.g. a future Favorites page action) —
no manual refresh, no polling, per architecture Section 3.

Contains no other business logic and never touches SQL directly.
"""

from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt
from PySide6.QtWidgets import QPushButton

from repositories.clothing_repository import ClothingRepository
from utils.icon_utils import get_icon

FAVORITE_BUTTON_SIZE = 36      # outer button diameter
ICON_SIZE_BASE = 22            # heart icon at rest
ICON_SIZE_SCALE_UP = 28        # heart icon at animation peak
ANIMATION_DURATION_MS = 150


class FavoriteButton(QPushButton):
    """Heart toggle, synced live to ClothingRepository.favorite_changed."""

    def __init__(
        self,
        item_id: int,
        repository: ClothingRepository,
        is_favorite: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._item_id = item_id
        self._repository = repository

        self.setCheckable(True)
        self.setChecked(is_favorite)
        self.setFixedSize(FAVORITE_BUTTON_SIZE, FAVORITE_BUTTON_SIZE)
        self.setProperty("role", "favorite-heart")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            f"QPushButton {{ border-radius: {FAVORITE_BUTTON_SIZE // 2}px; }}"
        )
        self._icon_empty = get_icon("heart_empty")
        self._icon_filled = get_icon("heart_filled")
        self._refresh_icon()

        self.clicked.connect(self._on_clicked)
        self._repository.favorite_changed.connect(self._on_favorite_changed_elsewhere)

    def _refresh_icon(self) -> None:
        """Show filled heart when checked, outline heart when unchecked."""
        icon = self._icon_filled if self.isChecked() else self._icon_empty
        if not icon.isNull():
            self.setIcon(icon)
            self.setIconSize(QSize(ICON_SIZE_BASE, ICON_SIZE_BASE))
            self.setText("")
        else:
            self.setText("\u2665")

    def _on_clicked(self) -> None:
        new_state = self.isChecked()
        self._refresh_icon()
        self._play_scale_animation()
        self._repository.set_favorite(self._item_id, new_state)

    def _on_favorite_changed_elsewhere(self, item_id: int, is_favorite: bool) -> None:
        if item_id != self._item_id:
            return
        if self.isChecked() != is_favorite:
            self.setChecked(is_favorite)
            self._refresh_icon()

    def _play_scale_animation(self) -> None:
        """
        Scale-up animation per Section 8's finalized spec.

        Animates iconSize, not geometry. This is the correct approach for
        buttons inside a QLayout: the button's position is owned by the
        layout and must never be moved. Animating iconSize grows and shrinks
        the rendered heart WITHIN the fixed-size button area, making drift
        geometrically impossible — the button's (x, y) never changes.

        Previous implementation animated `geometry` (position in parent
        coords), which caused cumulative drift because Qt integer rounding
        in QRect.moveCenter() could mis-restore the top-left by 1px per
        click, compounding across repeated toggles.
        """
        base = QSize(ICON_SIZE_BASE, ICON_SIZE_BASE)
        peak = QSize(ICON_SIZE_SCALE_UP, ICON_SIZE_SCALE_UP)

        animation = QPropertyAnimation(self, b"iconSize", self)
        animation.setDuration(ANIMATION_DURATION_MS)
        animation.setStartValue(base)
        animation.setKeyValueAt(0.5, peak)
        animation.setEndValue(base)
        animation.setEasingCurve(QEasingCurve.Type.OutInQuad)
        animation.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)
        self._active_animation = animation
