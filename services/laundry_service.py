"""
LaundryService — purely informational laundry status toggling.

Per architecture Section 4 (folder structure comment): "purely
informational status toggling." Laundry status never restricts selection
anywhere in the application (Section 6.4) — it is tracking-only. This
service exists because the architecture names it explicitly; it wraps
ClothingRepository.set_in_laundry() with a clear domain-level name and
a single validation (item must exist before toggling).

No business logic beyond existence check — no rules about which items
can be in laundry, no limits, no workflow constraints. The repository
emits item_updated on every toggle; UI subscribers (LaundryPage,
ClothingDetailPage's laundry button) react via that signal.
"""

from __future__ import annotations

from repositories.clothing_repository import ClothingRepository


class LaundryService:
    """Purely informational laundry status toggling."""

    def __init__(self, repository: ClothingRepository) -> None:
        self._repository = repository

    def mark_in_laundry(self, item_id: int) -> None:
        """Add an item to the laundry list."""
        if self._repository.get_by_id(item_id) is None:
            raise LookupError(f"Clothing item {item_id} does not exist.")
        self._repository.set_in_laundry(item_id, True)

    def remove_from_laundry(self, item_id: int) -> None:
        """Remove an item from the laundry list (mark as washed)."""
        if self._repository.get_by_id(item_id) is None:
            raise LookupError(f"Clothing item {item_id} does not exist.")
        self._repository.set_in_laundry(item_id, False)

    def toggle(self, item_id: int, is_in_laundry: bool) -> None:
        """Set laundry status to the given value."""
        if self._repository.get_by_id(item_id) is None:
            raise LookupError(f"Clothing item {item_id} does not exist.")
        self._repository.set_in_laundry(item_id, is_in_laundry)
