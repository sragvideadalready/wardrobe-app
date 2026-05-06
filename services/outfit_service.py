"""
OutfitService — Today's Outfit upsert + wear count delta logic.

Per architecture Section 6.1: "This logic lives entirely in OutfitService."

Core responsibility: when saving today's outfit, compare the new
selection against whatever was previously saved for today (if anything),
apply exactly the right wear_count increments and decrements, then upsert
the outfit_log row. No other feature modifies wear_count (Section 6.2:
"Only Today's Outfit logging affects wear_count and history").

Delta rules (Section 6.1 example):
    old = (Top A, Bottom B, Shoes C, Handbag None)
    new = (Top A, Bottom D, Shoes C, Handbag None)
    -> Bottom B: -1, Bottom D: +1, Top A: unchanged, Shoes C: unchanged.

Slots that stay the same (old id == new id): no change.
Slot cleared (old id present, new id None): decrement old only.
Slot filled (old id None, new id present): increment new only.
Slot swapped (old id X, new id Y, X != Y): decrement X, increment Y.
"""

from __future__ import annotations

from datetime import date

from models.outfit_log import OutfitLog
from repositories.clothing_repository import ClothingRepository
from repositories.outfit_log_repository import OutfitLogRepository


class OutfitService:
    """Outfit upsert + wear-count delta logic."""

    def __init__(
        self,
        outfit_log_repository: OutfitLogRepository,
        clothing_repository: ClothingRepository,
    ) -> None:
        self._outfit_repo = outfit_log_repository
        self._clothing_repo = clothing_repository

    def get_today_outfit(self) -> OutfitLog | None:
        """Return today's OutfitLog, or None if not yet logged."""
        return self._outfit_repo.get_today()

    def save_today_outfit(
        self,
        top_id: int | None,
        bottom_id: int | None,
        shoes_id: int | None,
        handbag_id: int | None,
    ) -> OutfitLog:
        """
        Save today's outfit, applying the correct wear-count delta.
        Loads any existing entry for today to compute the delta, then
        upserts the outfit_log row. Returns the saved OutfitLog.
        """
        today = date.today().isoformat()
        existing = self._outfit_repo.get_today()

        old_top = existing.top_id if existing else None
        old_bottom = existing.bottom_id if existing else None
        old_shoes = existing.shoes_id if existing else None
        old_handbag = existing.handbag_id if existing else None

        self._apply_delta(old_top, top_id)
        self._apply_delta(old_bottom, bottom_id)
        self._apply_delta(old_shoes, shoes_id)
        self._apply_delta(old_handbag, handbag_id)

        return self._outfit_repo.upsert(
            logged_date=today,
            top_id=top_id,
            bottom_id=bottom_id,
            shoes_id=shoes_id,
            handbag_id=handbag_id,
        )

    def _apply_delta(self, old_id: int | None, new_id: int | None) -> None:
        """
        Apply the wear-count delta for a single slot transition.
        Same id (including both None) = no change.
        """
        if old_id == new_id:
            return
        if old_id is not None:
            self._clothing_repo.decrement_wear_count(old_id)
        if new_id is not None:
            self._clothing_repo.increment_wear_count(new_id)
